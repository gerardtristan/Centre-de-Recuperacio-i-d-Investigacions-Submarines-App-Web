# ruff: noqa: F811
"""ENC-002b: «Torna els diners» no torna res d'un sol clic. L'import no ve omplert i, abans de
fer-la, un resum («Tornaràs X d'un pagament de Y») demana la confirmació, amb la mateixa clau als
dos passos. I a «Revisa una devolució», l'etiqueta del motiu del resum d'errors és la del
formulari enviat. Proveïdor fals, sense xarxa. Només dades inventades."""

import re
from uuid import uuid4

import pytest

from apps.core.models import Charge
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.licences.tests.conftest import annual, make_licence  # noqa: F401 (fixtures)
from apps.payments.models import RefundRequest
from apps.payments.tests.test_processing import transit  # noqa: F401 (fixture)
from apps.payments.tests.test_refund_screens import (  # noqa: F401 (fixtures)
    REASON,
    card,
    decision_url,
    enrolment_proposal,
    fresh_code,
    licence_proposal,
    provider,
    refund_url,
    treasurer,
)
from apps.treasury.models import Movement
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db


def first_step(client, payment, amount, key):
    return client.post(refund_url(payment), {"amount": amount, "reason": REASON, "key": str(key)})


def confirm(client, payment, amount, key):
    data = {"amount": amount, "reason": REASON, "key": str(key), "confirma": "1"}
    return client.post(refund_url(payment), {**data, "code": fresh_code(client)})


def test_the_amount_is_not_prefilled(treasurer, card):
    page = main_of(client_for(treasurer).get(refund_url(card)).content.decode())
    (amount,) = re.findall(r'<input[^>]*name="amount"[^>]*>', page)
    assert "value=" not in amount
    assert "el rebut, anul·lat amb el motiu de la devolució." in page


def test_one_post_of_the_form_refunds_nothing_and_shows_the_summary(treasurer, card):
    key = uuid4()
    response = first_step(client_for(treasurer), card, "120,00", key)

    assert response.status_code == 200
    assert not RefundRequest.objects.exists()
    assert not Movement.objects.filter(kind=Movement.Kind.REFUND).exists()
    page = main_of(response.content.decode())
    assert "Tornaràs 120,00\xa0€ d'un pagament de 120,00\xa0€." in page
    assert "El càrrec i el rebut quedaran anul·lats." in page
    assert f'value="{key}"' in page  # la mateixa clau passa al pas de confirmar
    assert 'name="confirma"' in page


def test_a_partial_summary_says_the_charge_stays_paid(treasurer, card):
    page = main_of(first_step(client_for(treasurer), card, "40,00", uuid4()).content.decode())
    assert "Tornaràs 40,00\xa0€ d'un pagament de 120,00\xa0€." in page
    assert "quedaran anul·lats" not in page and "continuarà «pagat»" in page


def test_more_than_what_is_left_is_an_error_before_the_summary(treasurer, card):
    page = first_step(client_for(treasurer), card, "120,01", uuid4()).content.decode()
    assert "La suma de les devolucions passaria de l&#x27;import cobrat." in page
    assert 'name="confirma"' not in page


def test_zero_is_an_error_before_the_summary(treasurer, card):
    page = first_step(client_for(treasurer), card, "0", uuid4()).content.decode()
    assert "L&#x27;import ha de ser un enter positiu de cèntims." in page
    assert 'name="confirma"' not in page


def test_change_goes_back_to_the_form_with_what_was_written(treasurer, card):
    key = uuid4()
    data = {"amount": "40,00", "reason": REASON, "key": str(key), "canvia": "1"}
    page = main_of(client_for(treasurer).post(refund_url(card), data).content.decode())
    assert 'value="40,00"' in page and REASON in page and f'value="{key}"' in page
    assert 'name="confirma"' not in page and not RefundRequest.objects.exists()


def test_the_confirmation_refunds_once_even_if_it_is_sent_twice(treasurer, card):
    key, client = uuid4(), client_for(treasurer)
    first_step(client, card, "120,00", key)
    assert confirm(client, card, "120,00", key).status_code == 302
    assert confirm(client, card, "120,00", key).status_code == 302

    assert RefundRequest.objects.get().amount_cents == 12_000
    assert Movement.objects.filter(kind=Movement.Kind.REFUND).count() == 1
    assert Charge.objects.get(pk=card.charge_id).status == Charge.Status.CANCELLED


# --- (a) L'etiqueta del motiu, segons l'acció enviada; (b) «motiu», no «nota» -------------------


def errata_of(response):
    return re.search(r'<section class="errata".*?</section>', response.content.decode(), re.S)[0]


def test_the_error_summary_names_the_discard_reason(treasurer, licence_proposal):
    url = decision_url("llicencia", licence_proposal)
    errata = errata_of(client_for(treasurer).post(url, {"accio": "descarta", "reason": " "}))
    assert "<b>Motiu per descartar-la</b>" in errata and "Motiu de la devolució" not in errata


def test_the_error_summary_names_the_refund_reason(treasurer, enrolment_proposal):
    url = decision_url("inscripcio", enrolment_proposal)
    errata = errata_of(client_for(treasurer).post(url, {"accio": "fes", "reason": " "}))
    assert "<b>Motiu de la devolució</b>" in errata
    assert "Cal un motiu que expliqui la decisió." in errata and "nota" not in errata
