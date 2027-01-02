"""Pantalles del 03 al navegador (T-M03-19 i T-M03-22): el responsable de material mira els
informes i el tresorer canvia el cost i el preu d'ús d'un tipus. I treu una assignació
equivocada, amb motiu (ENC-116). Pantalles a 1280, 390 i 320 px. Només dades inventades."""

import datetime
import re

import pytest
from django.db.backends.postgresql.psycopg_any import DateRange
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.activities import cancellation
from apps.activities.models import Activity
from apps.activities.tests.helpers import a_personal_account, an_outing
from apps.activities.tests.test_attendance import a_session, enrolled
from apps.equipment import (
    assignments,
    handover,
    inventory,
    places,
    rental_charges,
    rentals,
    reviews,
)
from apps.equipment.models import (
    ActivityTypicalEquipment,
    CentreRate,
    DiveCentre,
    EquipmentAssignment,
    EquipmentNeed,
    EquipmentType,
    UsagePrice,
    UsageRate,
)
from conftest import PASSWORD

from .conftest import login_admin, make_admin, menu_entry
from .test_carnet_079 import login_personal

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("january_2027")]


def of(word, what, who):
    """El nom d'una casella de la graella (ENC-150): «Club … : Jaquet, Alumna Prova»."""
    return re.compile(rf"^\W*{word}\b.*: {what}, {who} Prova$")


def opens(page, word, what, who):
    """Obre la casella i en torna la finestra."""
    page.get_by_role("link", name=of(word, what, who)).click()
    window = page.get_by_role("dialog")
    expect(window).to_be_visible()
    return window


def test_the_keeper_reads_the_reports(page, live_server, transactional_db, review):
    keeper = make_admin("material.prova", "equipment_manager")
    regulator = EquipmentType.objects.get(name="Regulador")
    soon = timezone.localdate() + datetime.timedelta(days=10)
    inventory.create_item(equipment_type=regulator, by=keeper, next_review_on=soon)
    login_admin(page, live_server.url, keeper.login)

    page.goto(f"{live_server.url}{reverse('administration:equipment_reports')}")
    expect(page.get_by_role("heading", name="Informes de material")).to_be_visible()
    expect(
        page.get_by_role("table", name="Peces amb la revisió a prop o vençuda, per data")
    ).to_contain_text("MAT-0001")
    review("material-informes")


def test_the_treasurer_changes_the_usage_cost(page, live_server, transactional_db, review):
    treasurer = make_admin("tresorer.prova", "treasurer")
    login_admin(page, live_server.url, treasurer.login)

    page.goto(f"{live_server.url}{reverse('administration:equipment_types')}")
    expect(page.get_by_role("heading", name="Catàleg de material")).to_be_visible()
    page.get_by_label("Tipus de material").select_option(label="Jaquet")
    page.get_by_label("Cost per dia").fill("1,25")
    page.get_by_label("Preu per dia per a un soci").fill("3")
    page.get_by_label("Preu per dia per a un no soci").fill("4,50")
    page.get_by_label("Motiu del canvi").fill("Cost i preu revisats (inventats).")
    review("material-cost-us-formulari")
    page.get_by_role("button", name="Desa el canvi").click()
    expect(page.get_by_text("Canvi desat.")).to_be_visible()
    row = page.get_by_role("row").filter(has=page.get_by_role("rowheader", name="Jaquet"))
    expect(row).to_contain_text("4,50")
    review("material-cost-us")
    assert UsageRate.objects.get().cost_per_day_cents == 125
    assert UsagePrice.objects.get().member_price_cents == 300


def test_the_keeper_adds_edits_and_retires_a_piece(page, live_server, transactional_db, review):
    """ENC-006 (a): inventari, alta, canvi d'estat, baixa amb motiu i historial."""
    keeper = make_admin("material.prova", "equipment_manager")
    login_admin(page, live_server.url, keeper.login)

    page.goto(f"{live_server.url}{reverse('administration:equipment_inventory')}")
    expect(page.get_by_role("heading", name="Inventari de material")).to_be_visible()
    page.get_by_label("Tipus de material").select_option(label="Jaquet")
    page.get_by_label("Talla").fill("M")
    page.get_by_label("Cost de compra").fill("120,50")
    review("material-inventari-alta")
    page.get_by_role("button", name="Afegeix la peça").click()
    expect(page.get_by_text("Peça MAT-0001 afegida.")).to_be_visible()
    page.get_by_role("button", name="Posa-la en revisió").click()
    expect(page.get_by_text("Estat canviat.")).to_be_visible()
    review("material-peca")
    page.get_by_label("Cost de compra").fill("99")
    page.get_by_role("button", name="Desa les dades").click()
    history = page.get_by_role("table", name="Els canvis de la peça")
    expect(history.get_by_role("cell", name="120,50 €")).to_be_visible()  # ENC-045: no en cèntims
    page.get_by_label("Motiu de la baixa").fill("Cremallera trencada (inventat).")
    page.get_by_role("button", name="Dona de baixa").click()
    expect(page.get_by_text("Peça donada de baixa.")).to_be_visible()
    expect(page.get_by_role("table", name="Els canvis de la peça")).to_contain_text(
        "Cremallera trencada"
    )
    review("material-peca-baixa")

    page.goto(f"{live_server.url}{reverse('administration:equipment_inventory')}")
    expect(page.get_by_role("table", name="Peces del club")).to_contain_text("Donada de baixa")
    review("material-inventari")


