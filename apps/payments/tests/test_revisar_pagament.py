"""Revisar un pagament (auditoria de disseny P0-6b, error F5): el botó de la llista ja no diu
«Tanca»; la pàgina té un sol títol, l'import i l'ordre notificats al costat dels esperats, i
«Marca com a pagat» (M14) o «Marca com a fallit». A qui no té M14, la pàgina li diu quin permís li
falta, i el servidor li denega «pagat». Només dades inventades."""

import pytest

from apps.core.models import Payment
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.payments.models import ProviderEvent, ReviewClosure
from apps.payments.tests.test_payments_list import R, html, person, to_review  # noqa: F401
from apps.payments.tests.test_review_close import FAILED, NOTE, PAID, close_url
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db


def page(account, attempt):
    response = client_for(account).get(close_url(attempt))
    assert response.status_code == 200
    return main_of(response.content.decode())


def test_f5_the_list_button_says_review_not_close(make_admin, to_review):  # noqa: F811
    listed = html(client_for(make_admin(R.TREASURER)))
    assert ">Revisa</a>" in listed and ">Tanca</a>" not in listed


def test_expected_and_notified_side_by_side(make_admin, to_review):  # noqa: F811
    to_review.provider_code, to_review.provider_order_id = "fake", "ORD-PROVA-7"
    to_review.save(update_fields=["provider_code", "provider_order_id"])
    ProviderEvent.objects.create(
        provider_code="fake", payload_hash="3" * 64, order_id="ORD-PROVA-7", amount_cents=8000,
        result=ProviderEvent.Result.PROCESSED,
    )  # fmt: skip
    text = page(make_admin(R.TREASURER), to_review)
    assert text.count("<h1") == 1 and "Revisa un pagament" in text
    assert "Esperat" in text and "Notificat" in text
    assert "90,00\xa0€" in text and "80,00\xa0€" in text and text.count("ORD-PROVA-7") == 2


def test_without_a_notification_it_says_so(make_admin, to_review):  # noqa: F811
    assert "Cap notificació desada" in page(make_admin(R.TREASURER), to_review)


def test_the_treasurer_marks_it_paid_or_failed(make_admin, to_review):  # noqa: F811
    text = page(make_admin(R.TREASURER), to_review)
    assert ">Marca com a pagat</button>" in text and ">Marca com a fallit</button>" in text
    assert "que el teu compte no té" not in text


def test_f5_without_m14_the_treasurer_does_it_and_the_server_refuses(
    make_admin,  # noqa: F811
    to_review,  # noqa: F811
):
    # B6 amb edició, sense M14 (tret a l'editor).
    admin = make_admin(R.ADMINISTRATOR, without=["core.charges.record_manual"])
    text = page(admin, to_review)
    assert "que el teu compte no té" in text
    assert ">Marca com a pagat</button>" not in text and 'value="paid"' not in text
    assert ">Marca com a fallit</button>" in text
    response = client_for(admin).post(close_url(to_review), {"outcome": PAID, "note": NOTE})
    assert response.status_code == 200
    assert not ReviewClosure.objects.exists() and not Payment.objects.exists()
    response = client_for(admin).post(close_url(to_review), {"outcome": FAILED, "note": NOTE})
    assert response.status_code == 302 and ReviewClosure.objects.get().outcome == FAILED
