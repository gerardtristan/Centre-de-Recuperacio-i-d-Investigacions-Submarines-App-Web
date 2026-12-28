# ruff: noqa: F811 (fixtures importades com a paràmetres)
"""ENC-134 (decisió 134; RN-M06-29): documents d'una llicència i còpia del DNI, sense pantalles.
«CA-n» és el criteri n de l'encàrrec. Només dades inventades."""

import datetime
import io
import threading

import pytest
from django.core.exceptions import ValidationError
from django.core.files.storage import storages
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection, transaction
from django.http import Http404
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.activities import filings
from apps.activities.models import CertificationFiling
from apps.activities.tests.helpers import a_member
from apps.activities.tests.test_card_photos import GPS, jpeg, png
from apps.activities.tests.test_filings import (  # noqa: F401 (fixtures)
    levels,
    padi_cert,
    secretary,
    setting,
)
from apps.core import audit, files, privacy
from apps.core.audit import Action
from apps.core.models import AuditEntry, PrivateFile, Role, RolePermission, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.licences import day, documents, filing, services, types
from apps.licences.models import Licence, LicenceAttachment, LicenceDocumentType, LicenceType
from conftest import CommittedDataTestCase

pytestmark = pytest.mark.django_db
Removal = LicenceAttachment.Removal
PDF = b"%PDF-1.7\n%justificant inventat\n"


def upload(target, by, *, identity=False, data=None, name="foto.jpg", kind=None):
    kind = kind or LicenceDocumentType.objects.filter(is_identity=identity).first()
    return documents.upload(target, kind, SimpleUploadedFile(name, data or jpeg()), by=by)


def gone(attachment, cause):
    """La fila hi és, sense fitxer, i el contingut ja no és a l'emmagatzematge."""
    key = attachment.file.storage_key
    attachment.refresh_from_db()
    assert (attachment.file, attachment.removal) == (None, cause)
    assert attachment.removed_at is not None and not storages["private"].exists(key)
    return True


@pytest.fixture
def holder():
    return a_member("Laia")


@pytest.fixture
def licence(holder, make_licence):
    return make_licence(person=holder.person)


@pytest.fixture
def asks(annual):
    """El tipus de llicència demana la còpia del DNI."""
    annual.requires_identity_copy = True
    annual.save()


@pytest.fixture
def homologation(holder, levels, make_admin):
    setting(documents.FILING_KEY, True, make_admin(Role.Code.ADMINISTRATOR))
    return filings.request_homologation(padi_cert(holder.person, levels[0]), by=holder)


# --- CA-1 i CA-3: què es pot pujar i com es desa ------------------------------------------------


@pytest.mark.parametrize(
    ("name", "data", "code"),
    [
        ("foto.jpg", b"MZ programa inventat", "type"),
        ("foto.jpg", PDF, "type"),
        ("foto.jpg", b"\xff\xd8\xff" + b"trencada", "broken"),
        ("foto.heic", b"\x00\x00\x00\x18ftypheic" + b"\x00" * 8, "heic"),
    ],
)
def test_ca_1_a_file_that_is_not_what_it_says_is_rejected(licence, holder, name, data, code):
    with pytest.raises(ValidationError) as error:
        upload(licence, holder, name=name, data=data)
    assert error.value.code == code
    assert not LicenceAttachment.objects.exists() and not PrivateFile.objects.exists()


def test_ca_3_the_saved_photo_has_no_location_and_is_encrypted(licence, holder):
    webp = io.BytesIO()
    exif = Image.Exif()
    exif[0x010E] = GPS.decode()
    Image.new("RGB", (40, 25)).save(webp, "WEBP", exif=exif)
    for name, data in (("a.jpg", jpeg()), ("b.png", png()), ("c.webp", webp.getvalue())):
        assert GPS in data
        file = upload(licence, holder, name=name, data=data).file
        content = files.read_decrypted(file)
        assert GPS not in content and content.startswith(b"\xff\xd8\xff")
        assert not Image.open(io.BytesIO(content)).getexif()
        assert file.storage_key.startswith("llicencies/")
        with storages["private"].open(file.storage_key) as stored:
            assert content not in stored.read()


