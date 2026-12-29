"""ENC-129 (decisió 134; RN-M08-05): cada xifra del dashboard porta al seu llistat, ja filtrat. Cada
prova segueix l'enllaç de la pantalla i compara la xifra amb el total del llistat que s'obre, amb
files que hi entren i files que no. El rellotge és a les 0.30 h de l'1 de juliol a Barcelona (a UTC
encara és 30 de juny). Només dades inventades."""

import datetime
import html
import re

import pytest
from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone

from apps.activities.models import Activity, Enrolment
from apps.activities.tests.helpers import a_person, a_place, an_open_course, outing_data
from apps.activities.tests.test_stats import enrol
from apps.core import privacy
from apps.core.charges import euros
from apps.core.models import Department, Person, Role, RolePermission
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.dashboard import panels
from apps.dashboard.indicators import CATALOG
from apps.equipment import inventory
from apps.equipment.models import EquipmentItem, EquipmentType
from apps.expenses.models import Expense
from apps.expenses.tests.test_expenses import data as expense_data
from apps.expenses.tests.test_expenses import invoice
from apps.grants.models import GrantCall
from apps.licences.models import Licence, LicenceType
from apps.members.models import Member, MembershipType
from apps.website.models import ContactMessage, ContactReason
from apps.website.tests.test_contact_07 import _message

pytestmark = pytest.mark.django_db
R = Role.Code
D = datetime.date
NOW = datetime.datetime(2027, 6, 30, 22, 30, tzinfo=datetime.UTC)
TODAY = D(2027, 7, 1)
DAY = datetime.timedelta(days=1)
LONG_AGO = D(2020, 1, 1)


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    """`clock(moment)` mou el rellotge."""

    def move(moment):
        monkeypatch.setattr(timezone, "now", lambda: moment)

    move(NOW)
    assert timezone.localdate() == TODAY
    cache.clear()
    yield move
    cache.clear()


def card(client, code, period="year"):
    """El bloc de l'indicador, tal com surt a la pantalla."""
    url = reverse("administration:dashboard_panel", args=[CATALOG[code].panels[0]])
    page = client.get(url, {"periode": period}, follow=True).content.decode()
    return re.search(rf'<section[^>]*="bloc-{code}">.*?</section>', page, re.S).group(0)


def figure(section):
    return html.unescape(re.search(r'<p class="parrilla-xifra[^>]*>([^<]*)</p>', section).group(1))


def links(section):
    """[(adreça, text visible)]"""
    found = re.findall(r'<a href="([^"]*)">([^<]*)<', section)
    return [(html.unescape(url), html.unescape(text)) for url, text in found]


def total(client, url):
    """El total que diu el llistat que obre aquesta adreça."""
    response = client.get(url)
    assert response.status_code == 200, url
    page = main_of(response.content.decode())
    if resum := re.search(r'id="llistat-resum"[^>]*>(\d+)', page):
        return resum.group(1)
    return re.search(r'(?:<caption>|<p class="text-2">)(\d+) (?:soci|despes|dat)', page).group(1)


def assert_same(client, code, expected, period="year"):
    """La xifra, el text de l'enllaç i el total del llistat que obre diuen el mateix."""
    section = card(client, code, period)
    ((url, text),) = links(section)
    assert figure(section) == str(expected)
    assert re.search(rf"\b{expected}\b", text), text
    assert total(client, url) == str(expected), url
    return url


def member(status="active", joined=LONG_AGO, first="Sòcia"):
    return Member.objects.create(
        person=a_person(first), type=MembershipType.objects.get(code="full"), status=status,
        joined_on=joined, member_number=7000 + Member.objects.count(),
        left_on=TODAY if status == "left" else None,
    )  # fmt: skip


def test_active_unpaid_and_by_type(make_admin):  # noqa: F811
    for status in ("active", "active", "active", "unpaid", "unpaid", "pending", "left"):
        member(status)
    treasurer = admin_client(make_admin(R.TREASURER))  # P4 «Cons.»: veu tots els socis
    assert_same(treasurer, "active_members", 3)
    assert_same(treasurer, "unpaid_members", 2)
    ((url, text),) = links(card(treasurer, "active_by_type"))
    assert text == "Veure els 3 socis" and total(treasurer, url) == "3"


