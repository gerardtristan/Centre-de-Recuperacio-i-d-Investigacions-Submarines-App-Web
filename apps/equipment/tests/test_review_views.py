"""ENC-006 (c): registrar una revisió i veure les peces vençudes (T-M03-14; RN-M03-15; CA-M03-12;
MT11). Només dades inventades."""

import datetime

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_ADMIN
from apps.core.models import ClubDay, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.equipment import inventory, reviews
from apps.equipment.models import EquipmentReview, EquipmentType

pytestmark = pytest.mark.django_db
R = Role.Code
LIST = reverse("administration:equipment_reviews")


def page(review):
    return reverse("administration:equipment_review", args=[review.pk])


@pytest.fixture
def keeper(make_admin):  # noqa: F811
    return make_admin(R.EQUIPMENT_MANAGER)


def tank(by, days):
    return inventory.create_item(
        equipment_type=EquipmentType.objects.get(name="Ampolla"), litres=12, by=by,
        next_review_on=timezone.localdate() + datetime.timedelta(days=days),
    )  # fmt: skip


def test_overdue_and_soon_and_schedule(login_as, keeper):
    late, soon, far = tank(keeper, -3), tank(keeper, 5), tank(keeper, 300)
    client = login_as(keeper, AREA_ADMIN)
    html = main_of(client.get(LIST).content.decode()).split("Revisions obertes")[0]
    assert late.code in html and soon.code in html and far.code not in html  # el selector, a part
    assert "Vençuda" in html
    ClubDay.objects.create(date=timezone.localdate(), name="Festa inventada", kind="holiday")
    assert 'data-calendari="id_prevista"' in client.get(LIST).content.decode()  # ENC-170
    today = timezone.localdate().isoformat()
    data = {"peca": late.pk, "tipus": "hydrostatic_test", "prevista": today, "qui": "Taller"}
    response = client.post(LIST, data)
    review = EquipmentReview.objects.get()
    assert response.status_code == 303 and response["Location"] == page(review)
    told = client.get(page(review)).content.decode()
    assert "Festa inventada" in told and 'data-calendari="id_propera"' in told
    # Una segona revisió oberta de la mateixa peça, no.
    html = main_of(client.post(LIST, data).content.decode())
    assert "ja té una revisió oberta" in html


def test_send_and_close_ok_and_failed(login_as, keeper):
    item = tank(keeper, -3)
    today = timezone.localdate()
    review = reviews.schedule_review(item, kind="visual_inspection", due_on=today, by=keeper)
    client = login_as(keeper, AREA_ADMIN)
    assert (
        client.post(page(review), {"envia": "1", "enviada": today.isoformat()}).status_code == 303
    )
    item.refresh_from_db()
    assert item.status == "in_review"
    later = (today + datetime.timedelta(days=365)).isoformat()
    close = {"tanca": "1", "feta": today.isoformat(), "resultat": "ok", "cost": "35,50"}
    html = main_of(client.post(page(review), close).content.decode())
    assert "Cal la data de la propera revisió" in html  # l'ampolla la porta
    response = client.post(page(review), {**close, "propera": later})
    assert response.status_code == 303
    review.refresh_from_db()
    item.refresh_from_db()
    assert (review.result, review.cost_cents, item.status) == ("ok", 3550, "available")
    assert item.next_review_on.isoformat() == later
    # Una revisió tancada ja no té formularis.
    assert "Tanca la revisió" not in main_of(client.get(page(review)).content.decode())
    # Fallida: la peça es dona de baixa.
    second = reviews.schedule_review(item, kind="visual_inspection", due_on=today, by=keeper)
    failed = {"tanca": "1", "feta": today.isoformat(), "resultat": "failed"}
    assert client.post(page(second), failed).status_code == 303
    item.refresh_from_db()
    assert item.status == "retired"


@pytest.mark.parametrize("role", [R.INSTRUCTOR, R.BOARD, R.SECRETARY])
def test_without_mt11_not_found(login_as, keeper, make_admin, role):  # noqa: F811
    item = tank(keeper, -3)
    review = reviews.schedule_review(item, kind="other", due_on=timezone.localdate(), by=keeper)
    client = login_as(make_admin(role), AREA_ADMIN)
    assert client.get(LIST).status_code == 404
    assert client.post(LIST, {"peca": item.pk}).status_code == 404
    assert client.get(page(review)).status_code == 404
    data = {"tanca": "1", "feta": timezone.localdate().isoformat(), "resultat": "failed"}
    assert client.post(page(review), data).status_code == 404
    item.refresh_from_db()
    assert item.status == "available"