def test_the_keeper_assigns_delivers_and_returns(page, live_server, transactional_db, review):
    """ENC-006 (b): assignar una peça del club a un participant, lliurar-la i retornar-la."""
    keeper = make_admin("material.prova", "equipment_manager")
    manager = make_admin("cursos.prova", "courses_manager")
    activity = an_outing(manager)
    enrolled(activity, "Alumna")
    jacket = EquipmentType.objects.get(name="Jaquet")
    inventory.create_item(equipment_type=jacket, by=keeper, size="M")
    login_admin(page, live_server.url, keeper.login)

    page.goto(f"{live_server.url}{reverse('administration:equipment_assignments')}")
    expect(page.get_by_role("heading", name="Material dels participants")).to_be_visible()
    page.get_by_role("link", name=f"Material de {activity.title}").click()
    page.get_by_label("Participant").select_option(label="Alumna Prova")
    page.get_by_label("Peça del club").select_option(label="MAT-0001 · Jaquet M")
    review("material-assigna-formulari")
    page.get_by_role("button", name="Assigna", exact=True).click()
    expect(page.get_by_text("Material assignat.")).to_be_visible()
    opens(page, "Club", "Jaquet", "Alumna").get_by_role("button", name="Lliura").click()  # ENC-150
    expect(page.get_by_text("Lliurat.")).to_be_visible()
    review("material-participants")
    window = opens(page, "Club", "Jaquet", "Alumna")
    review("material-casella")
    # A la finestra, el títol de sota no s'enganxa als botons de la targeta.
    card = window.locator("section.targeta").last.bounding_box()
    below = window.get_by_role("heading", name="Assigna'n una altra").bounding_box()
    assert below["y"] - card["y"] - card["height"] >= 12, (card, below)
    window.get_by_role("button", name="Retorna i posa-la en revisió").click()
    expect(page.get_by_text("Retornat.")).to_be_visible()
    expect(page.get_by_role("table", name="Material de cada participant")).to_contain_text(
        "Retornada"
    )


def test_the_keeper_records_a_review(page, live_server, transactional_db, review):
    """ENC-006 (c): les peces vençudes, programar una revisió, enviar-la i tancar-la."""
    keeper = make_admin("material.prova", "equipment_manager")
    regulator = EquipmentType.objects.get(name="Regulador")
    late = timezone.localdate() - datetime.timedelta(days=3)
    inventory.create_item(equipment_type=regulator, by=keeper, next_review_on=late)
    login_admin(page, live_server.url, keeper.login)

    page.goto(f"{live_server.url}{reverse('administration:equipment_reviews')}")
    expect(page.get_by_role("table", name="Peces amb la revisió a prop")).to_contain_text("Vençuda")
    page.get_by_label("Peça", exact=True).select_option(label="MAT-0001 · Regulador")
    page.get_by_label("Qui la fa").fill("Taller inventat")
    review("material-revisions")
    page.get_by_role("button", name="Programa la revisió").click()
    expect(page.get_by_text("Revisió programada.")).to_be_visible()
    page.get_by_role("button", name="Marca-la enviada").click()
    expect(page.get_by_text("Revisió marcada com a enviada.")).to_be_visible()
    page.get_by_label("Correcta", exact=True).check()
    page.get_by_label("Propera revisió").fill(
        (timezone.localdate() + datetime.timedelta(days=365)).isoformat()
    )
    review("material-revisio-tanca")
    page.get_by_role("button", name="Tanca la revisió").click()
    expect(page.get_by_text("Revisió tancada.")).to_be_visible()


def test_the_keeper_prints_the_rental_list(
    page, live_server, transactional_db, review, page_checks
):
    """ENC-006 (d): la llista de lloguer d'un centre, per imprimir, en CSV i marcada enviada."""
    keeper = make_admin("material.prova", "equipment_manager")
    manager = make_admin("cursos.prova", "courses_manager")
    activity = an_outing(manager)
    centre = DiveCentre.objects.create(name="Centre inventat")
    jacket = EquipmentType.objects.get(name="Jaquet")
    CentreRate.objects.create(
        centre=centre, label="Jaquet", equipment_type=jacket, cost_cents=1000,
        member_price_cents=1200, valid_from=activity.starts_on, created_by=keeper,
    )  # fmt: skip
    for name in ("Alumna", "Alumne"):
        assignments.assign_rented(enrolled(activity, name), jacket, centre, by=keeper)
    login_admin(page, live_server.url, keeper.login)

    url = reverse("administration:equipment_activity_assignments", args=[activity.pk])
    page.goto(f"{live_server.url}{url}")
    page.get_by_role("link", name="Llista de lloguer").click()
    page.get_by_role("button", name="Genera la llista: Centre inventat").click()
    expect(page.get_by_role("table", name="Material per llogar")).to_contain_text("Jaquet")
    expect(page.get_by_role("button", name="Imprimeix")).to_be_visible()
    review("material-llista-lloguer")
    page_checks.expect_download(reverse("administration:equipment_rental_list", args=[activity.pk]))
    with page.expect_download() as download:
        page.get_by_role("button", name="Descarrega el CSV").click()
    assert download.value.suggested_filename.endswith(".csv")
    rental = reverse("administration:equipment_rental_list", args=[activity.pk])
    page.goto(f"{live_server.url}{rental}")  # sense tornar a enviar «Genera»
    page.get_by_role("button", name="Marca-la enviada").click()
    expect(page.get_by_text("Llista marcada com a enviada.")).to_be_visible()

    # ENC-032 (CA-M03-22): el club cancel·la l'activitat i el centre ja tenia la llista.
    Activity.objects.filter(pk=activity.pk).update(status="open")
    activity.refresh_from_db()
    cancellation.cancel_activity(activity, by=manager, reason="Mala mar (inventat).")
    page.goto(f"{live_server.url}{reverse('administration:equipment_assignments')}")
    expect(page.get_by_role("row", name=activity.title)).to_contain_text("Avisa el centre")
    review("material-cancellada-llistat")
    page.get_by_role("link", name=f"Material de {activity.title}").click()
    page.get_by_role("link", name="Llista de lloguer").click()
    expect(page.get_by_text("Avisa el centre.")).to_be_visible()
    review("material-cancellada-avisa-centre")