def test_a_big_photo_is_reduced_and_a_pdf_is_kept_as_it_is(licence, holder):
    big = upload(licence, holder, data=jpeg((3000, 100))).file
    assert Image.open(io.BytesIO(files.read_decrypted(big))).width == documents.MAX_SIDE
    pdf = upload(licence, holder, name="j.pdf", data=PDF)
    assert documents.open_document(holder, pdf)[0] == PDF


def test_a_photo_is_saved_the_right_way_up_and_a_huge_one_is_rejected(licence, holder, monkeypatch):
    exif, out = Image.Exif(), io.BytesIO()
    exif[0x0112] = 6  # feta amb el mòbil dret
    Image.new("RGB", (40, 25)).save(out, "JPEG", exif=exif)
    content = files.read_decrypted(upload(licence, holder, data=out.getvalue()).file)
    assert Image.open(io.BytesIO(content)).size == (25, 40)
    monkeypatch.setattr(documents, "MAX_PIXELS", 40 * 25 - 1)
    with pytest.raises(ValidationError) as error:
        upload(licence, holder, name="b.png", data=png())
    assert error.value.code == "big"


def test_the_size_limit_also_counts_the_photo_before_it_is_reduced(licence, holder, monkeypatch):
    """Un JPEG progressiu en guarda tots els coeficients, encara que en surti reduït."""
    monkeypatch.setattr(documents, "MAX_SOURCE_PIXELS", 4000 * 3000 - 1)
    with pytest.raises(ValidationError) as error:
        upload(licence, holder, data=jpeg((4000, 3000)))
    assert error.value.code == "big"


def test_a_wide_photo_from_a_phone_is_accepted(licence, holder):
    content = files.read_decrypted(upload(licence, holder, data=jpeg((6000, 3376))).file)
    assert Image.open(io.BytesIO(content)).width == documents.MAX_SIDE


def test_a_photo_with_broken_metadata_is_rejected_with_a_message(licence, holder, monkeypatch):
    monkeypatch.setattr(documents.ImageOps, "exif_transpose", lambda image: int(None))
    with pytest.raises(ValidationError) as error:
        upload(licence, holder)
    assert error.value.code == "broken"


# --- CA-2: qui els obre -------------------------------------------------------------------------


def test_ca_2_only_the_holder_and_lc12_open_it_and_each_opening_is_audited(
    login_as, licence, holder, secretary, make_admin
):
    attachment = upload(licence, holder)
    mine = reverse("licences:document", args=[attachment.pk])
    admin = reverse("administration:licence_document", args=[attachment.pk])
    for account, area, url in ((holder, AREA_PERSONAL, mine), (secretary, AREA_ADMIN, admin)):
        client = login_as(account, area)
        response = client.get(url)
        assert response.status_code == 200 and response["Cache-Control"] == "no-store"
        assert response["X-Content-Type-Options"] == "nosniff"
        assert response["Referrer-Policy"] == "no-referrer"
        # La vista general no n'obre cap: allà no hi ha marca d'aigua ni C2.
        space = "core" if url == mine else "administration"
        general = reverse(f"{space}:private_file", args=[attachment.file_id])
        assert client.get(general).status_code == 404
    opened = AuditEntry.objects.filter(action=Action.FILE_OPENED)
    assert {e.actor_account_id for e in opened} == {holder.pk, secretary.pk}
    assert "Laia" not in str([e.details for e in opened])

    assert login_as(a_member("Pau"), AREA_PERSONAL).get(mine).status_code == 404
    for role in (Role.Code.PRESIDENT, Role.Code.TREASURER, Role.Code.INSTRUCTOR, Role.Code.BOARD):
        assert login_as(make_admin(role), AREA_ADMIN).get(admin).status_code == 404
    assert opened.count() == 2