@pytest.mark.parametrize(
    ("period", "expected"), [("year", 3), ("month", 1), ("quarter", 1), ("last_12_months", 5)]
)
def test_joined_in_the_period_with_both_ends(make_admin, period, expected):  # noqa: F811
    for day in (
        D(2026, 7, 31),
        D(2026, 8, 1),
        D(2026, 12, 31),
        D(2027, 1, 1),
        D(2027, 6, 30),
        TODAY,
    ):
        member(joined=day)
    member("left", joined=D(2026, 7, 31))  # de baixa, i fora del període
    client = admin_client(make_admin(R.SECRETARY))
    url = assert_same(client, "new_members", expected, period)
    assert url.endswith("&fins_a=2027-07-01")


def test_joined_has_no_link_if_the_list_would_have_fewer(make_admin):  # noqa: F811
    """Sense P4 sencer el llistat no filtra per data; i una persona anonimitzada és una alta del
    període que no surt a cap llistat."""
    gone = member(joined=D(2027, 2, 1), first="Oblidada")
    member(joined=D(2027, 3, 1))
    treasurer, secretary = make_admin(R.TREASURER), admin_client(make_admin(R.SECRETARY))
    assert_same(secretary, "new_members", 2)
    section = card(admin_client(treasurer), "new_members")
    assert figure(section) == "2" and links(section) == []
    privacy.anonymise_person(gone.person, by=make_admin(R.ADMINISTRATOR))
    section = card(secretary, "new_members")
    assert figure(section) == "2" and links(section) == []
    assert_same(secretary, "new_members", 0, "month")  # al juliol no n'hi ha cap


def licence(expires, **fields):
    kind, _created = LicenceType.objects.get_or_create(
        name="Anual (inventat)",
        defaults={"category": "amateur", "validity_rule": "calendar_year"},
    )
    values = {
        "person": a_person("Titular"), "licence_type": kind, "validity_rule": "calendar_year",
        "status": "active", "origin": "external", "starts_on": D(2027, 1, 1),
        "expires_on": expires, **fields,
    }  # fmt: skip
    return Licence.objects.create(**values)


def test_licences_to_renew(make_admin):  # noqa: F811
    days = panels.business_settings.get("licences.to_renew_days") * DAY
    licence(TODAY)
    licence(TODAY + days)
    licence(TODAY - DAY)  # caducada
    licence(TODAY + days + DAY)  # encara no toca
    licence(TODAY + DAY, expiry_confirmed=False, origin="imported_m01")
    licence(TODAY + 5 * DAY, starts_on=TODAY + DAY)  # «Vigent més endavant»: abans, a la xifra
    licence(TODAY, validity_rule="single_day", starts_on=TODAY)
    RolePermission.objects.filter(
        role__code=R.TREASURER, permission_code="licences.field.details"
    ).delete()  # sense C6 no es filtra per venciment, i el nombre ha de ser el mateix
    for role in (R.SECRETARY, R.TREASURER):
        assert_same(admin_client(make_admin(role)), "licences_to_renew", 2)


def outing(place, day=TODAY + DAY, places=10, **fields):
    return Activity.objects.create(
        **outing_data(place, starts_on=day, ends_on=day, max_places=places,
                      **{"status": "open", **fields})
    )  # fmt: skip


