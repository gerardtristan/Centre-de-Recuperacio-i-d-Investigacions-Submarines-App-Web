"""ENC-150, criteri 3 (decisió 134): canviar el material que es va demanar. El
participant, des de la seva inscripció i a temps; després, només qui porta el material. Cap peça ni
cap càrrec no canvia sol. Només dades inventades."""

import datetime
import importlib
from html import unescape

import pytest
from django.apps import apps as django_apps
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.activities.models import Activity, Enrolment
from apps.activities.tests.helpers import a_personal_account, moment
from apps.activities.tests.test_attendance import a_session, enrolled
from apps.core import business_settings
from apps.core.models import AuditEntry, PermissionMatrixVersion, Role, RolePermission, Setting
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments, bulk, costs, handover, need_changes, needs
from apps.equipment.models import (
    ActivityTypicalEquipment,
    DiveCentre,
    EquipmentAssignment,
    EquipmentNeed,
)

from .test_assignments import (  # noqa: F401 (fixtures)
    JUNE,
    jacket,
    keeper,
    kind,
    manager,
    outing,
    rented_jacket,
)
from .test_cost_previst_enc149 import usage
from .test_graella_enc150 import asks, key, page, says

pytestmark = pytest.mark.django_db
R = Role.Code
ON_TIME = moment(2027, 6, 12, 23)  # l'activitat comença el 14; amb 2 dies, l'últim és el 12
LATE = moment(2027, 6, 13, 0, 30)


@pytest.fixture
def activity(manager):  # noqa: F811
    """Jaquet i ploms, obligatoris; llanterna, opcional."""
    activity = outing(manager)
    asks(activity, "Jaquet", "Ploms")
    asks(activity, "Llanterna", required=False)
    return activity


@pytest.fixture
def row(activity):
    row = enrolled(activity, "Ana")
    says(row, size="M")
    says(row, "Ploms", own=True)
    return row


@pytest.fixture
def account(row):
    return a_personal_account(row.person)


def pk(name):
    return kind(name).pk


def answers(**changes):
    """El que ja va dir (jaquet M i els ploms propis), amb `changes`."""
    data = {f"need_{pk('Jaquet')}": "need", f"size_{pk('Jaquet')}": "M"}
    return data | {f"need_{pk('Ploms')}": "own", f"want_{pk('Llanterna')}": False} | changes


def seen(row):
    return need_changes.state(need_changes.current(row, needs.asked(row.activity)))


def saved(row):
    rows = EquipmentNeed.objects.filter(enrolment=row).order_by("equipment_type__name")
    return [(n.equipment_type.name, n.brings_own, n.size) for n in rows]


BEFORE = [("Jaquet", False, "M"), ("Ploms", True, "")]


def own(row, account, data=None, **kwargs):
    kwargs = {"now": ON_TIME, "seen": seen(row)} | kwargs
    return need_changes.change_own(row, data or answers(), by=account, **kwargs)


def url(row):
    return reverse("equipment:needs_change", args=[row.pk])


def text(response):
    return unescape(main_of(response.content.decode()))


def typed(row, **changes):
    """El formulari del participant, com l'envia la peça."""
    data = {"vist": seen(row), f"need_{pk('Jaquet')}": "need", f"size_{pk('Jaquet')}": "M"}
    return data | {f"need_{pk('Ploms')}": "own"} | changes


# --- El participant -----------------------------------------------------------------------------


def test_the_participant_changes_it_from_their_enrolment(login_as, row, account):
    client = login_as(account, AREA_PERSONAL)
    mine = text(client.get(reverse("activities:mine")))
    assert "<dt>Jaquet</dt><dd>el necessites, talla M</dd>" in mine
    assert "<dt>Ploms</dt><dd>el portes</dd>" in mine
    assert url(row) in mine and "Ho pots canviar fins al 12/06/2027, inclòs." in mine
    shown = text(client.get(url(row)))
    assert 'value="M"' in shown and "errorlist" not in shown
    data = typed(row, **{f"need_{pk('Jaquet')}": "own", f"size_{pk('Jaquet')}": ""})
    done = client.post(url(row), data | {"opcional": [pk("Llanterna")]})
    assert (done.status_code, done["Location"]) == (303, reverse("activities:mine"))
    assert saved(row) == [("Jaquet", True, ""), ("Llanterna", False, ""), ("Ploms", True, "")]
    entries = AuditEntry.objects.filter(action=need_changes.CHANGED, target_id=str(row.pk))
    assert {(e.field, e.old_value, e.new_value) for e in entries} == {
        ("Llanterna", "", "el necessita"), ("Jaquet", "el necessita · M", "el porta"),
    }  # fmt: skip
    assert {e.actor_account_id for e in entries} == {account.pk}


