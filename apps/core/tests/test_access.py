"""Sessió obligatòria per defecte (RN-40)."""

import uuid

import pytest
from django.urls import URLPattern, URLResolver, get_resolver, reverse

# Rutes públiques declarades. Afegir-ne una obliga a canviar aquesta llista a propòsit.
PUBLIC_ROUTES = {
    "core:health",
    "core:queue_health",
    # Service worker de la web instal·lable (T-M01-21): la pàgina d'entrada també el registra
    # i el fitxer no porta cap dada.
    "core:service_worker",
    "core:favicon",
    # Ajuda per instal·lar la web a l'iPhone (041; T-M01-45): només text, cap dada.
    "core:install_help_iphone",
    # La política de privacitat vigent (T-DX-265; P-944, B): el text publicat, cap dada.
    "core:privacy",
    # Enllaç signat local (imita Scaleway fora de producció): l'enllaç és la credencial.
    "core:local_private_file",
    "accounts:login",
    "accounts:login_totp",
    "accounts:logout",
    # Enllaços del correu del compte personal: el testimoni és la credencial (RN-18).
    "accounts:verify_email",
    "accounts:verify_email_link",
    "accounts:password_reset",
    "accounts:password_reset_link",
    "accounts:password_reset_request",
    "accounts:signup",  # T-M01-53 (108, D)
    # T-M01-56 (108, D.3): l'enllaç d'un sol ús és la credencial (apagat: «no trobat»).
    "accounts:email_login_request",
    "accounts:email_login",
    "accounts:email_login_link",
    # T-M01-54 (108, D.2): «Continua amb Google» (apagat: «no trobat»); la identitat validada
    # de Google, desada a la sessió, és la credencial dels dos passos següents.
    "accounts:google_start",
    "accounts:google_return",
    "accounts:google_link",
    "accounts:google_signup",
    # T-M01-55 (108, D.3): el repte i la resposta de la clau d'accés (apagat: «no trobat»).
    "accounts:passkey_login_options",
    "accounts:passkey_login",
    "accounts:resend_verification",
    # Confirmació del correu d'entrada nou (RN-M01-79): el testimoni lliga el compte i l'adreça.
    "accounts:change_email",
    "accounts:change_email_link",
    # Invitació del compte personal (079, RN-M01-87): el testimoni és la credencial.
    "accounts:invitation",
    "accounts:invitation_link",
    "administration:login",
    "administration:login_totp",
    "administration:totp_enrol",
    # Canvi de la credencial temporal (CA-08.1): dins l'entrada, abans de tenir sessió.
    "administration:change_temporary_credential",
    "administration:logout",
    # Formulari «Fer-se soci» (RN-40, M01-8): P1 és del visitant.
    "members:join",
    # Verificació del carnet (P15, M01-8): qualsevol persona; el testimoni no dona cap dada.
    "members:card_verify",
    # Llicències per a no socis (T-M06-07, RN-M06-03): «no trobat» si l'opció és desactivada.
    "licences:public",
    "licences:guest_request",  # T-M06-07b: el mateix interruptor; l'enllaç de pagament, per correu
    # Inscripció d'un convidat (T-M02-14; decisió 021): només activitats públiques obertes a no
    # socis; l'enllaç per pagar, per correu.
    "activities:guest_enrol",
    # Llistat i detall públics de les activitats (T-M02-08b): cap dada personal.
    "activities:public_list",
    "activities:public_detail",
    # Contacte del 07 (T-M07-11; RN-M07-01): «no trobat» amb `website.contact_enabled` apagat.
    "website:contact",
    # Butlletí del 07 (T-M07-13; RN-M07-01): «no trobat» amb `website.newsletter_enabled` apagat;
    # l'enllaç del correu és la credencial de confirmar i de donar-se de baixa.
    "website:newsletter",
    "website:newsletter_confirm",
    "website:newsletter_unsubscribe",
    # Notícies publicades i fotos de la web (T-M07-08; RN-M07-01 i 02, P-489): un esborrany, una
    # retirada o una foto que no surt publicada donen «no trobat».
    "website:news_list",
    "website:news_detail",
    "website:media",
    # Fotos d'activitat del 02 a la web (T-M07-30; RN-M07-22): només una de publicable en aquell
    # moment (`activities.public.publishable_photo`); si no, «no trobat».
    "website:activity_photo",
    # Preguntes freqüents publicades (T-M07-09; RN-M07-01 i 12).
    "website:help",
    # Tutorials publicats (T-M07-10; RN-M07-01 i 11).
    "website:tutorial",
    # SEO (T-M07-24): mapa del lloc i robots; una pàgina publicada (`/<slug>/`, T-M07-05) o la 301.
    "website:sitemap",
    "website:robots",
    "website:page",
    # Enllaços de convidat (T-M00-02; RN-40, decisió 021): el testimoni és la credencial.
    "core:guest",
    "core:guest_link",
    "core:guest_link_request",
    # Notificacions del proveïdor de pagaments (M05a-8): només POST; la firma és la credencial.
    "payments:provider_notification",
    # Pàgina de pagament del proveïdor fals (T-M05b-04): fa el paper d'una pàgina de fora; només
    # respon amb el proveïdor fals, que només arrenca amb l'entorn de proves.
    "payments:fake_pay",
    # Pagament del convidat (T-M05b-08; decisió 021): l'enllaç de la 00 obert al navegador és la
    # credencial; sense, a `core:guest`.
    "payments:guest_charge",
    "payments:guest_pay_card",
    "payments:guest_pay_bizum",
    "payments:guest_pay_transfer",
    "payments:guest_status",
    "payments:guest_receipt",
    # Resposta del convidat a un preu del material que puja (ENC-151 b, decisió 134): només POST, amb
    # el mateix enllaç obert i només el material del seu càrrec; sense, a `core:guest`.
    "equipment:guest_price_answer",
}

