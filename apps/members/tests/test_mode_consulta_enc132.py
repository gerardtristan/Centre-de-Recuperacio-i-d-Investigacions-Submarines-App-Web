# ruff: noqa: F811
"""ENC-132 (c), criteris 1 i 4 (decisió 134): «Mode consulta» surt a cada pantalla que el compte pot
mirar però no tocar, diu quins rols hi poden fer canvis i no surt quan sí que pot. Es recorren
totes les de `SCREENS`, obertes de debò. Només dades inventades."""

import datetime
import re

import pytest
from django.db import transaction
from django.test import RequestFactory
from django.urls import resolve, reverse

from apps.activities.models import (
    Activity,
    DiverCertification,
    EnvironmentalSubtype,
    OutingType,
    Place,
)
from apps.activities.tests.helpers import outing_data
from apps.core import business_settings as service
from apps.core.models import Person, Role, RolePermission, Setting
from apps.core.permission_catalog import ADMINISTRATOR_ONLY, CATALOG, READ_ONLY_SCOPES
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment.models import DiveCentre
from apps.grants.models import GrantApplication, GrantCall
from apps.grants.tests.test_models import new_application, new_call
from apps.licences.models import Licence, LicenceType
from apps.members.models import Member, MemberRequest, MembershipType
from apps.members.templatetags.consulta import SCREENS, _codes, mode_consulta
from apps.members.tests.test_cards import make_member
from apps.treasury.tests.test_views import MANAGEMENT_ROLES, client_for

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


def an_active_licence(member):
    kind = LicenceType.objects.create(
        name="Anual inventada", category="amateur", validity_rule="calendar_year"
    )
    return Licence.objects.create(
        person=member.person, licence_type=kind, validity_rule=kind.validity_rule,
        status="active", origin="external", federation_number="F-1",
        starts_on=datetime.date(2026, 1, 1), expires_on=datetime.date(2026, 12, 31),
    ).pk  # fmt: skip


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
        "licence_documents": lambda: [an_active_licence(make_member())],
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
    view, groups = _codes(resolve(url))
    # Un permís protegit no té files: aquí només compten els que es poden donar.
    groups = [[c for c in group if not CATALOG[c].protected] for group in groups]
    assert not {c for group in groups for c in group} & ADMINISTRATOR_ONLY
    board, history = R.BOARD, R.HISTORY_DEPARTMENT
    look = next((s for s in CATALOG[view].allowed_scopes if s in READ_ONLY_SCOPES), "all")
    give(board, view, look)
    account = make_admin(board)
    client = client_for(account)
    page = main(client, url)
    assert page.count(BADGE) == 1 and "Hi poden fer canvis" not in page  # encara no pot ningú
    if name == "grant_justification":  # AJ12, protegit, només el tenen el tresorer i la Junta
        history, who = R.TREASURER, "Hi poden fer canvis: Tresorer."
    else:
        who = WHO
    for code in groups[-1]:
        give(history, code)
    if view not in groups[-1]:  # pot fer-hi canvis, però no obrir-la: no serveix de res dir-ho
        assert "Hi poden fer canvis" not in main(client, url)
        give(history, view)
    page = main(client, url)
    assert page.count(BADGE) == 1 and who in page
    for group in groups:
        for code in group:
            give(board, code)
        assert BADGE not in main(client, url), group
        RolePermission.objects.filter(role__code=board, permission_code__in=group).delete()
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
    page = main(client_for(make_admin(R.TREASURER)), url)  # encara pot importar un extracte
    assert BADGE not in page and "Importa un extracte" in page
    RolePermission.objects.filter(
        role__code=R.TREASURER, permission_code="core.bank_statement.import"
    ).delete()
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


def badge_for(account, url):
    """L'etiqueta sola, sense pintar la pantalla."""
    request = RequestFactory().get(url)
    request.user, request.resolver_match = account, resolve(url)
    return mode_consulta({"request": request})