def test_the_instructor_records_an_ad_hoc_rental(page, live_server, transactional_db, review):
    """ENC-032 (MT6b; CA-M03-20): l'instructor escriu el que ha cobrat el centre i veu el preu per
    al participant, mai el cost ni el marge."""
    keeper = make_admin("material.prova", "equipment_manager")
    manager = make_admin("cursos.prova", "courses_manager")
    teacher = make_admin("instructor.prova", "instructor")
    activity = an_outing(manager)
    a_session(manager, activity, activity.starts_on, teacher.person)
    enrolled(activity, "Alumna")
    centre = DiveCentre.objects.create(name="Centre inventat")
    jacket = EquipmentType.objects.get(name="Jaquet")
    CentreRate.objects.create(
        centre=centre, label="Jaquet", equipment_type=jacket, cost_cents=1000,
        member_price_cents=1200, valid_from=activity.starts_on, created_by=keeper,
    )  # fmt: skip
    login_admin(page, live_server.url, teacher.login)

    url = reverse("administration:equipment_activity_assignments", args=[activity.pk])
    page.goto(f"{live_server.url}{url}")
    page.get_by_label("Participant").select_option(label="Alumna Prova")
    page.get_by_label("Llogat").check()
    page.get_by_label("Tipus de material").select_option(label="Jaquet")
    page.get_by_label("Centre", exact=True).select_option(label="Centre inventat")
    page.get_by_label("Cost del centre").fill("11,50")
    review("material-lloguer-puntual-formulari")
    page.get_by_role("button", name="Assigna", exact=True).click()
    expect(page.get_by_text("Material assignat.")).to_be_visible()
    window = opens(page, "Centre", "Jaquet", "Alumna")
    expect(window).to_contain_text("preu per al participant: 12,00")
    expect(window).not_to_contain_text("11,50")
    review("material-lloguer-puntual")


def test_the_keeper_filters_what_is_late(page, live_server, transactional_db, review):
    """ENC-029: les revisions vençudes i les activitats amb material no retornat a temps."""
    keeper = make_admin("material.prova", "equipment_manager")
    manager = make_admin("cursos.prova", "courses_manager")
    kind = EquipmentType.objects.get(name="Regulador")
    today = timezone.localdate()
    late, soon, lent = (
        inventory.create_item(
            equipment_type=kind, by=keeper, next_review_on=today + datetime.timedelta(days=days)
        )
        for days in (-3, 10, 900)
    )
    back, out = an_outing(manager), an_outing(manager, starts_on=datetime.date(2027, 6, 20),
                                              ends_on=datetime.date(2027, 6, 20))  # fmt: skip
    row = assignments.assign_club(enrolled(back, "Alumna"), lent, by=keeper)
    handover.deliver(row, by=keeper)
    ended = today - datetime.timedelta(days=30)
    EquipmentAssignment.objects.update(period=DateRange(ended, ended, "[]"))
    Activity.objects.filter(pk=back.pk).update(starts_on=ended, ends_on=ended, status="done")
    Activity.objects.filter(pk=out.pk).update(title="Sortida que encara no s'ha fet")
    login_admin(page, live_server.url, keeper.login)

    page.goto(f"{live_server.url}{reverse('administration:equipment_reviews')}")
    due = page.get_by_role("table", name="Peces amb la revisió a prop o vençuda, per data")
    expect(due).to_contain_text(soon.code)
    page.get_by_label("Peces que vencen").select_option(label="Només les vençudes")
    page.get_by_role("button", name="Filtra").click()
    expect(due).to_contain_text(late.code)
    expect(due).not_to_contain_text(soon.code)
    review("material-revisions-vencudes")

    page.goto(f"{live_server.url}{reverse('administration:equipment_assignments')}")
    expect(page.get_by_text("Sortida que encara no s'ha fet", exact=True)).to_be_visible()
    page.get_by_role("link", name="Material no retornat a temps").click()
    expect(page.get_by_role("link", name=f"Material de {back.title}")).to_be_visible()
    expect(page.get_by_text("Sortida que encara no s'ha fet", exact=True)).to_have_count(0)
    review("material-no-retornat")


