"""ENC-150 (b) (decisió 134): les accions en bloc de la pestanya «Material». Diuen abans què faran i
a quants, fan exactament el que s'ha ensenyat i surten senceres o gens. Només dades inventades."""

import re
import threading
from html import unescape

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse

from apps.accounts.models import Account
from apps.accounts.security import AREA_ADMIN
from apps.activities.models import Activity
from apps.activities.tests.test_attendance import a_session, enrolled
from apps.activities.tests.test_enrolment import _committed_manager
from apps.core.models import (
    AccountRole,
    AuditEntry,
    Charge,
    GuestLink,
    OutgoingEmail,
    Role,
    RolePermission,
)
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import assignments, bulk, handover, inventory, places, rental_charges
from apps.equipment.models import (
    CentreRate,
    DiveCentre,
    EquipmentAssignment,
    EquipmentItem,
    EquipmentNeed,
)
from conftest import CommittedDataTestCase, run_together

from .test_assignments import (  # noqa: F401 (fixtures)
    JUNE,
    jacket,
    keeper,
    kind,
    manager,
    outing,
    rented_jacket,
)
from .test_graella_enc150 import asks, page, says
from .test_rental_charges import switch_on  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
R = Role.Code
NAMES = ("Ana", "Biel", "Carla")


@pytest.fixture
def activity(manager):  # noqa: F811
    return outing(manager)


@pytest.fixture
def centre(manager, keeper, activity):  # noqa: F811
    """El centre habitual del lloc de l'activitat, amb tarifa de jaquet (12,00 €)."""
    centre = DiveCentre.objects.create(name="Centre inventat")
    rented_jacket(centre, keeper)
    places.set_usual_centre(activity.place, centre, by=manager)
    return centre


def need(activity, size="M", names=NAMES, what="Jaquet"):
    people = [enrolled(activity, name) for name in names]
    for person in people:
        says(person, what, size=size)
    return people


def bloc(activity, action):
    return f"{page(activity)}?bloc={action}"


def token(html):
    return re.search(r'name="pla" value="([^"]+)"', html).group(1)


def shown(client, url):
    return unescape(main_of(client.get(url).content.decode()))


def test_criterion_2_it_says_what_and_how_many_and_then_does_it(login_as, keeper, activity):  # noqa: F811
    ana, _biel, carla = need(activity)
    pieces = [jacket(keeper, "m"), jacket(keeper, "M")]  # la talla s'escriu a mà
    jacket(keeper, "L")
    client = login_as(keeper, AREA_ADMIN)
    url = bloc(activity, "club")
    assert url.split("?")[1] in shown(client, page(activity))
    html = shown(client, url)
    assert "S'assignaran 2 coses a 2 participants" in re.sub(r"\s+", " ", html)
    assert all(piece.code in html for piece in pieces)
    assert "1 es queda per assignar" in html and "Carla Prova: no queda cap peça lliure" in html
    assert not EquipmentAssignment.objects.exists()  # mirar-ho no fa res
    assert client.post(url, {"pla": token(html)}).status_code == 303
    rows = EquipmentAssignment.objects.all()
    assert {(row.enrolment_id, row.item) for row in rows} == {
        (ana.pk, pieces[0]), (_biel.pk, pieces[1]),
    }  # fmt: skip
    # Només en queda una, i no hi ha cap peça: res per confirmar.
    html = shown(client, url)
    assert "Ara no hi ha res que es pugui assignar així." in html
    assert client.post(url, {"pla": token(html)}).status_code == 200
    assert EquipmentAssignment.objects.count() == 2 and not rows.filter(enrolment=carla).exists()


def test_the_first_to_enrol_goes_first(keeper, activity):  # noqa: F811
    zoe, ana = need(activity, names=("Zoe", "Ana"))
    jacket(keeper)
    assert [line.enrolment for line in bulk.plan(activity, bulk.CLUB).lines] == [zoe]


