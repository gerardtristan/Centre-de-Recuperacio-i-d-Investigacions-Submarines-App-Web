"""«Ja en tinc una» (T-M06-08; CA-M06-12; RN-M06-14; LC3)."""

import datetime
import html

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Account
from apps.accounts.security import AREA_PERSONAL
from apps.core import business_settings
from apps.core.models import AuditEntry, Charge, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.licences import imports, services
from apps.licences.models import Licence, LicenceType, ValidityRule
from apps.licences.services import (
    DateInPast,
    DayLicencesDisabled,
    ExpiryTooFar,
    InvalidFederationNumber,
    NotAvailable,
    WaitingForDate,
    declare_existing,
)
from apps.licences.tests.test_request import PASSWORD, TODAY, options, soci  # noqa: F401
from apps.members import licences as member_licences
from apps.members.models import LicenceRecord
from apps.members.tests.test_roster import make_member

D = datetime.date
R = Role.Code
END_OF_YEAR = D(2027, 12, 31)


def declare(actor, person, licence_type, number="CAT-12345", expires_on=END_OF_YEAR, **kw):
    return declare_existing(
        person, licence_type, federation_number=number, expires_on=expires_on, actor=actor,
        today=TODAY, **kw,
    )  # fmt: skip


def test_ca_m06_12_active_external_without_charge(options, soci, annual):  # noqa: F811
    licence = declare(soci, soci.person, annual, number="  CAT-12345 ")
    assert (licence.status, licence.origin) == ("active", "external")
    assert (licence.starts_on, licence.expires_on) == (TODAY, D(2027, 12, 31))
    assert licence.federation_number == "CAT-12345"
    assert (licence.charge, licence.price_kind, licence.price_cents) == (None, None, None)
    assert not Charge.objects.exists()
    entry = AuditEntry.objects.get(action=services.ACTION_DECLARED)
    assert "federation_number" not in entry.new_value
    assert services.current(soci.person, D(2027, 12, 31)).origin == "external"


def test_a_given_start_date_is_kept(options, soci, annual):  # noqa: F811
    licence = declare(soci, soci.person, annual, starts_on=D(2027, 1, 10))
    assert licence.starts_on == D(2027, 1, 10)


@pytest.mark.parametrize("role", [R.SECRETARY, R.COURSES_MANAGER, R.TREASURER, R.PRESIDENT])
def test_lc3_roles_declare_it_for_someone_else(options, soci, annual, make_admin, role):  # noqa: F811
    assert declare(make_admin(role), soci.person, annual).origin == "external"


@pytest.mark.parametrize("role", [R.INSTRUCTOR, R.EQUIPMENT_MANAGER, R.BOARD, None])
def test_others_get_not_found(options, soci, annual, make_admin, role):  # noqa: F811
    with pytest.raises(Http404):
        declare(make_admin(*([role] if role else [])), soci.person, annual)
    with pytest.raises(Http404):
        declare(None, soci.person, annual)
    assert not Licence.objects.exists()


@pytest.mark.parametrize("number", ["", "   ", None, "X" * 31])
def test_the_number_is_required(options, soci, annual, number):  # noqa: F811
    with pytest.raises(InvalidFederationNumber):
        declare(soci, soci.person, annual, number=number)


def test_an_expired_licence_is_rejected(options, soci, annual):  # noqa: F811
    with pytest.raises(DateInPast):
        declare(soci, soci.person, annual, expires_on=D(2027, 3, 14))


def test_an_inactive_type_or_a_disabled_single_day(options, soci, annual):  # noqa: F811
    day = LicenceType.objects.create(
        name="Un dia (inventat)", category="amateur", validity_rule=ValidityRule.SINGLE_DAY
    )
    with pytest.raises(DayLicencesDisabled):
        declare(soci, soci.person, day, expires_on=TODAY)
    options[services.DAY_ENABLED] = True
    assert declare(soci, soci.person, day, expires_on=TODAY).starts_on == TODAY
    annual.active = False
    annual.save()
    with pytest.raises(NotAvailable):
        declare(soci, soci.person, annual)


# --- ENC-028: la mateixa llicència, dues vegades --------------------------------------------------


@pytest.fixture
def undated(annual):
    """Un soci amb un registre de la fitxa sense caducitat, del tipus «Aficionat anual»."""
    member = make_member(31, "Marta")
    record = LicenceRecord.objects.create(
        member=member, licence_type=f" {annual.name.upper()} ", issued_on=D(2027, 1, 10),
        source="cluber",
    )  # fmt: skip
    return record, Account.objects.create_personal(member.person, "marta31@example.org", PASSWORD)


def test_a_licence_waiting_for_its_date_is_not_registered_again(options, undated, annual):  # noqa: F811
    record, account = undated
    with pytest.raises(WaitingForDate, match="declara'n la caducitat"):
        declare(account, account.person, annual)
    assert not Licence.objects.exists()
    # D'un altre tipus, sí; i del mateix, quan el registre ja té data (per exemple, el d'enguany).
    other = LicenceType.objects.create(
        name="Una altra (inventada)", category="amateur", validity_rule=ValidityRule.CALENDAR_YEAR
    )
    assert declare(account, account.person, other).origin == "external"
    LicenceRecord.objects.filter(pk=record.pk).update(
        expires_on=D(2027, 3, 1), expiry_declared=True
    )
    assert declare(account, account.person, annual).origin == "external"