def test_free_places_and_low_occupancy(make_admin):  # noqa: F811
    manager = make_admin(R.COURSES_MANAGER)
    place = a_place(manager, prices=None)
    E = Enrolment.Status
    half = outing(place, places=4)  # 50 % just: no és «per sota»
    for status in (E.CONFIRMED, E.CONFIRMED, E.OFFERED, E.WAITLISTED):
        enrol(half, status)
    low = outing(place, places=10)
    enrol(low, E.PENDING_PAYMENT)  # ocupa, però no és confirmada
    full = outing(place, places=1)
    enrol(full)
    outing(place, day=TODAY)  # comença avui (a UTC, demà)
    outing(place, day=TODAY - DAY)
    outing(place, status="registration_closed")
    outing(place, status="draft")
    client = admin_client(manager)
    section = card(client, "free_places")
    ((url, _text),) = links(section)
    page = main_of(client.get(url).content.decode())
    assert figure(section) == "10"  # 1 + 9
    assert "2 activitats · 10 places lliures</p>" in page
    assert_same(client, "low_occupancy", 1)
    # AC20 (informes, només recomptes) sense AC7: cap enllaç.
    board = admin_client(make_admin(R.BOARD))
    for code in ("free_places", "low_occupancy"):
        assert links(card(board, code)) == []


def test_places_open_the_courses_and_the_activities(make_admin):  # noqa: F811
    """ENC-143: són dos llistats; cada enllaç diu els seus i, junts, fan la xifra."""
    manager = make_admin(R.COURSES_MANAGER)
    day = TODAY + DAY
    course = an_open_course(manager)
    Activity.objects.filter(pk=course.pk).update(starts_on=day, ends_on=day, max_places=6)
    client = admin_client(manager)
    ((url, text),) = links(card(client, "low_occupancy"))  # només cursos: un sol enllaç
    assert url.startswith(reverse("administration:courses")) and text == "Veure 1 curs"
    cache.clear()
    for _n in range(2):
        outing(course.place or a_place(manager, prices=None), places=4)
    section = card(client, "low_occupancy")
    assert figure(section) == "3"
    found = links(section)
    assert [text for _url, text in found] == ["Veure 1 curs", "Veure les 2 activitats"]
    assert [total(client, url) for url, _text in found] == ["1", "2"]
    section = card(client, "free_places")
    assert figure(section) == "14"
    found = links(section)
    assert [text for _url, text in found] == [
        "Veure els cursos amb places", "Veure les activitats amb places",
    ]  # fmt: skip
    pages = [main_of(client.get(url).content.decode()) for url, _text in found]
    assert "1 curs · 6 places lliures</p>" in pages[0]
    assert "2 activitats · 8 places lliures</p>" in pages[1]


def test_equipment_to_review(make_admin):  # noqa: F811
    manager = make_admin(R.EQUIPMENT_MANAGER)
    notice = panels.business_settings.get("equipment.review_notice_days") * DAY
    for due in (TODAY - DAY, TODAY + notice, TODAY + notice + DAY):
        inventory.create_item(
            equipment_type=EquipmentType.objects.get(name="Ampolla"), litres=12,
            next_review_on=due, by=manager,
        )  # fmt: skip
    retired = inventory.create_item(
        equipment_type=EquipmentType.objects.get(name="Ampolla"), litres=12,
        next_review_on=TODAY, by=manager,
    )  # fmt: skip
    EquipmentItem.objects.filter(pk=retired.pk).update(
        status="retired", retired_reason="Motiu inventat"
    )
    assert_same(admin_client(manager), "equipment_to_review", 2)


def test_grants_closing(make_admin):  # noqa: F811
    treasurer = make_admin(R.TREASURER)
    notice = max(panels.business_settings.get("grants.deadline_reminder_days")) * DAY
    for n, day in enumerate((TODAY, TODAY + notice, TODAY - DAY, TODAY + notice + DAY)):
        GrantCall.objects.create(
            body="Diputació Inventada", name=f"Ajut {n}", created_by=treasurer, closes_on=day,
            max_resolution_days=90,
        )  # fmt: skip
    client = admin_client(treasurer)
    url = assert_same(client, "grants_closing", 2)
    page = main_of(client.get(url).content.decode())
    rows = page.split('id="titol-properes"')[1].count('<th scope="row"')
    assert rows == 2
    assert main_of(client.get(url.split("?")[0]).content.decode()).count("Ajut 3") == 1


def spend(treasurer, day, cents=1000, **fields):
    from apps.expenses.models import Supplier

    supplier, _created = Supplier.objects.get_or_create(name="Nàutica Inventada SL")
    values = expense_data(supplier, invoice_date=day, amount_cents=cents)
    values["invoice_number"] = f"F-{Expense.objects.count()}"
    return Expense.objects.create(recorded_by=treasurer, **values, **fields)