def test_the_identity_copy_needs_c2_too_and_is_always_watermarked(
    asks, licence, holder, secretary, make_admin
):
    attachment = upload(licence, holder, identity=True, data=jpeg((900, 600)))
    stored = files.read_decrypted(attachment.file)
    for account in (holder, secretary):
        content, _file = documents.open_document(account, attachment)
        marked, clean = (Image.open(io.BytesIO(c)).convert("L") for c in (content, stored))
        assert marked.size == clean.size
        for box in ((0, 0, 450, 300), (450, 300, 900, 600)):  # retallar-la no la treu
            assert marked.crop(box).getextrema() != clean.crop(box).getextrema()

    treasurer = make_admin(Role.Code.TREASURER)
    RolePermission.objects.create(
        role=Role.objects.get(code=Role.Code.TREASURER), permission_code=documents.PERMISSION,
        scope="all",
    )  # fmt: skip
    documents.open_document(treasurer, upload(licence, holder))
    with pytest.raises(Http404):
        documents.open_document(treasurer, attachment)  # LC12 sense C2
    with pytest.raises(Http404):
        upload(licence, treasurer, identity=True)


def test_read_only_lc12_opens_but_does_not_upload_or_withdraw(licence, holder, secretary):
    RolePermission.objects.filter(
        role__code=Role.Code.SECRETARY, permission_code=documents.PERMISSION
    ).update(scope="read")
    attachment = upload(licence, holder)
    documents.open_document(secretary, attachment)
    with pytest.raises(Http404):
        upload(licence, secretary)
    with pytest.raises(Http404):
        documents.withdraw(attachment, reason="Prova", by=secretary)


# --- CA-4: el document d'identitat --------------------------------------------------------------


def test_ca_4_nothing_asks_for_it_until_the_club_says_so(licence, holder, levels):
    assert not LicenceType.objects.filter(requires_identity_copy=True).exists()
    assert Setting.objects.get(key=documents.FILING_KEY).initial_value is False
    filing_ = filings.request_homologation(padi_cert(holder.person, levels[0]), by=holder)
    for target in (licence, filing_):
        assert not documents.identity_missing(target)
        with pytest.raises(ValidationError, match="no demana"):
            upload(target, holder, identity=True)
    assert not PrivateFile.objects.exists()


def test_ca_4_only_while_the_procedure_is_open_and_only_a_photo(asks, licence, holder):
    assert documents.identity_missing(licence)
    with pytest.raises(ValidationError):
        upload(licence, holder, identity=True, name="dni.pdf", data=PDF)
    upload(licence, holder, identity=True)
    assert not documents.identity_missing(licence)
    Licence.objects.filter(pk=licence.pk).update(status="active")
    with pytest.raises(ValidationError, match="no demana"):
        upload(licence, holder, identity=True)


def test_ca_4_it_goes_away_when_the_licence_is_active(
    asks, licence, holder, secretary, django_capture_on_commit_callbacks
):
    Licence.objects.filter(pk=licence.pk).update(status="paid")
    copy, photo = upload(licence, holder, identity=True), upload(licence, holder)
    with django_capture_on_commit_callbacks(execute=True):
        filing.mark_active(licence, "FED-1", actor=secretary, today=datetime.date(2027, 3, 15))
    assert gone(copy, Removal.COMPLETED) and copy.removed_by == secretary
    assert copy.uploaded_by == holder
    assert documents.live().get() == photo  # els altres documents es queden


def test_ca_4_it_goes_away_when_the_licence_is_cancelled_or_lapses(
    asks, licence, holder, secretary, make_licence, django_capture_on_commit_callbacks
):
    copy = upload(licence, holder, identity=True)
    with django_capture_on_commit_callbacks(execute=True):
        services.cancel(licence, "Duplicada", actor=secretary)
    assert gone(copy, Removal.COMPLETED)

    one_day = make_licence(person=holder.person, validity_rule="single_day", status="paid",
                           expires_on=datetime.date(2027, 3, 15))  # fmt: skip
    copy = upload(one_day, holder, identity=True)
    with django_capture_on_commit_callbacks(execute=True):
        assert day.lapse_overdue(datetime.date(2027, 3, 16)) == 1
    assert gone(copy, Removal.COMPLETED) and copy.removed_by is None


@pytest.mark.parametrize("done", [True, False])
def test_ca_4_it_goes_away_when_the_homologation_is_resolved(
    homologation, holder, secretary, levels, done, django_capture_on_commit_callbacks
):
    copy = upload(homologation, holder, identity=True)
    with pytest.raises(ValidationError, match="aquí"):  # una homologació només té el DNI
        upload(homologation, holder)
    filings.mark_filed(homologation, by=secretary)
    with django_capture_on_commit_callbacks(execute=True):
        if done:
            filings.mark_done(homologation, by=secretary, target_level=levels[1], number="F-1",
                              issued_on=datetime.date(2027, 3, 1))  # fmt: skip
        else:
            filings.reject(homologation, by=secretary, reason="Falta un paper")
    assert gone(copy, Removal.COMPLETED)
    assert not documents.identity_missing(CertificationFiling.objects.get(pk=homologation.pk))