def test_only_what_is_missing(keeper, activity):  # noqa: F811
    has, own, _silent = (enrolled(activity, name) for name in NAMES)
    says(has, size="M")
    says(own, own=True)
    assignments.assign_club(has, jacket(keeper), by=keeper)
    jacket(keeper)
    plan = bulk.plan(activity, bulk.CLUB)
    assert (plan.lines, plan.skipped) == ([], [])


def test_if_it_has_changed_nothing_is_saved_and_it_is_shown_again(login_as, keeper, activity):  # noqa: F811
    ana, *_rest = need(activity)
    first, second = jacket(keeper), jacket(keeper)
    client = login_as(keeper, AREA_ADMIN)
    url = bloc(activity, "club")
    before = token(shown(client, url))
    inventory.change_status(first, EquipmentItem.Status.IN_REVIEW, by=keeper)
    html = unescape(main_of(client.post(url, {"pla": before}).content.decode()))
    assert "Mentrestant ha canviat alguna cosa" in html and not EquipmentAssignment.objects.exists()
    assert second.code in html and first.code not in html
    assert client.post(url, {"pla": token(html)}).status_code == 303
    row = EquipmentAssignment.objects.get()
    assert (row.enrolment, row.item) == (ana, second)


def test_criterion_2_if_one_line_fails_none_is_saved(
    keeper,  # noqa: F811
    activity,
    centre,
    monkeypatch,
    switch_on,  # noqa: F811
):
    """Tampoc cap càrrec ni cap correu: surten de la cua, dins de la mateixa transacció."""
    for person in need(activity):
        with_email(person)
    done, real = [], assignments._create

    def the_last_fails(*args, **kwargs):
        if len(done) == 2:
            raise ValidationError("Error inventat.")
        done.append(real(*args, **kwargs))
        return done[-1]

    monkeypatch.setattr(assignments, "_create", the_last_fails)
    now = bulk.plan(activity, bulk.CENTRE)
    with pytest.raises(ValidationError, match="No s'ha desat res. Jaquet, Carla Prova: Error"):
        bulk.confirm(activity, bulk.CENTRE, now.token, by=keeper)
    assert len(done) == 2
    for model in (EquipmentAssignment, Charge, OutgoingEmail, GuestLink):
        assert not model.objects.exists()


def with_email(enrolment, account=False):
    person, address = enrolment.person, f"p{enrolment.pk}@example.org"
    person.contact_email = address
    person.save(update_fields=["contact_email"])
    if account:
        Account.objects.create_personal(person, address)
        Account.objects.filter(person=person).update(status=Account.Status.ACTIVE)


def test_from_the_centre_with_the_switch_off_nobody_pays(login_as, keeper, activity, centre):  # noqa: F811
    for person in need(activity, "S"):
        with_email(person, account=True)
    says(enrolled(activity, "Dora"), "Aletes", size="40")  # el centre no en té tarifa
    client = login_as(keeper, AREA_ADMIN)
    url = bloc(activity, "centre")
    html = shown(client, url)
    text = re.sub(r"\s+", " ", html)
    assert "S'assignaran 3 coses a 3 participants, del centre «Centre inventat»" in text
    assert "Cap participant no ha de pagar res ni rep cap correu." in text and "12,00" not in text
    assert "Dora Prova: el centre no té cap tarifa vigent" in text
    assert client.post(url, {"pla": token(html)}).status_code == 303
    rows = EquipmentAssignment.objects.all()
    assert {(row.centre, row.cost_cents) for row in rows} == {(centre, 1000)} and len(rows) == 3
    assert not Charge.objects.exists() and not OutgoingEmail.objects.exists()