def test_sending_it_unchanged_leaves_no_trace(row, account):
    assert own(row, account) == [] and saved(row) == BEFORE
    assert not AuditEntry.objects.filter(action=need_changes.CHANGED).exists()


def test_the_deadline_is_a_setting_and_then_the_screen_says_who_to_ask(
    login_as,
    row,
    account,
    keeper,  # noqa: F811
):
    big = answers(**{f"size_{pk('Jaquet')}": "L"})
    with pytest.raises(ValidationError, match="El termini era el .+ escriu al club: .+@"):
        own(row, account, big, now=LATE)
    assert saved(row) == BEFORE
    business_settings.change(need_changes.UNTIL, 0, keeper)
    assert own(row, account, big, now=moment(2027, 6, 14, 8)) == ["Jaquet"]  # el mateix dia
    with pytest.raises(ValidationError):
        own(row, account, now=moment(2027, 6, 15, 0, 30))
    for wrong in (-1, 31):
        with pytest.raises(ValidationError):
            business_settings.change(need_changes.UNTIL, wrong, keeper)
    # A la pantalla: l'activitat és demà i en calen dos.
    business_settings.change(need_changes.UNTIL, 30, keeper)
    soon = timezone.localdate() + datetime.timedelta(days=1)
    Activity.objects.filter(pk=row.activity_id).update(starts_on=soon, ends_on=soon)
    client = login_as(account, AREA_PERSONAL)
    mine = text(client.get(reverse("activities:mine")))
    assert url(row) not in mine and "escriu al club: " in mine
    for shown in (client.get(url(row)), client.post(url(row), typed(row))):
        assert "El termini era el" in text(shown) and "escriu al club: " in text(shown)
        assert "<form" not in text(shown)
    assert saved(row) == [("Jaquet", False, "L"), ("Ploms", True, "")]


def test_nobody_else_can_change_it(login_as, row, account, keeper):  # noqa: F811
    for other, area in ((a_personal_account(), AREA_PERSONAL), (keeper, None)):
        with pytest.raises(Http404):
            own(row, other)
        if area:
            assert login_as(other, area).get(url(row)).status_code == 404
    Enrolment.objects.filter(pk=row.pk).update(channel=Enrolment.Channel.GUEST)
    row.refresh_from_db()
    with pytest.raises(Http404):
        own(row, account)
    client = login_as(account, AREA_PERSONAL)
    assert client.get(url(row)).status_code == client.post(url(row), {}).status_code == 404
    assert url(row) not in text(client.get(reverse("activities:mine")))
    assert saved(row) == BEFORE


def test_without_a_session_it_asks_to_log_in(client, row):
    assert client.get(url(row)).status_code == 302


def test_only_a_live_enrolment_of_an_activity_still_to_come(login_as, row, account):
    for status in ("done", "cancelled", "closed"):
        Activity.objects.filter(pk=row.activity_id).update(
            status=status, cancellation_reason="Vent"
        )
        with pytest.raises(ValidationError):
            own(row, account)
    Activity.objects.filter(pk=row.activity_id).update(status="open")
    Enrolment.objects.filter(pk=row.pk).update(status="cancelled", cancelled_reason="Inventat")
    with pytest.raises(ValidationError):
        own(row, account)
    client = login_as(account, AREA_PERSONAL)
    assert client.get(url(row)).status_code == client.post(url(row), {}).status_code == 303
    assert saved(row) == BEFORE


def test_the_waiting_list_can_change_it_too(row, account):
    Enrolment.objects.filter(pk=row.pk).update(status="waitlisted")
    row.refresh_from_db()
    assert own(row, account, answers(**{f"want_{pk('Llanterna')}": True})) == ["Llanterna"]


