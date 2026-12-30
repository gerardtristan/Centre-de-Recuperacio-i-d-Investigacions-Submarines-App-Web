"""Menú de l'administració (T-DX-76, V5 i V19): cada pantalla de l'administració marca l'entrada
d'on s'obre. Les rutes noves han de penjar d'una entrada o ser a `STANDALONE`."""

import pytest
from django.urls import URLPattern, URLResolver, get_resolver, reverse

from apps.accounts.navigation import ACTIVITY_SCREENS, ENTRIES
from apps.accounts.security import AREA_ADMIN
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

# Pantalles sense menú: entrar, sortir, el doble factor de la primera entrada i els fitxers privats.
STANDALONE = {
    # T-M02-20 (P-41): només POST, des de la pantalla de resultats ambientals.
    "administration:activity_environment_photo",
    "administration:activity_environment_photo_retire",
    "administration:activity_environment_photo_reauthorise",  # T-M02-58 (P-845), només POST
    "administration:activity_environment_photo_people",  # ENC-024 (P-1050 B), només POST
    "administration:activity_environment_photo_author_search",  # T-M02-61, fragment del selector
    # ENC-171 (a): fins que DISSENY els posa entrada al grup «Activitats».
    "administration:instructor_availability",
    "administration:instructor_roster",
    "administration:instructor_availability_person",
    "administration:instructor_availability_remove",  # només POST
    "administration:tab_titles",  # ENC-155: els títols de les pestanyes, només POST
    "administration:tab_pin",  # ENC-156, només POST, com la de sota
    "administration:tab_pin_order",
    "administration:search",  # ENC-153: el fragment de la cerca global, només POST
    "administration:shortcut_add",  # ENC-154, només POST, com els dos de sota
    "administration:shortcut_remove",
    "administration:shortcut_order",
    "administration:login",
    "administration:login_totp",
    "administration:logout",
    "administration:change_temporary_credential",
    "administration:totp_enrol",
    "administration:private_file",
    "administration:licence_document",  # ENC-134: un fitxer, no una pantalla
    # T-M07-06b: la vista prèvia (dins de l'editor) i les accions de l'editor, només POST.
    "administration:website_page_preview",
    "administration:website_template_preview",  # ENC-177: l'exemple d'una plantilla, dins d'un marc
    "administration:website_map",  # ENC-176: des de «Pàgines»; l'entrada, quan tingui el dibuix
    "administration:website_map_menu",  # ENC-176, només POST, com les dues de sota
    "administration:website_map_place",
    "administration:website_map_button",
    "administration:website_page_autosave",
    "administration:website_page_photo_add",  # ENC-161, només POST: puja una foto
    "administration:website_page_details",  # ENC-030 (b)
    "administration:website_page_share",
    "administration:website_page_publish",
    "administration:website_page_request_review",  # T-M07-26, POST de l'editor
    "administration:website_page_revert",
    # T-M07-22: les accions de les versions, només POST (la pantalla de versions marca «Pàgines»).
    "administration:website_page_schedule",
    "administration:website_page_schedule_cancel",
    "administration:website_page_retire",
    "administration:website_page_restore",
    # T-M07-20a: patrons i blocs compartits des de l'editor, només POST.
    "administration:website_page_library",
    # T-M07-30: les fotos del selector i de la vista prèvia (una imatge, no una pantalla).
    "administration:website_photo",
    # ENC-178: la biblioteca de fotos, fins que DISSENY li doni l'entrada del menú.
    "administration:website_library",
    "administration:website_library_add",
    "administration:website_library_photo",
    "administration:website_library_retire",
    "administration:website_library_folder_add",
    "administration:website_library_folder",
    "administration:website_library_activities",
    "administration:website_library_activity",
    "administration:website_library_move",
    "administration:website_library_use",
    "administration:website_library_undo",
    "administration:cluber_undo",  # ENC-001, només POST, des de la prova de Cluber
    "administration:certification_import_undo",  # T-M02-31, només POST, des de la importació
    "administration:physical_card_delivered",  # T-DX-227b, només POST, des de la llista
    "administration:account_create_person_search",  # R18-11 (P-1107): el selector, només POST
    "administration:activity_desk_person_search",  # ENC-013: el selector, només POST
    "administration:licences_declare_person_search",  # ENC-045: el selector, només POST
    # ENC-170: el calendari d'un camp de data, en una finestra; i el text de sota, un fragment.
    "administration:calendar_month",
    "administration:calendar_day",
    "administration:previews:calendari_administracio",  # ENC-165: només hi redirigeix
    "administration:previews:reassignar",  # ENC-165: el mateix
    "administration:previews:calendari_mes",
    "administration:previews:moure_activitat",
    "administration:previews:finances_ambit",  # ENC-166: només hi redirigeix
    "administration:previews:pendents_antiguitat",  # ENC-166: el mateix
    "administration:notice_read",  # ENC-004, només POST, des de la safata
    "administration:notices_read_all",  # ENC-059, només POST, des de la safata
    "administration:notice_remove",  # ENC-127, només POST, des de la safata
    "administration:notices_remove_all",  # ENC-127, només POST, des de la safata
    "administration:locked_data_file",  # ENC-023, només POST, des de la consulta
    "administration:member_section",  # ENC-123, fragment de la fitxa del soci
    "administration:member_images_withdraw",  # ENC-043, només POST, des de la fitxa
    "administration:non_member_section",  # ENC-138, fragment de la fitxa de no soci
    "administration:person_invite",  # ENC-140, només POST, des de la fitxa de no soci
}