def test_a_cancelled_activity_keeps_its_material_to_return(
    page, live_server, transactional_db, review
):
    """ENC-032 (c): sense cap llista de lloguer enviada, el material lliurat ha de tornar."""
    keeper = make_admin("material.prova", "equipment_manager")
    manager = make_admin("cursos.prova", "courses_manager")
    activity = an_outing(manager)
    regulator = EquipmentType.objects.get(name="Regulador")
    soon = activity.starts_on + datetime.timedelta(days=200)
    item = inventory.create_item(equipment_type=regulator, by=keeper, next_review_on=soon)
    row = assignments.assign_club(enrolled(activity, "Alumna"), item, by=keeper)
    handover.deliver(row, by=keeper)
    Activity.objects.filter(pk=activity.pk).update(status="open")
    activity.refresh_from_db()
    cancellation.cancel_activity(activity, by=manager, reason="Mala mar (inventat).")
    login_admin(page, live_server.url, keeper.login)

    page.goto(f"{live_server.url}{reverse('administration:equipment_assignments')}")
    expect(page.get_by_role("row", name=activity.title)).not_to_contain_text("Avisa el centre")
    page.get_by_role("link", name=f"Material de {activity.title}").click()
    expect(page.get_by_role("row", name="Alumna")).to_contain_text("inscripció:")
    review("material-cancellada-per-retornar")
    window = opens(page, "Club", "Regulador", "Alumna")
    window.get_by_role("button", name="Retorna", exact=True).click()
    expect(page.get_by_text("Retornat.")).to_be_visible()


def test_enc_086_a_retired_piece_is_marked_and_not_delivered(
    page, live_server, transactional_db, review
):
    """CA-M03-12: la peça que no supera la revisió surt marcada a les assignacions futures."""
    keeper = make_admin("material.prova", "equipment_manager")
    activity = an_outing(make_admin("cursos.prova", "courses_manager"))
    kind = EquipmentType.objects.get(name="Regulador")
    soon = activity.starts_on + datetime.timedelta(days=200)
    bad, good = (
        inventory.create_item(equipment_type=kind, by=keeper, next_review_on=soon) for _ in "ab"
    )
    assignments.assign_club(enrolled(activity, "Alumna"), bad, by=keeper)
    assignments.assign_club(enrolled(activity, "Benet"), good, by=keeper)
    failed = reviews.schedule_review(bad, kind="regulator_service", due_on=soon, by=keeper)
    reviews.close_review(failed, done_on=timezone.localdate(), result="failed", by=keeper)
    login_admin(page, live_server.url, keeper.login)

    page.goto(f"{live_server.url}{reverse('administration:equipment_assignments')}")
    expect(page.get_by_text("Material que no es pot lliurar")).to_be_visible()
    review("material-peca-de-baixa-llista")
    page.get_by_role("link", name=f"Material de {activity.title}").click()
    marked = page.get_by_role("row", name="Alumna")
    expect(marked).to_contain_text("Peça donada de baixa")
    window = opens(page, "Club", "Regulador", "Alumna")
    expect(window.get_by_role("link", name="Treu-la")).to_be_visible()
    expect(window.get_by_role("button", name="Lliura")).to_have_count(0)
    window.get_by_role("link", name="Torna al material").click()
    window = opens(page, "Club", "Regulador", "Benet")
    expect(window.get_by_role("button", name="Lliura")).to_be_visible()
    window.get_by_role("link", name="Torna al material").click()
    review("material-peca-de-baixa")