def test_the_same_checks_as_when_enrolling(login_as, row, account):
    jacket_, weights, tank = pk("Jaquet"), pk("Ploms"), pk("Ampolla")
    for wrong in (
        {f"size_{jacket_}": ""},
        {f"need_{jacket_}": ""},
        {f"need_{jacket_}": "algun"},
        {f"size_{jacket_}": "x" * 11},
        {f"size_{weights}": "M"},
        {f"need_{tank}": "need", f"litres_{tank}": 12},  # no és a la llista de l'activitat
        {f"want_{jacket_}": True},  # és obligatori, no opcional
    ):
        with pytest.raises(ValidationError):
            own(row, account, answers(**wrong))
    client = login_as(account, AREA_PERSONAL)
    shown = text(client.post(url(row), typed(row, **{f"size_{jacket_}": ""})))
    assert "Revisa el material" in shown and "Escriu la talla." in shown
    data = {name: value for name, value in typed(row).items() if name != f"need_{jacket_}"}
    assert "Falta dir si el portes o el necessites." in text(client.post(url(row), data))
    shown = text(client.post(url(row), typed(row, **{f"need_{tank}": "own"})))
    assert str(need_changes.MOVED) in shown
    assert saved(row) == BEFORE


def test_what_somebody_changed_meanwhile_is_not_overwritten(login_as, row, account, keeper):  # noqa: F811
    old = typed(row)
    bigger = {f"need_{pk('Jaquet')}": "need", f"size_{pk('Jaquet')}": "L"}
    one = need_changes.state(
        {pk("Jaquet"): EquipmentNeed.objects.get(enrolment=row, equipment_type=pk("Jaquet"))}
    )
    need_changes.change_for(row, kind("Jaquet"), bigger, by=keeper, seen=one)
    with pytest.raises(ValidationError, match="mentre ho miraves"):
        own(row, account, seen=old["vist"])
    shown = text(login_as(account, AREA_PERSONAL).post(url(row), old))
    assert str(need_changes.MOVED) in shown and 'value="L"' in shown
    assert saved(row) == [("Jaquet", False, "L"), ("Ploms", True, "")]


def test_what_is_already_assigned_is_not_changed_by_the_participant(
    login_as,
    row,
    account,
    keeper,  # noqa: F811
):
    assignments.assign_club(row, jacket(keeper), by=keeper)
    client = login_as(account, AREA_PERSONAL)
    shown = text(client.get(url(row)))
    assert "Ja tens material assignat" in shown and "escriu al club: " in shown
    data = typed(row, **{f"size_{pk('Jaquet')}": "L", "opcional": [pk("Llanterna")]})
    shown = text(client.post(url(row), data))
    assert "no ho pots canviar des d'aquí: Jaquet." in shown
    assert saved(row) == BEFORE  # ni la llanterna: tot o res
    assert client.post(url(row), typed(row, opcional=[pk("Llanterna")])).status_code == 303
    assert ("Llanterna", False, "") in saved(row)


def test_a_new_required_thing_can_be_answered_and_an_own_one_is_not_lost(row, account, activity):
    ActivityTypicalEquipment.objects.filter(activity=activity, equipment_type=pk("Ploms")).update(
        is_required=False
    )
    asks(activity, "Boia")
    data = answers(**{f"need_{pk('Boia')}": "own"})
    del data[f"need_{pk('Ploms')}"]
    assert own(row, account, data) == ["Boia"]
    assert saved(row) == [("Boia", True, ""), *BEFORE]  # els ploms, encara els seus


def test_when_the_activity_is_over_it_does_not_send_anybody_to_the_club(login_as, row, account):
    """Feta, tancada o cancel·lada: el que va demanar hi és, i el motiu no és mai el termini."""
    client = login_as(account, AREA_PERSONAL)
    for status in ("done", "closed", "cancelled"):
        Activity.objects.filter(pk=row.activity_id).update(
            status=status, cancellation_reason="Vent"
        )
        mine = text(client.get(reverse("activities:mine")))
        assert "<dt>Jaquet</dt><dd>el necessites, talla M</dd>" in mine
        assert url(row) not in mine and "ho pots canviar" not in mine
        assert "escriu al club" not in mine
        for shown in (client.get(url(row)), client.post(url(row), typed(row))):
            assert "L'activitat ja s'ha fet o s'ha cancel·lat." in text(shown)
            assert "El termini" not in text(shown) and "escriu al club" not in text(shown)
    assert saved(row) == BEFORE