@pytest.mark.parametrize("role", MANAGEMENT_ROLES)
def test_every_setting_says_the_same_as_the_service(make_admin, role):
    """Amb la matriu inicial: cada ajust i cada apartat, contra `business_settings.can_edit`."""
    account = make_admin(role)
    editable = {}
    for setting in Setting.objects.all():
        section = service.section_code(setting.module)
        if section not in CATALOG or not service.can_view(account, setting.module):
            continue
        can = service.can_edit(account, setting)
        url = reverse("administration:setting_detail", args=[setting.module, setting.key])
        assert bool(badge_for(account, url)) != can, setting.key
        editable[setting.module] = editable.get(setting.module, False) or can
    for module, can in editable.items():
        url = reverse("administration:settings_section", args=[module])
        assert bool(badge_for(account, url)) != can, module


def test_the_justification_needs_also_the_documents(make_admin):
    """Generar el paquet demana AJ7 amb edició i AJ12 (protegit): l'administrador no té AJ12 i la
    Junta només consulta AJ7. Només hi pot fer res el tresorer."""
    url = address("grant_justification", make_admin(R.TREASURER))
    for role in (R.ADMINISTRATOR, R.BOARD):
        assert "Hi poden fer canvis: Tresorer." in badge_for(make_admin(role), url), role
    assert badge_for(make_admin(R.TREASURER), url) == ""


def test_to_revoke_a_mandate_one_must_see_it_whole(make_admin):
    url = address("payments_mandates", None)
    give(R.SECRETARY, "payments.mandates.revoke")  # A4 li queda amb «Cons.»: no en veu cap
    assert "Administrador, Tresorer." in badge_for(make_admin(R.SECRETARY), url)


@pytest.mark.parametrize("alone", ["members.edit_join_date", "core.charges.record_manual"])
def test_a_permission_that_shows_nothing_alone_does_not_hide_the_badge(make_admin, alone):
    # Amb dades mínimes i sense les quotes, cap dels dos no fa sortir cap botó a la fitxa.
    RolePermission.objects.filter(role__code=R.PRESIDENT).delete()
    give(R.PRESIDENT, "members.list", "read_minimal")
    give(R.PRESIDENT, alone)
    page = badge_for(make_admin(R.PRESIDENT), address("member_detail", None))
    assert BADGE in page


# --- La taula no pot quedar enrere ----------------------------------------------------------------

# On porten els enllaços que només fan mirar. Qualsevol altre enllaç, botó o formulari al costat de
# «Mode consulta» fa fallar la prova: o el seu permís falta a `SCREENS`, o s'apunta aquí.
ONLY_TO_LOOK_AT = set(SCREENS) | {
    "home",
    "settings",
    "audit_log",
    "private_file",
    "members_list",
    "non_member_detail",
    "activity_detail",
    "activity_reports",
    "activity_participant_card",
    "environmental_project",
    "equipment_assignments",
    "grants_calendar",
    "payments_detail",
    "payments_list",
    "treasury_settlements",
}
# Formularis que no canvien res: un CSV i la vista prèvia d'un text legal. (La cerca dels llistats
# es coneix per `llistat-form`.)
HARMLESS_FORMS = {"treasury_export", "activity_participants", "legal_text_detail"}


def one_of_each(rows, *fields):
    """Una fila de cada estat: els botons d'una pantalla depenen de com és el que s'hi mira."""
    kinds = rows.order_by().values(*fields).distinct()
    return [[rows.filter(**kind).order_by("pk").last().pk] for kind in kinds]


