"""Llicències al navegador (T-M06-09 i 10, vistes v1; LC4, LC5): la secretaria veu el llistat,
filtra les pagades, en marca una com a tramitada i la deixa vigent amb el número federatiu.
Pantalles a 1280, 390 i 320 px (clar i fosc). Només dades inventades."""

import datetime
import re

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.core import business_settings
from apps.core.models import Person
from apps.licences.models import Licence, LicenceType
from apps.members.models import LicenceRecord
from apps.members.tests.test_roster import make_member

from .conftest import login_admin, make_admin, menu_entry

pytestmark = pytest.mark.e2e
D = datetime.date
HTMX = 30_000


def licence(first, last, status, licence_type, **fields):
    person = Person.objects.create(first_name=first, last_name=last, origin="web")
    values = {
        "validity_rule": licence_type.validity_rule,
        "origin": "club",
        "price_kind": "member",
        "price_cents": 9000,
        "starts_on": D(2026, 3, 15),
        "expires_on": D(2026, 12, 31),
    }
    values.update(fields)
    return Licence.objects.create(person=person, licence_type=licence_type, status=status, **values)


def test_secretary_files_and_activates_a_licence(page, live_server, transactional_db, review):
    annual = LicenceType.objects.create(
        name="Aficionat anual (inventat)", category="amateur", validity_rule="calendar_year"
    )
    licence("Anna", "Vila Prova", "paid", annual)
    licence("Pere", "Roca Prova", "requested", annual)
    licence("Joan", "Bosch Prova", "active", annual, origin="external", price_kind=None,
            price_cents=None, federation_number="F-0001")  # fmt: skip
    # Del pas únic sense caducitat (T-M06-23): «Pendent de confirmar» i «Per confirmar».
    licence("Eva", "Mas Prova", "active", annual, origin="imported_m01", price_kind=None,
            price_cents=None, expires_on=None, expiry_confirmed=False)  # fmt: skip
    secretary = make_admin("secretaria.prova", "secretary")

    login_admin(page, live_server.url, secretary.login)
    # Hi arriba pel menú: l'entrada només surt amb LC4.
    entry = menu_entry(page, "Llicències")
    entry.click()
    expect(page).to_have_url(f"{live_server.url}{reverse('administration:licences')}")
    expect(entry).to_have_attribute("aria-current", "page")
    expect(page.get_by_role("heading", name="Llicències federatives")).to_be_visible()
    expect(page.locator("#llistat-resum")).to_have_text("4 llicències")
    expect(page.get_by_role("row", name="Mas Prova")).to_contain_text("Pendent de confirmar")
    download = "Descarrega el fitxer per a la federació (1 pagada)"
    expect(page.get_by_role("button", name=download)).to_be_visible()
    review("llicencies-llistat")

    page.get_by_label("Estat").select_option(label="Pagada")
    page.get_by_role("button", name="Filtra").click()
    expect(page.locator("#llistat-resum")).to_have_text("1 llicència", timeout=HTMX)
    expect(page.locator("#llistat")).to_contain_text("Vila Prova")
    page.get_by_role("button", name="Marca tramitada").click()
    expect(page.get_by_text("Llicència marcada com a tramitada.")).to_be_visible()

    page.get_by_role("link", name="Marca-la vigent").click()
    expect(page.get_by_role("heading", name="Deixa vigent una llicència")).to_be_visible()
    page.get_by_role("button", name="Sí, deixa-la vigent").click()
    expect(page.get_by_text("Aquest camp és obligatori.").first).to_be_visible()
    review("llicencia-vigent")
    page.get_by_label("Número federatiu").fill("F-0002")
    page.get_by_role("button", name="Sí, deixa-la vigent").click()
    expect(page.get_by_text("Llicència vigent.")).to_be_visible()
    assert Licence.objects.get(person__first_name="Anna").federation_number == "F-0002"


