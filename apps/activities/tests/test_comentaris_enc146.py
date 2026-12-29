# ruff: noqa: F811 (fixtures importades com a paràmetres)
"""ENC-146 (b) (decisió 134; RN-M02-68): els comentaris amb fitxers d'una activitat de medi ambient,
sense la pantalla (`test_fil_comentaris_enc146.py`). «CA-n» és el criteri n de l'encàrrec. Només
dades inventades."""

import datetime
import io
import threading
import uuid
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from django.core.exceptions import ValidationError
from django.core.files.storage import storages
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, OperationalError, connection, transaction
from django.http import Http404
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from apps.accounts.models import Account
from apps.activities import card_photos, comments
from apps.activities.models import Activity, ActivityComment, ActivityCommentFile
from apps.core import files, privacy
from apps.core.models import AuditEntry, PrivateFile, Role, RolePermission
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.core.tests.test_office_files_enc146 import EXE, ooxml, pack
from conftest import CommittedDataTestCase, run_together

from .helpers import an_outing
from .test_card_photos import GPS, PNG, jpeg
from .test_enrolment import _committed_manager
from .test_environment import env_outing, manager  # noqa: F401 (fixtures)

pytestmark = pytest.mark.django_db
S, R = Activity.Status, Role.Code
PDF = b"%PDF-1.7\n%transsecte inventat\n"
TEXT = "Plànol inventat del transsecte."
REASON = "És el plànol de l'any passat (inventat)."


def a_file(name="transsecte.pdf", content=PDF):
    return SimpleUploadedFile(name, content)


def opened(account, each):
    return admin_client(account).get(reverse("administration:private_file", args=[each.file_id]))


@pytest.fixture
def outing(manager):
    return env_outing(manager, status=S.OPEN, title="Cens inventat")


@pytest.fixture
def comment(outing, manager):
    return comments.publish(outing, by=manager, text=TEXT, uploads=[a_file()])


@pytest.fixture
def treasurer(make_admin):
    return make_admin(R.TREASURER)  # AC7, sense AC14


@pytest.fixture
def board(make_admin):
    return make_admin(R.BOARD)  # AC14 «Cons.», sense AC7


# --- Publicar -----------------------------------------------------------------------------------


@pytest.mark.parametrize("status", [S.DRAFT, S.OPEN, S.IN_PROGRESS, S.DONE, S.CLOSED])
def test_a_comment_with_files_before_and_after_the_day(manager, status):
    outing = env_outing(manager, status=status)
    uploads = [a_file(), a_file("fitxa espècies.docx", ooxml())]
    comment = comments.publish(outing, by=manager, text=f" {TEXT} ", uploads=uploads)
    assert (comment.text, comment.author) == (TEXT, manager)
    assert [each.name for each in comment.files.all()] == ["transsecte.pdf", "fitxa espècies.docx"]
    stored = comment.files.first().file
    assert (stored.kind, stored.owner) == (PrivateFile.Kind.ACTIVITY_FILE, manager.person)
    with storages["private"].open(stored.storage_key, "rb") as handle:
        assert PDF not in handle.read()  # xifrat
    entry = AuditEntry.objects.get(action=comments.PUBLISHED)
    assert entry.details == {"activity": outing.pk, "files": 2}  # ni el text ni cap nom
    assert "transsecte" not in str(entry.__dict__) + stored.download_name


def test_ca_1_a_wrong_file_is_rejected_with_its_name_and_the_reason(manager, outing):
    wrong = {
        "macros.docx": (ooxml(extra=[("word/vbaProject.bin", "x")]), "macros"),
        "programa.docx": (EXE, "no és el que diu el nom"),
        "comprimit.zip": (pack([("a.txt", "hola")]), ""),
        "foto.heic": (b"\x00\x00\x00\x18ftypheic" + bytes(20), "JPG"),
        "tallada.jpg": (b"\xff\xd8\xff\xe0\x00\x01" + bytes(4), "llegir la imatge"),
    }
    for name, (content, why) in wrong.items():
        with pytest.raises(ValidationError) as error:
            comments.publish(
                outing, by=manager, text=TEXT, uploads=[a_file(), a_file(name, content)]
            )
        (message,) = error.value.messages
        assert message.startswith(f"«{name}»: ") and why in message
    with pytest.raises(ValidationError) as error:
        comments.publish(
            outing, by=manager, text=TEXT,
            uploads=[a_file(name, content) for name, (content, _why) in wrong.items()],
        )  # fmt: skip
    assert len(error.value.messages) == len(wrong)  # tots alhora, també la foto malmesa
    assert not ActivityComment.objects.exists() and not PrivateFile.objects.exists()  # tot o res


