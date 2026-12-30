"""ENC-173: «quant triga cada tràmit». El càlcul (`core.durations`) i els casos que dona el servei
de lectura de cada mòdul. Només dades inventades."""

import datetime

import pytest
from django.utils import timezone

from apps.activities.durations import homologation_cases, leave_cases
from apps.activities.models import CertificationFiling, Enrolment, LeaveRequest
from apps.activities.tests.helpers import an_outing
from apps.activities.tests.test_filings import levels, padi_cert  # noqa: F401 (fixture)
from apps.core.durations import Cases, charge_cases, stage_days, summary, timing
from apps.core.models import Charge, Department, Payment, PaymentCancellation, Role
from apps.licences.durations import licence_cases
from apps.licences.models import Licence, LicenceType
from apps.members.durations import join_cases
from apps.members.models import AnnualFee, Member, MemberRequest, MembershipType, MemberStatusChange

from .conftest import make_admin  # noqa: F401 (fixture)

R = Role.Code


def at(day, hour=12):
    """Un moment en l'hora del club: el dia `day` de març del 2026."""
    return timezone.make_aware(datetime.datetime(2026, 3, day, hour))


def case(*days):
    return tuple(None if day is None else at(day) for day in days)


def test_criterion_1_a_known_table_of_cases():
    # Dies del primer pas: 1 a 9 i 20; del segon, sempre 2.
    first = [1, 2, 3, 4, 5, 6, 7, 8, 9, 20]
    cases = Cases([case(1, 1 + n, 3 + n) for n in first], open=4)
    total, (approval, payment), slowest = summary(cases, 5)
    assert (approval.median, approval.slow, approval.cases) == (5.5, 9, 10)
    assert (payment.median, payment.slow) == (2, 2)
    assert (total.median, total.slow, total.cases) == (7.5, 11, 10)
    assert slowest == 0
    assert approval.days == dict.fromkeys(first, 1)


@pytest.mark.parametrize(
    ("days", "median", "slow"),
    [([3], 3, 3), ([0, 0, 0, 0, 30], 0, 30), ([4, 1, 2, 3], 2.5, 4), (range(1, 21), 10.5, 18)],
)
def test_the_median_and_the_slow_ones(days, median, slow):
    found = timing(days, 1)
    assert (found.median, found.slow) == (median, slow)


def test_fewer_cases_than_the_setting_give_no_average():
    cases = Cases([case(1, 5, 6)] * 4, open=0)
    total, stages, slowest = summary(cases, 5)
    assert [total.median, total.slow, slowest] == [None] * 3 and total.cases == 4
    assert all(stage.median is None for stage in stages)
    assert summary(cases, 4)[2] == 0


def test_criterion_3_days_are_the_club_ones():
    utc = datetime.UTC
    # 23.30 UTC del 9 de juliol ja és el dia 10 a Barcelona; 21.30, encara el 9.
    late = datetime.datetime(2026, 7, 9, 23, 30, tzinfo=utc)
    assert stage_days((late, datetime.datetime(2026, 7, 10, 20, 0, tzinfo=utc))) == [0]
    early = datetime.datetime(2026, 7, 9, 21, 30, tzinfo=utc)
    assert stage_days((early, late)) == [1]


def test_criterion_5_a_skipped_stage_never_gives_a_negative_time():
    assert stage_days(case(1, None, 8)) == [None, 7]
    assert stage_days(case(1, 8, None)) == [7, None]
    assert stage_days(case(5, 3, 9)) == [0, 4]  # un pas anterior al d'abans: zero, i no menys dos
    cases = Cases([case(1, None, 8)] * 5 + [case(1, 3, 8)] * 5, open=0)
    total, stages, slowest = summary(cases, 5)
    assert [stage.cases for stage in stages] == [5, 10] and total.median == 7
    assert (stages[0].median, stages[1].median, slowest) == (2, 6, 1)


