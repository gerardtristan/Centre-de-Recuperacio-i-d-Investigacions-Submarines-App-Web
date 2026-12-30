"""ENC-153 (b, 2; RN-M01-110): les activitats, els participants i els diners de la cerca global.
L'import, la referència i el nom de qui paga, amb el seu permís i sense; i l'instructor, només el
que és seu. Només dades inventades."""

import pytest
from django.urls import reverse

from apps.activities.models import Activity, Enrolment, Session
from apps.activities.tests.helpers import at, outing_data
from apps.core.models import Person
from apps.core.money import euros
from apps.core.tests.test_search_people_enc153b import C2, P4, P24, P25, search_as  # noqa: F401
from apps.core.tests.test_search_permissions import (  # noqa: F401 (fixtures)
    R,
    admin_client,
    give,
    member,
    recent,
    results,
    world,
)
from apps.treasury import views as treasury
from apps.treasury.references import transfer_reference

pytestmark = pytest.mark.django_db
AC7, AC8 = "activities.manage", "activities.participants.view"
B6, T1, T9, P10 = "payments.view", "treasury.view", "treasury.export", "members.fees.view"


# --- Activitats i participants --------------------------------------------------------------------


def test_an_activity_by_title_place_and_day(search_as, world):  # noqa: F811
    url = reverse("administration:activity_detail", args=[world.outing.pk])
    row = ("Nocturna", "14/06/2027 · Illes Medes", url)
    for text in ("nocturna", "illes MEDES", "14/06/2027", "14-6-27", "medes 14/06/2027"):
        assert search_as("activities", text, AC7) == [row], text
    assert search_as("activities", "nocturna 15/06/2027", AC7) == []


@pytest.fixture
def taught(world, make_admin, make_person):  # noqa: F811
    """Un curs amb un alumne confirmat i un en espera, i l'instructor que hi fa classe."""
    teacher = make_admin(R.INSTRUCTOR)
    course = Activity.objects.create(
        **outing_data(world.outing.place, title="Bateig seu", status="open")
    )
    session = Session.objects.create(
        activity=course, kind="sea", starts_at=at(9), ends_at=at(11), place=world.outing.place
    )
    session.instructors.add(teacher.person)
    for first, status in (("Alumna", "confirmed"), ("Espera", "pending_payment")):
        Enrolment.objects.create(
            activity=course, person=make_person(first, "Inventat"), status=status,
            channel="account", price_kind="member", price_cents=4500, created_at=at(8),
        )  # fmt: skip
    return admin_client(teacher), course, session


def test_an_instructor_only_finds_the_people_and_the_activities_of_the_own_sessions(taught):
    client, course, session = taught
    url = reverse("administration:activity_participants", args=[course.pk])
    assert client.get(url).status_code == 200
    found = [(r.title, r.url) for r in results(client, "inventat")]
    assert found == [("Alumna Inventat", url)]  # ni en Pol, ni qui és en espera, ni cap soci
    assert [r.title for r in results(client, "medes")] == ["Bateig seu"]
    for text in ("aina", "pol", "nocturna", "42", "600333444", "quota inventada", "12345"):
        assert results(client, text) == [], text
    Activity.objects.filter(pk=course.pk).update(status="draft")
    assert results(client, "medes") == []
    Activity.objects.filter(pk=course.pk).update(status="open")
    Session.objects.filter(pk=session.pk).update(cancelled=True, cancellation_reason="Prova")
    assert results(client, "medes") == results(client, "inventat") == []


def test_who_has_both_lists_of_people_does_not_get_them_twice(search_as):  # noqa: F811
    assert len(search_as("participants", "pol", AC8, P4)) == 1
    assert search_as("participants", "pol", AC8, P4, P24) == []


# --- Diners ---------------------------------------------------------------------------------------


def test_the_payer_needs_p4(search_as, world):  # noqa: F811
    url = reverse("administration:payments_detail", args=[world.attempt.pk])
    for text in ("quota inventada", "1.234,50 €", "1234,50"):
        [(title, detail, where)] = search_as("payments", text, B6)
        assert (title, where) == ("Quota inventada", url)
        assert detail.startswith(euros(123450)) and "Aina" not in detail
    assert search_as("payments", "aina", B6) == []
    assert search_as("payments", "aina", B6, P4)[0][1].endswith("Aina Inventada")


def test_the_number_of_a_member_in_a_concept_needs_p4(search_as, world):  # noqa: F811
    charge = world.attempt.charge
    type(charge).objects.filter(pk=charge.pk).update(kind="card", concept="Carnet físic, soci 42")
    assert search_as("payments", "soci 42", B6) == []
    assert search_as("payments", "carnet", B6)[0][0] == "Carnet físic"
    assert search_as("payments", "soci 42", B6, P4)[0][0] == "Carnet físic, soci 42"


