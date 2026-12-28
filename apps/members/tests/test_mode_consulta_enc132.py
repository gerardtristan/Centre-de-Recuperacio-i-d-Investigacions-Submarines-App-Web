# ruff: noqa: F811
"""ENC-132 (c), criteris 1 i 4 (decisió 134): «Mode consulta» surt a cada pantalla que el compte pot
mirar però no tocar, diu quins rols hi poden fer canvis i no surt quan sí que pot. Es recorren
totes les de `SCREENS`, obertes de debò. Només dades inventades."""

import pytest
from django.urls import resolve, reverse

from apps.activities.models import Activity, EnvironmentalSubtype, OutingType, Place
from apps.activities.tests.helpers import outing_data
from apps.core.models import Person, Role, RolePermission, Setting
from apps.core.permission_catalog import ADMINISTRATOR_ONLY, CATALOG, READ_ONLY_SCOPES
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment.models import DiveCentre
from apps.grants.tests.test_models import new_application, new_call
from apps.members.models import MemberRequest, MembershipType
from apps.members.templatetags.consulta import SCREENS, _codes
from apps.members.tests.test_cards import make_member
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
R = Role.Code
BADGE = 'class="mode-consulta"'
WHO = "Hi poden fer canvis: Departament d&#x27;Història."
# Permisos amb «Cons.» que només obren pantalles on ningú no pot canviar res, o cap pantalla.
ONLY_TO_LOOK = {
    "expenses.reports",
    "grants.audit.view",
    "activities.income.view",
    "activities.reports.view",
    "activities.card_photos.view",
    "equipment.stock.view",
    "equipment.costs.view",
}


def give(role, code, scope="all"):
    RolePermission.objects.update_or_create(
        role=Role.objects.get(code=role), permission_code=code, defaults={"scope": scope}
    )


def outing(by, **fields):
    place, _new = Place.objects.get_or_create(name="Port inventat", created_by=by)
    return Activity.objects.create(**outing_data(place, **fields))


def address(name, by):
    """L'adreça de la pantalla, amb l'objecte inventat que li cal."""

    def request_of(kind, **fields):
        member = fields.get("member")
        person = member.person if member else Person.objects.create(first_name="Bet", origin="web")
        kinds = MembershipType.objects.get(code="full")
        return MemberRequest.objects.create(
            kind=kind, person=person, requested_type=kinds, channel="web", **fields
        ).pk

    args = {
        "legal_text_detail": lambda: ["privacy"],
        "settings_section": lambda: ["members"],
        "setting_detail": lambda: ["members", "members.renewal_notice_months"],
        "membership_type_edit": lambda: [MembershipType.objects.get(code="full").pk],
        "member_detail": lambda: [make_member().pk],
        "join_request_detail": lambda: [request_of("join")],
        "member_request_detail": lambda: [request_of("change_type", member=make_member())],
        "place_detail": lambda: [outing(by).place_id],
        "person_certifications": lambda: [make_member().person_id],
        "equipment_centre": lambda: [DiveCentre.objects.create(name="Centre inventat").pk],
        "grant_call": lambda: [new_call(by).pk],
        "grant_application": lambda: [new_application(new_call(by), by).pk],
        "grant_justification": lambda: [new_application(new_call(by), by).pk],
        "activity_environment": lambda: [
            outing(
                by,
                outing_type=OutingType.objects.get(is_environmental=True),
                subtype=EnvironmentalSubtype.objects.get(name="Neteja"),
            ).pk
        ],
        "activity_participants": lambda: [outing(by).pk],
        "activity_margin": lambda: [outing(by).pk],
        "equipment_activity_assignments": lambda: [outing(by).pk],
    }
    return reverse(f"administration:{name}", args=args[name]() if name in args else [])


def main(client, url):
    response = client.get(url)
    assert response.status_code == 200, url
    return main_of(response.content.decode())


