"""ENC-129 (decisió 134) al navegador: del dashboard, cada xifra obre el seu llistat ja filtrat, amb
el mateix nombre. Socis, activitats, calendari dels ajuts, despeses sense factura i informe per
departament. Captures a 1280, 390 i 320 px. Només dades inventades."""

import datetime

import pytest
from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.activities.models import Activity
from apps.activities.tests.helpers import a_member, a_place, outing_data
from apps.core.charges import euros
from apps.core.models import Department
from apps.expenses import income
from apps.expenses.models import Expense, Supplier
from apps.expenses.tests.test_expenses import data as expense_data
from apps.grants.models import GrantCall
from apps.members.models import Member
from apps.treasury.models import TreasuryAccount

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e


def test_each_figure_opens_its_list_with_the_same_number(
    page, live_server, transactional_db, review
):
    today = timezone.localdate()
    admin = make_admin("admin.prova", "administrator", "secretary", "treasurer", "courses_manager")
    for status in ("active", "active", "active", "unpaid", "left"):
        a_member(status=status, account=False)
    joined = Member.objects.filter(status="active").order_by("pk").values_list("pk", flat=True)[:2]
    Member.objects.filter(pk__in=list(joined)).update(joined_on=today)
    place = a_place(admin, prices=None)
    soon = today + datetime.timedelta(days=5)
    for day, places in ((soon, 8), (soon, 4), (today, 9)):  # la d'avui ja no és «propera»
        Activity.objects.create(
            **outing_data(place, starts_on=day, ends_on=day, max_places=places, status="open")
        )
    for n, days in enumerate((3, 400)):
        GrantCall.objects.create(
            body="Diputació Inventada", name=f"Ajut inventat {n}", created_by=admin,
            closes_on=today + datetime.timedelta(days=days), max_resolution_days=90,
        )  # fmt: skip
    supplier = Supplier.objects.create(name="Nàutica Inventada SL")
    for n, day in enumerate((today, datetime.date(today.year - 1, 1, 1))):
        Expense.objects.create(
            recorded_by=admin, **expense_data(supplier, invoice_date=day, invoice_number=f"F-{n}")
        )
    for name in ("Cursos inventats", "Medi ambient inventat"):
        income.record_other_income(
            kind="sponsorship", payer="Empresa Inventada", amount_cents=5000, value_date=today,
            account=TreasuryAccount.objects.get(name="Banc principal"),
            department=Department.objects.create(name=name), by=admin,
        )  # fmt: skip
    cache.clear()
    login_admin(page, live_server.url, admin.login)
    general = f"{live_server.url}{reverse('administration:dashboard')}?periode=year"

    def follow(panel, name, link):
        page.goto(panel)
        card = page.locator(".targeta", has=page.get_by_role("heading", name=name, exact=True))
        card.get_by_role("link", name=link).click()

    page.goto(general)
    review("dashboard-general-enllacos")
    follow(general, "Altes del període", "Veure les 2 altes")
    expect(page.locator("#llistat-resum")).to_have_text("2 socis")
    expect(page.get_by_label("Data d'alta: des del")).to_have_value(f"{today.year}-01-01")
    review("socis-altes-del-periode")
    follow(general, "Socis actius", "Veure els 3 socis")
    expect(page.locator("#llistat-resum")).to_have_text("3 socis")
    follow(general, "Places lliures a les properes activitats", "Veure les activitats amb places")
    expect(page.locator("#llistat-resum")).to_have_text("2 activitats · 12 places lliures")
    review("activitats-places-lliures")
    page.get_by_label("Places a les properes").select_option("")  # treu el filtre
    page.get_by_role("button", name="Filtra").click()
    expect(page.locator("#llistat-resum")).to_have_text("3 activitats")
    follow(general, "Ajuts que tanquen aviat", "Veure 1 data")
    expect(page.get_by_text("1 data dins dels dies d'avís dels ajuts.")).to_be_visible()
    review("ajuts-tram-avis")

    economic = f"{live_server.url}{reverse('administration:dashboard_panel', args=['economic'])}"
    page.goto(f"{economic}?periode=year")
    review("dashboard-economic-enllacos")
    follow(f"{economic}?periode=year", "Despeses sense factura", "Veure 1 despesa")
    expect(page.locator("caption")).to_contain_text("1 despesa sense factura")
    review("despeses-sense-factura-periode")
    follow(
        f"{economic}?periode=year", "Ingressos per departament",
        "Veure l'informe de Medi ambient inventat",
    )  # fmt: skip
    row = page.get_by_role("row", name="Altres ingressos sense activitat")
    expect(row).to_contain_text(euros(5000))