def test_who_left_and_came_back_sees_the_material_once(login_as, row, account):
    old = enrolled(row.activity, "Bea")
    Enrolment.objects.filter(pk=old.pk).update(
        status="cancelled", cancelled_reason="Inventat", person=row.person
    )
    mine = text(login_as(account, AREA_PERSONAL).get(reverse("activities:mine")))
    assert mine.count("inscripcio-") == 4  # les dues targetes (títol i etiqueta)
    assert mine.count("El teu material") == mine.count(url(row)) == 1
    live = mine[mine.index(f'id="inscripcio-{row.pk}"') :].split('id="inscripcio-')[1]
    assert url(row) in live


def test_with_no_change_it_says_so(login_as, row, account, keeper):  # noqa: F811
    client = login_as(account, AREA_PERSONAL)
    done = text(client.post(url(row), typed(row), follow=True))
    assert "No hi havia cap canvi per desar." in done and "queda desat" not in done
    client, cell = login_as(keeper, AREA_ADMIN), page(row.activity, key(row))
    data = {f"need_{pk('Jaquet')}": "need", f"size_{pk('Jaquet')}": "M"}
    data["vist"] = client.get(cell).context["need_seen"]
    done = text(client.post(cell, data, follow=True))
    assert "No hi havia cap canvi per desar." in done and "queda desat" not in done
    assert not AuditEntry.objects.filter(action=need_changes.CHANGED).exists()


# --- Qui porta el material ----------------------------------------------------------------------


def test_the_keeper_changes_it_from_the_grid_at_any_time(login_as, row, keeper):  # noqa: F811
    soon = timezone.localdate()
    Activity.objects.filter(pk=row.activity_id).update(starts_on=soon, ends_on=soon)
    client = login_as(keeper, AREA_ADMIN)
    cell = page(row.activity, key(row))
    response = client.get(cell)
    assert "Canvia el que va demanar" in text(response)
    data = {f"need_{pk('Jaquet')}": "need", f"size_{pk('Jaquet')}": ""}
    data["vist"] = response.context["need_seen"]
    assert "Cal la talla" in text(client.post(cell, data))
    assert saved(row) == BEFORE
    data[f"size_{pk('Jaquet')}"] = "L"
    done = client.post(cell, data, follow=True)
    assert "El que demana queda desat." in text(done) and "no s'ha tret" not in text(done)
    assert saved(row) == [("Jaquet", False, "L"), ("Ploms", True, "")]
    assert str(need_changes.MOVED) in text(client.post(cell, data))  # el que es veia ja no hi és
    # Un opcional que ningú no havia demanat: la casella també s'obre.
    fins = page(row.activity, key(row, "Llanterna"))
    assert f"?casella={key(row, 'Llanterna')}" in text(client.get(page(row.activity)))
    client.post(fins, {"vist": "", f"want_{pk('Llanterna')}": "on"})
    assert ("Llanterna", False, "") in saved(row)
    (entry, _fins) = AuditEntry.objects.filter(action=need_changes.CHANGED).order_by("pk")
    assert (entry.old_value, entry.new_value) == ("el necessita · M", "el necessita · L")
    assert entry.actor_account == keeper


def test_criterion_3_it_warns_and_nothing_is_taken_out(login_as, row, keeper):  # noqa: F811
    centre = DiveCentre.objects.create(name="Centre inventat")
    rented_jacket(centre, keeper)
    given = assignments.assign_rented(row, kind("Jaquet"), centre, by=keeper)
    before = EquipmentAssignment.objects.filter(pk=given.pk).values().get()
    client = login_as(keeper, AREA_ADMIN)
    cell = page(row.activity, key(row))
    response = client.get(cell)
    assert "no el treu ni toca cap càrrec" in text(response)
    data = {"vist": response.context["need_seen"], f"need_{pk('Jaquet')}": "own"}
    done = text(client.post(cell, data, follow=True))
    assert "ja té material assignat (Jaquet): no s'ha tret" in done and "avisa el centre" in done
    assert EquipmentAssignment.objects.filter(pk=given.pk).values().get() == before
    assert saved(row) == [("Jaquet", True, ""), ("Ploms", True, "")]


def test_only_mt6_of_that_activity_changes_it(login_as, row, manager, make_admin):  # noqa: F811
    teacher = make_admin(R.INSTRUCTOR)
    data = {"vist": "", f"need_{pk('Jaquet')}": "own"}
    cell = page(row.activity, key(row))

    def changes(by):
        return need_changes.change_for(row, kind("Jaquet"), data, by=by, seen=one)

    one = need_changes.state(
        {pk("Jaquet"): EquipmentNeed.objects.get(enrolment=row, equipment_type=pk("Jaquet"))}
    )
    for by in (teacher, make_admin(R.SECRETARY)):
        with pytest.raises(Http404):
            changes(by)
        assert login_as(by, AREA_ADMIN).post(cell, data).status_code == 404
    a_session(manager, row.activity, JUNE, teacher.person)
    assert saved(row) == BEFORE and changes(teacher) == ["Jaquet"]