def test_ca_2_a_file_without_text_asks_what_it_is(manager, outing):
    for text, uploads, message in (
        ("  ", [a_file()], "Escriu què hi adjuntes."),
        ("", [], "Escriu el comentari."),
        ("x" * 2001, [], "massa llarg"),
        (TEXT, [a_file()] * (comments.MAX_FILES + 1), "10 fitxers com a màxim"),
        ("Cala\x00", [a_file()], "caràcters nuls"),
    ):
        with pytest.raises(ValidationError, match=message):
            comments.publish(outing, by=manager, text=text, uploads=uploads)
    assert not ActivityComment.objects.exists() and not PrivateFile.objects.exists()
    with pytest.raises(IntegrityError), transaction.atomic():
        ActivityComment.objects.create(activity=outing, text="", author=manager)


def stored_files():
    folder = files.KIND_PREFIXES[PrivateFile.Kind.ACTIVITY_FILE]
    try:
        return set(storages["private"].listdir(folder)[1])
    except FileNotFoundError:
        return set()


def test_the_activity_is_not_locked_while_the_files_go_up(manager, outing):
    with CaptureQueriesContext(connection) as queries:
        comments.publish(outing, by=manager, text=TEXT, uploads=[a_file(), a_file("b.pdf")])
    sql = [query["sql"] for query in queries]
    (lock,) = (n for n, each in enumerate(sql) if "FOR NO KEY UPDATE" in each)
    saved = [n for n, each in enumerate(sql) if each.startswith('INSERT INTO "core_privatefile"')]
    assert len(saved) == 2 and max(saved) < lock


@pytest.mark.parametrize("problem", ["cancelled", "changed", "disabled"])
def test_all_or_nothing_also_in_the_storage(manager, outing, monkeypatch, problem):
    before, store = stored_files(), files.store
    expected = ValidationError if problem == "cancelled" else Http404
    immersion = an_outing(manager)

    def interrupted(*args, **kwargs):
        if kwargs["download_name"].endswith("-2.pdf"):  # mentre es puja el segon
            if problem == "disabled":
                Account.objects.filter(pk=manager.pk).update(status=Account.Status.DISABLED)
            else:
                Activity.objects.filter(pk=outing.pk).update(**{
                    "cancelled": {"status": S.CANCELLED, "cancellation_reason": "Mala mar"},
                    "changed": {"outing_type": immersion.outing_type, "subtype": None},
                }[problem])  # fmt: skip
        return store(*args, **kwargs)

    monkeypatch.setattr(files, "store", interrupted)
    with pytest.raises(expected):
        comments.publish(outing, by=manager, text=TEXT, uploads=[a_file(), a_file("b.pdf")])
    assert not ActivityComment.objects.exists() and not PrivateFile.objects.exists()
    assert stored_files() == before


def test_a_connection_lost_after_saving_loses_no_file(manager, outing, monkeypatch):
    @contextmanager
    def dropped():
        with transaction.atomic():
            yield
        raise OperationalError  # confirmat, però la resposta no arriba

    key = uuid.uuid4()
    with monkeypatch.context() as patched:
        patched.setattr(comments, "transaction", SimpleNamespace(atomic=dropped))
        with pytest.raises(OperationalError):
            comments.publish(outing, by=manager, text=TEXT, uploads=[a_file()], submission=key)
    each = ActivityCommentFile.objects.get()
    assert opened(manager, each).content == PDF
    again = comments.publish(outing, by=manager, text=TEXT, uploads=[a_file()], submission=key)
    assert again == each.comment


def test_a_file_that_cannot_be_deleted_does_not_hide_the_message(manager, outing, monkeypatch):
    before, store = stored_files(), files.store

    def cancels(*args, **kwargs):
        Activity.objects.filter(pk=outing.pk).update(
            status=S.CANCELLED, cancellation_reason="Mala mar"
        )
        return store(*args, **kwargs)

    monkeypatch.setattr(files, "store", cancels)
    with patch.object(type(storages["private"]), "delete", side_effect=OSError):
        with pytest.raises(ValidationError, match="s'ha cancel·lat"):
            comments.publish(outing, by=manager, text=TEXT, uploads=[a_file()])
    assert len(stored_files() - before) == 1
    files.purge_orphan_files(now=timezone.now() + datetime.timedelta(days=2))
    assert not stored_files() - before