def test_enc_095_moving_the_dates_says_which_pieces_to_assign_again(
    page, live_server, transactional_db, review
):
    """RN-M03-02: la peça que els dies nous és en una altra activitat surt marcada. ENC-105: també
    diu quants lloguers cal revisar, i a l'inventari la peça lliurada és «En ús»."""
    manager = make_admin("cursos.prova", "courses_manager")
    kind = EquipmentType.objects.get(name="Regulador")
    there, activity = an_outing(manager), an_outing(manager)
    late = there.starts_on + datetime.timedelta(days=30)
    Activity.objects.filter(pk=there.pk).update(starts_on=late, ends_on=late)
    there.refresh_from_db()
    busy, free, lent = (
        inventory.create_item(
            equipment_type=kind, by=manager, next_review_on=late + datetime.timedelta(days=200)
        )
        for _ in "abc"
    )
    assignments.assign_club(enrolled(there, "Primera"), busy, by=manager)
    assignments.assign_club(enrolled(there, "Segona"), lent, by=manager)
    handover.deliver(
        assignments.assign_club(enrolled(activity, "Carla"), lent, by=manager), by=manager
    )
    assignments.assign_club(enrolled(activity, "Alumna"), busy, by=manager)
    assignments.assign_club(enrolled(activity, "Benet"), free, by=manager)
    centre = DiveCentre.objects.create(name="Centre inventat de la costa")
    CentreRate.objects.create(
        centre=centre, label="Regulador", equipment_type=kind, cost_cents=1000,
        member_price_cents=1200, valid_from=activity.starts_on, created_by=manager,
    )  # fmt: skip
    assignments.assign_rented(enrolled(activity, "Dora"), kind, centre, by=manager)
    login_admin(page, live_server.url, manager.login)

    page.goto(f"{live_server.url}{reverse('administration:activity_edit', args=[activity.pk])}")
    page.get_by_label("Data d'inici").fill(late.isoformat())
    page.get_by_label("Data de final").fill(late.isoformat())
    page.get_by_role("button", name="Desa").first.click()
    expect(page.get_by_text("Canvis desats.")).to_be_visible()
    expect(page.get_by_text("Cal tornar a assignar 1 peça del club")).to_be_visible()
    expect(page.get_by_text("Hi ha 1 peça ja lliurada")).to_be_visible()
    expect(page.get_by_text("Cal revisar 1 lloguer amb el centre")).to_be_visible()
    review("material-canvi-de-dates-avis")

    page.goto(
        live_server.url
        + reverse("administration:equipment_activity_assignments", args=[activity.pk])
    )
    marked = page.get_by_role("row", name="Alumna")
    expect(marked).to_contain_text("La peça és en una altra activitat aquells dies")
    window = opens(page, "Club", "Regulador", "Alumna")
    expect(window.get_by_role("link", name="Treu-la")).to_be_visible()
    expect(window.get_by_role("button", name="Lliura")).to_have_count(0)
    window.get_by_role("link", name="Torna al material").click()
    window = opens(page, "Club", "Regulador", "Benet")
    expect(window.get_by_role("button", name="Lliura")).to_be_visible()
    window.get_by_role("link", name="Torna al material").click()
    review("material-canvi-de-dates-marca")

    page.goto(live_server.url + reverse("administration:equipment_inventory"))
    expect(page.get_by_role("row", name=lent.code)).to_contain_text("En ús")
    expect(page.get_by_role("row", name=free.code)).to_contain_text("Disponible")
    review("material-inventari-en-us")


def test_enc_116_the_keeper_takes_out_a_wrong_assignment(
    page, live_server, transactional_db, review
):
    """MAN-67: «Treu-la», amb motiu, i la peça torna a ser lliure. D'un lloguer, la pantalla diu que
    cal avisar el centre, que ja té la llista."""
    keeper = make_admin("material.prova", "equipment_manager")
    activity = an_outing(make_admin("cursos.prova", "courses_manager"))
    jacket = EquipmentType.objects.get(name="Jaquet")
    item = inventory.create_item(equipment_type=jacket, by=keeper, size="M")
    assignments.assign_club(enrolled(activity, "Alumna"), item, by=keeper)
    centre = DiveCentre.objects.create(name="Centre inventat")
    CentreRate.objects.create(
        centre=centre, label="Jaquet", equipment_type=jacket, cost_cents=1000,
        member_price_cents=1200, valid_from=activity.starts_on, created_by=keeper,
    )  # fmt: skip
    assignments.assign_rented(enrolled(activity, "Benet"), jacket, centre, by=keeper)
    rentals.mark_sent(rentals.generate(activity, centre, by=keeper).rental_list, by=keeper)
    login_admin(page, live_server.url, keeper.login)

    page.goto(f"{live_server.url}{reverse('administration:equipment_assignments')}")
    page.get_by_role("link", name=f"Material de {activity.title}").click()
    review("material-treu-boto")
    opens(page, "Club", "Jaquet", "Alumna").get_by_role("link", name="Treu-la").click()
    expect(page.get_by_role("heading", name="Treu el material assignat")).to_be_visible()
    entry = menu_entry(page, "Material dels participants")
    expect(entry).to_have_attribute("aria-current", "page")
    page.get_by_role("button", name="Treu-la").click()  # sense motiu
    expect(page.get_by_role("alert")).to_contain_text("Cal el motiu per treure-la.")
    review("material-treu-sense-motiu")
    page.get_by_label("Motiu").fill("Era per a una altra persona (inventat).")
    page.get_by_role("button", name="Treu-la").click()
    expect(page.get_by_text("Assignació treta.")).to_be_visible()
    expect(page.get_by_role("row", name="Alumna")).not_to_contain_text("Club")
    expect(page.get_by_label("Peça del club")).to_contain_text(item.code)  # torna a ser lliure
    review("material-treta")

    opens(page, "Centre", "Jaquet", "Benet").get_by_role("link", name="Treu-la").click()
    expect(page.get_by_text("Centre inventat ja té la llista de lloguer")).to_be_visible()
    review("material-treu-lloguer")
    page.get_by_label("Motiu").fill("Porta el seu (inventat).")
    page.get_by_role("button", name="Treu-la").click()
    # Ni la llista de l'activitat ni ningú no demanen res més.
    expect(page.get_by_text("Aquesta activitat no demana cap material.")).to_be_visible()

    # MAN-86 (decisió 137): l'avís es queda fins que el centre té una llista nova.
    page.goto(f"{live_server.url}{reverse('administration:equipment_assignments')}")
    expect(page.get_by_role("row", name=activity.title)).to_contain_text("Avisa el centre")
    review("material-treu-lloguer-llistat")
    page.get_by_role("link", name=f"Material de {activity.title}").click()
    page.get_by_role("link", name="Llista de lloguer").click()
    expect(page.get_by_text("S'ha tret material que aquest centre ja té")).to_be_visible()
    review("material-treu-lloguer-avisa")
    page.get_by_role("button", name="Genera la llista: Centre inventat").click()
    expect(page.get_by_text("Aquest centre no té cap lloguer")).to_be_visible()
    page.get_by_role("button", name="Marca-la enviada").click()
    expect(page.get_by_text("Llista marcada com a enviada.")).to_be_visible()
    expect(page.get_by_text("Avisa el centre.")).to_have_count(0)