def admin_route_names(resolver=None, namespace=""):
    for pattern in (resolver or get_resolver()).url_patterns:
        if isinstance(pattern, URLResolver):
            inner = f"{namespace}{pattern.namespace}:" if pattern.namespace else namespace
            yield from admin_route_names(pattern, inner)
        elif isinstance(pattern, URLPattern) and pattern.name:
            name = f"{namespace}{pattern.name}"
            if name.startswith("administration:"):
                yield name


def test_every_admin_route_belongs_to_an_entry_or_is_standalone():
    in_menu = {route for name, _label, kids in ENTRIES for route in (name, *kids)}
    in_menu |= set(ACTIVITY_SCREENS)
    assert sorted(set(admin_route_names()) - in_menu - STANDALONE) == []
    assert not STANDALONE & in_menu


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("page", "role", "parent"),
    [
        ("administration:payments_returns", "treasurer", "administration:payments_remittances"),
        # T-DX-236 (P1-10): «Textos legals» té entrada pròpia al grup «Configuració».
        ("administration:legal_texts", "administrator", "administration:legal_texts"),
        # T-DX-213 (P-545): la junta hi entra amb AC14 «Cons.»
        ("administration:environment_overview", "board", "administration:environment_overview"),
        # T-DX-214: WP11, d'inici només l'Administrador (decisió 115).
        (
            "administration:website_contact_blocked",
            "administrator",
            "administration:website_contact_blocked",
        ),
    ],
)
def test_the_parent_entry_is_current_on_its_sub_page(login_as, make_admin, page, role, parent):  # noqa: F811
    response = login_as(make_admin(role), AREA_ADMIN).get(reverse(page))
    assert response.status_code == 200
    assert f'<a href="{reverse(parent)}" aria-current="page">' in response.content.decode()


@pytest.mark.parametrize(
    ("page", "parent"),
    [
        ("administration:licence_documents", "administration:licences"),
        ("administration:filing_identity", "administration:filings"),
        ("administration:environmental_project", "administration:environment_overview"),
    ],
)
def test_the_document_screens_mark_their_list(page, parent):
    """ENC-134: s'obren des del llistat i marquen la seva entrada."""
    assert page in {name: kids for name, _label, kids in ENTRIES}[parent]


@pytest.mark.django_db
def test_the_blocked_contact_entry_needs_wp11(login_as, make_admin):  # noqa: F811
    """T-DX-214 (decisió 115): sense WP11, l'entrada no surt (i la pantalla és «no trobat»)."""
    url = reverse("administration:website_contact_blocked")
    home = reverse("administration:home")
    assert url in login_as(make_admin("administrator"), AREA_ADMIN).get(home).content.decode()
    assert url not in login_as(make_admin("treasurer"), AREA_ADMIN).get(home).content.decode()


