"""ENC-009 (a3); D-35: lligar despeses a un ajut des de la fitxa de la sol·licitud (AJ7; CA-M09A-09,
10 i 21). Sense pantalla, cap despesa no s'hi podia lligar i el paquet de justificació sortia buit.
El tresorer i l'administrador lliguen i donen de baixa; la Junta només ho consulta (AJ7, consulta):
cap POST, «no trobat». Només dades inventades."""

from datetime import date
from html import unescape

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.core.models import AuditEntry, Department, Role
from apps.core.tests.conftest import main_of
from apps.grants import justification as j
from apps.grants import package, requirements
from apps.grants.models import GrantApplication, GrantExpenseLink
from apps.grants.tests.test_actions_m09a20 import submitted_for
from apps.grants.tests.test_justification import expense
from apps.grants.tests.test_resolution import grant, submitted  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
R = Role.Code


def page(application):
    return reverse("administration:grant_application", args=[application.pk])


def html_of(response):
    return unescape(main_of(response.content.decode()))


@pytest.fixture
def granted(submitted, treasurer):  # noqa: F811
    return grant(submitted, treasurer)


def link_data(item, euros="60", **extra):
    return {"action": "link", "expense": item.pk, "amount_cents": euros, **extra}


def test_el_tresorer_lliga_una_despesa_i_el_paquet_ja_no_surt_buit(login_as, granted, treasurer):
    item = expense(treasurer, number="F-7")
    client = login_as(treasurer, AREA_ADMIN)
    html = html_of(client.get(page(granted)))
    assert "Lliga la despesa" in html and 'name="activity"' not in html  # CA-M09-09
    response = client.post(page(granted), link_data(item), follow=True)
    assert "Despesa lligada a l'ajut." in html_of(response)
    link = GrantExpenseLink.objects.get(application=granted)
    assert (link.expense, link.amount_cents, link.created_by) == (item, 6000, treasurer)
    assert AuditEntry.objects.get(action=j.EXPENSE_LINKED).details["amount_cents"] == 6000
    assert "F-7" in html_of(response)
    built = package.build_package(granted, treasurer, confirmed_empty=True)
    assert built.totals["excluded"]  # sense factura, però la despesa ja hi és


def test_l_administrador_hi_lliga_i_dona_de_baixa(login_as, make_admin, granted, treasurer):
    admin = make_admin(R.ADMINISTRATOR)
    client = login_as(admin, AREA_ADMIN)
    client.post(page(granted), link_data(expense(treasurer), "12,50"))
    link = GrantExpenseLink.objects.get(application=granted)
    assert link.amount_cents == 1250
    response = client.post(page(granted), {"action": "unlink", "enllac": link.pk}, follow=True)
    assert "Despesa donada de baixa de l'ajut." in html_of(response)
    link.refresh_from_db()  # CA-M09A-21: la baixa es conserva
    assert (link.removed_by, link.removed_at is not None) == (admin, True)
    assert AuditEntry.objects.filter(action=j.EXPENSE_UNLINKED).count() == 1
    assert "Donada de baixa" in html_of(response)


def test_la_junta_ho_consulta_pero_no_hi_lliga_ni_en_les_seves(
    login_as, make_admin, call, treasurer, general
):
    board = make_admin(R.BOARD)
    own = grant(submitted_for(call, treasurer, general, board.person), treasurer)
    item = expense(treasurer)
    link = j.link_expense(own, item, 3000, by=treasurer)
    client = login_as(board, AREA_ADMIN)
    html = html_of(client.get(page(own)))
    assert "Despeses lligades" in html and "30,00" in html
    assert "Lliga la despesa" not in html and "Dona-la de baixa" not in html
    other = expense(treasurer, number="F-2")
    assert client.post(page(own), link_data(other)).status_code == 404
    assert client.post(page(own), {"action": "unlink", "enllac": link.pk}).status_code == 404
    assert GrantExpenseLink.objects.filter(application=own, removed_at__isnull=True).count() == 1


def test_sense_aj7_ni_aj3_no_trobat(login_as, make_admin, granted, treasurer):
    client = login_as(make_admin(R.SECRETARY), AREA_ADMIN)
    assert client.get(page(granted)).status_code == 404
    assert client.post(page(granted), link_data(expense(treasurer))).status_code == 404
    assert not GrantExpenseLink.objects.exists()


def test_ca_m09a_09_i_10_les_regles_del_servei_surten_a_la_pantalla(
    login_as, granted, treasurer, call, general
):
    client = login_as(treasurer, AREA_ADMIN)
    other = expense(treasurer, department=Department.objects.create(name="Medi ambient"))
    offered = client.get(page(granted)).context["link_form"].fields["expense"].queryset
    assert other not in offered
    response = client.post(page(granted), link_data(other), follow=True)
    assert "Despesa:" in html_of(response)
    shared = expense(treasurer, amount=10000, number="F-2")
    second = grant(submitted_for(call, treasurer, general, treasurer.person), treasurer)
    j.link_expense(second, shared, 8000, by=treasurer)
    response = client.post(page(granted), link_data(shared, "30"), follow=True)
    assert "ja té 80,00\xa0€ imputats de 100,00\xa0€" in html_of(response)
    assert not GrantExpenseLink.objects.filter(application=granted).exists()


def test_presentada_sense_concedir_no_es_lliga(login_as, submitted, treasurer):  # noqa: F811
    client = login_as(treasurer, AREA_ADMIN)
    assert "Lliga la despesa" not in html_of(client.get(page(submitted)))
    response = client.post(page(submitted), link_data(expense(treasurer)), follow=True)
    assert "Només es lliguen despeses a un ajut concedit." in html_of(response)


def test_justificada_nomes_amb_un_requeriment_obert(login_as, granted, treasurer):
    GrantApplication.objects.filter(pk=granted.pk).update(
        status="justified", justified_on=date(2027, 9, 1)
    )
    client = login_as(treasurer, AREA_ADMIN)
    item = expense(treasurer)
    response = client.post(page(granted), link_data(item), follow=True)
    assert "cal un requeriment obert" in html_of(response)
    requirement = requirements.record_requirement(
        granted,
        origin="body",
        received_on=date(2027, 9, 10),
        due_on=date(2027, 9, 20),
        description="Falta una factura",
        responsible=treasurer.person,
        by=treasurer,
    )
    assert "Requeriment obert" in html_of(client.get(page(granted)))
    client.post(page(granted), link_data(item, requirement=requirement.pk))
    link = GrantExpenseLink.objects.get(application=granted)
    assert link.requirement == requirement
    client.post(page(granted), {"action": "unlink", "enllac": link.pk})
    assert GrantExpenseLink.objects.get(pk=link.pk).removed_at is None  # sense requeriment, no
    client.post(
        page(granted), {"action": "unlink", "enllac": link.pk, "requirement": requirement.pk}
    )
    link.refresh_from_db()
    assert link.removed_requirement == requirement