class TestTwoClicksAtOnce(CommittedDataTestCase):
    def test_two_equal_requests_at_once_save_one(self):
        self._two_clicks()
        assert self.left == 1

    def test_the_second_click_does_not_fail_if_its_file_cannot_be_deleted(self):
        with patch.object(type(storages["private"]), "delete", side_effect=OSError):
            self._two_clicks()
        assert self.left == 2  # l'altre, per a `purge_orphan_files`

    def _two_clicks(self):
        manager = _committed_manager()
        outing = env_outing(manager, status=S.OPEN)
        before, store, key = stored_files(), files.store, uuid.uuid4()
        both, saved = threading.Barrier(2), []

        def together(*args, **kwargs):  # cap dels dos ha desat res quan l'altre puja el fitxer
            both.wait(20)
            return store(*args, **kwargs)

        def click():
            saved.append(comments.publish(
                outing, by=manager, text=TEXT, uploads=[a_file()], submission=key
            ))  # fmt: skip

        with patch.object(files, "store", together):
            run_together([click, click])

        assert saved[0] == saved[1]
        assert ActivityComment.objects.count() == PrivateFile.objects.count() == 1
        self.left = len(stored_files() - before)
        assert AuditEntry.objects.filter(action=comments.PUBLISHED).count() == 1


def test_the_same_page_with_other_files_saves_them_too(manager, outing):
    key = uuid.uuid4()
    for upload in (a_file(), a_file(content=PDF + b"una altra versio"), a_file("b.pdf")):
        comments.publish(outing, by=manager, text=TEXT, uploads=[upload], submission=key)
    assert ActivityComment.objects.count() == PrivateFile.objects.count() == 3


def test_a_double_click_saves_one_and_an_old_page_with_another_text_saves_two(manager, outing):
    key = uuid.uuid4()
    first, again = (
        comments.publish(outing, by=manager, text=TEXT, uploads=[a_file()], submission=key)
        for _click in range(2)
    )
    assert first == again and PrivateFile.objects.count() == 1
    assert AuditEntry.objects.filter(action=comments.PUBLISHED).count() == 1
    other = comments.publish(outing, by=manager, text="Un altre comentari.", submission=key)
    assert other != first and ActivityComment.objects.count() == 2


def test_no_photo_keeps_its_location(manager, outing):
    webp, exif = io.BytesIO(), Image.Exif()
    exif[0x010E] = GPS.decode()
    Image.new("RGB", (40, 25)).save(webp, "WEBP", exif=exif)
    # Alguns mòbils afegeixen una segona foto al darrere, amb les seves metadades.
    photos = {"a.jpg": jpeg() + jpeg(), "b.png": PNG, "c.webp": webp.getvalue()}
    assert all(GPS in content for content in photos.values())
    comments.publish(
        outing, by=manager, text=TEXT, uploads=[a_file(*each) for each in photos.items()]
    )
    saved = ActivityCommentFile.objects.select_related("file")
    assert [each.name for each in saved] == ["a.jpg", "b.png", "c.jpg"]
    for each in saved:
        content = files.read_decrypted(each.file)
        assert GPS not in content and Image.open(io.BytesIO(content)).size == (40, 25)
        assert each.file.content_type.startswith("image/")


@pytest.mark.parametrize("options", [{}, {"progressive": True}])
def test_a_jpeg_ends_where_the_picture_ends(options):
    out = io.BytesIO()
    noise = Image.effect_noise((160, 120), 80).convert("RGB")
    noise.save(out, "JPEG", quality=95, **options)
    clean = card_photos.strip_jpeg(out.getvalue() + b"\x00\x00" + jpeg())
    assert clean == card_photos.strip_jpeg(out.getvalue()) and GPS not in clean
    assert Image.open(io.BytesIO(clean)).tobytes() == Image.open(out).tobytes()


# --- Qui ----------------------------------------------------------------------------------------


def test_who_comments_opens_and_withdraws(make_admin, treasurer, board, outing, comment):
    each = comment.files.get()
    assert opened(treasurer, each).content == opened(board, each).content == PDF
    comments.publish(outing, by=treasurer, text="Des de tresoreria.")
    instructor = make_admin(R.INSTRUCTOR)
    for account in (board, instructor):
        with pytest.raises(Http404):
            comments.publish(outing, by=account, text=TEXT)
    for account in (board, treasurer, instructor):
        with pytest.raises(Http404):
            comments.withdraw(comment, by=account, reason=REASON)
    RolePermission.objects.filter(
        role__code=R.TREASURER, permission_code="activities.manage"
    ).delete()
    for account in (treasurer, instructor):
        assert opened(account, each).status_code == 404
        assert not comments.can_see(account, outing)


