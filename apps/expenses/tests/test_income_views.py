"""ENC-009 (b), D-21: «Altres ingressos», la llista i el formulari per registrar un patrocini, un
donatiu o un altre ingrés amb el seu moviment a la tresoreria (MG4; P-M09-C). Un ajut no s'hi
registra: va per la seva sol·licitud (D-34). Sense MG4, «no trobat». Només dades inventades."""

from datetime import date, timedelta
from unittest import mock
from uuid import uuid4

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Account
from apps.accounts.security import AREA_ADMIN
from apps.activities.models import Activity
from apps.activities.tests.helpers import an_outing
from apps.core.models import AuditEntry, Department, Person, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.expenses import income
from apps.expenses.models import OtherIncome
from apps.margins.models import Period
from apps.treasury.models import Movement, TreasuryAccount
from conftest import CommittedDataTestCase, run_together

pytestmark = pytest.mark.django_db
R = Role.Code
URL = "/gestio/despeses/ingressos/"


@pytest.fixture
def as_role(login_as, make_admin):  # noqa: F811
    def login(role):
        return login_as(make_admin(role), AREA_ADMIN)

    return login


def form(**extra):
    return {
        "key": str(uuid4()),  # ENC-032: la clau del formulari
        "kind": "sponsorship",
        "payer": "Nàutica Inventada SL",
        "amount": "1200,50",
        "account": TreasuryAccount.objects.get(name="Banc principal").pk,
        "value_date": "2026-10-20",
        "department": Department.objects.get(name="General").pk,
        **extra,
    }


def test_the_route_is_the_planned_one():
    assert reverse("administration:other_income") == URL


def test_the_treasurer_records_a_sponsorship_with_its_movement(as_role):
    client = as_role(R.TREASURER)
    html = main_of(client.get(URL).content.decode())
    assert "Registra un ingrés" in html and "Cap ingrés." in html
    assert 'etiqueta-seccio">Despeses i ajuts<' in html  # el grup del menú (ENC-038)

    response = client.post(URL, form())
    assert response.status_code == 303
    record = OtherIncome.objects.get()
    assert (record.kind, record.amount_cents, record.payer) == (
        "sponsorship",
        120050,
        "Nàutica Inventada SL",
    )
    movement = Movement.objects.get(kind=Movement.Kind.OTHER_INCOME)
    assert record.movement == movement and movement.amount_cents == 120050
    assert movement.value_date == date(2026, 10, 20)
    assert "Nàutica" not in movement.concept  # sense el pagador (S-M09-03)
    assert AuditEntry.objects.filter(action=income.OTHER_INCOME_RECORDED).count() == 1

    listed = main_of(client.get(URL).content.decode())
    assert "Patrocini" in listed and "Nàutica Inventada SL" in listed and "1.200,50" in listed


def test_a_donation_is_recorded_too(as_role):
    as_role(R.ADMINISTRATOR).post(URL, form(kind="donation", payer="Anònim", amount="50"))
    assert OtherIncome.objects.get().kind == "donation"


def test_a_grant_is_not_offered_and_is_refused(as_role):
    client = as_role(R.TREASURER)
    html = main_of(client.get(URL).content.decode())
    assert 'value="grant"' not in html
    response = client.post(URL, form(kind="grant"))
    assert response.status_code == 200
    assert not OtherIncome.objects.exists() and not Movement.objects.exists()


def test_a_closed_period_saves_nothing_and_says_why(as_role):
    Period.objects.create(starts_on=date(2026, 10, 1), ends_on=date(2026, 10, 31), status="closed")
    response = as_role(R.TREASURER).post(URL, form())
    assert response.status_code == 200
    assert not OtherIncome.objects.exists() and not Movement.objects.exists()
    assert "tancat" in main_of(response.content.decode())


def test_a_future_date_is_refused(as_role):
    """ENC-098 (P-224): com un traspàs, un arqueig o el pagament d'una despesa."""
    tomorrow = timezone.localdate() + timedelta(days=1)
    response = as_role(R.TREASURER).post(URL, form(value_date=tomorrow.isoformat()))
    assert response.status_code == 200 and "no pot ser futura" in response.content.decode()
    assert not OtherIncome.objects.exists() and not Movement.objects.exists()


def test_a_zero_amount_is_refused(as_role):
    response = as_role(R.TREASURER).post(URL, form(amount="0"))
    assert response.status_code == 200 and not OtherIncome.objects.exists()