def test_from_the_centre_with_the_switch_on_one_charge_each_and_one_notice(
    login_as,
    keeper,  # noqa: F811
    activity,
    centre,
    switch_on,  # noqa: F811
):
    """RN-M03-11: un càrrec per lloguer. L'avís, un per participant, amb tot el que li toca; sense
    compte, l'enllaç de convidat de cada càrrec, que és el que el deixa pagar."""
    CentreRate.objects.create(
        centre=centre, label="Aletes", equipment_type=kind("Aletes"), cost_cents=300,
        member_price_cents=500, valid_from=JUNE, created_by=keeper,
    )  # fmt: skip
    ana, biel = need(activity, names=NAMES[:2])
    says(ana, "Aletes", size="40")
    with_email(ana, account=True)
    with_email(biel)
    client = login_as(keeper, AREA_ADMIN)
    url = bloc(activity, "centre")
    html = shown(client, url)
    assert "Es crearan 3 càrrecs, un per cada cosa que es cobra" in html and "12,00" in html
    RolePermission.objects.filter(
        role__code=R.EQUIPMENT_MANAGER, permission_code="equipment.field.participant_price"
    ).delete()  # C4: sense, cap import
    assert "12,00" not in shown(client, url)
    assert client.post(url, {"pla": token(html)}).status_code == 303
    amounts = {(c.person, c.amount_cents) for c in Charge.objects.all()}
    assert amounts == {(ana.person, 1200), (ana.person, 500), (biel.person, 1200)}
    notice = OutgoingEmail.objects.get(person=ana.person)
    assert notice.template == rental_charges.NOTICE_TEMPLATE
    assert "Aletes, Jaquet" in notice.body_text and "17,00" in notice.body_text
    assert "/pagaments/" not in notice.body_text  # l'inici, on hi ha tots dos
    assert GuestLink.objects.get().person == biel.person
    assert OutgoingEmail.objects.filter(person=biel.person).count() == 1


def test_turning_the_switch_on_in_between_does_not_charge_by_surprise(
    keeper,  # noqa: F811
    activity,
    centre,
    monkeypatch,
):
    need(activity)
    before = bulk.plan(activity, bulk.CENTRE).token
    monkeypatch.setattr(rental_charges, "enabled", lambda: True)
    with pytest.raises(ValidationError, match="Mentrestant"):
        bulk.confirm(activity, bulk.CENTRE, before, by=keeper)
    assert not EquipmentAssignment.objects.exists()


def test_without_a_usual_centre_it_says_so(login_as, keeper, activity):  # noqa: F811
    need(activity)
    html = shown(login_as(keeper, AREA_ADMIN), bloc(activity, "centre"))
    assert "el lloc de l'activitat no té cap centre habitual" in html
    assert "Lloga'ls al centre" not in html


def test_it_needs_mt6_on_the_activity(login_as, make_admin, manager, activity):  # noqa: F811
    """RN-M03: l'instructor, només a les activitats on fa classe; amb MT7 i sense MT6, res."""
    need(activity)
    teacher = make_admin(R.INSTRUCTOR)
    client = login_as(teacher, AREA_ADMIN)
    url = bloc(activity, "club")
    assert client.get(url).status_code == client.post(url).status_code == 404
    a_session(manager, activity, JUNE, teacher.person)
    assert client.get(url).status_code == 200
    assert client.get(bloc(activity, "x")).status_code == 404
    RolePermission.objects.filter(
        role__code=R.INSTRUCTOR, permission_code=assignments.ASSIGN
    ).delete()
    html = shown(client, page(activity))
    assert "Ana" in html and "bloc=" not in html
    assert client.get(url).status_code == client.post(url).status_code == 404
    with pytest.raises(Http404):
        bulk.confirm(activity, bulk.CLUB, bulk.plan(activity, bulk.CLUB).token, by=teacher)


def two_each(activity, *names):
    asks(activity, "Jaquet", quantity=2)
    return need(activity, names=names)


def test_from_the_club_it_gives_all_the_units_there_are(login_as, keeper, activity):  # noqa: F811
    ana, biel = two_each(activity, *NAMES[:2])
    for _unit in range(3):
        jacket(keeper)
    client = login_as(keeper, AREA_ADMIN)
    url = bloc(activity, "club")
    html = shown(client, url)
    assert "S'assignaran 3 coses a 2 participants" in re.sub(r"\s+", " ", html)
    assert "1 es queda per assignar" in html and "Biel Prova: no queda cap peça lliure" in html
    assert client.post(url, {"pla": token(html)}).status_code == 303
    rows = EquipmentAssignment.objects.all()
    assert (rows.filter(enrolment=ana).count(), rows.filter(enrolment=biel).count()) == (2, 1)
    assert "1 de 2 · talla M" in shown(client, page(activity))