def test_enc_150_the_grid_says_where_each_thing_comes_from(
    page, live_server, transactional_db, review
):
    """La pestanya «Material»: la graella, la casella a la finestra comuna i, a 390 px, una targeta
    per participant."""
    keeper = make_admin("material.prova", "equipment_manager", "courses_manager")
    activity = an_outing(keeper)
    kinds = {
        name: EquipmentType.objects.get(name=name)
        for name in ("Neoprè", "Jaquet", "Regulador", "Ampolla", "Aletes", "Màscara")
    }
    for kind in kinds.values():
        ActivityTypicalEquipment.objects.create(
            activity=activity, equipment_type=kind, quantity_per_participant=1
        )
    centre = DiveCentre.objects.create(name="Centre inventat de la costa")
    CentreRate.objects.create(
        centre=centre, label="Jaquet", equipment_type=kinds["Jaquet"], cost_cents=1000,
        member_price_cents=1200, valid_from=activity.starts_on, created_by=keeper,
    )  # fmt: skip
    soon = activity.starts_on + datetime.timedelta(days=200)
    suit = inventory.create_item(equipment_type=kinds["Neoprè"], by=keeper, size="M")
    regulator = inventory.create_item(
        equipment_type=kinds["Regulador"], by=keeper, next_review_on=soon
    )
    asks, brings, _silent = (enrolled(activity, name) for name in ("Alumna", "Benet", "Carla"))
    for name, kind in kinds.items():
        says = {"size": "M"} if kind.sizing == "size" else {}
        says |= {"litres": 12} if kind.sizing == "litres" else {}
        EquipmentNeed.objects.create(
            enrolment=asks, equipment_type=kind, brings_own=name == "Màscara", **says
        )
        EquipmentNeed.objects.create(enrolment=brings, equipment_type=kind, brings_own=True)
    assignments.assign_rented(asks, kinds["Jaquet"], centre, by=keeper)
    row = assignments.assign_club(asks, regulator, by=keeper)
    reviews.schedule_review(regulator, kind="regulator_service", due_on=soon, by=keeper)
    inventory.change_status(regulator, "in_review", by=keeper)
    login_admin(page, live_server.url, keeper.login)

    page.goto(f"{live_server.url}{reverse('administration:activity_detail', args=[activity.pk])}")
    tabs = page.get_by_role("navigation", name="Apartats de l’activitat")
    tabs.get_by_role("link", name="Material").click()
    expect(tabs.locator("[aria-current=page]")).to_have_text("Material")
    line = page.get_by_role("row", name="Alumna")
    expect(line).to_contain_text("No es pot lliurar")
    expect(page.get_by_role("row", name="Carla")).to_contain_text("Sense resposta")
    review("material-graella")
    for width in (320, 390, 1280):
        page.set_viewport_size({"width": width, "height": 900})
        wide = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        assert wide <= 0, width

    window = opens(page, "Per assignar", "Neoprè", "Alumna")
    expect(window.get_by_role("heading", name="Neoprè · Alumna Prova")).to_be_visible()
    window.get_by_label("Peça del club").select_option(label=f"{suit.code} · Neoprè M")
    review("material-graella-casella")
    window.get_by_role("button", name="Assigna", exact=True).click()
    expect(page.get_by_text("Material assignat.")).to_be_visible()
    page.get_by_role("button", name=of("Lliura", "Neoprè", "Alumna")).click()  # a la graella
    expect(page.get_by_text("Lliurat.")).to_be_visible()
    assert EquipmentAssignment.objects.get(item=suit).status == "delivered"
    row.refresh_from_db()
    assert row.status == "planned"


def test_enc_150_b_what_is_missing_is_assigned_at_once(page, live_server, transactional_db, review):
    """Les accions en bloc diuen abans què faran i a quants; després, la graella ho ensenya."""
    keeper = make_admin("material.prova", "equipment_manager", "courses_manager")
    activity = an_outing(keeper)
    jacket = EquipmentType.objects.get(name="Jaquet")
    centre = DiveCentre.objects.create(name="Centre inventat")
    CentreRate.objects.create(
        centre=centre, label="Jaquet", equipment_type=jacket, cost_cents=1000,
        member_price_cents=1200, valid_from=activity.starts_on, created_by=keeper,
    )  # fmt: skip
    places.set_usual_centre(activity.place, centre, by=keeper)
    inventory.create_item(equipment_type=jacket, by=keeper, size="M")
    for name in ("Alumna", "Benet", "Carla"):
        EquipmentNeed.objects.create(
            enrolment=enrolled(activity, name), equipment_type=jacket, brings_own=False, size="M"
        )
    login_admin(page, live_server.url, keeper.login)

    url = reverse("administration:equipment_activity_assignments", args=[activity.pk])
    page.goto(f"{live_server.url}{url}")
    review("material-bloc-graella")
    page.get_by_role("link", name="Assigna peces del club per talla").click()
    window = page.get_by_role("dialog")
    expect(window).to_contain_text("a 1 participant")
    expect(window).to_contain_text("2 es queden per assignar")
    review("material-bloc-club")
    window.get_by_role("button", name="Assigna les peces").click()
    expect(page.get_by_text("S'ha assignat 1 cosa.")).to_be_visible()
    page.get_by_role("link", name="Els que falten, del centre de l'activitat").click()
    expect(window).to_contain_text("a 2 participants")
    review("material-bloc-centre")
    window.get_by_role("button", name="Lloga'ls al centre").click()
    expect(page.get_by_text("S'han assignat 2 coses.")).to_be_visible()
    expect(page.get_by_role("link", name=of("Club", "Jaquet", "Alumna"))).to_be_visible()
    expect(page.get_by_role("link", name=of("Centre", "Jaquet", "Carla"))).to_be_visible()
    expect(page.get_by_role("link", name="Assigna peces del club")).to_have_count(0)
    review("material-bloc-fet")