def test_nor_when_the_record_has_moved_and_still_has_no_date(options, soci, annual):  # noqa: F811
    moved = Licence.objects.create(
        person=soci.person, licence_type=annual, validity_rule=annual.validity_rule,
        status="active", origin="imported_m01", expiry_confirmed=False, starts_on=D(2027, 1, 10),
    )  # fmt: skip
    with pytest.raises(WaitingForDate):
        declare(soci, soci.person, annual)
    services.declare_expiry(moved, D(2027, 3, 1), actor=soci)
    assert declare(soci, soci.person, annual).origin == "external"


# --- MAN-88 (P-1285 B, decisió 137; VC-86): un màxim d'anys, a tot arreu on s'escriu la data ------

REVIEW = "Repassa la data de caducitat: no pot ser d'aquí a més de 10 anys."


def in_years(years):
    day = timezone.localdate()
    return D(day.year + years, day.month, min(day.day, 28))


def test_ten_years_at_most(options, soci, annual):  # noqa: F811
    limit = TODAY.replace(year=TODAY.year + 10)
    for wrong in (limit + datetime.timedelta(days=1), D(2999, 12, 31)):
        with pytest.raises(ExpiryTooFar) as error:
            declare(soci, soci.person, annual, expires_on=wrong)
        assert str(error.value) == REVIEW
    assert not Licence.objects.exists()
    assert declare(soci, soci.person, annual, expires_on=limit).expires_on == limit


def test_the_limit_is_a_setting(options, soci, annual, make_admin):  # noqa: F811
    business_settings.change("licences.expiry_max_years", 2, make_admin(R.ADMINISTRATOR), "Prova")
    with pytest.raises(ExpiryTooFar, match="més de 2 anys"):
        declare(soci, soci.person, annual, expires_on=TODAY.replace(year=TODAY.year + 3))


def test_the_same_limit_for_a_licence_without_date(options, soci, annual, make_admin):  # noqa: F811
    waiting = Licence.objects.create(
        person=soci.person, licence_type=annual, validity_rule=annual.validity_rule,
        status="active", origin="imported_m01", expiry_confirmed=False, starts_on=D(2026, 1, 10),
    )  # fmt: skip
    with pytest.raises(ExpiryTooFar):
        services.declare_expiry(waiting, in_years(11), actor=soci)
    with pytest.raises(ExpiryTooFar):
        imports.confirm_expiry(waiting, in_years(11), actor=make_admin(R.SECRETARY))
    waiting.refresh_from_db()
    assert waiting.expires_on is None and not waiting.expiry_confirmed


def test_the_same_limit_for_a_record_of_the_member_file(undated, make_admin):  # noqa: F811
    record, account = undated
    Account.objects.filter(pk=account.pk).update(status="active")
    account.refresh_from_db()
    with pytest.raises(ValidationError, match="Repassa la data"):
        member_licences.declare_expiry(record, by=account, expires_on=in_years(11))
    data = {"licence_type": "Una", "issued_on": D(2026, 1, 10), "expires_on": in_years(11)}
    with pytest.raises(ValidationError, match="Repassa la data"):
        member_licences.correct_record(record, by=make_admin(R.SECRETARY), **data)
    record.refresh_from_db()
    assert record.expires_on is None


def test_a_far_date_already_confirmed_does_not_block_other_corrections(undated, make_admin):  # noqa: F811
    """El màxim pot haver baixat després: només es mira si la data canvia o si l'ha declarada."""
    record, _account = undated
    LicenceRecord.objects.filter(pk=record.pk).update(expires_on=in_years(12))
    secretary = make_admin(R.SECRETARY)
    data = {"licence_type": "Una altra", "issued_on": record.issued_on}
    assert member_licences.correct_record(record, by=secretary, expires_on=in_years(12), **data)
    record.refresh_from_db()
    assert (record.licence_type, record.expires_on) == ("Una altra", in_years(12))
    with pytest.raises(ValidationError, match="Repassa la data"):
        member_licences.correct_record(record, by=secretary, expires_on=in_years(13), **data)
    LicenceRecord.objects.filter(pk=record.pk).update(expiry_declared=True)
    with pytest.raises(ValidationError, match="Repassa la data"):  # desar-la la confirmaria
        member_licences.correct_record(record, by=secretary, expires_on=in_years(12), **data)


def test_the_member_reads_why_and_the_form_keeps_what_was_written(login_as, options, soci, annual):  # noqa: F811
    Account.objects.filter(pk=soci.pk).update(status="active")
    client = login_as(soci, AREA_PERSONAL)
    url, wrong = reverse("licences:mine"), in_years(900)
    data = {"declara": "1", "j-tipus": annual.pk, "j-numero": "CAT-1", "j-venciment": wrong}
    page = html.unescape(client.post(url, data).content.decode())
    assert REVIEW in page and wrong.isoformat() in page
    assert not Licence.objects.exists()