def test_secretary_cancels_a_requested_licence(page, live_server, transactional_db, review):
    """ENC-007 (T-M06-12; LC6): des del llistat, «Cancel·la la llicència» d'una
    sol·licitada amb el càrrec
    pendent; sense motiu no es desa; amb motiu, cancel·lada i el càrrec anul·lat."""
    from apps.core import audit, charges
    from apps.core.models import Charge, Department

    annual = LicenceType.objects.create(
        name="Aficionat anual (inventat)", category="amateur", validity_rule="calendar_year"
    )
    requested = licence("Pere", "Roca Prova", "requested", annual)
    requested.charge = charges.create_charge(
        requested.person, kind=Charge.Kind.LICENCE, amount_cents=9000, origin="licences",
        concept="Llicència inventada", by=audit.system("e2e-enc007"),
        department=Department.objects.get(name=Department.GENERAL),
    )  # fmt: skip
    requested.save()
    secretary = make_admin("secretaria.prova", "secretary")

    login_admin(page, live_server.url, secretary.login)
    page.goto(f"{live_server.url}{reverse('administration:licences')}")
    review("llicencies-llistat-cancella")
    row = page.get_by_role("row", name="Roca Prova")
    row.get_by_role("link", name="Cancel·la la llicència").click()
    expect(page.get_by_role("heading", name="Cancel·la una llicència")).to_be_visible()
    expect(page.get_by_text("El càrrec pendent de 90,00 € s'anul·larà")).to_be_visible()
    page.get_by_role("button", name="Sí, cancel·la la llicència").click()
    expect(page.get_by_text("Aquest camp és obligatori.").first).to_be_visible()
    review("llicencia-cancella")
    page.get_by_label("Motiu").fill("Ha demanat la baixa (motiu inventat)")
    page.get_by_role("button", name="Sí, cancel·la la llicència").click()
    expect(page.get_by_text("Llicència cancel·lada.")).to_be_visible()
    expect(page.get_by_role("row", name="Roca Prova")).to_contain_text("Cancel·lada")
    requested.refresh_from_db()
    assert (requested.status, requested.charge.status) == ("cancelled", "cancelled")


def test_secretary_registers_a_licence_someone_already_has(
    page, live_server, transactional_db, review
):
    """ENC-045 (T-M06-08; LC3): des del llistat, «Ja en tinc una» en nom d'una sòcia, triada amb
    el selector. Vigent, externa i sense cap càrrec."""
    LicenceType.objects.create(
        name="Aficionat anual (inventat)", category="amateur", validity_rule="calendar_year"
    )
    person = make_member(3001, last="Vila Inventada").person
    secretary = make_admin("secretaria.prova", "secretary")
    login_admin(page, live_server.url, secretary.login)
    menu_entry(page, "Llicències").click()
    page.get_by_role("link", name="Registra la llicència que algú ja té").click()
    expect(page.get_by_role("heading", name="Registra la llicència que algú ja té")).to_be_visible()
    page.get_by_role("button", name="Registra la llicència").click()
    expect(page.get_by_text("Tria la persona de la llista de la cerca.")).to_be_visible()
    review("llicencia-registra-errors")

    sp = page.get_by_role("group", name="Persona")
    expect(sp.locator(".selector-persones-opcio")).to_have_count(0)  # cap llista abans d'escriure
    page.wait_for_load_state()  # sense selector-persones.js, escriure no busca (ENC-060)
    sp.get_by_label("Nom o número de soci").fill("vila")
    sp.get_by_role("button", name=re.compile("Anna Vila Inventada")).click()
    page.get_by_label("Tipus").select_option(label="Aficionat anual (inventat)")
    page.get_by_label("Número de la llicència").fill("CAT-12345")
    page.get_by_label("Caduca el").fill("2999-12-31")  # P-1285 B (decisió 137)
    page.get_by_role("button", name="Registra la llicència").click()
    expect(page.get_by_text("Repassa la data de caducitat")).to_be_visible()
    review("llicencia-registra-massa-lluny")
    page.get_by_label("Caduca el").fill((timezone.localdate() + datetime.timedelta(60)).isoformat())
    review("llicencia-registra")
    page.get_by_role("button", name="Registra la llicència").click()
    expect(page.get_by_text("Llicència registrada. No cal tramitar-ne cap.")).to_be_visible()
    review("llicencia-registrada")
    row = Licence.objects.get()
    assert (row.person, row.status, row.origin, row.charge) == (person, "active", "external", None)


