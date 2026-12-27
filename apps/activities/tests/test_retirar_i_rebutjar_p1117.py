# ruff: noqa: F811 (fixtures importades com a paràmetres)
"""Retirar, rebutjar i apagar les titulacions declarades (ENC-075; P-1117 C, decisió 131;
RN-M02-66): la persona retira una declaració que ningú no ha verificat; la secretaria en rebutja una
amb motiu i la persona ho veu i en rep l'avís; l'ajust VC-74 apaga les noves; i qui s'havia inscrit
amb aquella titulació conserva la plaça, però el responsable torna a veure què li falta. Dades
inventades."""

import html

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse

from apps.accounts.security import AREA_PERSONAL
from apps.activities import certification_records as records
from apps.activities import enrolment, filings, privacy, requirement_acceptance, requirements
from apps.activities.models import DiverCertification, Enrolment
from apps.activities.views.admin_filings import eligible_certifications
from apps.core import business_settings
from apps.core.models import AuditEntry, Notice, Role
from apps.core.permission_catalog import CATALOG
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client

from .helpers import BEFORE_DEADLINE, a_member, an_open_outing
from .test_filings import levels, setting  # noqa: F401 (fixture)
from .test_titulacions_declarades_p1105 import URL, YEAR, admin_url, declaration, text

pytestmark = pytest.mark.django_db
R = Role.Code
S = DiverCertification.Source
REASON = "El carnet és d'una altra persona (motiu inventat)."
MISSING = "No té cap titulació d'aquest nivell."


@pytest.fixture
def secretary(make_admin):
    return make_admin(R.SECRETARY)


def declared(account, level):
    return records.declare(account.person, by=account, level=level, agency=level.agency, year=YEAR)


def withdraw(cert):
    return {"accio": "retira", "titulacio": cert.pk}


def reject(cert, reason=REASON):
    return {"accio": "rebutja", "titulacio": cert.pk, "motiu": reason}


# --- La persona retira la seva -----------------------------------------------------------------


def test_the_member_withdraws_a_declaration_nobody_has_verified(login_as, levels):
    account = a_member("Laia")
    cert = declared(account, levels[0])
    client = login_as(account, AREA_PERSONAL)
    assert "Retira la titulació" in text(client)
    assert client.post(URL, withdraw(cert)).status_code == 303
    assert not DiverCertification.objects.exists()
    entry = AuditEntry.objects.get(action=records.WITHDRAWN)
    assert (entry.actor_account, entry.target_id) == (account, str(cert.pk))
    assert entry.details["level"] == levels[0].pk
    page = text(client)
    assert "Titulació retirada." in page and "Retira la titulació" not in page


def test_a_verified_an_imported_or_a_rejected_one_is_not_withdrawn(login_as, levels, secretary):
    account = a_member("Laia")
    client = login_as(account, AREA_PERSONAL)
    verified, rejected = declared(account, levels[0]), declared(account, levels[1])
    records.verify(verified, by=secretary)
    records.reject(rejected, by=secretary, reason=REASON)
    imported = records.load(account.person, by=secretary, source=S.IMPORTED, level=levels[0])
    assert "Retira la titulació" not in text(client)
    for cert in (verified, rejected, imported):
        assert client.post(URL, withdraw(cert)).status_code == 303
        assert "ja està verificada o rebutjada" in text(client)
    assert DiverCertification.objects.count() == 3


def test_only_the_person_withdraws_it(login_as, levels, secretary):
    cert = declared(a_member("Laia"), levels[0])
    other = a_member("Pau")
    assert login_as(other, AREA_PERSONAL).post(URL, withdraw(cert)).status_code == 404
    for by in (other, secretary):
        with pytest.raises(Http404):
            records.withdraw(cert, by=by)
    assert DiverCertification.objects.filter(pk=cert.pk).exists()


