"""ENC-096: lligar una factura o un ingrés tardà a una activitat ja tancada (L-M09-02, RN-M09-07,
CA-M09-11), des de «Reparteix entre activitats» (MG3) i «Altres ingressos» (MG4), amb una
confirmació que exigeix el servidor. Només dades inventades."""

from datetime import date

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.core.models import Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.expenses.models import ExpenseAllocation, OtherIncome
from apps.expenses.tests.test_allocation import expense, outing
from apps.expenses.tests.test_allocation_views import url
from apps.expenses.tests.test_income_views import URL, form
from apps.margins import closing, period_closing, reports
from apps.margins.models import MarginSnapshot, Period
from apps.treasury.models import Movement

pytestmark = pytest.mark.django_db
R = Role.Code
WARNING = "El marge tancat no canvia: l'import sortirà com a ajust posterior."
CONFIRM = "Marca la casella per confirmar"


@pytest.fixture
def setup(login_as, make_admin):  # noqa: F811
    """(client del tresorer, el tresorer, sortida oberta a costos, sortida tancada)."""
    treasurer, manager = make_admin(R.TREASURER), make_admin(R.COURSES_MANAGER)
    first, closed = outing(manager, 2, present=2), outing(manager, 3, present=3)
    closing.close_activity(closed, by=treasurer)
    closed.refresh_from_db()
    return login_as(treasurer, AREA_ADMIN), treasurer, first, closed


def assert_adjustment(client, activity, cents, shown):
    """El marge congelat no canvia; l'import surt a la fitxa i a l'informe com a ajust posterior."""
    snapshot = MarginSnapshot.objects.get(activity=activity)
    assert snapshot.margin_cents == 0
    assert closing.later_adjustments(snapshot).margin_effect_cents == cents
    page = client.get(reverse("administration:activity_margin", args=[activity.pk]))
    assert shown in main_of(page.content.decode()).split("Ajustos posteriors", 1)[1]
    today = timezone.localdate()
    report = reports.department_report(activity.department, today, today)
    assert (report.margins_total_cents, report.later_adjustments_cents) == (0, cents)


def test_a_late_invoice_goes_to_a_closed_activity_only_when_confirmed(setup):
    client, treasurer, _first, closed = setup
    spent = expense(treasurer, 50000)
    html = main_of(client.get(url(spent)).content.decode())
    assert f"{closed.title} ({closed.starts_on:%d/%m/%Y}, tancada)" in html
    query = {"tancades": closed.pk, "criteri": "equal"}
    proposal = main_of(client.get(url(spent), query).content.decode())
    assert WARNING in proposal and 'name="confirmo"' in proposal

    data = {**query, f"import-{closed.pk}": "300,00"}
    refused = client.post(url(spent), data)
    assert refused.status_code == 200 and CONFIRM in main_of(refused.content.decode())
    assert not ExpenseAllocation.objects.exists()

    assert client.post(url(spent), {**data, "confirmo": "on"}).status_code == 303
    assert ExpenseAllocation.objects.get().amount_cents == 30000
    assert_adjustment(client, closed, -30000, "-300,00")
    # Ja no es pot canviar: la pantalla ho diu i no torna a oferir el formulari.
    html = main_of(client.get(url(spent)).content.decode())
    assert "no es torna a repartir" in html and "<form" not in html


def test_an_open_and_a_closed_activity_share_an_invoice(setup):
    client, treasurer, first, closed = setup
    spent = expense(treasurer, 50000)
    query = {"activitats": first.pk, "tancades": closed.pk, "criteri": "participants"}
    proposal = main_of(client.get(url(spent), query).content.decode())
    assert 'value="200,00"' in proposal and 'value="300,00"' in proposal
    data = {**query, f"import-{first.pk}": "200,00", f"import-{closed.pk}": "300,00"}
    assert client.post(url(spent), data).status_code == 200
    assert not ExpenseAllocation.objects.exists()  # ni la part de l'oberta
    assert client.post(url(spent), {**data, "confirmo": "on"}).status_code == 303
    assert dict(ExpenseAllocation.objects.values_list("activity", "amount_cents")) == {
        first.pk: 20000, closed.pk: 30000,
    }  # fmt: skip


