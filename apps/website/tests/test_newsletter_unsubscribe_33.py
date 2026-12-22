"""Baixa d'un clic del butlletí i pàgina de baixa (T-M07-33; 108, C.5; P-622 B, P-428; RN-M07-06 i
08, CA-M07-09). Wireframe: `design/wireframes/butlleti-baixa.html`. Només dades inventades."""

import re

import pytest
from django.conf import settings as django_settings
from django.test import Client
from django.urls import reverse

from apps.core import business_settings, mail, texts
from apps.core.models import LegalText, OutgoingEmail, Role, Setting
from apps.core.tests.conftest import (
    main_of,
    make_admin,  # noqa: F401 (fixture)
)
from apps.website import newsletter
from apps.website.models import NewsletterDelivery, NewsletterSubscription

pytestmark = pytest.mark.django_db
S = NewsletterSubscription.Status
ONE_CLICK = "List-Unsubscribe=One-Click"
FORM = "application/x-www-form-urlencoded"


@pytest.fixture
def enabled():
    Setting.objects.filter(key=newsletter.ENABLED).update(initial_value=True)


@pytest.fixture
def text():
    return LegalText.objects.create(kind="newsletter", version=1, content="Butlletí inventat")


@pytest.fixture
def sub(enabled, text):
    subscription, _ = newsletter.subscribe("mar@example.org", legal_text=text)
    newsletter.confirm(subscription.token)
    subscription.refresh_from_db()
    return subscription


def _url(token):
    return reverse("website:newsletter_unsubscribe", args=[token])


def _main(response):
    """El contingut de la pàgina sense el testimoni CSRF, que canvia a cada petició."""
    page = main_of(response.content.decode())
    return re.sub(r'name="csrfmiddlewaretoken" value="[^"]*"', "", page)


def _status(subscription):
    subscription.refresh_from_db()
    return subscription.status


# --- (a) Capçaleres a cada butlletí -------------------------------------------------------------


def test_each_newsletter_carries_the_one_click_headers(sub, make_admin):  # noqa: F811
    president = make_admin(Role.Code.PRESIDENT)
    draft = newsletter.save_draft(actor=president, subject="Desembre", body="Text inventat")
    newsletter.send(draft, actor=president)
    newsletter.send_batch(list(NewsletterDelivery.objects.values_list("pk", flat=True)))
    email = OutgoingEmail.objects.get()
    link = django_settings.PUBLIC_SITE_URL + _url(sub.token)
    assert email.headers == {"List-Unsubscribe": f"<{link}>", "List-Unsubscribe-Post": ONE_CLICK}
    assert link in email.body_text


# --- (b) Obrir l'enllaç no dona de baixa; el botó i el clic del programa de correu, sí ---------


def test_opening_the_link_only_shows_the_page(client, sub):
    response = client.get(_url(sub.token))
    assert response.status_code == 200
    assert _status(sub) == S.CONFIRMED
    page = main_of(response.content.decode())
    # La baixa és el primer botó i l'únic principal; les alternatives, plegades a sota.
    buttons = re.findall(r"<button[^>]*>", page)
    assert "boto-principal" in buttons[0] and 'value="baixa"' in buttons[0]
    assert sum("boto-principal" in b for b in buttons) == 1
    assert page.index("m de baixa</button>") < page.index("<details")
    assert '<details class="alternatives" open' not in page
    assert sub.email not in page


def test_the_button_unsubscribes_with_csrf(sub):
    strict = Client(enforce_csrf_checks=True)
    assert strict.post(_url(sub.token), {"accio": "baixa"}).status_code == 403
    assert _status(sub) == S.CONFIRMED
    page = strict.get(_url(sub.token)).content.decode()
    token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', page).group(1)
    response = strict.post(_url(sub.token), {"accio": "baixa", "csrfmiddlewaretoken": token})
    assert "T'has donat de baixa" in response.content.decode()
    assert _status(sub) == S.UNSUBSCRIBED


def test_rfc_8058_one_click_post_needs_no_csrf_and_is_idempotent(sub):
    strict = Client(enforce_csrf_checks=True)
    for _ in range(2):
        assert strict.post(_url(sub.token), ONE_CLICK, content_type=FORM).status_code == 200
    assert _status(sub) == S.UNSUBSCRIBED
    assert list(sub.events.values_list("kind", flat=True)).count("unsubscribed") == 1


def test_without_the_one_click_body_a_post_without_csrf_is_refused(sub):
    strict = Client(enforce_csrf_checks=True)
    for body in ("List-Unsubscribe=Altres", "accio=baixa", ""):
        assert strict.post(_url(sub.token), body, content_type=FORM).status_code == 403
    assert _status(sub) == S.CONFIRMED


