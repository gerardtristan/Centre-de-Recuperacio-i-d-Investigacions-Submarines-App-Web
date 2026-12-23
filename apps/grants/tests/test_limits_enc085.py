"""ENC-085: casos límit dels ajuts (L-M09-05, L-M09A-01, L-M09A-03 i L-M09A-05). Només dades
inventades."""

from datetime import date, timedelta
from uuid import uuid4

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.core.charges import euros
from apps.core.models import AccountRole, Department, Role
from apps.core.tests.conftest import main_of
from apps.expenses.models import OtherIncome
from apps.expenses.services import ExpenseRejected
from apps.grants import income, reminders, services
from apps.grants.models import GrantApplication, GrantCall
from apps.grants.tests.test_package_10a import PROOF, granted, linked  # noqa: F401 (fixture)
from apps.grants.tests.test_resolution import submitted  # noqa: F401 (fixture)
from apps.treasury.models import CostCentre, Movement, TreasuryAccount

pytestmark = pytest.mark.django_db
CALENDAR = "administration:grants_calendar"


def page(login_as, account, name, *args):
    response = login_as(account, AREA_ADMIN).get(reverse(name, args=args))
    return main_of(response.content.decode())


def test_l_m09_05_un_ajut_per_a_dos_departaments_son_dos_ingressos(granted, treasurer, login_as):  # noqa: F811
    """Dos ingressos, un per departament, lligats a la mateixa sol·licitud. El centre de cost de
    la sol·licitud és del seu departament: a l'altre no hi va."""
    diving, other = (Department.objects.create(name=n) for n in ("Fons marí", "Escola inventada"))
    centre = CostCentre.objects.create(name="Projecte inventat", department=granted.department)
    GrantApplication.objects.filter(pk=granted.pk).update(cost_centre=centre)
    client = login_as(treasurer, AREA_ADMIN)
    url = reverse("administration:grant_application", args=[granted.pk])
    data = {
        "action": "income",
        "amount_cents": "1200",
        "account": TreasuryAccount.objects.get(name="Banc principal").pk,
        "value_date": "2027-07-01",
    }
    for department in ("", diving.pk):  # sense triar-ne cap, el de la sol·licitud
        response = client.post(
            url, {**data, "department": department, "key": str(uuid4())}, follow=True
        )
        assert "Ingrés registrat." in main_of(response.content.decode())
    own, second = OtherIncome.objects.order_by("pk")
    assert (own.grant_application, second.grant_application) == (granted, granted)
    assert (own.department, own.cost_centre) == (granted.department, centre)
    assert (second.department, second.cost_centre) == (diving, None)
    assert second.movement.department == diving
    html = main_of(client.get(url).content.decode())
    assert f"{euros(120000)}</span> · {diving.name}" in html

    # El mateix formulari, enviat dos cops amb un altre departament, no en fa un tercer.
    key = uuid4()
    fields = {"amount_cents": 100, "account": own.movement.account,
              "value_date": date(2027, 7, 1), "by": treasurer, "key": key}  # fmt: skip
    income.record_grant_income(granted, department=diving, **fields)
    with pytest.raises(ExpenseRejected):
        income.record_grant_income(granted, department=other, **fields)
    assert Movement.objects.filter(kind=Movement.Kind.OTHER_INCOME).count() == 3


def test_l_m09a_01_una_convocatoria_sense_tancament_surt_oberta_al_calendari(
    call, treasurer, login_as
):
    today = timezone.localdate()
    GrantCall.objects.create(body="Ajuntament Inventat", name="Amb data", created_by=treasurer,
                             closes_on=today + timedelta(days=3))  # fmt: skip
    GrantCall.objects.create(body="Ajuntament Inventat", name="Encara no", created_by=treasurer,
                             opens_on=today + timedelta(days=3))  # fmt: skip
    html = page(login_as, treasurer, CALENDAR)
    section = html[html.index('id="titol-obertes"') :]
    section = section[: section.index("</section>")]
    assert "Medi marí" in section and "Oberta" in section
    assert "Amb data" not in section and "Encara no" not in section
    assert reminders.send_due(today) == 0  # i cap avís de tancament


def test_l_m09a_03_la_justificacio_es_compara_amb_el_concedit(granted, treasurer, login_as):  # noqa: F811
    """L'exemple del pla: 74.000 de 240.000 (30,8 %), amb la despesa sense factura fora."""
    linked(granted, treasurer, 50000, "F-1")
    linked(granted, treasurer, 24000, "F-2")
    linked(granted, treasurer, 6500, "F-3", docs=(PROOF,))
    GrantApplication.objects.filter(pk=granted.pk).update(amount_requested_cents=300000)
    client = login_as(treasurer, AREA_ADMIN)
    url = reverse("administration:grant_justification", args=[granted.pk])
    client.post(url, {"action": "build"})
    html = main_of(client.get(url).content.decode())
    assert f"{euros(74000)}</span> de {euros(240000)} concedits (30,8 %)" in html
    assert euros(300000) not in html


@pytest.fixture
def orphan(call, treasurer, make_admin):
    """La junta, responsable d'una sol·licitud, perd el rol i es queda amb un altre."""
    board = make_admin(Role.Code.BOARD, Role.Code.COURSES_MANAGER)
    application = services.create_application(
        call, responsible=board.person, department=Department.objects.get(name="General"),
        by=treasurer,
    )  # fmt: skip
    assert set(reminders.accounts(board.person)) == {board, treasurer}
    AccountRole.objects.filter(admin_account=board, role__code=Role.Code.BOARD).update(
        removed_at=timezone.now()
    )
    return application


def test_l_m09a_05_sense_responsable_al_calendari(orphan, treasurer, login_as):
    html = page(login_as, treasurer, CALENDAR)
    section = html[html.index('id="titol-sense-responsable"') :]
    section = section[: section.index("</section>")]
    assert "Medi marí" in section
    assert reverse("administration:grant_application", args=[orphan.pk]) in section
    services.change_responsible(orphan, treasurer.person, by=treasurer)
    assert "titol-sense-responsable" not in page(login_as, treasurer, CALENDAR)


def test_l_m09a_05_els_avisos_van_al_tresorer(orphan, treasurer):
    assert reminders.accounts(orphan.responsible) == [treasurer]