def test_secretary_adds_a_licence_from_the_member_file(page, live_server, transactional_db, review):
    """ENC-133 (decisió 134): a la fitxa, «Afegeix una llicència» obre el formulari de les
    llicències amb la persona ja posada i el tipus d'una llista; en desar, es torna a la fitxa i
    la llicència hi surt, al costat del registre antic, que no canvia."""
    LicenceType.objects.create(
        name="Aficionat anual (inventat)", category="amateur", validity_rule="calendar_year"
    )
    member = make_member(3001, last="Vila Inventada")
    old = LicenceRecord.objects.create(
        member=member, licence_type="Anual FECDAS (text antic)", source="cluber",
        issued_on=D(2025, 1, 15), expires_on=D(2025, 12, 31),
    )  # fmt: skip
    secretary = make_admin("secretaria.prova", "secretary")
    login_admin(page, live_server.url, secretary.login)
    page.goto(f"{live_server.url}{reverse('administration:member_detail', args=[member.pk])}")
    page.locator("#llicencia > summary").click()  # ENC-123: les seccions surten plegades
    review("fitxa-llicencia-abans")
    page.get_by_role("link", name="Afegeix una llicència").click()
    expect(page.get_by_role("heading", name="Registra la llicència que algú ja té")).to_be_visible()
    expect(page.get_by_text("Anna Vila Inventada")).to_be_visible()
    expect(page.get_by_role("group", name="Persona")).to_have_count(0)  # cap selector ni cerca
    expect(page.get_by_text("Afegeix-ne un de nou")).to_have_count(0)  # sense LC8
    page.get_by_label("Tipus").select_option(label="Aficionat anual (inventat)")
    page.get_by_label("Número de la llicència").fill("CAT-12345")
    expires = timezone.localdate() + datetime.timedelta(60)
    page.get_by_label("Caduca el").fill(expires.isoformat())
    review("llicencia-des-de-la-fitxa")
    page.get_by_role("button", name="Registra la llicència").click()
    expect(page.get_by_role("heading", name="Anna Vila Inventada")).to_be_visible()
    expect(page.get_by_text("Llicència registrada. No cal tramitar-ne cap.")).to_be_visible()
    rows = page.locator("#llicencia tbody tr")
    expect(rows).to_have_count(2)
    expect(rows.filter(has_text="Aficionat anual (inventat)")).to_contain_text(
        expires.strftime("%d/%m/%Y")
    )
    expect(rows.filter(has_text="Anual FECDAS (text antic)")).to_contain_text("31/12/2025")
    review("fitxa-llicencia-afegida")
    row = Licence.objects.get()
    assert (row.person, row.status, row.origin) == (member.person, "active", "external")
    old.refresh_from_db()
    assert (old.licence_type, old.expires_on, old.licence_ref) == (
        "Anual FECDAS (text antic)", D(2025, 12, 31), None,
    )  # fmt: skip


