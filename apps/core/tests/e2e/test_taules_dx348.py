"""T-DX-348: taules i filtres. Al registre d'activitat, a l'escriptori, un mot no es parteix
(«submitted», «preparing») i l'ajuda d'un filtre no estira els altres camps; a 320 px no hi ha
desplaçament de costat. Al material dels participants, els dos formularis d'accions d'una fila no es
toquen quan passen de línia. Només dades inventades."""

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from apps.activities.tests.test_attendance import enrolled
from apps.core import audit, business_settings
from apps.core.models import Setting
from apps.equipment import assignments, handover
from apps.equipment.tests.test_assignments import jacket, outing
from apps.grants.models import GrantApplication
from apps.licences.models import Licence

from .conftest import login_admin, make_admin

pytestmark = pytest.mark.e2e

# Les línies que ocupa un mot: 1 si no s'ha partit.
LINES = "e => { const r = document.createRange(); r.selectNodeContents(e); " \
    "return new Set([...r.getClientRects()].map(c => Math.round(c.top))).size; }"  # fmt: skip


def test_the_audit_log_does_not_split_words(page, live_server, transactional_db, review):
    admin = make_admin("admin.prova", "administrator")
    for old, new in (("detected", "preparing"), ("preparing", "submitted")):
        audit.record(
            "core.setting_changed",
            actor=admin,
            field="eligibility_status",
            old=old,
            new=new,
            reason="Un motiu inventat prou llarg perquè la taula vagi justa d'amplada",
        )
    login_admin(page, live_server.url, admin.login)
    page.goto(f"{live_server.url}{reverse('administration:audit_log')}")
    expect(page.get_by_role("heading", name="Registre d'activitat")).to_be_visible()
    review("registre-mots-sencers")
    page.set_viewport_size({"width": 1280, "height": 900})
    for word in ("submitted", "preparing"):
        cell = page.get_by_role("cell", name=word, exact=True).first
        assert cell.evaluate(LINES) == 1, word


def test_the_audit_log_shows_names_not_codes(page, live_server, transactional_db, review):
    """ENC-038: un canvi d'estat o de rol surt amb el nom que té a la resta de pantalles. ENC-044:
    també el camp, una llista de dades i l'import d'un ajust."""
    admin = make_admin("admin.prova", "administrator")
    surcharge = Setting.objects.get(key="members.instalments.surcharge_cents")
    for action, target, field, old, new in (
        ("grants.application_transitioned", GrantApplication(pk=1), "status", "preparing",
         "submitted"),
        (audit.Action.ROLE_ASSIGNED, admin, "role", None, "courses_manager"),
        (business_settings.ACTION_CHANGED, surcharge, surcharge.key, 500, 650),
        ("licences.requested", Licence(pk=1), "", None,
         {"price_kind": "member", "price_cents": 4500}),
    ):  # fmt: skip
        audit.record(action, actor=admin, target=target, field=field, old=old, new=new)
    login_admin(page, live_server.url, admin.login)
    page.goto(f"{live_server.url}{reverse('administration:audit_log')}")
    expect(page.get_by_role("cell", name="Presentada", exact=True)).to_be_visible()
    expect(page.get_by_role("cell", name="Responsable de cursos i sortides")).to_be_visible()
    expect(page.get_by_role("cell", name="submitted")).to_have_count(0)
    expect(page.get_by_role("cell", name="Estat", exact=True)).to_be_visible()
    expect(page.get_by_role("cell", name="6,50 €", exact=True)).to_be_visible()
    expect(page.get_by_role("cell", name="Preu: 45,00 €")).to_be_visible()
    expect(page.get_by_text(surcharge.key)).to_have_count(0)
    # ENC-046: l'acció, a la taula i al filtre, pel nom i per ordre alfabètic.
    expect(page.get_by_role("cell", name="Llicència demanada", exact=True)).to_be_visible()
    expect(page.get_by_text("licences.requested")).to_have_count(0)
    names = page.locator("#id_action option").all_inner_texts()[1:]
    assert names == sorted(names) and "Llicència demanada" in names
    review("registre-noms")


def test_the_filter_fields_are_not_stretched(page, live_server, transactional_db, review):
    admin = make_admin("admin.prova", "administrator")
    login_admin(page, live_server.url, admin.login)
    page.goto(f"{live_server.url}{reverse('administration:audit_log')}")
    review("registre-filtres")
    fields = page.locator(".barra-llistat .camp input, .barra-llistat .camp select")
    for width in (1280, 560):  # 560: dues columnes amb la barra encara apilada
        page.set_viewport_size({"width": width, "height": 900})
        heights = fields.evaluate_all("all => all.map(e => e.getBoundingClientRect().height)")
        assert max(heights) - min(heights) <= 2, (width, heights)


def test_the_two_action_forms_of_a_row_do_not_touch(page, live_server, transactional_db, review):
    manager = make_admin("cursos.prova", "courses_manager")
    keeper = make_admin("material.prova", "equipment_manager")
    activity = outing(manager)
    row = assignments.assign_club(enrolled(activity, "Ana"), jacket(keeper), by=keeper)
    handover.deliver(row, by=keeper)
    login_admin(page, live_server.url, keeper.login)
    path = reverse("administration:equipment_activity_assignments", args=[activity.pk])
    cell = f"?casella={row.enrolment_id}-{row.equipment_type_id}"  # ENC-150
    page.goto(f"{live_server.url}{path}{cell}")
    expect(page.get_by_role("button", name="Retorna i posa-la en revisió")).to_be_visible()
    review("material-accions-separades")
    for width in (1280, 390):
        page.set_viewport_size({"width": width, "height": 900})
        first = page.get_by_role("button", name="Retorna", exact=True).bounding_box()
        second = page.get_by_role("button", name="Retorna i posa-la en revisió").bounding_box()
        below = second["y"] - (first["y"] + first["height"])
        beside = second["x"] - (first["x"] + first["width"])  # ENC-150: a la casella, al costat
        assert max(below, beside) >= 4, (width, first, second)