def test_with_a_homologation_it_is_neither_withdrawn_nor_rejected(login_as, levels, secretary):
    account = a_member("Laia")
    cert = declared(account, levels[0])
    filings.request_homologation(cert, by=account)
    with pytest.raises(ValidationError, match="homologació"):
        records.withdraw(cert, by=account)
    with pytest.raises(ValidationError, match="homologació oberta"):
        records.reject(cert, by=secretary, reason=REASON)
    assert "Retira la titulació" not in text(login_as(account, AREA_PERSONAL))
    assert not AuditEntry.objects.filter(action__in=[records.WITHDRAWN, records.REJECTED]).exists()


# --- La secretaria en rebutja una --------------------------------------------------------------


def test_the_secretary_rejects_one_and_the_member_sees_why(login_as, levels, secretary):
    account = a_member("Laia")
    cert = declared(account, levels[0])
    client = admin_client(secretary)
    assert "Rebutja la titulació" in text(client, admin_url(account.person))
    assert client.post(admin_url(account.person), reject(cert)).status_code == 303
    cert.refresh_from_db()
    assert (cert.rejected_by, cert.rejection_reason) == (secretary, REASON)
    assert AuditEntry.objects.get(action=records.REJECTED).reason == REASON
    page = text(client, admin_url(account.person))
    assert "Rebutjada" in page and REASON in page and "Rebutja la titulació" not in page
    assert 'value="verifica"' not in page
    notice = Notice.objects.get(account=account)
    assert notice.url == URL and REASON not in notice.title + notice.text
    mine = text(login_as(account, AREA_PERSONAL))
    assert "Rebutjada" in mine and REASON in mine and "Demana l'homologació" not in mine


@pytest.mark.parametrize("reason", ["", "   ", "x" * (records.MAX_REASON + 1)])
def test_it_needs_a_reason(levels, secretary, reason):
    account = a_member("Laia")
    cert = declared(account, levels[0])
    client = admin_client(secretary)
    client.post(admin_url(account.person), reject(cert, reason))
    cert.refresh_from_db()
    assert not cert.is_rejected and not Notice.objects.exists()
    assert "motiu" in text(client, admin_url(account.person))


@pytest.mark.parametrize("role", [R.BOARD, R.INSTRUCTOR, R.TREASURER, R.PRESIDENT])
def test_without_ac29_with_edit_nobody_rejects(levels, make_admin, role):
    account = a_member("Laia")
    cert = declared(account, levels[0])
    client = admin_client(make_admin(role))
    assert client.post(admin_url(account.person), reject(cert)).status_code == 404
    assert not DiverCertification.objects.get().is_rejected


def test_nobody_rejects_their_own_nor_one_that_is_not_a_declaration(levels, secretary):
    own = DiverCertification.objects.create(
        person=secretary.person, level=levels[0], agency=levels[0].agency, source=S.DECLARED
    )
    with pytest.raises(ValidationError, match="pròpies"):
        records.reject(own, by=secretary, reason=REASON)
    imported = records.load(
        a_member("Laia", account=False), by=secretary, source=S.IMPORTED, level=levels[0]
    )
    with pytest.raises(ValidationError, match="no és una declaració"):
        records.reject(imported, by=secretary, reason=REASON)


def test_a_rejected_one_counts_for_nothing_and_can_be_declared_again(levels, secretary, make_admin):
    account = a_member("Laia")
    activity = an_open_outing(make_admin(R.COURSES_MANAGER), min_level=levels[0])
    cert = declared(account, levels[0])
    stale = DiverCertification.objects.get(pk=cert.pk)
    records.reject(cert, by=secretary, reason=REASON)
    result = requirements.check(activity, account.person, mode="warn")
    assert result.checks[0].detail == MISSING
    assert not eligible_certifications().exists()
    with pytest.raises(ValidationError, match="rebutjat"):
        records.verify(stale, by=secretary)
    with pytest.raises(ValidationError, match="rebutjat"):
        filings.request_homologation(stale, by=account)
    assert not declared(account, levels[0]).is_rejected


# --- Qui s'havia inscrit amb aquella titulació ---------------------------------------------------