def test_one_stage_or_no_time_at_all_has_no_slowest_stage():
    assert summary(Cases([case(1, 9)] * 5, open=0), 5)[2] is None
    assert summary(Cases([case(1, 1, 1)] * 5, open=0), 5)[2] is None
    assert summary(Cases([], open=3), 5)[1:] == ([], None)


# --- Els casos de cada mòdul --------------------------------------------------------------------


def ago(days_ago, hour=12):
    day = timezone.localdate() - datetime.timedelta(days=days_ago)
    return timezone.make_aware(datetime.datetime.combine(day, datetime.time(hour)))


def period():
    return ago(300).date(), timezone.localdate()


def a_charge(person, created, paid=None, status=None, kind="licence"):
    general = Department.objects.get(name=Department.GENERAL)
    status = status or (Charge.Status.PAID if paid else Charge.Status.PENDING)
    charge = Charge.objects.create(
        person=person, kind=kind, amount_cents=100, concept="Prova", origin="members",
        department=general, status=status,
    )  # fmt: skip
    Charge.objects.filter(pk=charge.pk).update(created_at=created)
    if paid:
        Payment.objects.create(charge=charge, amount_cents=100, method="card", paid_at=paid)
    return charge


def a_join(person, created, resolved=None, paid=None, *, exempt=False, owes=False):
    S = MemberRequest.Status
    if resolved is None:
        joined = MemberRequest.objects.create(
            kind="join", person=person, channel="web",
            requested_type=MembershipType.objects.get(code="full"),
        )  # fmt: skip
        MemberRequest.objects.filter(pk=joined.pk).update(created_at=created)
        return joined
    member, _new = Member.objects.get_or_create(
        person=person,
        defaults={
            "type": MembershipType.objects.get(code="full"), "joined_on": resolved.date(),
            "status": Member.Status.PENDING if owes else Member.Status.ACTIVE,
        },
    )  # fmt: skip
    joined = MemberRequest.objects.create(
        kind="join", person=person, member=member, channel="web", requested_type=member.type,
        status=S.APPROVED, resolved_at=resolved,
    )  # fmt: skip
    MemberRequest.objects.filter(pk=joined.pk).update(created_at=created)
    if not exempt:
        charge = a_charge(person, resolved, paid, kind="fee")
        AnnualFee.objects.create(
            member=member, period=resolved.year, kind="annual", charge=charge,
            due_on=resolved.date(), sequence=member.fees.count() + 1,
        )  # fmt: skip
    if exempt or paid:
        MemberStatusChange.objects.create(
            member=member, from_status="pending", to_status="active",
            from_type=member.type, to_type=member.type,
            effective_on=(paid or resolved).date(), created_at=paid or resolved,
        )  # fmt: skip
    return joined


@pytest.mark.django_db
def test_a_join_ends_with_the_fee_paid_or_with_the_approval_of_an_exempt(make_person):
    paid = (ago(30), ago(20), ago(5))
    a_join(make_person("Núria"), *paid)
    exempt = (ago(12), ago(10))
    a_join(make_person("Marta"), *exempt, exempt=True)
    a_join(make_person("Pol"), ago(9))  # per revisar
    a_join(make_person("Pau"), ago(9), ago(8), owes=True)  # aprovada, sense pagar
    MemberRequest.objects.create(
        kind="join", person=make_person("Rai"), channel="web", status="rejected",
        requested_type=MembershipType.objects.get(code="full"), resolved_at=ago(1),
        resolution_reason="Prova",
    )  # fmt: skip
    cases = join_cases(*period())
    assert set(cases.finished) == {paid, (*exempt, None)}
    assert cases.open == 2
    assert join_cases(ago(4).date(), timezone.localdate()).finished == []  # acabades abans


@pytest.mark.django_db
def test_a_readmission_is_another_join(make_person):
    person = make_person("Núria")
    first, second = (ago(200), ago(190), ago(180)), (ago(20), ago(18), ago(3))
    a_join(person, *first)
    a_join(person, *second)
    assert sorted(join_cases(*period()).finished) == [first, second]


