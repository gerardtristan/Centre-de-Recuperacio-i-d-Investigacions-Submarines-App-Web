"""ENC-171 (b) al navegador: el quadrant de la setmana proposa qui dona les sessions que no té
ningú, diu per què en falta una i només desa amb «Confirma i avisa». Només dades inventades."""

import datetime

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities.models import CertificationLevel, DiverCertification
from apps.activities.tests.helpers import a_place, an_open_course
from apps.activities.tests.test_disponibilitat_enc171 import said
from apps.activities.tests.test_reassignar_enc165 import teacher, teachers

from .conftest import login_admin, make_admin
from .test_calendari_administracio_enc165 import lesson

pytestmark = [pytest.mark.e2e, pytest.mark.usefixtures("january_2027")]
MONDAY = datetime.date(2027, 6, 14)
SUNDAY = MONDAY + datetime.timedelta(days=6)


def test_the_week_roster(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    laia, oriol = teacher("Laia"), teacher("Oriol")
    teacher("Jordi")  # no ha dit res
    said(laia, until=SUNDAY), said(oriol, hours=(9, 12))
    pool = a_place(manager, prices=None)
    water = an_open_course(manager, title="Open Water", starts_on=MONDAY, ends_on=SUNDAY)
    first = lesson(water, "pool", MONDAY, (10, 11), pool)
    second = lesson(water, "theory", MONDAY, (18, 20), pool)
    third = lesson(water, "theory", MONDAY, (19, 21), pool)

    login_admin(page, live_server.url, manager.login)
    page.goto(f"{live_server.url}{reverse('administration:instructor_roster')}?data=2027-06-14")
    expect(page.get_by_role("heading", name="Falten instructors a 3 sessions")).to_be_visible()
    review("quadrant")
    page.get_by_role("link", name="Proposa").click()
    expect(page.get_by_role("heading", name="1 sessió per cobrir")).to_be_visible()
    expect(page.get_by_text("No han dit si poden:")).to_be_visible()
    review("quadrant-proposta")
    assert not teachers(first) | teachers(second) | teachers(third)
    expect(page.locator(".reten-sessio.es-proposada")).to_have_count(2)
    page.set_viewport_size({"width": 390, "height": 844})
    expect(page.locator(".reten-persona").first).to_be_in_viewport()  # la columna dels noms, fixa
    page.set_viewport_size({"width": 1280, "height": 900})
    page.get_by_role("button", name="Confirma i avisa").first.click()
    expect(page.get_by_text("Fet: s'han posat instructors a 2 sessions.")).to_be_visible()
    expect(page.get_by_role("heading", name="Falten instructors a 1 sessió")).to_be_visible()
    assert teachers(first) == {"Oriol"} and teachers(second) | teachers(third) == {"Laia"}


def test_the_roster_covers_only_who_is_missing(page, live_server, transactional_db, review):
    """ENC-182 (a): la sessió diu quants en calen, la fitxa quina titulació demana, i el quadrant
    en cobreix els que pot i diu quants en falten i per què."""
    manager = make_admin("cursos.prova", "courses_manager")
    jordi, laia, oriol = teacher("Jordi"), teacher("Laia"), teacher("Oriol")
    for person in (jordi, laia, oriol):
        said(person, until=SUNDAY)
    level = CertificationLevel.objects.create(name="Nivell inventat d'instructor", rank=50)
    for person in (jordi, laia):
        DiverCertification.objects.create(person=person, level=level, source="club_course")
    pool = a_place(manager, prices=None)
    water = an_open_course(manager, title="Open Water", starts_on=MONDAY, ends_on=SUNDAY)
    session = lesson(water, "sea", MONDAY, (10, 12), pool)
    session.instructors.set([jordi])

    login_admin(page, live_server.url, manager.login)
    entry = reverse("administration:catalogue_entry", args=[water.catalogue_entry_id])
    page.goto(f"{live_server.url}{entry}")
    page.locator("#id_instructor_level").select_option(label=level.name)
    review("fitxa-titulacio-instructor")
    page.get_by_role("button", name="Desa les dades").click()
    expect(page.get_by_text("Canvis desats.")).to_be_visible()

    page.goto(f"{live_server.url}{reverse('administration:activity_detail', args=[water.pk])}")
    page.locator("summary", has_text="Canvia la sessió").click()
    page.locator(f"#id_sessio-{session.pk}-instructors_needed").fill("3")
    page.get_by_role("button", name="Desa els canvis").click()
    expect(page.locator("td .estat-avis")).to_contain_text("Falten 2 instructors")
    page.locator("summary", has_text="Canvia la sessió").click()
    page.evaluate("window.scrollTo(0, 0)")  # la barra de pestanyes és enganxosa
    review("sessio-quants-calen")

    page.goto(f"{live_server.url}{reverse('administration:instructor_roster')}?data=2027-06-14")
    expect(page.get_by_text("Falten 2 instructors", exact=True)).to_be_visible()
    page.get_by_role("link", name="Proposa").click()
    expect(page.locator(".reten-sessio.es-proposada")).to_have_count(1)
    expect(page.locator(".reten-motiu")).to_contain_text("Falta 1 instructor")
    expect(page.locator(".reten-motiu")).to_contain_text("Oriol Prova. Cal «Nivell inventat")
    expect(page.get_by_text("Les persones inscrites, no.")).to_be_visible()
    review("quadrant-quants-falten")
    page.get_by_role("link", name="Afegeix-hi un instructor").click()  # i no el canvia per en Jordi
    expect(page.locator(f"#sessio-{session.pk}")).to_be_in_viewport()
    expect(page.locator(f"#id_sessio-{session.pk}-instructors_needed")).to_be_visible()
    page.go_back()
    page.get_by_role("button", name="Confirma i avisa").first.click()
    expect(page.get_by_text("Fet: s'han posat instructors a 1 sessió.")).to_be_visible()
    assert teachers(session) == {"Jordi", "Laia"}
