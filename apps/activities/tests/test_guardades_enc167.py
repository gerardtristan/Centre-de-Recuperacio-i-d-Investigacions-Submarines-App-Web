# ruff: noqa: F811
"""ENC-167 (decisió 134; RN-M02-72): guardar una activitat. Només dades inventades."""

import json
import time

import pytest
from django.test import Client
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.accounts.sessions import AREA_SESSION_KEY, AUTH_AT_SESSION_KEY
from apps.activities import saved, states
from apps.activities.models import Activity, OutingType, SavedActivity
from apps.core import privacy
from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)

from .helpers import REASON, a_member, an_open_course, an_open_outing, an_outing
from .test_attendance import manager  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
LIST = reverse("activities:saved")
TAKE_OVER = reverse("activities:saved_take_over")
NOBODY = 987654


def press(client, pk, action="guarda", **data):
    return client.post(reverse("activities:save", args=[pk]), {"accio": action, **data})


def titles(client):
    return {row["title"] for row in client.get(LIST).context["rows"]}


@pytest.fixture
def login_as():
    """Un navegador per sessió: aquí n'hi ha més d'una alhora."""

    def login(account, area):
        browser = Client()
        browser.force_login(account)
        session = browser.session
        session.update({AREA_SESSION_KEY: area, AUTH_AT_SESSION_KEY: time.time()})
        session.save()
        return browser

    return login


@pytest.fixture
def me(login_as):
    account = a_member("Sòcia")
    return account, login_as(account, AREA_PERSONAL)


def test_only_who_saved_it_sees_the_list(me, login_as, client, make_admin, manager):
    """Criteri 1."""
    account, mine = me
    outing = an_open_outing(manager, title="Sortida guardada")
    for _click in range(2):  # el segon clic no fa res
        response = press(mine, outing.pk, des_de="fitxa")
        assert response.status_code == 303
        assert response["Location"] == reverse("activities:public_detail", args=[outing.pk])
    assert SavedActivity.objects.count() == 1 and titles(mine) == {"Sortida guardada"}
    assert "no-store" in mine.get(LIST)["Cache-Control"]
    other = login_as(a_member("Altra"), AREA_PERSONAL)
    assert titles(other) == set()
    press(other, outing.pk, "treu")  # només treu la seva
    assert titles(mine) == {"Sortida guardada"}
    admin = login_as(make_admin(Role.Code.ADMINISTRATOR), AREA_ADMIN)
    assert admin.get(LIST).status_code != 200
    assert client.get(LIST).status_code == press(client, outing.pk).status_code == 302
    press(mine, outing.pk, "treu")
    assert titles(mine) == set() and not SavedActivity.objects.exists()


def test_the_public_pages_offer_the_button_only_with_a_personal_session(me, client, manager):
    outing = an_open_outing(manager, title="Sortida guardada")
    pages = reverse("activities:public_list"), reverse("activities:public_detail", args=[outing.pk])
    url = reverse("activities:save", args=[outing.pk])
    for page in pages:
        assert url not in client.get(page).content.decode()
    account, mine = me
    for page in pages:
        assert 'value="guarda"' in mine.get(page).content.decode()
    saved.save(account.person, outing.pk)
    for page in pages:
        response = mine.get(page)
        assert 'value="treu"' in response.content.decode()
        assert "no-store" in response["Cache-Control"]
    assert press(mine, outing.pk, "treu", des_de="llista")["Location"] == pages[0]


def test_the_ones_in_the_browser_move_to_the_account(me, client, manager):
    """Criteri 2: el servidor. Esborrar-les del navegador ho fa el navegador, amb la resposta."""
    account, mine = me
    first, second = (an_open_outing(manager, title=f"Sortida {n}") for n in (1, 2))
    draft = an_outing(manager)
    saved.save(account.person, first.pk)
    ids = [first.pk, second.pk, second.pk, draft.pk, NOBODY, "x", "9" * 40, ""]
    response = mine.post(TAKE_OVER, {"id": ids})
    assert (response.status_code, response.content) == (204, b"")  # no diu quines
    assert saved.saved_pks(account.person) == {first.pk, second.pk}
    assert mine.post(TAKE_OVER, {"id": [draft.pk]}).status_code == 204
    assert client.post(TAKE_OVER, {"id": [first.pk]}).status_code == 302