def test_expenses_without_invoice(make_admin):  # noqa: F811
    treasurer = make_admin(R.TREASURER)
    for day in (D(2027, 7, 1), D(2027, 7, 31), D(2027, 6, 30), D(2027, 8, 1)):
        spend(treasurer, day)
    spend(treasurer, TODAY, invoice_file=invoice(treasurer.person))
    Expense.objects.filter(pk=spend(treasurer, TODAY).pk).update(status="annulled")
    client = admin_client(treasurer)
    url = assert_same(client, "expenses_without_invoice", 2, "month")
    section = card(client, "expenses_without_invoice_amount", "month")
    assert figure(section) == euros(2000)
    assert links(section) == [(url, "Veure el detall")]
    page = html.unescape(main_of(client.get(url).content.decode()))
    assert f'Total: <span class="import">{euros(2000)}</span>' in page
    wrong = client.get(url.split("?")[0], {"des_de": "2027-08-01", "fins_a": "2027-07-01"})
    assert "anterior a la inicial" in wrong.content.decode()


def test_each_department_opens_its_report(make_admin, monkeypatch):  # noqa: F811
    from apps.expenses import income
    from apps.treasury.models import TreasuryAccount

    treasurer = make_admin(R.TREASURER)
    Department.objects.create(name="Sense moviments")
    for name, cents in (("Medi & Mar", 5000), ("Cursos inventats", 7000)):
        department = Department.objects.create(name=name)
        for kind, amount, day in (
            ("sponsorship", cents, TODAY), ("sponsorship", 300, D(2027, 6, 30)),
        ):  # fmt: skip
            income.record_other_income(
                kind=kind, payer="Empresa Inventada", amount_cents=amount, value_date=day,
                account=TreasuryAccount.objects.get(name="Banc principal"),
                department=department, by=treasurer,
            )  # fmt: skip
    board = admin_client(make_admin(R.BOARD))  # MG8 «Cons.»
    section = card(board, "department_income", "month")
    found = links(section)
    assert [text for _url, text in found] == [
        "Veure l'informe de Cursos inventats", "Veure l'informe de Medi & Mar",
    ]  # fmt: skip
    for (url, _text), cents in zip(found, (7000, 5000), strict=True):
        assert "+" not in url and "Mar" not in url  # el número del departament, no el nom
        page = html.unescape(main_of(board.get(url).content.decode()))
        line = page.split("Altres ingressos sense activitat</th>")[1].split("</tr>")[0]
        assert euros(cents) in line and euros(cents) in html.unescape(section)
    assert links(card(admin_client(make_admin(R.SECRETARY)), "department_income", "month")) == []


def test_department_expenses_are_the_line_of_the_report(make_admin, monkeypatch):  # noqa: F811
    """La xifra i la línia de l'informe surten de `margins.department_report`, amb les mateixes
    dates."""
    from types import SimpleNamespace

    from apps.margins import reports

    real, seen = reports.department_report, []

    def spent(department, starts_on, ends_on, *args):
        seen.append((starts_on, ends_on))
        found = real(department, starts_on, ends_on, *args)
        fields = {**vars(found), "expenses_without_activity_cents": 4200}
        return SimpleNamespace(**fields, margins_total_cents=0, total_cents=-4200)

    monkeypatch.setattr(reports, "department_report", spent)
    monkeypatch.setattr(panels, "department_report", spent)
    client = admin_client(make_admin(R.TREASURER))
    section = card(client, "department_expenses", "quarter")
    url = links(section)[0][0]
    page = html.unescape(main_of(client.get(url).content.decode()))
    line = page.split("Despeses sense activitat</th>")[1].split("</tr>")[0]
    assert euros(-4200) in line and euros(4200) in html.unescape(section)
    assert set(seen) == {(D(2027, 7, 1), D(2027, 9, 30))}


