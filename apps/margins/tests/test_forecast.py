"""T-M09-11, part prevista: marge previst d'una activitat amb els costos previstos i el material
previst del 03 (RN-M09-06; ENC-149). Només dades inventades."""

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities.tests.helpers import START
from apps.activities.tests.test_attendance import enrolled
from apps.core import notices
from apps.core.charges import euros
from apps.core.models import OutgoingEmail
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment.models import ActivityTypicalEquipment, EquipmentType, UsageRate
from apps.expenses.models import ExpenseCategory
from apps.margins import calc, planned, services
from apps.margins.tests.test_planned import activity, boat, treasurer  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db


@pytest.fixture
def suit(activity):  # noqa: F811
    """Un neoprè obligatori per participant; encara sense cap cost posat."""
    suit = EquipmentType.objects.get(name="Neoprè")
    ActivityTypicalEquipment.objects.create(
        activity=activity, equipment_type=suit, quantity_per_participant=1
    )
    return suit


def costs_350(suit):
    UsageRate.objects.create(equipment_type=suit, cost_per_day_cents=350, valid_from=START)


def free(activity):  # noqa: F811
    """Gratuïta: ni si s'omple no té ingressos (P-1364)."""
    activity.price_member_cents = 0
    activity.save()


def test_marge_previst_amb_els_costos_previstos_i_el_material_previst(
    activity,  # noqa: F811
    treasurer,  # noqa: F811
    suit,
):
    planned.set_planned_cost(activity, boat(), 25000, by=treasurer)
    planned.set_planned_cost(
        activity, ExpenseCategory.objects.get(name="Aire"), 12000, by=treasurer
    )
    costs_350(suit)
    for i in range(8):
        enrolled(activity, f"P{i}")

    margin = services.activity_margin(activity)

    assert margin.kind == calc.FORECAST
    assert margin.breakdown["costs_by_category"] == {"Embarcació": 25000, "Aire": 12000}
    assert (margin.material_cost_cents, margin.breakdown["material_source"]) == (2800, "planned")
    assert margin.margin_cents == 36000 - 25000 - 12000 - 2800


def test_la_pantalla_diu_d_on_surt_el_material_i_quin_cost_hi_falta(
    login_as, activity, treasurer, suit  # noqa: F811
):  # fmt: skip
    """ENC-149, criteri 5: una tarifa que falta es diu, no compta com a zero en silenci."""
    client = login_as(treasurer, AREA_ADMIN)

    def shown():
        url = reverse("administration:activity_margin", args=[activity.pk])
        return main_of(client.get(url).content.decode())

    html = shown()
    assert "Falta el cost de Neoprè." in html and "per a les 12 places" in html
    # P-1364: es diu al títol, a l'avís i a la fila d'ingressos (12 × 45,00 €)
    assert "Marge previst si s'omple" in html and "si s'omplen les 12 places" in html
    assert "Inscripcions, si s'omple" in html and euros(54000) in html
    costs_350(suit)
    html = shown()
    assert "Falta el cost" not in html and "42,00\xa0€" in html  # 12 × 3,50
    enrolled(activity)
    html = shown()
    assert "1 participant sense resposta" in html and "places" not in html
    assert "s'omple" not in html and euros(4500) in html
    ActivityTypicalEquipment.objects.all().delete()
    assert "sense resposta" not in shown()


def test_l_avis_de_marge_baix_tambe_diu_el_cost_que_falta(activity, treasurer, suit):  # noqa: F811
    free(activity)
    treasurer.notification_email = "tresoreria@example.org"
    treasurer.save()
    planned.set_planned_cost(activity, boat(), 1000, by=treasurer)
    said = "-10,00\xa0€ si s'omple (falta el cost de Neoprè)"
    assert said in OutgoingEmail.objects.get(template="avis-marge-baix").body_text
    assert [said in notice.text for notice in notices.for_account(treasurer)] == [True]


def test_sense_ingressos_ni_cost_de_material_el_previst_son_els_costos(activity, treasurer):  # noqa: F811
    free(activity)
    planned.set_planned_cost(activity, boat(), 25000, by=treasurer)
    margin = services.activity_margin(activity)
    assert (margin.margin_cents, margin.material_cost_cents, margin.margin_pct_tenths) == (
        -25000,
        0,
        None,
    )


def test_el_marge_real_sense_moviments_ni_despeses_es_zero(activity):  # noqa: F811
    margin = services.activity_margin(activity, calc.REAL)
    assert (margin.kind, margin.margin_cents, margin.margin_pct_tenths) == (calc.REAL, 0, None)
