"""ENC-121 (b) i ENC-145 (decisió 134): activitats, homologacions i historial de baixes amb el
servei comú de llistats: cerca, dates i ordre, i els filtres d'abans. Només dades inventades."""

import datetime

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.activities import cancellation, filings
from apps.activities.models import Activity, CertificationFiling, LeaveRequest, Place
from apps.core.models import Person, Role, RolePermission
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

from .helpers import a_course, a_member, a_place, an_outing, moment
from .test_cancellation import provider  # noqa: F401 (autouse)
from .test_filings import levels, padi_cert  # noqa: F401 (fixture)
from .test_sollicituds_baixa_p1136 import ask, decide

pytestmark = pytest.mark.django_db
R = Role.Code
D = datetime.date
ACTIVITIES = reverse("administration:activities")
FILINGS = reverse("administration:filings")
LEAVES = reverse("administration:leave_requests")
LEAVE_HISTORY = reverse("administration:leave_requests", kwargs={"vista": "historial"})
HTMX = {"HX-Request": "true"}


@pytest.fixture
def manager(make_admin):  # noqa: F811
    return make_admin(R.COURSES_MANAGER)


@pytest.fixture
def secretary(make_admin):  # noqa: F811
    return make_admin(R.SECRETARY)


def found(response, value):
    assert response.status_code == 200
    return [value(row) for row in response.context["listing"].page]


# --- Activitats -------------------------------------------------------------------------------


@pytest.fixture
def activities(manager, login_as):
    reef = a_place(manager)
    Place.objects.filter(pk=reef.pk).update(name="Cala Àgata (inventada)")
    for title, make, day, status, place in (
        ("Bateig de març", an_outing, D(2027, 3, 1), "draft", reef),
        ("Matinal d'apnea", an_outing, D(2027, 1, 10), "open", None),
        ("Curs d'apnea", a_course, D(2027, 1, 10), "open", None),
        ("Àncora i cap", an_outing, D(2027, 2, 5), "cancelled", reef),
    ):
        activity = make(manager, title=title)
        Activity.objects.filter(pk=activity.pk).update(
            starts_on=day, ends_on=day, status=status, place=place,
            place_text="" if place or make is a_course else "Local inventat",
            cancellation_reason="Motiu inventat." if status == "cancelled" else "",
        )  # fmt: skip
    client = login_as(manager, AREA_ADMIN)

    def titles(method="get", headers=None, url=ACTIVITIES, **data):
        response = getattr(client, method)(url, data, headers=headers)
        return found(response, lambda activity: activity.title)

    return titles


def test_activities_search_by_title_and_place(activities):
    assert activities("post", q="BATEIG de marc") == ["Bateig de març"]
    assert activities("post", q="agata") == ["Bateig de març"]
    assert activities("post", q="ancora") == []  # cancel·lada: fora del filtre per defecte
    assert activities("post", q="ancora", estat="totes") == ["Àncora i cap"]
    assert len(activities(q="bateig")) == 2  # a l'adreça, el text no fa res


def test_activities_dates_order_and_filters(activities):
    live = ["Matinal d'apnea", "Bateig de març"]
    assert activities() == live  # per data d'inici, sense les fetes ni les cancel·lades
    assert activities(estat="totes") == ["Matinal d'apnea", "Àncora i cap", "Bateig de març"]
    assert activities(estat="cancelled") == ["Àncora i cap"]
    assert activities(url=reverse("administration:courses")) == ["Curs d'apnea"]
    assert activities(des_de="2027-03-01", fins_a="2027-03-01") == ["Bateig de març"]
    assert activities(ordre="-inici") == live[::-1]
    assert activities(ordre="titol", estat="totes")[-1] == "Matinal d'apnea"
    assert activities(ordre="cost") == live


def test_an_old_saved_address_shows_no_error(manager, login_as):
    response = login_as(manager, AREA_ADMIN).get(ACTIVITIES, {"estat": "vives"})
    assert not response.context["listing"].form.errors
    assert "vives" not in response.context["listing"].address


# --- Homologacions ----------------------------------------------------------------------------


@pytest.fixture
def pending(levels, secretary, login_as):  # noqa: F811
    for first, last, number, day in (
        ("Núria", "García", "PADI-77", D(2027, 2, 1)),
        ("Biel", "Zamora", "PADI-12", D(2027, 1, 1)),
        ("Àlex", "Bosch", "PADI-30", D(2027, 3, 1)),
    ):
        person = a_member(first).person
        Person.objects.filter(pk=person.pk).update(last_name=last)
        cert = padi_cert(person, levels[0])
        type(cert).objects.filter(pk=cert.pk).update(number=number)
        now = timezone.make_aware(datetime.datetime.combine(day, datetime.time(0, 30)))
        filings.request_homologation(cert, by=secretary, now=now)
    client = login_as(secretary, AREA_ADMIN)

    def names(method="get", **data):
        response = getattr(client, method)(FILINGS, data)
        return found(response, lambda filing: filing.person.first_name)

    return names


def test_filings_search_dates_and_order(pending):
    assert pending() == ["Biel", "Núria", "Àlex"]  # l'ordre de petició, com sempre
    assert pending("post", q="garcia") == ["Núria"]
    assert pending("post", q="padi-30") == ["Àlex"]
    assert pending(des_de="2027-02-01", fins_a="2027-02-01") == ["Núria"]
    assert pending(ordre="persona") == ["Àlex", "Núria", "Biel"]
    assert pending(ordre="-demanada") == ["Àlex", "Núria", "Biel"]