def test_a_cancelled_done_or_withdrawn_one_shows_its_state(me, manager):
    """Criteri 3."""
    account, mine = me
    names = ("Oberta", "Cancel·lada", "Feta", "Retirada", "Passada")
    rows = {name: an_open_outing(manager, title=f"Sortida {name}") for name in names}
    rows["Curs"] = an_open_course(manager)
    for row in rows.values():
        saved.save(account.person, row.pk)
    states.cancel(rows["Cancel·lada"], by=manager, reason=REASON)
    Activity.objects.filter(pk=rows["Feta"].pk).update(status="done")
    inside = OutingType.objects.create(
        name="De dins", on_web=False, default_department=rows["Retirada"].department
    )
    Activity.objects.filter(pk=rows["Retirada"].pk).update(outing_type=inside)
    Activity.objects.filter(pk=rows["Passada"].pk).update(
        starts_on="2026-05-01", ends_on="2026-05-01"
    )
    response = mine.get(LIST)
    shown = {row["pk"]: (row["status"], row["listed"]) for row in response.context["rows"]}
    assert shown == {
        rows["Oberta"].pk: ("Inscripcions obertes", True),
        rows["Curs"].pk: ("Inscripcions obertes", True),
        rows["Cancel·lada"].pk: ("Cancel·lada", False),
        rows["Feta"].pk: ("Feta", False),
        rows["Retirada"].pk: ("Ja no surt a la web", False),
        rows["Passada"].pk: ("Ja ha passat", False),
    }
    html = main_of(response.content.decode())
    assert REASON not in html
    link = 'href="{}"'.format
    assert link(reverse("activities:public_detail", args=[rows["Oberta"].pk])) in html
    assert link(reverse("activities:public_detail", args=[rows["Cancel·lada"].pk])) not in html
    press(mine, rows["Cancel·lada"].pk, "treu", des_de="fitxa")  # sempre es pot treure
    assert rows["Cancel·lada"].pk not in saved.saved_pks(account.person)


def test_the_list_does_not_query_per_row(me, manager, django_assert_num_queries):
    account, _mine = me
    for _n in range(4):
        saved.save(account.person, an_open_outing(manager).pk)
    with django_assert_num_queries(2):
        assert len(saved.saved_list(account.person)) == 4


def test_an_unpublished_one_answers_as_if_it_did_not_exist(me, manager):
    """Criteri 4."""
    _account, mine = me
    draft, cancelled = an_outing(manager), an_open_outing(manager)
    states.cancel(cancelled, by=manager, reason=REASON)
    answers = [press(mine, pk) for pk in (draft.pk, cancelled.pk, NOBODY, 9**30)]
    assert {response.status_code for response in answers} == {404}
    # Treure tampoc no diu si existeix.
    gone = [press(mine, pk, "treu", des_de="fitxa") for pk in (draft.pk, NOBODY)]
    assert {(r.status_code, r["Location"]) for r in gone} == {(303, LIST)}
    assert press(mine, draft.pk, "altra").status_code == 404
    assert not SavedActivity.objects.exists()


def test_gdpr_the_copy_has_them_and_erasure_deletes_them(me, make_admin, manager):
    """Criteri 5, i el dret d'accés."""
    account, _mine = me
    outing = an_open_outing(manager, title="Sortida guardada")
    other = a_member("Altra").person
    for person in (account.person, other):
        saved.save(person, outing.pk)
    copy = privacy.export_person(account.person)["activitats"]["activitats_guardades"]
    assert [row["activitat"] for row in copy] == ["Sortida guardada"]
    privacy.anonymise_person(account.person, by=make_admin(Role.Code.ADMINISTRATOR))
    assert list(SavedActivity.objects.values_list("person", flat=True)) == [other.pk]


def test_nobody_is_told_who_saved_it(me, login_as, make_admin, manager):
    """Criteri 6: ni el registre, ni l'administració, ni el resum de l'esborrat, ni la còpia de
    dades d'una altra persona."""
    account, mine = me
    outing = an_open_outing(manager, title="Sortida de prova")
    admin = login_as(make_admin(Role.Code.ADMINISTRATOR), AREA_ADMIN)
    pages = [
        reverse("administration:activity_detail", args=[outing.pk]),
        reverse("administration:activity_participants", args=[outing.pk]),
        reverse("administration:activities"),
    ]
    before = AuditEntry.objects.count(), privacy.describe(account.person)
    press(mine, outing.pk)
    mine.post(TAKE_OVER, {"id": [outing.pk]})
    press(mine, outing.pk, "treu")
    press(mine, outing.pk)
    assert (AuditEntry.objects.count(), privacy.describe(account.person)) == before
    for page in pages:
        html = main_of(admin.get(page).content.decode())
        assert "uardad" not in html and "Sòcia" not in html, page
    responsible = outing.responsible
    assert "Sòcia" not in json.dumps(privacy.export_person(responsible), default=str)


def test_htmx_gets_no_page(me, manager):
    _account, mine = me
    outing = an_open_outing(manager)
    url = reverse("activities:save", args=[outing.pk])
    response = mine.post(url, {"accio": "guarda"}, headers={"HX-Request": "true"})
    assert response.status_code == 204
    assert mine.get(url).status_code == 405
