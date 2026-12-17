"""Identificador de creditor com a ajust (decisió 121; RN-M05a-04): buit, la variable d'entorn;
amb valor, el de l'ajust. Des del 17/12/2026 és un valor de diners (RN-AJ-04, T-DX-271): nota,
data d'entrada en vigor, registre amb el valor anterior i avís al tresorer i a la junta. Només
dades inventades: un identificador fictici amb els dígits de control correctes (ISO 7064,
mòdul 97-10, com l'IBAN)."""

import datetime
import importlib

import pytest
from django.apps import apps as django_apps
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse
from django.utils import timezone

from apps.core import business_settings
from apps.core.models import AuditEntry, OutgoingEmail, Role, Setting, SettingVersion
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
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


MIGRATION = importlib.import_module("apps.payments.migrations.0032_creditor_identifier_money")


def set_value(make_admin, value, role=R.TREASURER, when=None):  # noqa: F811
    return business_settings.change(
        KEY, value, make_admin(role), note="Prova", effective_from=when or timezone.localdate()
    )


def test_the_setting_starts_empty_so_the_environment_variable_is_the_default(settings):
    setting = Setting.objects.get(key=KEY)
    assert (setting.module, setting.value_type, setting.initial_value) == ("payments", "text", "")
    assert setting.affects_money and setting.effective_dated  # 17/12/2026: RN-AJ-04
    settings.SEPA_CREDITOR_IDENTIFIER = ENV
    assert mandates.creditor_identifier() == ENV
    settings.SEPA_CREDITOR_IDENTIFIER = ""
    assert mandates.creditor_identifier() == ""


def test_a_saved_value_wins_and_is_normalised_and_recorded(settings, make_admin):  # noqa: F811
    settings.SEPA_CREDITOR_IDENTIFIER = ENV
    set_value(make_admin, " es10 zzz g000 00000 ")
    assert mandates.creditor_identifier() == OURS
    entry = AuditEntry.objects.get(action=business_settings.ACTION_CHANGED, field=KEY)
    assert (entry.old_value, entry.new_value, entry.reason) == ("", OURS, "Prova")
    assert SettingVersion.objects.get(setting__key=KEY).previous_value == ""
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


# --- 17/12/2026: un valor de diners (RN-AJ-04) --------------------------------------------------


@pytest.mark.parametrize(
    ("note", "when"), [("", "today"), ("Prova", None)], ids=["sense nota", "sense data"]
)
def test_a_change_needs_a_note_and_a_date(make_admin, note, when):  # noqa: F811
    with pytest.raises(ValidationError):
        business_settings.change(
            KEY,
            OURS,
            make_admin(R.TREASURER),
            note=note,
            effective_from=timezone.localdate() if when else None,
        )
    assert not Setting.objects.get(key=KEY).versions.exists()


def test_a_change_sends_one_notice_to_the_treasurer_and_the_board(make_admin):  # noqa: F811
    for role, address in ((R.TREASURER, "tresorer@example.org"), (R.BOARD, "junta@example.org")):
        recipient = make_admin(role)
        recipient.notification_email = address
        recipient.save()
    set_value(make_admin, OURS)
    emails = OutgoingEmail.objects.filter(template=business_settings.EMAIL_TEMPLATE)
    assert sorted(emails.values_list("to_address", flat=True)) == [
        "junta@example.org",
        "tresorer@example.org",
    ]
    assert OURS in emails.first().body_text


def test_a_future_value_waits_for_its_date(settings, make_admin):  # noqa: F811
    settings.SEPA_CREDITOR_IDENTIFIER = ENV
    tomorrow = timezone.localdate() + datetime.timedelta(days=1)
    set_value(make_admin, OURS, when=tomorrow)
    assert mandates.creditor_identifier() == ENV  # avui, encara la variable d'entorn
    assert business_settings.get(KEY, tomorrow) == OURS


def test_the_screen_asks_for_the_date_and_the_note(make_admin):  # noqa: F811
    client = admin_client(make_admin(R.TREASURER))
    url = reverse("administration:setting_detail", args=["payments", KEY])
    page = client.get(url).content.decode()
    assert 'name="effective_from"' in page and "Obligatòria: explica el canvi." in page
    client.post(url, {"value": OURS, "effective_from": "", "note": ""})
    assert not Setting.objects.get(key=KEY).versions.exists()


def test_the_migration_keeps_an_undated_value_and_goes_back(make_admin):  # noqa: F811
    MIGRATION.to_plain(django_apps, None)
    business_settings.change(KEY, OURS, make_admin(R.TREASURER))  # abans: sense nota ni data
    MIGRATION.to_money(django_apps, None)
    setting = Setting.objects.get(key=KEY)
    assert setting.affects_money and setting.effective_dated
    assert business_settings.get(KEY) == OURS  # el valor desat abans de la migració es manté
    MIGRATION.to_plain(django_apps, None)
    setting.refresh_from_db()
    assert not (setting.affects_money or setting.effective_dated)
    assert business_settings.get(KEY) == OURS