def test_admin_adds_a_licence_from_the_file_and_can_add_a_type(
    page, live_server, transactional_db, review
):
    """ENC-133, criteri 1: amb el permís dels tipus, «Afegeix-ne un de nou» en crea un sense
    sortir del formulari (ENC-126)."""
    member = make_member(3001, last="Vila Inventada")
    admin = make_admin("administracio.prova", "administrator")
    login_admin(page, live_server.url, admin.login)
    page.goto(f"{live_server.url}{reverse('administration:licences_declare')}?soci={member.pk}")
    review("llicencia-des-de-la-fitxa-tipus-nou")
    page.get_by_label("Número de la llicència").fill("CAT-12345")
    page.get_by_label("Tipus").select_option(label="+ Afegeix-ne un de nou")
    dialog = page.get_by_role("dialog", name="Tipus de llicència nou")
    dialog.get_by_label("Nom", exact=True).fill("Tècnic anual (inventat)")
    review("llicencia-tipus-nou-finestra")
    dialog.get_by_role("button", name="Afegeix-lo i tria'l").click()
    expect(dialog).to_be_hidden()
    chosen = page.get_by_label("Tipus", exact=True).locator("option:checked")
    expect(chosen).to_have_text("Tècnic anual (inventat)")
    expect(page.get_by_label("Número de la llicència")).to_have_value("CAT-12345")


def test_admin_moves_the_card_records_to_licences(page, live_server, transactional_db, review):
    """ENC-012 (T-M06-14; LC11): la prova diu què passaria sense escriure res; «Passa-les» i
    «Desfés el pas», tots dos amb motiu. Només dades inventades."""
    from apps.members.models import LicenceRecord
    from apps.members.tests.test_cards import make_member

    LicenceType.objects.create(
        name="Aficionat anual (inventat)", category="amateur", validity_rule="calendar_year"
    )
    for first, number, kind in (("Anna", 1, "Aficionat anual (inventat)"),
                                ("Joan", 2, "Tipus que el 06 no té")):  # fmt: skip
        LicenceRecord.objects.create(
            member=make_member(first, number=number, document=f"{number:08d}Z"),
            licence_type=kind, issued_on=D(2026, 1, 10), expires_on=D(2026, 12, 31),
            source="cluber",
        )  # fmt: skip
    admin = make_admin("admin.prova", "administrator")

    login_admin(page, live_server.url, admin.login)
    page.goto(f"{live_server.url}{reverse('administration:licences')}")
    page.get_by_role("link", name="Passa els registres de la fitxa a llicències").click()
    expect(
        page.get_by_role("heading", name="Passa els registres de la fitxa a llicències")
    ).to_be_visible()
    expect(page.get_by_text("«Tipus que el 06 no té» (1)")).to_be_visible()
    review("llicencies-pas-fitxa-prova")
    assert not Licence.objects.exists()
    page.get_by_label("Motiu").fill("Pas únic de prova (motiu inventat)")
    page.get_by_role("button", name="Sí, passa-les a llicències").click()
    expect(page.get_by_text("1 registre passat a llicència.")).to_be_visible()
    assert Licence.objects.get().origin == "imported_m01"
    page.get_by_role("button", name="Desfés el pas").click()
    expect(page.get_by_text("Aquest camp és obligatori.").first).to_be_visible()
    review("llicencies-pas-fitxa-desfes")
    page.get_by_label("Motiu").fill("Era una prova (motiu inventat)")
    page.get_by_role("button", name="Desfés el pas").click()
    expect(page.get_by_text("Pas desfet.")).to_be_visible()
    assert not Licence.objects.exists()