@pytest.mark.parametrize("name", SCREENS)
def test_the_badge_only_when_the_account_can_look_and_not_touch(make_admin, name):
    url = address(name, make_admin(R.ADMINISTRATOR))
    RolePermission.objects.all().delete()  # la matriu, buida: només el que posa la prova
    view, actions = _codes(resolve(url))
    board, history = R.BOARD, R.HISTORY_DEPARTMENT
    look = next((s for s in CATALOG[view].allowed_scopes if s in READ_ONLY_SCOPES), "all")
    give(board, view, look)
    account = make_admin(board)
    client = client_for(account)
    page = main(client, url)
    assert page.count(BADGE) == 1 and "Hi poden fer canvis" not in page  # encara no pot ningú
    give(history, actions[-1])
    if actions[-1] != view:  # pot fer-hi canvis, però no obrir-la: no serveix de res dir-ho
        assert "Hi poden fer canvis" not in main(client, url)
        give(history, view)
    page = main(client, url)
    assert page.count(BADGE) == 1 and WHO in page
    for code in dict.fromkeys(actions):
        give(board, code)
        assert BADGE not in main(client, url), code
        RolePermission.objects.filter(role__code=board, permission_code=code).delete()
        give(board, view, look)


def test_every_permission_that_can_be_only_read_has_its_screens():
    """Un permís nou amb «Cons.» ha de ser a `SCREENS`, o a la llista de les que ningú no toca."""
    views = {view for view, _actions in SCREENS.values()}
    readable = {
        code
        for code, perm in CATALOG.items()
        if perm.kind == "action" and READ_ONLY_SCOPES & set(perm.allowed_scopes)
        and not code.startswith("settings.section.")
    }  # fmt: skip
    in_a_page = {"members.licence_record.manage"}  # una secció de la fitxa del soci
    assert readable - views - in_a_page == ONLY_TO_LOOK


def test_the_table_only_names_permissions_of_the_matrix():
    codes = {c for view, actions in SCREENS.values() for c in (view, *actions) if "{" not in c}
    for code in codes:
        assert not CATALOG[code].protected and code not in ADMINISTRATOR_ONLY


def test_two_roles_a_changed_matrix_and_never_a_name(make_admin):
    """Criteri 1: amb només T1 surt i diu qui; amb T4 d'un altre rol del mateix compte, no."""
    url = reverse("administration:treasury_reconciliation")
    make_admin(R.TREASURER, person=Person.objects.create(first_name="Mireia", origin="web"))
    give(R.BOARD, "treasury.view")
    page = main(client_for(make_admin(R.BOARD)), url)
    assert "Hi poden fer canvis: Administrador, Tresorer." in page and "Mireia" not in page
    assert BADGE not in main(client_for(make_admin(R.BOARD, R.TREASURER)), url)
    for code in ("treasury.reconcile", "treasury.exclude"):
        RolePermission.objects.filter(role__code=R.TREASURER, permission_code=code).delete()
    page = main(client_for(make_admin(R.TREASURER)), url)
    assert "Hi poden fer canvis: Administrador." in page


def test_the_scope_counts_with_the_activity(make_admin):
    """El responsable només preveu costos de les seves activitats; les altres, les mira."""
    give(R.COURSES_MANAGER, "expenses.margin.view", "read")
    account = make_admin(R.COURSES_MANAGER)
    own, other = outing(account, responsible=account.person), outing(account)
    url = "administration:activity_margin"
    client = client_for(account)
    assert BADGE not in main(client, reverse(url, args=[own.pk]))
    page = main(client, reverse(url, args=[other.pk]))
    assert BADGE in page and "Responsable de cursos" not in page and "Tresorer" in page


def test_a_setting_that_only_the_section_can_change(make_admin):
    """Un valor pot tenir permís propi o no: compta el mateix que comprova el servei."""
    key = "members.card_back_text"
    assert Setting.objects.get(key=key).module == "members"
    url = reverse("administration:setting_detail", args=["members", key])
    treasurer, secretary = (client_for(make_admin(r)) for r in (R.TREASURER, R.SECRETARY))
    page = main(treasurer, url)
    assert BADGE in page and "Secretaria" in page and "Desa el valor" not in page
    page = main(secretary, url)
    assert BADGE not in page and "Desa el valor" in page
