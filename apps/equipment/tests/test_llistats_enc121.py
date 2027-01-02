"""ENC-121 (c), decisió 134: l'inventari i les revisions amb el servei comú de llistats (ENC-120).
El número de cada prova és el del criteri d'acceptació. Només dades inventades."""

import datetime

import pytest
from django.db import connection
from django.db.models import Q
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.core.models import Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import inventory, reviews
from apps.equipment.models import EquipmentItem, EquipmentReview, EquipmentType

pytestmark = pytest.mark.django_db
INVENTORY = reverse("administration:equipment_inventory")
REVIEWS = reverse("administration:equipment_reviews")
HTMX = {"HX-Request": "true"}


@pytest.fixture
def keeper(make_admin):  # noqa: F811
    return make_admin(Role.Code.EQUIPMENT_MANAGER)


@pytest.fixture
def staff(login_as, keeper):
    return login_as(keeper, AREA_ADMIN)


def day(days):
    return timezone.localdate() + datetime.timedelta(days=days)


@pytest.fixture
def items(keeper):
    """Un jaquet i dues ampolles, amb l'alta al mig de la nit: UTC no diu el mateix dia."""
    found = {}
    for code, kind, extra, added in (
        ("MAT-0001", "Jaquet", {"size": "M"}, (2026, 5, 9, 21, 59)),  # 23.59 del dia 9
        ("MAT-0002", "Ampolla", {"litres": 12, "next_review_on": day(-3)}, (2026, 5, 9, 22, 1)),
        ("MAT-0003", "Ampolla", {"litres": 15, "next_review_on": day(5)}, (2026, 5, 11, 10, 0)),
    ):
        item = inventory.create_item(
            equipment_type=EquipmentType.objects.get(name=kind), code=code, by=keeper, **extra
        )
        when = datetime.datetime(*added, tzinfo=datetime.UTC)
        EquipmentItem.objects.filter(pk=item.pk).update(created_at=when)
        found[code] = item
    return found


@pytest.fixture
def scheduled(items, keeper):
    return [
        reviews.schedule_review(items[code], kind=kind, due_on=day(days), by=keeper)
        for code, kind, days in (
            ("MAT-0001", "other", 1),
            ("MAT-0002", "visual_inspection", 9),
            ("MAT-0003", "hydrostatic_test", 4),
        )
    ]


def codes(response):
    """Els últims números dels codis de la llista, en ordre."""
    assert response.status_code == 200
    rows = response.context["listing"].page
    return [int(getattr(row, "item", row).code[-4:]) for row in rows]


def due(response):
    return [int(item.code[-4:]) for item in response.context["due"]]


def search(staff, url, text, **data):
    return staff.post(url, {"ordre": "", "q": text, **data})


@pytest.mark.parametrize(
    ("text", "expected"),
    [("mat-0002", [2]), ("AMPÒLLA", [3, 2]), ("0003 ampolla", [3]), ("res", [])],
)
def test_1_inventory_search(staff, items, text, expected):
    assert codes(search(staff, INVENTORY, text)) == expected


def test_1_inventory_dates_in_local_time(staff, items):
    one_day = {"des_de": "2026-05-10", "fins_a": "2026-05-10"}
    assert codes(staff.get(INVENTORY, one_day)) == [2]
    assert codes(staff.get(INVENTORY, {"fins_a": "2026-05-09"})) == [1]


@pytest.mark.parametrize(
    ("order", "expected"),
    [("", [3, 2, 1]), ("codi", [1, 2, 3]), ("-tipus", [1, 3, 2]), ("revisio", [2, 3, 1]),
     ("estat", [3, 2, 1]), ("notes", [3, 2, 1])],
)  # fmt: skip
def test_1_inventory_order(staff, items, keeper, order, expected):
    inventory.change_status(items["MAT-0001"], "in_review", by=keeper)
    inventory.change_status(items["MAT-0002"], "retired", by=keeper, reason="Fuita")
    assert codes(staff.get(INVENTORY, {"ordre": order})) == expected


def test_1_a_lent_piece_is_sorted_as_it_is_read(staff, items, monkeypatch):
    lent = lambda rows: rows.annotate(in_use=Q(code="MAT-0001"))  # noqa: E731
    monkeypatch.setattr(inventory, "with_use", lent)
    page = staff.get(INVENTORY, {"ordre": "-estat"})  # «En ús» i, després, «Disponible»
    assert codes(page) == [1, 3, 2] and "En ús" in main_of(page.content.decode())