def test_the_waiting_filter_goes_with_the_search_and_stays_in_the_address(
    pending, secretary, login_as
):
    long_ago = timezone.now() - datetime.timedelta(days=90)
    CertificationFiling.objects.filter(person__first_name__in=["Biel", "Núria"]).update(
        status="filed", filed_at=long_ago
    )
    assert pending(espera="1") == ["Biel", "Núria"]
    assert pending("post", espera="1", q="garcia") == ["Núria"]
    client = login_as(secretary, AREA_ADMIN)
    response = client.post(FILINGS, {"espera": "1", "q": "garcia"}, headers=HTMX)
    assert response["HX-Replace-Url"] == f"{FILINGS}?espera=1"


def test_an_anonymised_person_is_not_found(pending):
    Person.objects.filter(first_name="Núria").update(status="anonymised", anonymous_ref="A-9999")
    assert pending("post", q="garcia") == pending("post", q="padi-77") == []
    assert len(pending()) == 3


# --- Baixes: «Per respondre» i «Historial» (ENC-145) -----------------------------------------


@pytest.fixture
def leaves(manager, secretary):
    """Una d'acceptada, una de no acceptada, una que ja no cal respondre i una de pendent."""
    titles = ("Acceptada", "Refusada", "Ja no cal", "Oberta")
    made = {title: ask(manager, title=f"Sortida {title}")[0] for title in titles}
    decide(made["Acceptada"], secretary, True)
    decide(made["Refusada"], secretary, False)
    cancellation.cancel_enrolment(
        made["Ja no cal"].enrolment, by=manager, reason="Inventat.", now=moment(2027, 6, 1)
    )
    for day, leave in enumerate(made.values(), start=1):
        LeaveRequest.objects.filter(pk=leave.pk).update(created_at=moment(2027, 5, day))
    return made


def history(client, method="get", **data):
    response = getattr(client, method)(LEAVE_HISTORY, data)
    return found(response, lambda row: row.enrolment.activity.title.removeprefix("Sortida "))


@pytest.fixture
def closed_leaves(login_as, secretary, leaves):
    client = login_as(secretary, AREA_ADMIN)
    return lambda **data: history(client, **data)


@pytest.mark.parametrize(
    ("listing", "data", "expected"),
    [  # per l'etiqueta que es llegeix, no pel codi; el lloc escrit compta com el del catàleg
        ("activities", {"ordre": "estat"}, ["Àncora i cap", "Bateig de març", "Matinal d'apnea"]),
        ("activities", {"ordre": "lloc"}, ["Bateig de març", "Àncora i cap", "Matinal d'apnea"]),
        ("activities", {"ordre": "-lloc"}, ["Matinal d'apnea", "Àncora i cap", "Bateig de març"]),
        ("pending", {"ordre": "estat"}, ["Núria", "Àlex", "Biel"]),
        ("closed_leaves", {"ordre": "estat"}, ["Acceptada", "Ja no cal", "Refusada"]),
    ],
)
def test_the_other_orders_and_the_pages(listing, data, expected, request, monkeypatch):
    listed = request.getfixturevalue(listing)
    if listing == "activities":
        data = data | {"estat": "totes"}
    CertificationFiling.objects.filter(person__first_name="Biel").update(
        status="filed", filed_at=timezone.now()
    )
    assert listed(**data) == expected
    monkeypatch.setattr("apps.core.listing.PER_PAGE", 2)
    assert listed(**data) == expected[:2]
    assert listed(pagina="2", **data) == expected[2:]


def test_the_tabs_split_the_pending_from_the_closed_ones(login_as, secretary, leaves):
    client = login_as(secretary, AREA_ADMIN)
    page = client.get(LEAVES).content.decode()
    assert "Per respondre (1)</a>" in page
    assert "Sortida Oberta" in page and "Sortida Refusada" not in page
    assert "Per respondre (1)</a>" in client.get(LEAVE_HISTORY).content.decode()
    assert history(client) == ["Ja no cal", "Refusada", "Acceptada"]  # la més nova primer


def test_the_history_filters_searches_and_sorts(login_as, secretary, leaves):
    client = login_as(secretary, AREA_ADMIN)
    assert history(client, estat="accepted") == ["Acceptada"]
    assert history(client, estat="refused") == ["Refusada"]
    assert history(client, "post", q="sortida refus") == ["Refusada"]
    person = leaves["Acceptada"].enrolment.person
    Person.objects.filter(pk=person.pk).update(first_name="Núria", last_name="García")
    assert history(client, "post", q="nuria garcia") == ["Acceptada"]
    Person.objects.filter(pk=person.pk).update(status="anonymised", anonymous_ref="A-9999")
    assert history(client, "post", q="garcia") == []
    assert history(client, des_de="2027-05-02", fins_a="2027-05-02") == ["Refusada"]
    assert history(client, ordre="activitat") == ["Acceptada", "Ja no cal", "Refusada"]


def test_each_account_sees_the_history_only_with_ac31(login_as, make_admin, leaves):  # noqa: F811
    for role in R:
        account = make_admin(role)
        allowed = RolePermission.objects.filter(
            role__code=role, permission_code="activities.leave_requests.decide"
        ).exists()
        client = login_as(account, AREA_ADMIN)
        for method in ("get", "post"):
            status = getattr(client, method)(LEAVE_HISTORY).status_code
            assert (status == 404) is (not allowed), (role, method)