@pytest.mark.django_db
def test_a_payment_that_does_not_count_is_not_the_end(make_person, make_admin):  # noqa: F811
    person = make_person("Núria")
    done = a_charge(person, ago(20), ago(10))
    wrong = Payment.objects.create(charge=done, amount_cents=100, method="card", paid_at=ago(2))
    by = make_admin(R.TREASURER)
    PaymentCancellation.objects.create(payment=wrong, reason="Prova", cancelled_by=by)
    a_charge(person, ago(9))
    a_charge(person, ago(9), ago(5), status=Charge.Status.RETURNED)
    a_charge(person, ago(400), ago(390))  # fora del període
    cases = charge_cases(*period())
    assert [tuple(moments) for moments in cases.finished] == [(ago(20), ago(10))]
    assert cases.open == 2


def a_licence(person, created, filed=None, activated=None, *, status, origin="club"):
    annual, _new = LicenceType.objects.get_or_create(
        name="Anual (inventada)", defaults={"category": "amateur", "validity_rule": "calendar_year"}
    )
    price = {"price_kind": "member", "price_cents": 100} if origin == "club" else {}
    licence = Licence.objects.create(
        person=person, licence_type=annual, status=status, origin=origin, filed_at=filed,
        validity_rule=annual.validity_rule, starts_on="2027-01-01", expires_on="2027-12-31",
        activated_at=activated, cancellation_reason="Prova" if status == "cancelled" else "",
        **price,
    )  # fmt: skip
    Licence.objects.filter(pk=licence.pk).update(created_at=created)


@pytest.mark.django_db
def test_only_the_licences_the_club_files_count(make_person):
    done = (ago(20), ago(15), ago(3))
    a_licence(make_person("A"), *done, status="active")
    a_licence(make_person("B"), ago(9), ago(8), status="filed")
    a_licence(make_person("C"), ago(9), status="cancelled")
    a_licence(make_person("D"), ago(9), None, ago(9), status="active", origin="external")
    cases = licence_cases(*period())
    assert (list(cases.finished), cases.open) == ([done], 1)


@pytest.mark.django_db
def test_homologations_and_leave_requests(make_person, make_admin, levels):  # noqa: F811
    admin = make_admin(R.ADMINISTRATOR)
    for requested, filed, closed, status in (
        (ago(30), ago(20), ago(5), "done"),
        (ago(30), None, ago(25), "rejected"),  # rebutjada sense enviar-la: l'etapa del mig, saltada
        (ago(3), None, None, "requested"),
    ):
        person = make_person("Pere")
        CertificationFiling.objects.create(
            kind="homologation", person=person, status=status, requested_by=admin,
            source_certification=padi_cert(person, levels[0]), requested_at=requested,
            filed_at=filed, closed_at=closed, reason="Prova" if status == "rejected" else "",
        )  # fmt: skip
    cases = homologation_cases(*period())
    assert set(cases.finished) == {(ago(30), ago(20), ago(5)), (ago(30), None, ago(25))}
    assert cases.open == 1

    outing = an_outing(admin)
    for created, decided in ((ago(10), ago(6)), (ago(4), None)):
        enrolment = Enrolment.objects.create(
            activity=outing, person=make_person("Ona"), channel="account", price_kind="member",
            status="confirmed", price_cents=0, created_at=timezone.now(),
        )  # fmt: skip
        leave = LeaveRequest.objects.create(
            enrolment=enrolment, reason="Prova", status="refused" if decided else "pending",
            decided_by=admin if decided else None, decided_at=decided,
            decision_reason="Prova" if decided else "",
        )  # fmt: skip
        LeaveRequest.objects.filter(pk=leave.pk).update(created_at=created)
    cases = leave_cases(*period())
    assert (list(cases.finished), cases.open) == ([(ago(10), ago(6))], 1)