def test_ca_4_it_never_outlives_the_maximum_days(asks, licence, holder):
    copy = upload(licence, holder, identity=True)
    today = timezone.localdate()
    assert documents.purge_expired(today + datetime.timedelta(days=29)) == 0
    LicenceAttachment.objects.filter(pk=copy.pk).update(
        uploaded_at=timezone.now() - datetime.timedelta(days=30)
    )
    with pytest.raises(Http404):  # ni s'obre, si la tasca encara no ha corregut
        documents.open_document(holder, copy)
    assert documents.purge_expired() == 1
    assert gone(copy, Removal.EXPIRED) and copy.removed_by is None


def test_unticking_the_box_erases_the_copies_nobody_needs(
    asks, annual, licence, holder, make_admin
):
    copy = upload(licence, holder, identity=True)
    types.set_requires_identity_copy(annual, False, actor=make_admin(Role.Code.ADMINISTRATOR))
    assert documents.purge_expired() == 1 and gone(copy, Removal.COMPLETED)


def test_if_the_storage_fails_the_licence_is_active_and_the_next_day_erases_it(
    asks, licence, holder, secretary, monkeypatch, django_capture_on_commit_callbacks
):
    copy = upload(licence, holder, identity=True)
    with monkeypatch.context() as broken:
        broken.setattr(storages["private"], "delete", lambda name: 1 / 0)
        with django_capture_on_commit_callbacks(execute=True):
            services.cancel(licence, "Duplicada", actor=secretary)
    licence.refresh_from_db()
    assert licence.status == "cancelled" and documents.live().get() == copy
    assert documents.purge_expired() == 1 and gone(copy, Removal.COMPLETED)


def test_an_inactive_type_does_not_take_new_documents_but_the_identity_asked_for(
    asks, licence, holder
):
    LicenceDocumentType.objects.update(active=False)
    with pytest.raises(ValidationError, match="aquí"):
        upload(licence, holder)
    assert upload(licence, holder, identity=True).pk
    assert [row.is_identity for row in documents.uploadable_types(holder, licence)] == [True]


# --- CA-5: conservació, i retirar ---------------------------------------------------------------


def test_ca_5_the_file_goes_after_the_term_and_the_licence_stays(licence, holder):
    LicenceAttachment.objects.filter(pk=upload(licence, holder).pk).update(
        uploaded_at=timezone.make_aware(datetime.datetime(2027, 3, 15, 10))
    )
    photo = documents.live().get()
    assert documents.purge_expired(datetime.date(2028, 12, 31)) == 0  # caduca el 31/12/2027
    assert documents.purge_expired(datetime.date(2029, 1, 1)) == 1
    assert gone(photo, Removal.EXPIRED)
    assert Licence.objects.filter(pk=licence.pk).exists()
    entry = AuditEntry.objects.get(action=documents.ACTION_REMOVED)
    assert (entry.actor_kind, entry.actor_origin) == ("system", "licences.purge_documents")


def test_a_date_that_cannot_be_counted_does_not_stop_the_others(asks, make_licence, holder):
    far = make_licence(person=holder.person, expires_on=datetime.date(9999, 12, 31))
    kept, copy = upload(far, holder), upload(far, holder, identity=True)
    LicenceAttachment.objects.update(uploaded_at=timezone.now() - datetime.timedelta(days=60))
    assert documents.purge_expired() == 1 and gone(copy, Removal.EXPIRED)
    assert documents.live().get() == kept


def test_a_file_is_never_erased_inside_a_transaction_that_could_be_undone(licence, holder):
    attachment = upload(licence, holder)
    with pytest.raises(RuntimeError), transaction.atomic():
        documents.withdraw(attachment, reason="És borrosa", by=holder)
    assert documents.open_document(holder, attachment)