@pytest.mark.parametrize("how", ["withdraw", "reject"])
def test_who_enrolled_with_it_keeps_the_place_and_the_list_says_what_is_missing(
    levels, secretary, make_admin, how
):
    manager, account = make_admin(R.COURSES_MANAGER), a_member("Laia")
    cert = declared(account, levels[0])
    activity = an_open_outing(manager, min_level=levels[0])
    free = an_open_outing(manager)  # sense requisits: no canvia
    for where in (activity, free):
        enrolment.enrol(
            where, account.person, channel="account", actor=account, now=BEFORE_DEADLINE
        )
    row = Enrolment.objects.get(activity=activity)
    assert "sense verificar" in row.requirements_warning
    requirement_acceptance.accept(row, by=manager, reason="Ens ha ensenyat el carnet (inventat).")
    status = row.status

    if how == "withdraw":
        records.withdraw(cert, by=account)
    else:
        records.reject(cert, by=secretary, reason=REASON)

    row.refresh_from_db()
    assert MISSING in row.requirements_warning and row.status == status
    assert row.requirements_accepted_at is None and requirement_acceptance.needs_acceptance(row)
    entry = AuditEntry.objects.get(action=requirement_acceptance.RECHECKED)
    assert entry.target_id == str(row.pk) and entry.details["was_accepted"]
    assert "sense verificar" in str(entry.old_value) and MISSING in str(entry.new_value)
    page = text(admin_client(manager), reverse("administration:activity_participants",
                                               args=[activity.pk]))  # fmt: skip
    assert MISSING in page and "Accepta els requisits" in page


def test_another_certification_that_is_enough_changes_nothing(levels, secretary, make_admin):
    manager, account = make_admin(R.COURSES_MANAGER), a_member("Laia")
    cert = declared(account, levels[0])
    records.load(account.person, by=secretary, source=S.IMPORTED, level=levels[0], verified=True)
    activity = an_open_outing(manager, min_level=levels[0])
    enrolment.enrol(activity, account.person, channel="account", actor=account, now=BEFORE_DEADLINE)
    records.withdraw(cert, by=account)
    assert Enrolment.objects.get().requirements_warning == ""
    assert not AuditEntry.objects.filter(action=requirement_acceptance.RECHECKED).exists()


# --- L'ajust VC-74 -------------------------------------------------------------------------------


def test_vc_74_off_nobody_declares_and_the_old_ones_are_still_verified(
    login_as, levels, secretary, make_admin
):
    code = business_settings.permission_code(records.ENABLED_KEY)
    assert CATALOG[code].ref == "AJ02-29" and CATALOG[code].initial == {R.ADMINISTRATOR: "all"}
    assert business_settings.get(records.ENABLED_KEY) is True  # com fins ara
    account = a_member("Laia")
    cert = declared(account, levels[0])
    setting(records.ENABLED_KEY, False, make_admin(R.ADMINISTRATOR))
    client = login_as(account, AREA_PERSONAL)
    page = text(client)
    assert "Declara una titulació" not in page and "porta el carnet a la secretaria" in page
    assert "Pendent de verificar" in page and "Retira la titulació" in page
    refused = client.post(URL, declaration(levels, level=levels[1].pk, agency=levels[1].agency_id))
    assert "no es poden declarar" in html.unescape(refused.content.decode())
    assert DiverCertification.objects.count() == 1
    assert records.verify(cert, by=secretary).is_verified


# --- RGPD ----------------------------------------------------------------------------------------


def test_the_reason_is_exported_and_erased_also_from_the_log(levels, secretary):
    account = a_member("Laia")
    cert = declared(account, levels[0])
    records.reject(cert, by=secretary, reason=REASON)
    assert privacy.export(account.person)["titulacions"][0]["motiu_del_rebuig"] == REASON
    # El registre: la 00 hi arriba per aquests identificadors.
    assert str(cert.pk) in privacy.audit_targets(account.person)["activities.divercertification"]
    privacy.anonymise(account.person, by=secretary)
    cert.refresh_from_db()
    assert cert.is_rejected and cert.rejection_reason == "Esborrat RGPD de la persona."