def test_treasurer_adds_a_type_and_its_price(page, live_server, transactional_db, review):
    """Vistes v2 (T-M06-02; LC8): un tipus nou i el seu preu amb nota; el preu de soci és el de
    la federació i el de no soci hi afegeix el recàrrec."""
    treasurer = make_admin("tresoreria.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)
    entry = menu_entry(page, "Tipus i preus de llicència")
    entry.click()
    expect(page.get_by_role("heading", name="Tipus i preus de llicència")).to_be_visible()
    page.get_by_label("Nom", exact=True).fill("Aficionat anual (inventat)")
    page.get_by_label("Categoria").select_option(label="Aficionat")
    page.get_by_label("Durada").select_option(label="Any natural")
    page.get_by_role("button", name="Crea el tipus").click()
    expect(page.get_by_text("Tipus de llicència creat.")).to_be_visible()

    page.get_by_label("Tipus", exact=True).select_option(label="Aficionat anual (inventat)")
    page.get_by_label("Preu de la federació (preu de soci)").fill("90,00")
    page.get_by_label("Recàrrec de no soci").fill("20,00")
    page.get_by_label("Per a llicències que comencin des del").fill("2026-01-01")
    page.get_by_role("button", name="Desa el preu").click()
    expect(
        page.get_by_text("Cal emplenar aquest camp.").first.or_(
            page.get_by_text("Aquest camp és obligatori.").first
        )
    ).to_be_visible()
    review("llicencies-preu-sense-nota")
    page.get_by_label("Nota").fill("Tarifa de la federació (inventada)")
    page.get_by_role("button", name="Desa el preu").click()
    expect(page.get_by_text("Preu desat.", exact=False)).to_be_visible()
    # El nou i els sis de les dades inicials (T-M06-21).
    table = page.get_by_role("table", name="7 tipus de llicència, amb el preu d'avui")
    expect(table).to_contain_text("90,00 €")
    expect(table).to_contain_text("110,00 €")
    review("llicencies-preus")


def test_member_requests_a_licence_and_registers_one(page, live_server, builder, member, review):
    """Vistes v3 (T-M06-06 i 08): el soci arriba des del perfil a «La meva llicència», la demana
    (va a pagar) i registra la que ja té d'un altre tipus."""
    from apps.licences import prices

    from .test_carnet_079 import login_personal

    annual = LicenceType.objects.create(
        name="Aficionat anual (inventat)", category="amateur", validity_rule="calendar_year"
    )
    technical = LicenceType.objects.create(
        name="Tècnic 365 dies (inventat)", category="technical", validity_rule="days_365"
    )
    prices.add_price(
        annual, federation_cost_cents=9000, non_member_surcharge_cents=2000,
        valid_from=D(2020, 1, 1), note="Tarifa inventada",
        actor=make_admin("tresoreria.preus", "treasurer"),
    )  # fmt: skip
    login_personal(page, live_server.url, builder.personal(member.person))
    page.goto(f"{live_server.url}{reverse('members:profile')}")
    page.get_by_role("link", name="La meva llicència").click()
    expect(page.get_by_role("heading", name="La meva llicència", exact=True)).to_be_visible()
    expect(page.get_by_text("90,00 €")).to_be_visible()
    review("la-meva-llicencia")

    form = page.locator("form", has=page.get_by_role("button", name="Registra-la"))
    form.get_by_label("Tipus").select_option(label="Tècnic 365 dies (inventat)")
    form.get_by_label("Número de la llicència").fill("F-TEC-9")
    form.get_by_label("Caduca el").fill(f"{timezone.localdate() + datetime.timedelta(days=70)}")
    form.get_by_role("button", name="Registra-la").click()
    expect(page.get_by_text("Llicència registrada. No cal tramitar-ne cap.")).to_be_visible()
    expect(page.get_by_text("F-TEC-9")).to_be_visible()

    request_form = page.locator("form", has=page.get_by_role("button", name="Demana-la i paga"))
    request_form.get_by_label("Tipus").select_option(label="Aficionat anual (inventat)")
    request_form.get_by_role("button", name="Demana-la i paga").click()
    expect(page).to_have_url(re.compile(r"/socis/pagaments/\d+/$"))
    assert Licence.objects.filter(person=member.person, licence_type=technical).exists()
    page.goto(f"{live_server.url}{reverse('licences:mine')}")
    expect(page.get_by_text("Sol·licitada: falta pagar-la")).to_be_visible()
    review("la-meva-llicencia-demanada")


def test_visitor_sees_the_public_price_comparison(
    page, live_server, transactional_db, review, page_checks
):
    """T-M06-07 (CA-M06-06): amb l'opció de no socis activada, un visitant veu la comparació."""
    from apps.core.models import Setting
    from apps.licences.models import LicencePrice

    url = f"{live_server.url}{reverse('licences:public')}"
    page_checks.expect(404, reverse("licences:public"))
    assert page.goto(url).status == 404  # desactivada d'entrada (RN-M06-03)
    Setting.objects.filter(key="licences.non_members_enabled").update(initial_value=True)
    annual = LicenceType.objects.create(
        name="Aficionat anual (inventat)", category="amateur", validity_rule="calendar_year"
    )
    LicencePrice.objects.create(
        licence_type=annual, federation_cost_cents=9000, non_member_surcharge_cents=2000,
        valid_from=D(2020, 1, 1), note="Preu inventat", created_by=make_admin("tresorer.prova"),
    )  # fmt: skip
    page.goto(url)
    expect(page.get_by_role("heading", name="Llicència federativa")).to_be_visible()
    row = page.get_by_role("row", name="Aficionat anual (inventat)")
    expect(row).to_contain_text("110,00 €")
    expect(row).to_contain_text("90,00 €")
    expect(page.get_by_role("link", name="Fer-se soci")).to_be_visible()
    review("llicencies-publica")


def unconfirmed_licence(first, last, licence_type, **fields):
    """Una llicència del pas únic sense caducitat (T-M06-23)."""
    values = {
        "origin": "imported_m01", "price_kind": None, "price_cents": None,
        "starts_on": D(2026, 1, 10), "expires_on": None, "expiry_confirmed": False,
    }  # fmt: skip
    values.update(fields)
    return licence(first, last, "active", licence_type, **values)


def test_secretary_confirms_pending_licences(page, live_server, transactional_db, review):
    """T-M06-24 (CA-M06-32): des del llistat, «per confirmar»; en bloc les d'any natural i, una
    a una, la que el titular ha declarat."""
    annual = LicenceType.objects.create(
        name="Aficionat anual (inventat)", category="amateur", validity_rule="calendar_year"
    )
    unconfirmed_licence("Eva", "Mas Prova", annual)
    unconfirmed_licence("Pau", "Pons Prova", annual)
    declared = unconfirmed_licence("Rita", "Riu Prova", annual, expires_on=D(2026, 9, 30))
    LicenceRecord.objects.create(
        member=make_member(31, "Marc", "Font Prova"), licence_type=annual.name,
        issued_on=D(2026, 1, 10), source="cluber",
    )  # fmt: skip
    told = LicenceRecord.objects.create(
        member=make_member(32, "Noa", "Vila Prova"), licence_type=annual.name, source="cluber",
        issued_on=D(2026, 1, 10), expires_on=D(2026, 10, 31), expiry_declared=True,
    )  # fmt: skip
    secretary = make_admin("secretaria.prova", "secretary")
    login_admin(page, live_server.url, secretary.login)
    page.goto(f"{live_server.url}{reverse('administration:licences')}")
    page.get_by_role("link", name="5 per confirmar").click()
    expect(page.get_by_role("heading", name="Llicències per confirmar")).to_be_visible()
    # ENC-028: a sota, el registre de la fitxa que encara no ha passat a llicències.
    records = page.locator("#registres-de-la-fitxa")
    expect(records.get_by_role("row", name="Font Prova")).to_be_visible()
    review("llicencies-per-confirmar")
    records.get_by_role("checkbox", name="Font Prova").check()
    records.get_by_role("button", name="Confirma els registres seleccionats").click()
    expect(page.get_by_text("Confirmada 1 llicència amb caducitat")).to_be_visible()
    # El que el soci ja ha declarat no és a la confirmació en bloc: es confirma a la fitxa.
    expect(records.get_by_role("checkbox")).to_have_count(0)
    row = records.get_by_role("row", name="Vila Prova")
    row.get_by_role("link", name="Confirma la llicència").click()
    expect(page.get_by_label("Data de caducitat")).to_have_value("2026-10-31")
    page.get_by_role("button", name="Desa").click()
    expect(page.get_by_role("heading", name="Noa Vila Prova")).to_be_visible()
    told.refresh_from_db()
    assert (told.expires_on, told.expiry_declared) == (D(2026, 10, 31), False)
    page.goto(f"{live_server.url}{reverse('administration:licences_unconfirmed')}")
    expect(page.locator("#registres-de-la-fitxa")).to_have_count(0)
    page.get_by_role("checkbox", name="Aficionat anual (inventat) de Eva Mas Prova").check()
    page.get_by_role("button", name="Confirma les llicències seleccionades").click()
    expect(page.get_by_text("Confirmada 1 llicència")).to_be_visible()
    row = page.get_by_role("row", name="Riu Prova")
    row.get_by_role("link", name="Confirma la llicència").click()
    expect(page.get_by_label("Caduca el")).to_have_value("2026-09-30")
    review("llicencia-confirma-caducitat")
    page.get_by_role("button", name="Confirma la caducitat").click()
    expect(page.get_by_text("Caducitat confirmada.", exact=True)).to_be_visible()
    declared.refresh_from_db()
    assert declared.expiry_confirmed


def test_member_declares_the_expiry_of_a_pending_licence(
    page, live_server, builder, member, review
):
    """T-M06-24 (RN-M06-26): el titular escriu la data a «La meva llicència»; queda pendent."""
    from .test_carnet_079 import login_personal

    annual = LicenceType.objects.create(
        name="Aficionat anual (inventat)", category="amateur", validity_rule="calendar_year"
    )
    pending = Licence.objects.create(
        person=member.person, licence_type=annual, validity_rule="calendar_year",
        status="active", origin="imported_m01", starts_on=D(2026, 1, 10), expiry_confirmed=False,
    )  # fmt: skip
    login_personal(page, live_server.url, builder.personal(member.person))
    page.goto(f"{live_server.url}{reverse('licences:mine')}")
    expect(page.get_by_text("Pendent de confirmar")).to_be_visible()
    expect(page.get_by_text("Si és la llicència de dalt, no la registris")).to_be_visible()
    review("la-meva-llicencia-per-confirmar")
    form = page.locator("form", has=page.get_by_role("button", name="Desa la data"))
    form.get_by_label("Caduca el").fill("2026-12-31")
    form.get_by_role("button", name="Desa la data").click()
    expect(page.get_by_text("Data desada. La secretaria la confirmarà.")).to_be_visible()
    pending.refresh_from_db()
    assert (pending.expires_on, pending.expiry_confirmed) == (D(2026, 12, 31), False)


def test_member_declares_the_expiry_of_a_card_record_in_the_same_place(
    page, live_server, builder, member, review
):
    """ENC-028: el registre de la fitxa es declara a «La meva llicència»; el perfil hi porta."""
    from .test_carnet_079 import login_personal

    record = LicenceRecord.objects.create(
        member=member, licence_type="Aficionat anual (inventat)", issued_on=D(2026, 1, 10),
        source="cluber",
    )  # fmt: skip
    login_personal(page, live_server.url, builder.personal(member.person))
    page.goto(f"{live_server.url}{reverse('members:profile')}")
    page.get_by_role("link", name="Declara la caducitat").click()
    section = page.get_by_role("region", name="Falta la data de caducitat")
    expect(section).to_be_visible()
    expect(page.get_by_text("Si és la llicència de dalt, no la registris")).to_be_visible()
    review("la-meva-llicencia-registre-sense-data")
    section.locator("input[type=date]").fill("2026-12-31")
    section.get_by_role("button", name="Declara la caducitat").click()
    expect(page.get_by_text("Queda pendent que la secretaria la confirmi.")).to_be_visible()
    expect(section).to_have_count(0)
    expect(page.get_by_text("Si és la llicència de dalt, no la registris")).to_have_count(0)
    record.refresh_from_db()
    assert (record.expires_on, record.expiry_declared) == (D(2026, 12, 31), True)


def test_visitor_requests_a_licence_as_a_guest(page, live_server, texts, review):
    """T-M06-07b (P-M06-C, passos 3 i 4): des de la pàgina pública, el formulari de convidat."""
    from apps.core.models import GuestLink, Setting
    from apps.licences.models import LicencePrice

    Setting.objects.filter(key="licences.non_members_enabled").update(initial_value=True)
    annual = LicenceType.objects.create(
        name="Aficionat anual (inventat)", category="amateur", validity_rule="calendar_year"
    )
    LicencePrice.objects.create(
        licence_type=annual, federation_cost_cents=9000, non_member_surcharge_cents=2000,
        valid_from=D(2020, 1, 1), note="Preu inventat", created_by=make_admin("tresorer.prova"),
    )  # fmt: skip
    page.goto(f"{live_server.url}{reverse('licences:public')}")
    page.get_by_role("link", name="Demana-la").click()
    expect(page.get_by_role("heading", name="Demana la llicència federativa")).to_be_visible()
    review("llicencia-demana-convidat")
    page.get_by_label("Tipus de llicència").select_option(label="Aficionat anual (inventat)")
    page.get_by_label("Nom", exact=True).fill("Mar")
    page.get_by_label("Cognoms").fill("Convidada Prova")
    page.get_by_label("Correu electrònic").fill("mar.convidada@example.org")
    page.get_by_label("Data de naixement").fill("1990-05-01")
    page.locator("input[name='accept_privacy']").check()
    page.get_by_role("button", name="Envia la sol·licitud").click()
    expect(page.get_by_text("Sol·licitud enviada")).to_be_visible()
    licence = Licence.objects.get(person__first_name="Mar")
    assert (licence.status, licence.price_cents) == ("requested", 11000)
    assert GuestLink.objects.filter(charge=licence.charge).exists()


def test_secretary_changes_the_reminder_days(page, live_server, transactional_db, review):
    """T-M06-20 (VC-41, CA-M06-26): a «Ajustos de llicències» la secretaria canvia els dies dels
    avisos (un 121 no es desa) i el filtre del llistat en segueix els trams; les opcions de no
    socis i d'un dia les veu, però no les pot canviar (LC9, l'administrador)."""
    secretary = make_admin("secretaria.ajustos", "secretary")
    login_admin(page, live_server.url, secretary.login)
    menu_entry(page, "Ajustos").click()
    page.get_by_role("link", name="Ajustos de llicències").click()
    expect(page.get_by_role("heading", name="Ajustos de llicències")).to_be_visible()
    label = "Dies dels avisos de venciment de la llicència"
    expect(page.get_by_role("cell", name=label)).to_be_visible()
    review("llicencies-ajustos")
    expect(page.get_by_role("link", name="Historial: Llicència d'un dia")).to_be_visible()
    expect(page.get_by_role("link", name="Canvia: Llicència d'un dia")).to_have_count(0)
    page.get_by_role("link", name=f"Canvia: {label}").click()
    page.get_by_label("Valor nou").fill("45, 15, 121")
    page.get_by_role("button", name="Desa el valor").click()
    expect(page.get_by_text("No s'ha desat res.")).to_be_visible()
    page.get_by_label("Valor nou").fill("45, 15, 3")
    page.get_by_label("Nota").fill("Prova inventada")
    page.get_by_role("button", name="Desa el valor").click()
    expect(page.get_by_text("Valor desat.")).to_be_visible()
    review("llicencies-ajustos-avisos")
    assert business_settings.get("licences.reminder_days") == [45, 15, 3]

    page.goto(f"{live_server.url}{reverse('administration:licences')}")
    expect(page.get_by_label("Caduca d'aquí a")).to_contain_text("45 dies o menys")