def test_an_open_activity_needs_no_confirmation(setup):
    client, treasurer, first, closed = setup
    spent = expense(treasurer, 50000)
    query = {"activitats": first.pk, "criteri": "equal"}
    html = main_of(client.get(url(spent), query).content.decode())
    assert WARNING not in html and 'name="confirmo"' not in html
    # Una de tancada enviada com si fos oberta no se salta l'avís; i cal triar-ne alguna.
    for bad in ({"activitats": closed.pk}, {}):
        answer = client.post(url(spent), {"criteri": "equal", **bad,
                                          f"import-{closed.pk}": "1,00"})  # fmt: skip
        assert answer.status_code == 200 and "errata" in main_of(answer.content.decode())
    assert not ExpenseAllocation.objects.exists()


@pytest.mark.parametrize("role", [R.PRESIDENT, R.BOARD, R.COURSES_MANAGER, R.SECRETARY])
def test_without_mg3_a_closed_activity_is_not_found(setup, login_as, make_admin, role):  # noqa: F811
    _client, treasurer, _first, closed = setup
    spent = expense(treasurer, 50000)
    client = login_as(make_admin(role), AREA_ADMIN)
    data = {"tancades": closed.pk, "criteri": "equal", f"import-{closed.pk}": "1,00",
            "confirmo": "on"}  # fmt: skip
    assert client.get(url(spent), data).status_code == 404
    assert client.post(url(spent), data).status_code == 404
    assert not ExpenseAllocation.objects.exists()


def test_a_late_sponsorship_goes_to_a_closed_activity_only_when_confirmed(setup):
    client, _treasurer, _first, closed = setup
    html = main_of(client.get(URL).content.decode())
    assert f"{closed.title} ({closed.starts_on:%d/%m/%Y}, tancada)" in html and WARNING in html
    data = form(tancada=closed.pk, value_date=timezone.localdate().isoformat())
    refused = client.post(URL, data)
    assert refused.status_code == 200 and CONFIRM in main_of(refused.content.decode())
    assert not OtherIncome.objects.exists() and not Movement.objects.exists()

    assert client.post(URL, {**data, "confirmo": "on"}).status_code == 303
    assert OtherIncome.objects.get().activity == closed
    assert_adjustment(client, closed, 120050, "1.200,50")


def test_an_income_goes_to_one_activity_and_a_grant_to_none(setup):
    """Una de cada llista, una de tancada a la llista de les obertes o un ajut (CA-M09-09): res."""
    client, _treasurer, first, closed = setup
    for bad in (
        {"activity": first.pk, "tancada": closed.pk},
        {"activity": closed.pk},
        {"tancada": first.pk},
        {"tancada": closed.pk, "kind": "grant"},
    ):
        assert client.post(URL, form(confirmo="on", **bad)).status_code == 200
    assert not OtherIncome.objects.exists() and not Movement.objects.exists()


def test_rn_m09_16_a_closed_period_still_refuses_the_late_income(setup):
    """La confirmació no obre cap període: la data de valor ha de ser d'un d'obert (RN-T30)."""
    client, _treasurer, _first, closed = setup
    Period.objects.create(starts_on=date(2026, 10, 1), ends_on=date(2026, 10, 31), status="closed")
    response = client.post(URL, form(tancada=closed.pk, confirmo="on"))  # 20/10/2026
    assert response.status_code == 200
    assert not OtherIncome.objects.exists() and not Movement.objects.exists()


def test_an_activity_of_a_reopened_period_is_corrected_without_confirmation(setup, make_admin):  # noqa: F811
    """RN-M09-16: mentre el període és reobert, és amb les obertes: el marge es recalcularà."""
    client, treasurer, _first, closed = setup
    today = timezone.localdate()
    this = Period.objects.create(starts_on=today.replace(day=1), ends_on=today)
    items = period_closing.checklist(this)
    period_closing.close(this, by=treasurer, exceptions={i["key"]: "Inventat." for i in items})
    period_closing.reopen(this, by=make_admin(R.ADMINISTRATOR), reason="Un error (inventat).")
    spent = expense(treasurer, 50000)
    data = {"criteri": "equal", f"import-{closed.pk}": "300,00", "confirmo": "on"}
    assert client.post(url(spent), {**data, "tancades": closed.pk}).status_code == 200
    assert not ExpenseAllocation.objects.exists()
    del data["confirmo"]
    assert client.post(url(spent), {**data, "activitats": closed.pk}).status_code == 303
    assert period_closing.recompute_margin(closed, by=treasurer).margin_cents == -30000


def test_without_closed_activities_nothing_new_shows(login_as, make_admin):  # noqa: F811
    treasurer = make_admin(R.TREASURER)
    client = login_as(treasurer, AREA_ADMIN)
    for address in (url(expense(treasurer, 100)), URL):
        html = main_of(client.get(address).content.decode())
        assert "ja tancada" not in html and "ja tancades" not in html