def test_1_reviews_search_filters_both_tables(staff, scheduled):
    page = search(staff, REVIEWS, "ampolla")
    assert (due(page), codes(page)) == ([2, 3], [3, 2])
    page = search(staff, REVIEWS, "MAT-0003")
    assert (due(page), codes(page)) == ([3], [3])
    assert "1 peça que venç · 1 revisió oberta" in main_of(page.content.decode())


def test_1_reviews_dates(staff, scheduled):
    page = staff.get(REVIEWS, {"des_de": day(4).isoformat(), "fins_a": day(5).isoformat()})
    assert (due(page), codes(page)) == ([3], [3])


@pytest.mark.parametrize(
    ("order", "expected"),
    [("", [1, 3, 2]), ("-prevista", [2, 3, 1]), ("peca", [1, 2, 3]), ("revisio", [2, 3, 1]),
     ("notes", [1, 3, 2])],
)  # fmt: skip
def test_1_reviews_order(staff, scheduled, order, expected):  # d'entrada, la que toca abans
    assert codes(staff.get(REVIEWS, {"ordre": order})) == expected


def test_2_the_overdue_filter_stays_with_the_search(staff, scheduled):
    assert due(staff.get(REVIEWS, {"estat": "vencudes"})) == [2]  # l'enllaç de l'Inici
    response = staff.post(
        REVIEWS, {"ordre": "peca", "q": "ampolla", "estat": "vencudes"}, headers=HTMX
    )
    assert (due(response), codes(response)) == ([2], [2, 3])
    assert response["HX-Replace-Url"] == f"{REVIEWS}?estat=vencudes&ordre=peca"
    assert "ampolla" not in str(response.headers).lower()


@pytest.mark.parametrize(("estat", "what"), [("vencudes", [2]), ("aviat", [3])])
def test_2_the_filter_only_shows_the_pieces_that_are_due(staff, scheduled, estat, what):
    """MAN-91: «Peces que vencen» és un filtre de peces, i les revisions obertes no ho són."""
    page = staff.get(REVIEWS, {"estat": estat})
    html = main_of(page.content.decode())
    assert due(page) == what and "1 peça que venç" in html
    assert "<h2>Revisions obertes</h2>" not in html and "3 revisions obertes" not in html
    everything = main_of(staff.get(REVIEWS).content.decode())
    assert "<h2>Revisions obertes</h2>" in everything and "3 revisions obertes" in everything


@pytest.mark.parametrize("url", [INVENTORY, REVIEWS])
def test_the_other_form_of_the_page_still_shows_its_errors(staff, items, url):
    html = main_of(staff.post(url, {"tipus": "", "notes": "x"}).content.decode())
    assert "data-errata" in html
    assert search(staff, url, "ampolla").context["form"].errors == {}  # una cerca no desa res
    assert EquipmentItem.objects.count() == 3 and not EquipmentReview.objects.exists()


def test_who_only_looks_can_search_and_not_add(staff, items, monkeypatch):
    monkeypatch.setattr("apps.equipment.views_inventory.allowed", lambda *args: False)
    assert codes(search(staff, INVENTORY, "ampolla")) == [3, 2]
    jacket = EquipmentType.objects.get(name="Jaquet")
    assert staff.post(INVENTORY, {"tipus": jacket.pk, "talla": "M"}).status_code == 404
    assert EquipmentItem.objects.count() == 3


@pytest.mark.parametrize("url", [INVENTORY, REVIEWS])
def test_without_the_permission_a_search_is_not_found(login_as, make_admin, url):  # noqa: F811
    secretary = login_as(make_admin(Role.Code.SECRETARY), AREA_ADMIN)
    assert secretary.post(url, {"ordre": "", "q": "ampolla"}).status_code == 404


@pytest.mark.parametrize("url", [INVENTORY, REVIEWS])
def test_the_number_of_queries_does_not_grow_with_the_rows(staff, keeper, scheduled, url):
    def queries():
        with CaptureQueriesContext(connection) as captured:
            assert codes(search(staff, url, "ampolla"))
        return len(captured)

    queries()
    few = queries()
    for _n in range(5):
        item = inventory.create_item(
            equipment_type=EquipmentType.objects.get(name="Ampolla"), litres=12, by=keeper,
            next_review_on=day(2),
        )  # fmt: skip
        reviews.schedule_review(item, kind="other", due_on=day(2), by=keeper)
    assert queries() == few
