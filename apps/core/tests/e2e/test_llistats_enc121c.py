"""ENC-121 (c), decisió 134: l'inventari, les revisions, els missatges, els subscriptors i
el registre d'activitat amb el servei comú de llistats, al navegador. Només dades inventades."""

import datetime

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.core import audit
from apps.core.models import AuditEntry, Person, Setting
from apps.equipment import inventory, reviews
from apps.equipment.models import EquipmentItem, EquipmentType
from apps.members.models import Member, MembershipType
from apps.website import newsletter
from apps.website.models import NewsletterSubscription

from .conftest import login_admin, make_admin
from .test_contacte_admin import _message

pytestmark = pytest.mark.e2e


@pytest.fixture
def keeper(transactional_db):
    keeper = make_admin("material.llistats", "equipment_manager")
    today = timezone.localdate()
    for name, extra in (
        ("Jaquet", {"size": "M"}),
        ("Ampolla", {"litres": 12, "next_review_on": today - datetime.timedelta(days=3)}),
        ("Ampolla", {"litres": 15, "next_review_on": today + datetime.timedelta(days=5)}),
    ):
        item = inventory.create_item(
            equipment_type=EquipmentType.objects.get(name=name), by=keeper, **extra
        )
        reviews.schedule_review(item, kind="visual_inspection", due_on=today, by=keeper)
    return keeper


def search(page, label, text, summary):
    page.get_by_label(label, exact=True).fill(text)
    page.get_by_role("button", name="Filtra").click()
    # Sense JavaScript, la pàgina es torna a carregar sencera.
    expect(page.locator("#llistat-resum")).to_have_text(summary, timeout=15_000)
    assert text.lower() not in page.url.lower()


def sort(page, name):
    page.locator("#llistat").get_by_role("columnheader", name=name).get_by_role("button").click()
    expect(page.locator("th[aria-sort=ascending]")).to_contain_text(name)


def test_the_inventory_and_the_reviews(page, live_server, keeper, review):
    login_admin(page, live_server.url, keeper.login)
    page.goto(f"{live_server.url}{reverse('administration:equipment_inventory')}")
    review("inventari")
    search(page, "Codi o tipus", "ampòlla", "2 peces")
    sort(page, "Codi")
    expect(page.locator("#llistat tbody tr").first).to_contain_text("MAT-0002")
    review("inventari-cerca")
    # L'altre formulari de la pantalla: una alta amb errors ho diu i no és cap cerca.
    page.get_by_role("button", name="Afegeix la peça").click()
    expect(page.get_by_role("heading", name="Hi ha 1 error")).to_be_visible()

    page.goto(f"{live_server.url}{reverse('administration:equipment_reviews')}")
    search(page, "Peça o tipus", "ampolla", "2 peces que vencen · 2 revisions obertes")
    sort(page, "Peça")
    review("revisions-cerca")
    page.goto(f"{live_server.url}{reverse('administration:equipment_reviews')}?estat=vencudes")
    expect(page.get_by_label("Peces que vencen")).to_have_value("vencudes")
    search(page, "Peça o tipus", "ampolla", "1 peça que venç")
    assert page.url.endswith("?estat=vencudes")
    expect(page.get_by_role("heading", name="Revisions obertes")).to_have_count(0)


def test_the_two_forms_of_the_inventory_without_javascript(page, live_server, keeper):
    login_admin(page, live_server.url, keeper.login)
    context = page.context.browser.new_context(
        java_script_enabled=False, storage_state=page.context.storage_state()
    )
    plain = context.new_page()
    plain.goto(f"{live_server.url}{reverse('administration:equipment_inventory')}")
    search(plain, "Codi o tipus", "jaquet", "1 peça")
    plain.get_by_label("Tipus de material").select_option(label="Jaquet")
    plain.get_by_label("Talla", exact=True).fill("L")
    plain.get_by_role("button", name="Afegeix la peça").click()
    expect(plain.get_by_text("Peça MAT-0004 afegida.")).to_be_visible(timeout=15_000)
    assert EquipmentItem.objects.count() == 4
    context.close()