SAMPLE_VALUES = {
    "int": 1,
    "str": "x",
    "string": "x",
    "slug": "x",
    "path": "x",
    "uuid": uuid.UUID(int=0),
}


def _routes(patterns=None, namespace=""):
    """Totes les rutes, amb el nom complet i valors d'exemple per als paràmetres."""
    for entry in get_resolver().url_patterns if patterns is None else patterns:
        if isinstance(entry, URLResolver):
            child_ns = f"{namespace}{entry.namespace}:" if entry.namespace else namespace
            yield from _routes(entry.url_patterns, child_ns)
        elif isinstance(entry, URLPattern):
            if not entry.name:
                yield None, entry.callback, {}
                continue
            converters = getattr(entry.pattern, "converters", {})
            kwargs = {
                name: SAMPLE_VALUES[type(conv).__name__.removesuffix("Converter").lower()]
                for name, conv in converters.items()
            }
            yield f"{namespace}{entry.name}", entry.callback, kwargs


def _login_url_for(name):
    if name.startswith("administration:"):
        return reverse("administration:login")
    return reverse("accounts:login")


def test_every_route_has_a_name():
    # Sense nom, una ruta quedaria fora de la comprovació de sota.
    assert all(name for name, _, _ in _routes())


def test_declared_public_routes_match_the_list():
    declared = {name for name, view, _ in _routes() if not getattr(view, "login_required", True)}
    assert declared == PUBLIC_ROUTES


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("name", "kwargs"),
    [(name, kwargs) for name, _, kwargs in _routes() if name and name not in PUBLIC_ROUTES],
)
def test_private_route_without_session_redirects_to_login(client, name, kwargs):
    url = reverse(name, kwargs=kwargs)
    response = client.get(url)
    assert response.status_code == 302
    assert response["Location"] == f"{_login_url_for(name)}?next={url}"


@pytest.mark.django_db
def test_htmx_request_without_session_gets_hx_redirect(client):
    response = client.get(reverse("core:home"), headers={"HX-Request": "true"})
    assert response.status_code == 401
    assert response["HX-Redirect"] == reverse("accounts:login")


def test_health_is_public(client):
    response = client.get(reverse("core:health"))
    assert response.status_code == 200
    assert response.content == b"ok"


@pytest.mark.django_db
def test_home_with_personal_session(personal_account, login_as):
    client = login_as(personal_account, "personal")
    response = client.get(reverse("core:home"))
    assert response.status_code == 200
    assert "Plataforma del C.R.I.S." in response.content.decode()


@pytest.mark.django_db
def test_home_without_member_says_why_it_is_empty(personal_account, login_as):
    """Un compte personal sense fitxa de soci no veu la pàgina buida: li diu que encara no és
    soci i li porta a «Fes-te soci»."""
    client = login_as(personal_account, "personal")
    html = client.get(reverse("core:home")).content.decode()
    assert "Encara no ets soci" in html
    assert reverse("members:join") in html


@pytest.mark.django_db
def test_each_account_greets_only_its_own_person(make_person, login_as):
    """Cada compte veu el nom de la seva persona i mai el d'una altra (revisió de la
    T-M01-38). Una persona sense compte creada primer fa que els ids de compte i de persona
    no coincideixin: triar la persona per l'id del compte fallaria."""
    from apps.accounts.models import Account

    make_person(first_name="Sense", last_name="Compte")
    accounts = {}
    for first, last, login in [("Biel", "Mero", "biel@example.org"), ("Núria", "Pop", "n@x.org")]:
        account = Account.objects.create_personal(
            make_person(first, last), login, "contrasenya-de-proves-1954"
        )
        account.status = Account.Status.ACTIVE
        account.save()
        accounts[first] = account
    assert all(a.pk != a.person_id for a in accounts.values())
    for own, other in [("Biel", "Núria"), ("Núria", "Biel")]:
        text = login_as(accounts[own], "personal").get(reverse("core:home")).content.decode()
        assert f"Hola, {own}." in text
        assert other not in text