def test_withdrawing_needs_a_reason_and_the_holder_only_withdraws_their_own(
    licence, holder, secretary
):
    mine, clubs = upload(licence, holder), upload(licence, secretary)
    with pytest.raises(ValidationError):
        documents.withdraw(mine, reason=" ", by=holder)
    with pytest.raises(Http404):
        documents.withdraw(clubs, reason="No el vull", by=holder)
    documents.withdraw(mine, reason="És borrosa", by=holder)
    assert gone(mine, Removal.WITHDRAWN) and mine.removal_reason == "És borrosa"
    with pytest.raises(ValidationError):
        documents.withdraw(mine, reason="Un altre cop", by=secretary)


# --- CA-6 i CA-7: RGPD --------------------------------------------------------------------------


def test_ca_6_an_erasure_deletes_them_all(
    asks, licence, homologation, holder, secretary, django_capture_on_commit_callbacks
):
    kept = [upload(licence, holder), upload(licence, holder, identity=True),
            upload(homologation, holder, identity=True)]  # fmt: skip
    old = upload(licence, holder)
    documents.withdraw(old, reason="La Laia no la vol", by=secretary)
    with django_capture_on_commit_callbacks(execute=True):
        privacy.anonymise_person(holder.person, by=secretary)
    assert all(gone(attachment, Removal.ERASED) for attachment in kept)
    old.refresh_from_db()
    assert "Laia" not in old.removal_reason
    entry = AuditEntry.objects.get(action=documents.ACTION_REMOVED, target_id=str(old.pk))
    assert "Laia" not in entry.reason
    with pytest.raises(Http404):
        upload(Licence.objects.get(pk=licence.pk), secretary)


def test_ca_6_a_task_erases_them_too(
    licence, homologation, holder, make_admin, django_capture_on_commit_callbacks
):
    """La tasca de les baixes i qualsevol altra no tenen compte: qui, al registre."""
    task = audit.system("tasca inventada")
    copy = upload(homologation, holder, identity=True)
    with django_capture_on_commit_callbacks(execute=True):
        setting(documents.FILING_KEY, False, make_admin(Role.Code.ADMINISTRATOR))  # ja no cal
        documents.close_identity(homologation, by=task)
    assert gone(copy, Removal.COMPLETED) and copy.removed_by is None
    kept = upload(licence, holder)
    with django_capture_on_commit_callbacks(execute=True):
        privacy.anonymise_person(holder.person, by=task)
    assert gone(kept, Removal.ERASED) and kept.removed_by is None


class TestUploadingWhileThePersonIsErased(CommittedDataTestCase):
    def test_ca_6_the_document_does_not_outlive_the_person(self):
        holder = a_member("Laia")
        kind = LicenceType.objects.create(
            name="Anual (inventada)", category="amateur", validity_rule="calendar_year"
        )
        licence = Licence.objects.create(
            person=holder.person, licence_type=kind, validity_rule=kind.validity_rule,
            status="requested", origin="club", price_kind="member", price_cents=9000,
            starts_on=datetime.date(2027, 3, 15), expires_on=datetime.date(2027, 12, 31),
        )  # fmt: skip

        def erase():
            try:
                privacy.anonymise_person(holder.person, by=audit.system("prova"))
            finally:
                connection.close()

        eraser, read = threading.Thread(target=erase), documents._read

        def read_while_erasing(*args, **kwargs):
            eraser.start()
            eraser.join(2)
            return read(*args, **kwargs)

        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(documents, "_read", read_while_erasing)
            attachment = upload(licence, holder)
        eraser.join(20)
        assert gone(attachment, Removal.ERASED)


def test_ca_7_they_are_in_the_personal_export_without_the_file(
    asks, licence, homologation, holder, secretary
):
    upload(licence, secretary)
    copy = upload(homologation, holder, identity=True)
    club, own = privacy.export_person(holder.person)["llicencies"]["documents"]
    assert (club["llicencia"], club["pujat_per"]) == (licence.licence_type.name, "El club")
    assert (own["tipus"], own["llicencia"], own["pujat_per"], own["esborrat_el"]) == (
        "Document d'identitat", "Homologació", "Tu", None,
    )  # fmt: skip
    assert str(copy.file_id) not in str(own)