def test_with_mt7_alone_the_cell_has_no_form(login_as, row, manager, make_admin):  # noqa: F811
    teacher = make_admin(R.INSTRUCTOR)
    a_session(manager, row.activity, JUNE, teacher.person)
    RolePermission.objects.filter(
        role__code=R.INSTRUCTOR, permission_code=assignments.ASSIGN
    ).delete()
    client, cell = login_as(teacher, AREA_ADMIN), page(row.activity, key(row))
    assert "Canvia el que va demanar" not in text(client.get(cell))
    client.post(cell, {"vist": seen(row), f"need_{pk('Jaquet')}": "own"})
    assert saved(row) == BEFORE
    with pytest.raises(Http404):
        need_changes.change_for(row, kind("Jaquet"), {}, by=teacher, seen="")


def test_not_in_an_activity_that_is_over_nor_for_a_type_it_does_not_ask(row, keeper):  # noqa: F811
    data = {f"need_{pk('Jaquet')}": "own"}
    with pytest.raises(ValidationError, match="ja no demana"):
        need_changes.change_for(row, kind("Boia"), data, by=keeper, seen="")
    for status in ("cancelled", "closed"):
        Activity.objects.filter(pk=row.activity_id).update(
            status=status, cancellation_reason="Vent"
        )
        with pytest.raises(ValidationError, match="No s'ha desat res. L'activitat ja s'ha"):
            need_changes.change_for(row, kind("Jaquet"), data, by=keeper, seen="")
    assert saved(row) == BEFORE


@pytest.mark.parametrize(
    ("happens", "why"),
    [
        ("closed", "L'activitat ja s'ha tancat o s'ha cancel·lat."),
        ("cancelled", "L'activitat ja s'ha tancat o s'ha cancel·lat."),
        ("line", "Aquesta activitat ja no demana aquest material."),
        ("column", "Aquesta activitat ja no demana aquest material."),
        ("enrolment", "Aquesta inscripció no està confirmada."),
    ],
)
def test_what_can_no_longer_be_saved_says_why(login_as, row, keeper, happens, why):  # noqa: F811
    """Mentre la casella era oberta, algú ha tancat l'activitat o n'ha tret el material."""
    client = login_as(keeper, AREA_ADMIN)
    name = "Llanterna" if happens == "column" else "Jaquet"  # ningú més no la demana: surt sencera
    cell = page(row.activity, key(row, name))
    data = {"vist": client.get(cell).context["need_seen"], f"want_{pk('Llanterna')}": "on"}
    data |= {f"need_{pk('Jaquet')}": "own"}
    if happens in ("line", "column"):
        ActivityTypicalEquipment.objects.filter(equipment_type=pk(name)).delete()
    elif happens == "enrolment":
        Enrolment.objects.filter(pk=row.pk).update(status="cancelled", cancelled_reason="Inventat")
    else:
        Activity.objects.filter(pk=row.activity_id).update(
            status=happens, cancellation_reason="Vent"
        )
    done = client.post(cell, data, follow=True)
    assert f"No s'ha desat res. {why}" in text(done)
    assert saved(row) == BEFORE


# --- Les accions en bloc i l'ajust --------------------------------------------------------------


def test_a_change_expires_what_the_bulk_action_showed(row, account, keeper):  # noqa: F811
    jacket(keeper)
    shown = bulk.plan(row.activity, bulk.CLUB)
    assert len(shown.lines) == 1
    own(row, account, answers(**{f"size_{pk('Jaquet')}": "L"}))
    with pytest.raises(ValidationError):
        bulk.confirm(row.activity, bulk.CLUB, shown.token, by=keeper)
    assert not EquipmentAssignment.objects.exists()


def test_who_asks_for_it_again_is_given_it_again(row, account, keeper):  # noqa: F811
    """«Ja no el vol» val fins que ho torna a demanar."""
    jacket(keeper, "L")
    given = assignments.assign_club(row, jacket(keeper), by=keeper)
    handover.cancel(given, by=keeper, refused=True)
    assert not bulk.plan(row.activity, bulk.CLUB).lines
    own(row, account, answers(**{f"size_{pk('Jaquet')}": "L"}))
    (line,) = bulk.plan(row.activity, bulk.CLUB).lines
    assert line.item.size == "L"