def test_the_messages_and_the_subscribers(page, live_server, transactional_db, review, page_checks):
    _message("Quotes", "Núria Inventada", "Quan es paga la quota?")
    _message("Cursos", "Marc Inventat", "Hi ha curs al gener?")
    secretary = make_admin("secretaria.llistats", "secretary")
    login_admin(page, live_server.url, secretary.login)
    page.goto(f"{live_server.url}{reverse('administration:website_contact')}")
    review("missatges")
    search(page, "Motiu, nom o correu", "nuria", "1 missatge")
    sort(page, "Nom")
    review("missatges-cerca")

    Setting.objects.filter(key=newsletter.ENABLED).update(initial_value=True)
    now = timezone.now()
    for name in ("laia", "biel"):
        NewsletterSubscription.objects.create(
            email=f"{name}@example.org", token=name, status="confirmed", requested_at=now,
            confirmed_at=now,
        )  # fmt: skip
    admin = make_admin("administracio.llistats", "administrator")
    page.context.clear_cookies()
    login_admin(page, live_server.url, admin.login)
    path = reverse("administration:website_subscribers")
    page.goto(f"{live_server.url}{path}")
    review("subscriptors")
    search(page, "Correu", "biel", "1 subscripció")
    sort(page, "Correu")
    review("subscriptors-cerca")
    page_checks.expect_download(path)
    with page.expect_download() as download:  # ENC-139: el fitxer porta les files de la llista
        page.get_by_role("button", name="Descarrega el CSV").click()
    file = download.value.path().read_text(encoding="utf-8-sig")
    assert "biel@example.org" in file and "laia@example.org" not in file


def test_enc_139_the_subscribers_by_state_and_their_file(
    page, live_server, transactional_db, review
):
    Setting.objects.filter(key=newsletter.ENABLED).update(initial_value=True)
    now = timezone.now()
    for name, status in (("laia", "confirmed"), ("biel", "confirmed"), ("ona", "pending")):
        NewsletterSubscription.objects.create(
            email=f"{name}.un.correu.inventat.llarg@example.org", token=name, status=status,
            requested_at=now, confirmed_at=now if status == "confirmed" else None,
        )  # fmt: skip
    person = Person.objects.create(
        first_name="Laia", last_name="Inventada", origin="in_person",
        contact_email="laia.un.correu.inventat.llarg@example.org",
    )  # fmt: skip
    Member.objects.create(
        person=person, member_number=1954, type=MembershipType.objects.get(code="full"),
        status="active", joined_on=now.date(),
    )  # fmt: skip
    admin = make_admin("administracio.subscriptors", "administrator")
    login_admin(page, live_server.url, admin.login)
    page.goto(f"{live_server.url}{reverse('administration:website_subscribers')}")
    rows = page.locator("#llistat tbody")
    expect(rows.get_by_role("link")).to_have_count(1)
    review("subscriptors-estat")
    page.get_by_label("Estat", exact=True).select_option(label="Pendent de confirmar")
    page.get_by_role("button", name="Filtra").click()
    expect(page.locator("#llistat-resum")).to_have_text("1 subscripció")
    expect(rows).to_contain_text("ona.un.correu")
    assert page.url.endswith("?estat=pending")
    expect(page.get_by_role("button", name="Descarrega el CSV")).to_have_count(0)  # P-1287
    review("subscriptors-pendents")
    page.goto(f"{live_server.url}{reverse('administration:website_subscribers')}")
    rows.get_by_role("link").click()
    expect(page.get_by_role("heading", name="Laia Inventada")).to_be_visible()


def test_the_activity_log(page, live_server, transactional_db, review):
    admin, other = (make_admin(f"{name}.llistats", "administrator") for name in ("ona", "pau"))
    for actor, action, new in (
        (admin, audit.Action.ROLE_ASSIGNED, "board"),
        (other, audit.Action.ROLE_ASSIGNED, "treasurer"),
        (other, "licences.requested", None),
    ):
        audit.record(action, actor=actor, target=admin, field="role" if new else "", new=new)
    login_admin(page, live_server.url, admin.login)
    page.goto(f"{live_server.url}{reverse('administration:audit_log')}")
    review("registre")
    before = AuditEntry.objects.count()
    search(page, "Acció o compte", "pau.llistats", "2 entrades")
    sort(page, "Acció")
    expect(page.locator("#llistat tbody tr").first).to_contain_text("Llicència demanada")
    review("registre-cerca")
    page.get_by_label("Acció", exact=True).select_option(label="Llicència demanada")
    page.get_by_role("button", name="Filtra").click()
    expect(page.locator("#llistat-resum")).to_have_text("1 entrada")
    assert page.url.endswith("?action=licences.requested&ordre=accio")
    assert AuditEntry.objects.count() == before  # mirar el registre no hi escriu res