@pytest.mark.parametrize("role", [R.PRESIDENT, R.BOARD, R.SECRETARY, R.COURSES_MANAGER])
def test_without_mg4_it_is_not_found(as_role, role):
    client = as_role(role)
    assert client.get(URL).status_code == 404
    assert client.post(URL, form()).status_code == 404
    assert not OtherIncome.objects.exists()


# --- ENC-032: el formulari enviat dues vegades ----------------------------------------------------


def test_the_same_form_sent_twice_records_one_income(as_role):
    client, data = as_role(R.TREASURER), form()
    for _ in range(2):
        response = client.post(URL, data, follow=True)
        assert "Ingrés registrat (1.200,50" in main_of(response.content.decode())
    assert OtherIncome.objects.count() == 1 and Movement.objects.count() == 1
    assert AuditEntry.objects.filter(action=income.OTHER_INCOME_RECORDED).count() == 1


def test_two_equal_incomes_from_two_forms_are_two(as_role):
    client = as_role(R.TREASURER)
    keys = {str(client.get(URL).context["form"]["key"].value()) for _ in range(2)}
    assert len(keys) == 2
    for key in keys:
        client.post(URL, form(key=key))
    assert OtherIncome.objects.count() == Movement.objects.count() == 2


@pytest.mark.parametrize(
    "change", [{"amount": "1200,51"}, {"payer": "Una altra SL"}, {"value_date": "2026-10-21"}]
)
def test_a_form_already_sent_with_other_data_is_refused(as_role, change):
    client, data = as_role(R.TREASURER), form()
    client.post(URL, data)
    response = client.post(URL, {**data, **change})
    assert response.status_code == 200
    assert "ja s&#x27;ha enviat amb unes altres dades" in response.content.decode()
    assert OtherIncome.objects.count() == Movement.objects.count() == 1


def test_a_form_without_its_key_is_refused(as_role):
    response = as_role(R.TREASURER).post(URL, form(key=""))
    assert response.status_code == 200 and not OtherIncome.objects.exists()


class TestSimultaneous(CommittedDataTestCase):
    def test_a_double_click_records_one_income(self):
        person = Person.objects.create(first_name="Tresoreria", origin="in_person")
        actor = Account.objects.create_admin(person, "tresorer.simultani")
        patch = mock.patch(
            "apps.expenses.services.scope_for", return_value="all"
        )  # es prova la clau
        patch.start()
        self.addCleanup(patch.stop)
        data = {
            "kind": "sponsorship",
            "payer": "Nàutica Inventada SL",
            "amount_cents": 120050,
            "account": TreasuryAccount.objects.get(name="Banc principal"),
            "value_date": date(2026, 10, 20),
            "department": Department.objects.get(name="General"),
            "by": actor,
            "key": uuid4(),
        }

        def record():
            return income.record_other_income(**data).pk

        first, second = run_together([record, record])
        assert first == second
        assert OtherIncome.objects.count() == Movement.objects.count() == 1


# --- ENC-088: el patrocini d'una activitat (RN-M09-03) --------------------------------------------


def _outing(make_admin, **extra):  # noqa: F811
    activity = an_outing(make_admin(R.COURSES_MANAGER), title="Sortida inventada", **extra)
    Activity.objects.filter(pk=activity.pk).update(status=Activity.Status.OPEN)
    return activity


def test_a_sponsorship_can_go_to_an_activity(as_role, make_admin):  # noqa: F811
    activity = _outing(make_admin)
    client = as_role(R.TREASURER)
    label = f"Sortida inventada ({activity.starts_on:%d/%m/%Y})"
    assert label in main_of(client.get(URL).content.decode())
    assert client.post(URL, form(activity=activity.pk)).status_code == 303
    record = OtherIncome.objects.get()
    assert record.activity == activity
    entry = AuditEntry.objects.get(action=income.OTHER_INCOME_RECORDED)
    assert entry.details["activity"] == activity.pk
    table = main_of(client.get(URL).content.decode()).split("</table>")[0]
    assert label in table


def test_a_draft_is_not_offered(as_role, make_admin):  # noqa: F811
    """Una de tancada, a part i amb confirmació: `test_closed_activity_enc096`."""
    activity = _outing(make_admin)
    client = as_role(R.TREASURER)
    client.post(URL, form(activity=activity.pk, kind="grant"))  # un ajut, mai (CA-M09-09)
    Activity.objects.filter(pk=activity.pk).update(status=Activity.Status.DRAFT)
    assert "Sortida inventada" not in main_of(client.get(URL).content.decode())
    assert client.post(URL, form(activity=activity.pk)).status_code == 200
    assert not OtherIncome.objects.exists() and not Movement.objects.exists()
