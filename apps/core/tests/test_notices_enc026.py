"""Els avisos que no arribaven (ENC-026; MAN-37): l'homologació avisa el titular, una versió nova
d'un text legal avisa qui té donat aquell consentiment, i un canvi de diners arriba a la safata del
tresorer i de la junta encara que el compte no tingui correu. Cap correu nou. Només dades
inventades."""

# ruff: noqa: F811

import datetime

import pytest
from django.urls import reverse

from apps.accounts.models import Account
from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.activities import filings
from apps.activities.tests.helpers import a_member, a_person
from apps.activities.tests.test_filings import levels, padi_cert, secretary  # noqa: F401 (fixtures)
from apps.core import business_settings, consents, notices
from apps.core.models import Consent, Notice, OutgoingEmail, Role
from apps.core.permissions import has_perm
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
R = Role.Code
WEB = Consent.Channel.WEB
MONEY = "Ha canviat un valor de diners"


def titles(account):
    return list(notices.for_account(account).order_by("pk").values_list("title", flat=True))


# --- Homologacions ------------------------------------------------------------------------------


def test_the_holder_hears_when_the_homologation_is_filed_and_done_once(levels, secretary):
    account = a_member()
    filing = filings.request_homologation(padi_cert(account.person, levels[0]), by=account)
    assert titles(account) == []  # demanar-la no avisa: ho ha fet la persona
    filings.mark_filed(filing, by=secretary)
    done = {"target_level": levels[1], "number": "F-77", "issued_on": datetime.date(2027, 3, 1)}
    filings.mark_done(filing, by=secretary, **done)
    filings.mark_done(filing, by=secretary, **done)  # dues vegades: un sol avís
    assert titles(account) == [
        "La teva homologació és a la federació",
        "La teva homologació ja està feta",
    ]
    notice = notices.for_account(account).first()
    assert "Open Water (inventat)" in notice.text
    assert notice.url == reverse("activities:my_certifications")
    assert not OutgoingEmail.objects.exists()  # RN-M02-50: cap correu nou


def test_a_rejection_points_to_the_reason_without_copying_it(levels, secretary):
    account = a_member()
    filing = filings.request_homologation(padi_cert(account.person, levels[0]), by=account)
    filings.reject(filing, by=secretary, reason="Falta el carnet original (inventat)")
    (notice,) = notices.for_account(account)
    assert notice.title == "La teva homologació s'ha rebutjat"
    assert "Falta el carnet" not in notice.text


def test_without_a_personal_account_there_is_no_notice(levels, secretary):
    """Un convidat, o un menor de 14 anys (ENC-019: sense compte personal)."""
    filing = filings.request_homologation(padi_cert(a_person("Convidat"), levels[0]), by=secretary)
    filings.mark_filed(filing, by=secretary)
    assert not Notice.objects.exists()


# --- Textos legals ------------------------------------------------------------------------------


@pytest.fixture
def admin(make_admin):
    return make_admin(R.ADMINISTRATOR)


@pytest.fixture
def newsletter(admin):
    return consents.publish_text("newsletter", "Butlletí inventat, versió 1.", by=admin)


def test_a_new_version_reaches_only_who_has_the_consent_granted(admin, newsletter):
    granted, withdrawn, never, disabled = (a_member(n) for n in ("Dona", "Retira", "Mai", "Fora"))
    for account in (granted, withdrawn, disabled):
        consents.grant(account.person, "newsletter", channel=WEB)
    consents.withdraw(withdrawn.person, "newsletter", channel=WEB)
    Account.objects.filter(pk=disabled.pk).update(status=Account.Status.DISABLED)
    consents.grant(a_person("Convidat"), "newsletter", channel=WEB)  # sense compte
    rows = Consent.objects.count()

    consents.publish_text("newsletter", "Butlletí inventat, versió 2.", by=admin)

    (notice,) = Notice.objects.all()
    assert notice.account == granted
    assert notice.title == "Text legal actualitzat: Butlletí del club"
    assert notice.url == reverse("members:profile")
    # Un avís no és cap consentiment: el donat continua, lligat a la versió 1 (Q-029).
    assert Consent.objects.count() == rows
    assert consents.granted_text(granted.person, "newsletter") == newsletter
    assert not OutgoingEmail.objects.exists()


def test_the_first_version_and_the_texts_of_a_single_act_notify_nobody(admin, newsletter):
    account = a_member()
    consents.publish_text("guardian_authorization", "Autorització inventada, 1.", by=admin)
    consents.grant(account.person, "guardian_authorization", channel=WEB)
    consents.publish_text("guardian_authorization", "Autorització inventada, 2.", by=admin)
    assert not Notice.objects.exists()


def test_the_profile_shows_the_text_in_force_of_a_required_consent(admin, login_as):
    """«Condicions de soci» només es podia llegir en fer-se soci: l'avís porta aquí."""
    consents.publish_text("membership_terms", "Condicions inventades, versió 1.", by=admin)
    account = a_member()
    consents.grant(account.person, "membership_terms", channel=WEB)
    consents.publish_text("membership_terms", "Condicions inventades, versió 2.", by=admin)
    (notice,) = notices.for_account(account)
    html = login_as(account, AREA_PERSONAL).get(notice.url).content.decode()
    assert "Condicions inventades, versió 2." in html and "Llegeix el text (versió 2)" in html


# --- Canvi d'un valor de diners (RN-AJ-04) ------------------------------------------------------


def change_money(by):
    business_settings.notify_money_change(
        what="Quota inventada", previous="35,00\xa0€", new="40,00\xa0€",
        changed_by=by, note="Acord inventat", effective_from=datetime.date(2027, 1, 1),
    )  # fmt: skip


def test_the_treasurer_and_the_board_get_the_money_change_even_without_an_email(make_admin):
    treasurer, board = make_admin(R.TREASURER), make_admin(R.BOARD)
    for account in (treasurer, board):
        account.notification_email = ""
        account.save()
    secretary = make_admin(R.SECRETARY)
    change_money(treasurer)
    assert titles(treasurer) == titles(board) == [MONEY] and titles(secretary) == []
    text = notices.for_account(board).get().text
    assert text == "Quota inventada: 35,00\xa0€ → 40,00\xa0€, des del 01/01/2027."
    # Ni qui ho ha canviat ni la nota: són dades d'una altra persona (`core.notices`).
    assert str(treasurer.person) not in text and "Acord" not in text


def test_a_setting_is_named_as_on_its_screen_and_links_there(make_admin, login_as):
    key = "activities.homologation_fee_cents"
    label = business_settings.setting_label(key)
    assert label and key not in label
    treasurer, board = make_admin(R.TREASURER), make_admin(R.BOARD)
    treasurer.notification_email = "tresorer@example.org"
    treasurer.save()
    business_settings.change(
        key, 1500, treasurer, note="Prova", effective_from=datetime.date(2099, 1, 1)
    )
    notice = notices.for_account(treasurer).get()
    assert notice.text.startswith(f"{label}: 0,00\xa0€ → 15,00\xa0€")
    email = OutgoingEmail.objects.get(template=business_settings.EMAIL_TEMPLATE)
    assert label in email.body_text and key not in email.body_text  # ENC-038
    assert login_as(treasurer, AREA_ADMIN).get(notice.url).status_code == 200
    # La junta que no pot obrir aquell apartat rep l'avís, sense cap enllaç que no pugui obrir.
    can_open = has_perm(board, "settings.section.activities")
    assert bool(notices.for_account(board).get().url) == can_open
