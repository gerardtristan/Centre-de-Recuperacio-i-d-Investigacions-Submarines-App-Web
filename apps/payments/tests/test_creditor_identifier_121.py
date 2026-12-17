"""Identificador de creditor com a ajust (decisió 121; RN-M05a-04): buit, la variable d'entorn;
amb valor, el de l'ajust. Només dades inventades: un identificador fictici amb els dígits de
control correctes (ISO 7064, mòdul 97-10, com l'IBAN)."""

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404

from apps.core import business_settings
from apps.core.models import AuditEntry, Role, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.payments import campaigns, mandates, sepa_xml
from apps.payments.models import SepaMandate
from apps.payments.tests.test_mandate_signing import (  # noqa: F401 (fixtures)
    IBAN_2,
    account,
    browser,
    member,
    sign,
    signing_on,
    text,
)
from apps.payments.tests.test_remittances import signer, treasurer  # noqa: F401 (fixtures)
from apps.payments.tests.test_sepa_xml import NS, club, remittance  # noqa: F401 (fixtures)

pytestmark = pytest.mark.django_db
R = Role.Code
KEY = mandates.CREDITOR_IDENTIFIER
ENV = "ES00ZZZ00000000"
OURS = "ES10ZZZG00000000"  # inventat: «G00000000» no és cap NIF de debò


def set_value(make_admin, value, role=R.TREASURER):  # noqa: F811
    return business_settings.change(KEY, value, make_admin(role), note="Prova")


def test_the_setting_starts_empty_so_the_environment_variable_is_the_default(settings):
    setting = Setting.objects.get(key=KEY)
    assert (setting.module, setting.value_type, setting.initial_value) == ("payments", "text", "")
    assert not setting.affects_money
    settings.SEPA_CREDITOR_IDENTIFIER = ENV
    assert mandates.creditor_identifier() == ENV
    settings.SEPA_CREDITOR_IDENTIFIER = ""
    assert mandates.creditor_identifier() == ""


def test_a_saved_value_wins_and_is_normalised_and_recorded(settings, make_admin):  # noqa: F811
    settings.SEPA_CREDITOR_IDENTIFIER = ENV
    set_value(make_admin, " es10 zzz g000 00000 ")
    assert mandates.creditor_identifier() == OURS
    entry = AuditEntry.objects.get(action=business_settings.ACTION_CHANGED, field=KEY)
    assert (entry.old_value, entry.new_value) == ("", OURS)
    set_value(make_admin, "")  # buidar-lo torna a la variable d'entorn
    assert mandates.creditor_identifier() == ENV


@pytest.mark.parametrize(
    "value",
    [
        "ES11ZZZG00000000",  # un dígit de control canviat
        "ESAAZZZG00000000",  # sense dígits de control
        "ES10ZZZ",  # sense identificador nacional
        "1210ZZZG00000000",  # sense país
        "ES10ZZZG0000000€",  # un caràcter fora del joc
        "ES10ZZZ" + "0" * 29,  # més de 35 caràcters
    ],
)
def test_an_invalid_identifier_is_refused_and_nothing_is_saved(make_admin, value):  # noqa: F811
    with pytest.raises(ValidationError):
        set_value(make_admin, value)
    assert not Setting.objects.get(key=KEY).versions.exists()


@pytest.mark.parametrize("role", [R.TREASURER, R.ADMINISTRATOR])
def test_the_treasurer_and_the_administrator_edit_it(make_admin, role):  # noqa: F811
    assert business_settings.can_edit(make_admin(role), Setting.objects.get(key=KEY))


@pytest.mark.parametrize("role", [R.SECRETARY, R.PRESIDENT])
def test_other_roles_cannot_edit_it(make_admin, role):  # noqa: F811
    with pytest.raises(Http404):
        set_value(make_admin, OURS, role=role)
    assert not Setting.objects.get(key=KEY).versions.exists()


def test_new_mandate_takes_it_old_keeps_its_own(settings, make_admin, browser, text):  # noqa: F811
    assert sign(browser).status_code == 302  # `signing_on`: la variable d'entorn és ENV
    old = SepaMandate.objects.get()
    settings.SEPA_CREDITOR_IDENTIFIER = ""  # sense l'ajust, ja no es podria signar
    set_value(make_admin, OURS)
    assert sign(browser, iban=IBAN_2).status_code == 302  # canviar l'IBAN signa un mandat nou
    new = SepaMandate.objects.exclude(pk=old.pk).get()
    old.refresh_from_db()
    assert (old.creditor_identifier, new.creditor_identifier) == (ENV, OURS)


def test_the_campaign_is_ready_with_the_setting_alone(settings, make_admin):  # noqa: F811
    settings.MANDATE_SIGNING_ENABLED = True
    settings.SEPA_CREDITOR_IDENTIFIER = ""
    missing = campaigns.blocking_reason()
    assert missing  # sense identificador, no s'obre
    set_value(make_admin, OURS)
    assert campaigns.blocking_reason() != missing


def test_the_remittance_file_carries_the_setting(settings, make_admin, remittance, treasurer):  # noqa: F811
    settings.SEPA_CREDITOR_IDENTIFIER = ""
    set_value(make_admin, OURS)
    # Mandats signats després del canvi: amb un altre identificador, no surt (T-DX-268, P-1000).
    SepaMandate.objects.update(creditor_identifier=OURS)
    root = sepa_xml.fromstring(sepa_xml.remittance_file(remittance, treasurer))
    scheme = "p:CstmrDrctDbtInitn/p:PmtInf/p:CdtrSchmeId/p:Id/p:PrvtId/p:Othr/p:Id"
    assert root.findtext(scheme, namespaces=NS) == OURS