def test_enc_151_a_club_piece_says_what_it_charges(
    page, live_server, transactional_db, review, monkeypatch
):
    """Amb els càrrecs encesos (només aquí): la confirmació diu els càrrecs, abans de crear-los."""
    monkeypatch.setattr(rental_charges, "enabled", lambda: True)
    keeper = make_admin("material.prova", "equipment_manager", "courses_manager")
    activity = an_outing(keeper)
    jacket = EquipmentType.objects.get(name="Jaquet")
    UsagePrice.objects.create(
        equipment_type=jacket, member_price_cents=500, non_member_price_cents=700,
        valid_from=activity.starts_on,
    )  # fmt: skip
    for name in ("Alumna", "Benet"):
        inventory.create_item(equipment_type=jacket, by=keeper, size="M")
        EquipmentNeed.objects.create(
            enrolment=enrolled(activity, name), equipment_type=jacket, brings_own=False, size="M"
        )
    spare = inventory.create_item(equipment_type=jacket, by=keeper, size="L")
    login_admin(page, live_server.url, keeper.login)

    url = reverse("administration:equipment_activity_assignments", args=[activity.pk])
    page.goto(f"{live_server.url}{url}")
    page.get_by_role("link", name="Assigna peces del club per talla").click()
    window = page.get_by_role("dialog")
    expect(window).to_contain_text("Es crearan 2 càrrecs")
    expect(window.get_by_role("cell", name="€")).to_have_count(2)
    review("material-carrecs-club")
    window.get_by_role("button", name="Assigna les peces").click()
    expect(page.get_by_text("S'han assignat 2 coses.")).to_be_visible()
    page.get_by_role("link", name=of("Club", "Jaquet", "Alumna")).click()
    expect(window).to_contain_text("preu per al participant:")
    review("material-carrec-casella")
    # Una sola cosa: el càrrec també es diu abans.
    window.get_by_label("Peça del club").select_option(label=f"{spare.code} · Jaquet L")
    window.get_by_role("button", name="Assigna", exact=True).click()
    expect(page.get_by_role("alert")).to_contain_text("Encara no s'ha assignat")
    review("material-carrec-abans")
    page.get_by_role("button", name="Assigna i crea el càrrec").click()
    expect(page.get_by_text("Material assignat.")).to_be_visible()


def test_enc_150_who_no_longer_wants_it_is_not_given_another(
    page, live_server, transactional_db, review
):
    """Amb dues unitats per persona: la segona es treu amb «Ja no el vol», sense escriure cap
    motiu, i l'acció en bloc següent no la torna a assignar."""
    keeper = make_admin("material.prova", "equipment_manager", "courses_manager")
    activity = an_outing(keeper)
    jacket = EquipmentType.objects.get(name="Jaquet")
    ActivityTypicalEquipment.objects.create(
        activity=activity, equipment_type=jacket, quantity_per_participant=2
    )
    for _piece in range(3):
        inventory.create_item(equipment_type=jacket, by=keeper, size="M")
    student = enrolled(activity, "Alumna")
    EquipmentNeed.objects.create(
        enrolment=student, equipment_type=jacket, brings_own=False, size="M"
    )
    login_admin(page, live_server.url, keeper.login)

    url = reverse("administration:equipment_activity_assignments", args=[activity.pk])
    page.goto(f"{live_server.url}{url}")
    expect(page.get_by_role("row", name="Alumna")).to_contain_text("0 de 2")
    page.get_by_role("link", name="Assigna peces del club per talla").click()
    window = page.get_by_role("dialog")
    expect(window).to_contain_text("S'assignaran 2 coses a 1 participant")
    window.get_by_role("button", name="Assigna les peces").click()
    expect(page.get_by_text("S'han assignat 2 coses.")).to_be_visible()

    window = opens(page, "Club", "Jaquet", "Alumna")
    window.get_by_role("link", name="Treu-la").first.click()
    page.get_by_label("Ja no el vol").check()
    review("material-ja-no-el-vol")
    page.get_by_role("button", name="Treu-la").click()
    expect(page.get_by_text("Assignació treta.")).to_be_visible()
    expect(page.get_by_role("row", name="Alumna")).to_contain_text("1 de 2")
    page.get_by_role("link", name="Assigna peces del club per talla").click()
    window = page.get_by_role("dialog")
    expect(window).to_contain_text("Ara no hi ha res que es pugui assignar així.")
    expect(window).to_contain_text("ja no el volia")
    review("material-ja-no-el-vol-bloc")
    assert EquipmentAssignment.objects.filter(status="planned").count() == 1