@pytest.mark.usefixtures("switch_on")
def test_from_the_centre_only_the_units_missing_and_one_charge_each(keeper, activity, centre):  # noqa: F811
    ana, biel = two_each(activity, *NAMES[:2])
    with_email(ana, account=True)
    assignments.assign_club(biel, jacket(keeper), by=keeper)
    plan = bulk.plan(activity, bulk.CENTRE)
    assert (len(plan.lines), plan.people, plan.charged) == (3, 2, 3)
    assert bulk.confirm(activity, bulk.CENTRE, plan.token, by=keeper) == 3
    assert sorted(c.person.first_name for c in Charge.objects.all()) == ["Ana", "Ana", "Biel"]
    assert "2 × Jaquet" in OutgoingEmail.objects.get(person=ana.person).body_text


@pytest.mark.parametrize(("status", "allowed"), [("closed", 0), ("cancelled", 0), ("done", 1)])
def test_a_closed_or_cancelled_activity_has_no_bulk(login_as, keeper, activity, status, allowed):  # noqa: F811
    need(activity, names=NAMES[:1])
    jacket(keeper)
    before = bulk.plan(activity, bulk.CLUB).token
    # Sense passar pel servei: l'inscrit continua confirmat i només compta l'estat.
    Activity.objects.filter(pk=activity.pk).update(
        status=status, cancellation_reason="Mala mar (inventat)."
    )
    client = login_as(keeper, AREA_ADMIN)
    assert ("bloc=" in shown(client, page(activity))) == bool(allowed)
    response = client.post(bloc(activity, "club"), {"pla": before})
    assert response.status_code == (303 if allowed else 200)
    if not allowed:
        html = unescape(main_of(response.content.decode()))
        assert "tancada econòmicament. No s'ha desat res." in html and 'type="submit"' not in html
    assert EquipmentAssignment.objects.count() == allowed


def test_who_no_longer_wants_it_stays_out_until_somebody_gives_it(login_as, keeper, activity):  # noqa: F811
    ana, biel = need(activity, names=NAMES[:2])
    pieces = [jacket(keeper) for _unit in range(3)]
    client = login_as(keeper, AREA_ADMIN)
    logged = {}
    for student, data in ((ana, {"ja_no_el_vol": "on"}), (biel, {"motiu": "Peça equivocada."})):
        row = assignments.assign_club(student, pieces[0], by=keeper)
        cancel = reverse("administration:equipment_assignment_cancel", args=[activity.pk, row.pk])
        assert client.post(cancel, {}).status_code == 200  # sense motiu, res
        assert client.post(cancel, data).status_code == 303
        logged[student.pk] = AuditEntry.objects.filter(action=handover.STATUS_CHANGED).latest("pk")
    assert logged[ana.pk].reason == "Ja no el vol"
    plan = bulk.plan(activity, bulk.CLUB)
    assert [line.enrolment for line in plan.lines] == [biel]
    assert [(line.enrolment, line.why) for line in plan.skipped] == [(ana, "ja no el volia")]
    # A mà, sí; i si n'hi falta una altra, ara torna a entrar-hi.
    assignments.assign_club(ana, pieces[1], by=keeper)
    asks(activity, "Jaquet", quantity=2)
    assert ana in [line.enrolment for line in bulk.plan(activity, bulk.CLUB).lines]