def test_switched_off_the_unsubscribe_still_works(sub):
    """Revisió del lot 3 (LSSI): els correus de seguiment (T-M07-35) porten l'enllaç i
    `List-Unsubscribe` encara que el butlletí sigui apagat; la baixa no pot ser «no trobat»."""
    Setting.objects.filter(key=newsletter.ENABLED).update(initial_value=False)
    assert Client().get(_url(sub.token)).status_code == 200
    assert Client().post(_url(sub.token), ONE_CLICK, content_type=FORM).status_code == 200
    assert _status(sub) == S.UNSUBSCRIBED


# --- (c) Alternatives opcionals (P-428) ---------------------------------------------------------


def test_the_alternatives_are_a_setting_and_saving_one_does_not_unsubscribe(client, sub):
    assert newsletter.alternatives() == ["Només les sortides i els cursos", "Un resum al mes"]
    page = client.get(_url(sub.token)).content.decode()
    assert "Un resum al mes" in page and "Desa la preferència" in page
    response = client.post(_url(sub.token), {"accio": "preferencia", "choice": "Un resum al mes"})
    assert "Desat" in response.content.decode()
    sub.refresh_from_db()
    assert (sub.status, sub.preference) == (S.CONFIRMED, "Un resum al mes")
    assert sub.events.filter(kind="preference").count() == 1


def test_an_alternative_not_in_the_setting_is_not_saved(client, sub):
    response = client.post(_url(sub.token), {"accio": "preferencia", "choice": "Cada dia"})
    assert '<details class="alternatives" open' in response.content.decode()
    sub.refresh_from_db()
    assert sub.preference == "" and sub.status == S.CONFIRMED


def test_without_alternatives_the_page_only_has_the_button(client, sub):
    Setting.objects.filter(key=newsletter.ALTERNATIVES).update(initial_value="")
    assert business_settings.get(newsletter.ALTERNATIVES) == ""
    page = client.get(_url(sub.token)).content.decode()
    assert "m de baixa</button>" in page and "<details" not in page


# --- (d) El mateix missatge; enllaç no vàlid ----------------------------------------------------


def test_the_page_is_the_same_for_an_active_and_an_already_unsubscribed_link(client, sub, text):
    gone, _ = newsletter.subscribe("baixa@example.org", legal_text=text)
    newsletter.unsubscribe(gone.token)
    tokens = (gone.token, sub.token)
    assert len({_main(client.get(_url(t))) for t in tokens}) == 1
    pages = {_main(client.post(_url(t), {"accio": "baixa"})) for t in tokens}
    assert len(pages) == 1 and "T'has donat de baixa" in pages.pop()


def test_an_unknown_link_asks_for_the_address_and_answers_the_same(client, sub):
    url = _url("no-existeix")
    assert "Aquest enllaç no funciona" in client.get(url).content.decode()
    pages = {
        main_of(client.post(url, {"email": email}).content.decode())
        for email in ("Mar@example.org", "ningu@example.org")
    }
    assert len(pages) == 1 and "Si aquesta adreça rep el butlletí" in pages.pop()
    [email] = OutgoingEmail.objects.all()
    assert (email.to_address, email.template) == ("mar@example.org", "enllac-baixa-butlleti")
    assert _url(sub.token) in email.body_text
    assert _status(sub) == S.CONFIRMED


def test_the_address_form_has_limits(client, sub, settings):
    settings.JOIN_FORM_RECIPIENT_MAX_PER_DAY = 1
    for _ in range(3):
        client.post(_url("no-existeix"), {"email": "mar@example.org"})
    assert OutgoingEmail.objects.count() == 1


def test_the_address_form_needs_csrf(sub):
    strict = Client(enforce_csrf_checks=True)
    assert strict.post(_url("no-existeix"), {"email": "mar@example.org"}).status_code == 403
    assert not OutgoingEmail.objects.exists()


# --- (e) Tornar-s'hi a subscriure demana confirmació --------------------------------------------


def test_subscribing_again_goes_to_the_form_with_double_confirmation(client, sub):
    page = client.post(_url(sub.token), {"accio": "baixa"}).content.decode()
    assert f'href="{reverse("website:newsletter")}"' in page
    assert "Torna'm a subscriure" in page
    assert not newsletter.recipients().exists()


# --- (f) La baixa no toca els correus de servei -------------------------------------------------


def test_unsubscribing_does_not_stop_service_emails(client, sub):
    page = client.post(_url(sub.token), {"accio": "baixa"}).content.decode()
    assert "avisos de les teves quotes" in page
    assert mail.queue_email("prova", to="mar@example.org") is not None


def test_the_less_link_of_the_footer_opens_the_alternatives(client, sub):
    """Wireframe, pantalla 1: «Rep-ne menys» porta a la pàgina amb les alternatives obertes."""
    footer = texts.render_email(
        newsletter.TEMPLATE, {"subject": "s", "body": "b", "unsubscribe_url": "https://x/b/"}, "ca"
    )[1]
    assert "https://x/b/?menys" in footer
    assert (
        '<details class="alternatives" open'
        in client.get(_url(sub.token) + "?menys").content.decode()
    )
    assert _status(sub) == S.CONFIRMED