@pytest.mark.parametrize("who", ["participant", "keeper"])
def test_asking_again_for_the_same_counts(login_as, row, account, keeper, who):  # noqa: F811
    """Va dir «Ja no el vol» i torna a desar el que ja hi deia, la talla M."""
    given = assignments.assign_club(row, jacket(keeper), by=keeper)
    handover.cancel(given, by=keeper, refused=True)
    assert not bulk.plan(row.activity, bulk.CLUB).lines
    if who == "participant":
        client, where, data = login_as(account, AREA_PERSONAL), url(row), typed(row)
    else:
        client, where = login_as(keeper, AREA_ADMIN), page(row.activity, key(row))
        data = {f"need_{pk('Jaquet')}": "need", f"size_{pk('Jaquet')}": "M"}
        data["vist"] = client.get(where).context["need_seen"]
    assert "queda desat" in text(client.post(where, data, follow=True))
    (entry,) = AuditEntry.objects.filter(action=need_changes.CHANGED)
    assert (entry.old_value, entry.new_value) == ("ja no el vol", "el necessita · M")
    (line,) = bulk.plan(row.activity, bulk.CLUB).lines
    assert saved(row) == BEFORE
    # Un cop torna a tenir la peça, desar el mateix ja no és tornar-ho a demanar.
    assignments.assign_club(row, line.item, by=keeper)
    assert own(row, account) == []


def spent(activity):
    """El cost de material previst i el real, en cèntims."""
    real = costs.activity_material_cost(activity)
    forecast = costs.forecast_material_cost(activity).total_cents
    return forecast, real.club_use_cents + real.rental_cost_estimated_cents


def test_a_change_moves_the_forecast_and_never_the_real_cost(row, account, keeper):  # noqa: F811
    """ENC-149 (RN-M09-06): dos dies a 5,00 €. La Bea ja té el jaquet lliurat; l'Ana, demanat."""
    usage("Jaquet", 500)
    usage("Llanterna", 100)
    bea = enrolled(row.activity, "Bea")
    says(bea, size="M")
    says(bea, "Ploms", own=True)
    handover.deliver(assignments.assign_club(bea, jacket(keeper), by=keeper), by=keeper)
    assert spent(row.activity) == (2000, 1000)
    own(row, account, answers(**{f"want_{pk('Llanterna')}": True}))
    assert spent(row.activity) == (2200, 1000)
    own(row, account, answers(**{f"need_{pk('Jaquet')}": "own", f"size_{pk('Jaquet')}": ""}))
    assert spent(row.activity) == (1000, 1000)


def test_what_is_assigned_costs_the_same_whatever_the_keeper_writes(row, keeper):  # noqa: F811
    """Amb la peça ja lliurada, el previst i el real la compten un cop, digui el que digui."""
    usage("Jaquet", 500)
    handover.deliver(assignments.assign_club(row, jacket(keeper), by=keeper), by=keeper)
    one = need_changes.state(
        {pk("Jaquet"): EquipmentNeed.objects.get(enrolment=row, equipment_type=pk("Jaquet"))}
    )
    assert spent(row.activity) == (1000, 1000)
    need_changes.change_for(
        row, kind("Jaquet"), {f"need_{pk('Jaquet')}": "own"}, by=keeper, seen=one
    )
    assert spent(row.activity) == (1000, 1000)


def test_the_migration_can_be_undone_and_keeps_an_edited_value(keeper):  # noqa: F811
    migration = importlib.import_module("apps.core.migrations.0147_needs_edit_until_days")
    cells = RolePermission.objects.filter(permission_code=migration.CODE)
    versions = PermissionMatrixVersion.objects.filter(note=migration.NOTE)
    assert set(cells.values_list("role__code", flat=True)) == set(migration.ROLES)
    migration.unload(django_apps, None)
    assert not cells.exists() and not versions.exists()
    assert not Setting.objects.filter(key=migration.KEY).exists()
    migration.load(django_apps, None)
    assert business_settings.get(migration.KEY) == 2 and cells.count() == 2
    business_settings.change(migration.KEY, 5, keeper)
    migration.unload(django_apps, None)
    assert business_settings.get(migration.KEY) == 5