@pytest.mark.django_db
def test_screens_opened_from_an_activity_mark_its_list(login_as, make_admin):  # noqa: F811
    """T-DX-236 (P1-10) i ENC-143: els participants, l'horari i el marge s'obren des de la fitxa de
    l'activitat i marquen «Activitats», no «Informes» ni «Despeses sense factura»."""
    from apps.activities.tests.helpers import an_outing

    admin = make_admin("administrator")
    activity = an_outing(admin)
    client = login_as(admin, AREA_ADMIN)
    current = f'<a href="{reverse("administration:activities")}" aria-current="page">'
    for name in ("activity_participants", "activity_schedule", "activity_margin"):
        response = client.get(reverse(f"administration:{name}", args=[activity.pk]))
        assert response.status_code == 200, name
        assert current in response.content.decode(), name


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("without", "shown"), [((), True), (("activities.attendance.record",), False)]
)
def test_the_calendar_entry_needs_ac7_or_ac9(login_as, make_admin, without, shown):  # noqa: F811
    """ENC-143: la segona d'«Activitats»; a l'instructor li arriba per AC9, sense AC7."""
    admin = make_admin("instructor", without=without)
    response = login_as(admin, AREA_ADMIN).get(reverse("administration:home"))
    link = f'href="{reverse("administration:activity_calendar")}"'
    assert (link in response.content.decode()) is shown


def test_every_calendar_screen_hangs_from_the_calendar():
    """ENC-165: setmana, quatre setmanes, dia, moure i reassignar marquen «Calendari»."""
    children = {name: kids for name, _label, kids in ENTRIES}["administration:activity_calendar"]
    assert set(children) == {
        "administration:activity_calendar_month",
        "administration:activity_calendar_day",
        "administration:activity_move",
        "administration:session_reassign",
    }


@pytest.mark.django_db
def test_the_day_of_the_calendar_marks_it(login_as, make_admin):  # noqa: F811
    response = login_as(make_admin("administrator"), AREA_ADMIN).get(
        reverse("administration:activity_calendar_day")
    )
    nav = response.context["admin_nav"]
    assert [str(e.label) for e in nav.entries if e.current] == ["Calendari"]
    group = next(g for g in nav.groups if str(g.label) == "Activitats")
    assert [str(e.label) for e in group.entries][:2] == ["Activitats", "Calendari"]


@pytest.mark.django_db
def test_a_course_screen_marks_the_courses(login_as, make_admin):  # noqa: F811
    """ENC-143: la classe la diu la vista (`request.nav_kind`); mai les dues entrades."""
    from apps.activities.tests.helpers import a_course

    admin = make_admin("administrator")
    course = a_course(admin)
    client = login_as(admin, AREA_ADMIN)
    for name in ("activity_detail", "activity_participants", "activity_margin"):
        response = client.get(reverse(f"administration:{name}", args=[course.pk]))
        nav = response.context["admin_nav"]
        assert [str(e.label) for e in nav.entries if e.current] == ["Cursos"], name


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("name", "label"),
    [
        ("courses", "Cursos"),
        ("activities", "Activitats"),
        ("reinforcements", "Reforços"),
        ("activity_course_add", "Cursos"),
        ("activity_outing_add", "Activitats"),
    ],
)
def test_one_entry_is_current_for_each_screen(login_as, make_admin, name, label):  # noqa: F811
    response = login_as(make_admin("administrator"), AREA_ADMIN).get(
        reverse(f"administration:{name}")
    )
    nav = response.context["admin_nav"]
    assert [str(e.label) for e in nav.entries if e.current] == [label]


@pytest.mark.django_db
def test_the_course_and_activity_entries_keep_their_permission(login_as, make_admin):  # noqa: F811
    """ENC-143, criteri 1: qui veia el llistat veu les dues entrades; qui no, cap."""
    home = reverse("administration:home")
    both = {"administration:courses", "administration:activities"}
    for role, seen in (("administrator", True), ("instructor", False)):
        response = login_as(make_admin(role), AREA_ADMIN).get(home)
        names = {e.name for e in response.context["admin_nav"].entries}
        assert both <= names if seen else not both & names, role


@pytest.mark.django_db
def test_the_settings_index_lists_the_same_entries_as_the_menu_group(login_as, make_admin):  # noqa: F811
    """T-DX-236 (P1-10): el grup es diu «Configuració» i l'índex d'ajustos enllaça, a més dels
    apartats, les altres entrades del grup que el compte veu (textos legals). El cost d'ús és des de
    la T-DX-322 al grup «Material» i ja no hi surt."""
    html = login_as(make_admin("administrator"), AREA_ADMIN).get(reverse("administration:settings"))
    html = html.content.decode()
    main = html[html.index("<main") : html.index("</main>")]
    assert f'href="{reverse("administration:legal_texts")}"' in main
    assert f'href="{reverse("administration:equipment_usage_rates")}"' not in main
    assert "Configuració" in html