def test_enc_150_c_the_participant_and_then_the_keeper_change_it(
    page, live_server, transactional_db, review
):
    """Criteri 3: el participant canvia el que va demanar des de «Les meves activitats»; el que ja
    té assignat, només qui porta el material, i la peça es queda on era."""
    keeper = make_admin("material.prova", "equipment_manager", "courses_manager")
    activity = an_outing(keeper)
    kinds = {
        name: EquipmentType.objects.get(name=name) for name in ("Jaquet", "Ploms", "Llanterna")
    }
    for name, kind in kinds.items():
        ActivityTypicalEquipment.objects.create(
            activity=activity, equipment_type=kind, quantity_per_participant=1,
            is_required=name != "Llanterna",
        )  # fmt: skip
    student = enrolled(activity, "Alumna")
    for name, says in (("Jaquet", {"size": "M"}), ("Ploms", {})):
        EquipmentNeed.objects.create(
            enrolment=student, equipment_type=kinds[name], brings_own=name == "Ploms", **says
        )
    account = a_personal_account(student.person)
    account.set_password(PASSWORD)
    account.save()
    login_personal(page, live_server.url, account)

    page.goto(f"{live_server.url}{reverse('activities:mine')}")
    review("material-canvi-les-meves")
    page.get_by_role("link", name="Canvia el material").click()
    group = page.get_by_role("group", name="Jaquet")
    expect(group.get_by_role("radio", name="El necessito")).to_be_checked()
    page.get_by_label("Talla: Jaquet").fill("")
    page.get_by_role("button", name="Desa els canvis").click()
    expect(page.get_by_text("Escriu la talla.")).to_be_visible()
    review("material-canvi-error")
    page.get_by_label("Talla: Jaquet").fill("L")
    page.get_by_label("Llanterna").check()
    review("material-canvi")
    page.get_by_role("button", name="Desa els canvis").click()
    expect(page.get_by_text("El material que demanes queda desat.")).to_be_visible()
    expect(page.get_by_text("el necessites, talla L")).to_be_visible()

    item = inventory.create_item(equipment_type=kinds["Jaquet"], by=keeper, size="L")
    assignments.assign_club(student, item, by=keeper)
    page.get_by_role("link", name="Canvia el material").click()
    expect(page.get_by_text("Ja tens material assignat")).to_be_visible()
    review("material-canvi-assignat")

    page.context.clear_cookies()
    login_admin(page, live_server.url, keeper.login)
    url = reverse("administration:equipment_activity_assignments", args=[activity.pk])
    page.goto(f"{live_server.url}{url}")
    window = opens(page, "Club", "Jaquet", "Alumna")
    window.get_by_text("Canvia el que va demanar").click()
    window.get_by_label("Porta el seu").check()
    window.get_by_label("Talla").fill("")
    review("material-canvi-casella")
    window.get_by_role("button", name="Desa el que demana").click()
    expect(page.get_by_text("no s'ha tret ni s'ha tocat cap càrrec")).to_be_visible()
    row = page.get_by_role("row", name="Alumna")
    expect(row).to_contain_text(item.code)
    expect(row).to_contain_text("porta el seu")
    review("material-canvi-graella")


def test_enc_180_c_someone_says_that_what_is_missing_is_not_needed(
    page, live_server, transactional_db, review
):
    """P-1358: amb una unitat de dues, l'activitat no es pot tancar fins que algú ho resol."""
    keeper = make_admin("material.prova", "courses_manager", "equipment_manager")
    activity, jacket = an_outing(keeper), EquipmentType.objects.get(name="Jaquet")
    student = enrolled(activity, "Alumna")
    ActivityTypicalEquipment.objects.create(
        activity=activity, equipment_type=jacket, quantity_per_participant=2
    )
    EquipmentNeed.objects.create(
        enrolment=student, equipment_type=jacket, brings_own=False, size="M"
    )
    item = inventory.create_item(equipment_type=jacket, by=keeper, size="M")
    assignments.assign_club(student, item, by=keeper)
    login_admin(page, live_server.url, keeper.login)
    url = reverse("administration:equipment_activity_assignments", args=[activity.pk])
    page.goto(f"{live_server.url}{url}")

    window = opens(page, "Per assignar", "Jaquet", "Alumna")
    expect(window.get_by_text("En té 1 de 2.")).to_be_visible()
    review("material-unitats-casella")
    window.get_by_role("button", name="No li cal res més").click()
    expect(page.get_by_text("Marcat: no li cal res més.")).to_be_visible()
    expect(page.get_by_role("row", name="Alumna")).to_contain_text("No li cal res més")
    review("material-unitats-graella")
    window = opens(page, "Club", "Jaquet", "Alumna")
    review("material-unitats-desfes")
    window.get_by_role("button", name="Torna-ho a comptar").click()
    expect(page.get_by_text("Torna a comptar tot el que demana.")).to_be_visible()