def test_pending_contact_messages(make_admin):  # noqa: F811
    new = ContactMessage.Status.NEW
    _message(status=new)
    _message(status=new)
    _message(status="answered", finished_at=NOW)
    _message(status="closed", closed_reason="Motiu inventat", finished_at=NOW)
    secretary = admin_client(make_admin(R.SECRETARY))
    assert_same(secretary, "pending_contact_messages", 2)
    # Un pendent d'un motiu que no li arriba: la safata en tindria menys, i no hi ha enllaç.
    ContactReason.objects.get(name="Cursos").roles.set([Role.objects.get(code=R.TREASURER)])
    _message("Cursos")
    cache.clear()
    section = card(secretary, "pending_contact_messages")
    assert figure(section) == "3" and links(section) == []


def test_criterion_2_without_the_permission_the_figure_has_no_link(make_admin):  # noqa: F811
    """Un compte només amb DB1 veu totes les xifres i cap adreça de cap mòdul dins dels blocs."""
    member("unpaid")
    history = make_admin(R.HISTORY_DEPARTMENT)
    RolePermission.objects.filter(role__code=R.HISTORY_DEPARTMENT).exclude(
        permission_code="dashboard.view"
    ).delete()
    client = admin_client(history)
    for code in panels.READS:
        if code in {"signed_mandates"}:  # només amb una campanya oberta
            continue
        section = card(client, code)
        assert "<a " not in section and "/gestio/" not in section, code
    assert figure(card(client, "unpaid_members")) == "1"


def test_criterion_3_a_figure_of_another_day_says_the_day_and_has_no_link(make_admin, clock):  # noqa: F811
    """La memòria cau pot ensenyar una xifra d'abans de mitjanit: el llistat només sap avui."""
    member("active", joined=D(2027, 7, 1))
    client = admin_client(make_admin(R.SECRETARY))
    clock(datetime.datetime(2027, 7, 1, 21, 58, tzinfo=datetime.UTC))
    assert "Xifra del" not in card(client, "active_members")
    assert_same(client, "active_members", 1)
    clock(datetime.datetime(2027, 7, 1, 22, 1, tzinfo=datetime.UTC))  # ja és dia 2
    snapshots = [code for code, i in CATALOG.items() if i.snapshot and "general" in i.panels]
    assert len(snapshots) == 7
    for code in snapshots:
        section = card(client, code)
        assert "Xifra del 01/07/2027" in section and links(section) == [], code
    joined = card(client, "new_members")  # per dates: el llistat també sap les d'ahir
    assert "Xifra del" not in joined
    assert links(joined)[0][0].endswith("&fins_a=2027-07-01")
    assert_same(client, "new_members", 1)


def test_criterion_4_the_links_carry_no_personal_data(make_admin):  # noqa: F811
    for status in ("active", "unpaid", "left"):
        member(status, joined=D(2027, 2, 3), first="Nomsecret")
    client = admin_client(make_admin(R.ADMINISTRATOR, R.SECRETARY))
    allowed = {
        "estat": r"active|unpaid|open|to_renew|new", "places": r"lliures|poques", "tram": "avis",
        "des_de": r"2027-01-01", "fins_a": r"2027-07-01|2027-12-31", "agrupacio": "activity",
        "departament": r"\d+",
    }  # fmt: skip
    seen = set()
    for code in panels.READS:
        if code == "signed_mandates":
            continue
        for url, _text in links(card(client, code)):
            query = url.partition("?")[2]
            for name, _eq, value in (
                pair.partition("=") for pair in filter(None, query.split("&"))
            ):
                assert re.fullmatch(allowed[name], value), url
                seen.add(name)
    assert {"estat", "places", "tram", "des_de", "fins_a"} <= seen
    assert Person.objects.filter(first_name="Nomsecret").count() == 3


def test_a_failing_block_keeps_a_link_without_a_figure(make_admin, monkeypatch):  # noqa: F811
    def broken(reads):
        raise RuntimeError("inventat")

    monkeypatch.setitem(panels.READS, "unpaid_members", broken)
    section = card(admin_client(make_admin(R.SECRETARY)), "unpaid_members")
    assert [text for _url, text in links(section)] == ["Veure el detall"]