def test_only_the_files_of_a_live_comment_of_an_environmental_activity_open(manager, comment):
    each, immersion = comment.files.get(), an_outing(manager)
    with pytest.raises(Http404):
        comments.publish(immersion, by=manager, text=TEXT)
    loose = files.store(  # d'aquest tipus, però de cap comentari
        PDF, owner=manager.person, kind=PrivateFile.Kind.ACTIVITY_FILE,
        content_type="application/pdf", download_name="solt.pdf",
    )  # fmt: skip
    url = reverse("administration:private_file", args=[loose.pk])
    assert admin_client(manager).get(url).status_code == 404
    Activity.objects.filter(pk=comment.activity_id).update(
        outing_type=immersion.outing_type, subtype=None
    )
    assert opened(manager, each).status_code == 404  # la pestanya tampoc no hi és


def test_a_cancelled_activity_takes_no_more_comments(manager, outing, comment):
    Activity.objects.filter(pk=outing.pk).update(status=S.CANCELLED, cancellation_reason="Mala mar")
    with pytest.raises(ValidationError, match="ja no s'hi pot comentar"):
        comments.publish(outing, by=manager, text="Tard.")
    comments.withdraw(comment, by=manager, reason=REASON)  # com els documents


# --- Obrir i retirar ----------------------------------------------------------------------------


def test_ca_3_withdrawing_asks_why_and_nobody_opens_the_file_again(
    manager, board, treasurer, outing, comment
):
    each = comment.files.get()
    for wrong in (None, "  ", "x" * 301):
        with pytest.raises(ValidationError, match="Cal el motiu de la retirada"):
            comments.withdraw(comment, by=manager, reason=wrong)
    with pytest.raises(ValidationError, match="caràcters nuls"):
        comments.withdraw(comment, by=manager, reason="Cala\x00")
    comments.withdraw(comment, by=manager, reason=REASON)
    assert not comments.for_activity(outing).exists()
    for account in (manager, board, treasurer):
        assert opened(account, each).status_code == 404
    comment.refresh_from_db()
    assert comment.withdrawn_at
    assert (comment.withdrawn_by, comment.withdrawn_reason) == (manager, REASON)
    files.purge_expired()
    files.purge_orphan_files()
    assert storages["private"].exists(each.file.storage_key)  # no s'esborra res
    with pytest.raises(ValidationError, match="ja s'ha retirat"):
        comments.withdraw(comment, by=manager, reason=REASON)
    entry = AuditEntry.objects.get(action=comments.WITHDRAWN)
    assert (entry.reason, entry.details) == (REASON, {"activity": outing.pk})


def test_ca_4_every_download_is_an_attachment_and_is_recorded(manager, outing):
    comments.publish(outing, by=manager, text=TEXT, uploads=[a_file("a.png", PNG)])
    each = ActivityCommentFile.objects.get()
    for _time in range(2):
        response = opened(manager, each)
        assert response["Content-Disposition"].startswith("attachment")
        assert response["X-Content-Type-Options"] == "nosniff"
    entries = AuditEntry.objects.filter(action="files.opened", target_id=str(each.file_id))
    assert entries.count() == 2 and entries.first().details == {"kind": "activity_file"}


# --- RGPD ---------------------------------------------------------------------------------------


def test_ca_7_when_the_author_is_erased_the_comment_keeps_only_the_reference(
    make_admin, manager, outing
):
    author = make_admin(R.TREASURER)
    comments.publish(outing, by=author, text=TEXT, uploads=[a_file()])
    mine = comments.publish(outing, by=author, text="Un altre, retirat.")
    comments.withdraw(mine, by=manager, reason="L'autor s'ha equivocat (inventat).")
    data = privacy.export_person(author.person)["activitats"]["comentaris_a_les_activitats"]
    assert [(row["activitat"], row["fitxers"]) for row in data] == [
        ("Cens inventat", 1), ("Cens inventat", 0),
    ]  # fmt: skip
    assert data[1]["retirat_el"] and TEXT not in str(data)  # P-1335

    privacy.anonymise_person(author.person, by=make_admin(R.ADMINISTRATOR))

    (kept,) = comments.for_activity(outing)
    assert kept.text == TEXT
    assert str(kept.author.person) == kept.author.person.anonymous_ref
    assert opened(manager, kept.files.get()).content == PDF
    mine.refresh_from_db()
    assert "equivocat" not in mine.withdrawn_reason
    assert "equivocat" not in AuditEntry.objects.get(action=comments.WITHDRAWN).reason