def every_address():
    """Cada pantalla de la taula, amb les dades de demostració ja carregades."""
    activities = one_of_each(Activity.objects.all(), "kind", "status")
    green = Activity.objects.filter(outing_type__is_environmental=True)
    grants = one_of_each(GrantApplication.objects.all(), "status")
    joins = MemberRequest.objects.filter(kind="join")
    requests = MemberRequest.objects.exclude(kind="join")
    args = {
        "legal_text_detail": [["privacy"]],
        "settings_section": [["members"], ["payments"]],
        "setting_detail": [["members", "members.renewal_notice_months"]],
        "membership_type_edit": [[MembershipType.objects.get(code="full").pk]],
        "member_detail": one_of_each(Member.objects.all(), "status"),
        "join_request_detail": one_of_each(joins, "status"),
        "member_request_detail": one_of_each(requests, "kind", "status"),
        "place_detail": [[Place.objects.last().pk]],
        "person_certifications": [[DiverCertification.objects.last().person_id]],
        "equipment_centre": [[DiveCentre.objects.last().pk]],
        "grant_call": one_of_each(GrantCall.objects.all(), "eligibility_status"),
        "grant_application": grants,
        "grant_justification": grants,
        "activity_environment": one_of_each(green, "status"),
        "activity_participants": activities,
        "activity_margin": activities,
        "licence_documents": one_of_each(Licence.objects.all(), "status"),
        "equipment_activity_assignments": activities,
    }
    for name in SCREENS:
        for each in args.get(name, [[]]):
            yield name, reverse(f"administration:{name}", args=each)


def changes_beside_the_badge(client, url) -> set[str]:
    """Els enllaços i formularis que poden canviar alguna cosa, si la pantalla diu que no."""
    response = client.get(url)
    if response.status_code == 404:
        return set()
    page = main_of(response.content.decode())
    if BADGE not in page:
        return set()
    found = set()
    for tag, attributes in re.findall(r"<(a|form|button)\b([^>]*)>", page):
        to = re.search(r'\b(?:href|action|formaction|hx-post)="([^"?#]*)', attributes)
        if "pestanya" in attributes:  # el menú: una altra pantalla, amb la seva etiqueta
            continue
        if 'id="llistat-form"' in attributes:
            continue
        if (tag == "form" and "post" not in attributes) or (tag == "button" and not to):
            continue
        if tag == "a" and to and to[1].startswith("https://"):  # el mapa: surt de l'app
            continue
        name = resolve((to and to[1]) or url).url_name
        if name not in (ONLY_TO_LOOK_AT if tag == "a" else HARMLESS_FORMS):
            found.add(f"{tag} {name}")
    return found


def screens_that_lie(make_admin) -> dict[str, set[str]]:
    """Obre cada pantalla (1) amb cada rol i la matriu inicial, i (2) amb tots els permisos
    menys els que `SCREENS` diu que hi fan canvis: si hi queda un botó, a la taula li'n falta un.
    La crida la prova que ja carrega el conjunt «any», que tarda uns minuts."""
    lies: dict[str, set[str]] = {}
    addresses = list(every_address())
    for role in MANAGEMENT_ROLES:
        client = client_for(make_admin(role))
        for name, url in addresses:
            if found := changes_beside_the_badge(client, url):
                lies.setdefault(f"{name} ({role})", set()).update(found)
    all_roles = (R.TREASURER, R.BOARD, R.ADMINISTRATOR)  # amb ells, també els protegits
    client = client_for(make_admin(*all_roles))
    for role in all_roles:
        for code, permission in CATALOG.items():
            if not permission.protected:
                give(role, code, permission.allowed_scopes[0])
    for name, url in addresses:
        view, groups = _codes(resolve(url))
        scopes = {s for s in CATALOG[view].allowed_scopes if s in READ_ONLY_SCOPES} or {"all"}
        last = {group[-1] for group in groups}  # d'un parell, n'hi ha prou de treure'n un
        if view not in last and not any(CATALOG[code].protected for code in last):
            scopes.add("all")  # la vista sencera ensenya més coses que la de consulta
        for look in sorted(scopes):
            with transaction.atomic():
                RolePermission.objects.filter(permission_code__in=last).delete()
                for role in all_roles:
                    give(role, view, look)
                assert BADGE in main(client, url), url
                if found := changes_beside_the_badge(client, url):
                    lies.setdefault(f"{name} (falta a la taula)", set()).update(found)
                transaction.set_rollback(True)
    return lies