def test_the_transfer_reference_needs_t1(search_as, world):  # noqa: F811
    for key, charge in (("payments", world.attempt.charge), ("charges", world.charge)):
        reference = transfer_reference(charge).lower()
        assert search_as(key, reference, B6, P4) == []
        assert len(search_as(key, reference, B6, P4, T1)) == 1


def test_a_charge_opens_the_file_of_the_person(search_as, world, make_person):  # noqa: F811
    url = reverse("administration:member_detail", args=[world.member.pk])
    row = ("Càrrec inventat", f"{euros(6789)} · Pendent · Aina Inventada", url)
    for text in ("carrec inventat", "67,89", "aina"):
        assert search_as("charges", text, B6, P4) == [row], text
        assert search_as("charges", text, B6) == search_as("charges", text, P4) == []
    charge = world.charge
    type(charge).objects.filter(pk=charge.pk).update(kind="fee")
    assert search_as("charges", "67,89", B6, P4) == []  # una quota, P10
    assert len(search_as("charges", "67,89", B6, P4, P10)) == 1
    type(charge).objects.filter(pk=charge.pk).update(kind="licence", person=world.guest)
    assert search_as("charges", "67,89", B6, P4) == []  # la fitxa d'un no soci, P24
    [(_t, _d, where)] = search_as("charges", "67,89", B6, P4, P24)
    assert where == reverse("administration:non_member_detail", args=[world.guest.pk])


def test_a_movement_opens_the_list_on_its_day_without_the_text(search_as, world):  # noqa: F811
    account = world.movement.account_id
    url = reverse("administration:treasury_movements")
    where = f"{url}?des_de=2026-11-13&fins_a=2026-11-13&account={account}"
    row = ("Ajust d'arqueig", f"−{euros(4321)} · 13/11/2026 · Caixa", where)
    for text in ("arqueig", "43,21", "-43,21"):
        assert search_as("movements", text, T1) == [row], text
        assert search_as("movements", text, B6, P4) == []


def test_the_provider_reference_of_a_movement_needs_t9(search_as, monkeypatch):  # noqa: F811
    asked, real = [], treasury._filtered

    def spy(data, *, can_export):
        asked.append(can_export)
        return real(data, can_export=can_export)

    monkeypatch.setattr(treasury, "_filtered", spy)
    search_as("movements", "arqueig", T1)
    search_as("movements", "arqueig", T1, T9)
    assert asked == [False, True]


def test_an_anonymised_person_is_not_found_by_the_name(search_as, world):  # noqa: F811
    people = [world.member.person_id, world.guest.pk]
    for number, pk in enumerate(people, start=777):
        Person.objects.filter(pk=pk).update(status="anonymised", anonymous_ref=f"A-0{number}")
    assert search_as("participants", "inventat", AC8) == []
    assert search_as("payments", "aina", B6, P4) == search_as("charges", "aina", B6, P4) == []
    assert search_as("payments", "quota", B6, P4)[0][1].endswith("A-0777")


def test_without_the_permissions_of_the_money_an_amount_finds_nothing(make_admin, world):  # noqa: F811
    client = admin_client(make_admin(R.SHOP_MANAGER))
    give(R.SHOP_MANAGER, P4, P24, P25, C2, AC7, AC8, P10)
    for text in ("1234,50", "67,89", "43,21", "quota inventada", "arqueig"):
        assert results(client, text) == [], text


# --- Els títols de les fitxes ---------------------------------------------------------------------


def test_the_titles_of_the_files_need_the_permission_of_the_screen(make_admin, world):  # noqa: F811
    client = admin_client(make_admin(R.SHOP_MANAGER))
    pages = [
        ("activity_detail", world.outing.pk, "Nocturna", AC7),
        ("activity_participants", world.outing.pk, "Participants · Nocturna", AC8),
        ("payments_detail", world.attempt.pk, "Pagament de Quota inventada", B6),
    ]
    for name, pk, title, code in pages:
        url, gone = (reverse(f"administration:{name}", args=[key]) for key in (pk, 10**9))
        give(R.SHOP_MANAGER, code)
        assert recent(client, url, gone) == [(title, url)]
        assert client.get(url).status_code == 200
        give(R.SHOP_MANAGER, P10)
        assert recent(client, url) == []
        assert client.get(url).status_code == 404


def test_the_titles_of_what_an_instructor_opens(taught, world):  # noqa: F811
    client, course, _session = taught
    own, other = (
        reverse("administration:activity_participants", args=[a.pk]) for a in (course, world.outing)
    )
    detail = reverse("administration:activity_detail", args=[course.pk])
    assert recent(client, own, other, detail) == [("Participants · Bateig seu", own)]