@pytest.mark.usefixtures("switch_on")
def test_the_charges_text_says_what_will_happen(login_as, keeper, activity, centre):  # noqa: F811
    ana, _biel = need(activity, names=NAMES[:2])
    with_email(ana, account=True)
    client = login_as(keeper, AREA_ADMIN)
    text = re.sub(r"\s+", " ", shown(client, bloc(activity, "centre")))
    assert "Es crearan 2 càrrecs" in text and "excepte qui no té correu: Biel Prova." in text
    CentreRate.objects.update(member_price_cents=0, non_member_price_cents=0)
    text = re.sub(r"\s+", " ", shown(client, bloc(activity, "centre")))
    assert "Cap participant no ha de pagar res ni rep cap correu." in text
    assert "càrrec" not in text


def test_what_was_asked_and_how_many_are_part_of_what_was_shown(keeper, activity, centre):  # noqa: F811
    need(activity, names=NAMES[:1])
    seen = {bulk.plan(activity, bulk.CENTRE).token}
    EquipmentNeed.objects.update(size="L")
    seen.add(bulk.plan(activity, bulk.CENTRE).token)
    EquipmentNeed.objects.update(size="", litres=12)
    seen.add(bulk.plan(activity, bulk.CENTRE).token)
    asks(activity, "Jaquet", quantity=2)
    seen.add(bulk.plan(activity, bulk.CENTRE).token)
    assert len(seen) == 4


@pytest.mark.usefixtures("switch_on")
def test_if_the_third_notice_fails_nothing_is_left(keeper, activity, centre, monkeypatch):  # noqa: F811
    ana, biel, carla = need(activity)
    with_email(ana, account=True)
    with_email(biel)  # sense compte: un enllaç de convidat
    with_email(carla)
    sent, real = [], rental_charges.notify

    def the_third_fails(rows):
        if len(sent) == 2:
            assert OutgoingEmail.objects.count() == 2 and GuestLink.objects.count() == 1
            raise RuntimeError("Error inventat.")
        sent.append(real(rows))

    monkeypatch.setattr(rental_charges, "notify", the_third_fails)
    now = bulk.plan(activity, bulk.CENTRE)
    with pytest.raises(RuntimeError):
        bulk.confirm(activity, bulk.CENTRE, now.token, by=keeper)
    for model in (EquipmentAssignment, Charge, GuestLink, OutgoingEmail):
        assert not model.objects.exists()


class TestTwoAtOnce(CommittedDataTestCase):
    def test_criterion_1_the_second_gets_a_clear_message_and_saves_nothing(self):
        """Dues activitats els mateixos dies i una sola peça M: tots dos plans la porten
        (RN-M03-02). Cadascuna en demana una altra, lliure, que el segon tampoc no desa."""
        account = _committed_manager()
        AccountRole.objects.create(
            admin_account=account, role=Role.objects.get(code=R.EQUIPMENT_MANAGER)
        )
        for size in "MSL":
            jacket(account, size)
        activities = [outing(account), outing(account)]
        for activity, other in zip(activities, "SL", strict=True):
            need(activity, names=NAMES[:1])
            need(activity, other, names=NAMES[1:2])
        plans = [bulk.plan(activity, bulk.CLUB) for activity in activities]
        assert [len(plan.lines) for plan in plans] == [2, 2]
        plan_now, both = bulk.plan, threading.Barrier(2, timeout=60)

        def together(*args):  # cap dels dos no desa res fins que tots dos han tornat a fer el pla
            now = plan_now(*args)
            both.wait()
            return now

        def confirms(activity, plan):
            def run():
                try:
                    return bulk.confirm(activity, bulk.CLUB, plan.token, by=account)
                except ValidationError as error:
                    return " ".join(error.messages)

            return run

        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(bulk, "plan", together)
            results = run_together(
                [confirms(*pair) for pair in zip(activities, plans, strict=True)]
            )
        assert 2 in results
        (message,) = (result for result in results if result != 2)
        assert message.startswith("No s'ha desat res. Jaquet, Ana Prova: Aquesta peça ja és")
        winner = activities[results.index(2)]
        assert {row.activity for row in EquipmentAssignment.objects.all()} == {winner}
        assert EquipmentAssignment.objects.count() == 2
