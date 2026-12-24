"""Textos editables dels correus de pagaments (ENC-018 c; P-383 B, decisió 130; T-M00-08). El que és
comú a totes les àrees és a `apps/core/tests/test_texts.py`. Només dades inventades."""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse

from apps.core import business_settings, texts
from apps.core.models import (
    AuditEntry,
    OutgoingEmail,
    Role,
    RolePermission,
    Setting,
    SettingVersion,
)
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.payments import email_texts, mandates
from apps.payments.tests.test_mandates import IBAN, account, member, sign, text  # noqa: F401

pytestmark = pytest.mark.django_db

R = Role.Code
AREA = email_texts.AREA
CODE = f"settings.section.{AREA}"
DAY = datetime.date(2027, 1, 15)
MANDATE = {
    "reference": "CRIS000001M01",
    "creditor": "CREDITOR-INVENTAT",
    "signed_on": DAY,
    "masked_iban": "ES … 0000",
    "link": "https://exemple.invalid/mandat/",
}
CHARGE = {
    "concept": "Quota d'exemple",
    "amount": "55,00 €",
    "link": "https://exemple.invalid/pagar/",
}
ALTERNATIVE = {**CHARGE, "mandate_link": "", "saved_card": False, "unusable": False}
CARD_FEE = {
    "concept": "Quota d'exemple", "fee_id": 7, "charge_id": 9, "reason": "Prova.",
    "maybe_charged": False, "reviewed": False, "erased": False, "no_email": False,
    "member_told": True,
}  # fmt: skip
TOLD = "El soci ha rebut el correu per pagar-la d'una altra manera.\n\n"

# El context que hi posa cada servei, un cop per cas, el text que li toca i un tros del correu.
CASES = [
    ("avis-previ-remesa", {**CHARGE, **MANDATE, "collection_date": DAY}, "avis-previ-remesa",
     "Concepte: Quota d'exemple\nImport: 55,00 €\nReferència del mandat: CRIS000001M01\n"
     "Identificador de creditor: CREDITOR-INVENTAT\nCompte: ES … 0000\n"),
    ("avis-previ-targeta", {**CHARGE, "collection_date": DAY, "last4": "0000"},
     "avis-previ-targeta",
     "Concepte: Quota d'exemple\nImport: 55,00 €\nDia: 15/01/2027\nTargeta: acabada en 0000\n"),
    ("mandat-signat", MANDATE, "mandat-signat", "de la quota de soci del C.R.I.S. el 15/01/2027."),
    ("mandat-revocat", MANDATE, "mandat-revocat",
     "El teu mandat de domiciliació CRIS000001M01 (compte ES … 0000) ha quedat revocat."),
    ("mandat-caducat", {**MANDATE, "months": 36}, "mandat-caducat", "perquè fa 36 mesos que no"),
    ("campanya-mandats-invitacio", {"text": "Text de la junta.", "link": "https://exemple.invalid"},
     "campanya-mandats-invitacio", "Hola,\n\nText de la junta.\n\nTria com vols pagar"),
    ("campanya-mandats-recordatori", {"link": "https://exemple.invalid"},
     "campanya-mandats-recordatori", "Encara no ens has dit com vols pagar la quota de soci."),
    ("campanya-mandats-darrer-recordatori",
     {"link": "https://exemple.invalid", "collection_date": DAY},
     "campanya-mandats-darrer-recordatori", "que es cobrarà el 15/01/2027."),
    ("pagament-confirmat", {**CHARGE, "number": "R-2027-000001"}, "pagament-confirmat",
     "Hem rebut el pagament de 55,00 € per «Quota d'exemple»."),
    ("devolucio-feta",
     {**CHARGE, "amount": "20,00 €", "provider": True, "total": False, "number": "R-2027-000001"},
     "devolucio-feta",
     "t'ha tornat 20,00 € del pagament de «Quota d'exemple».\n\nEls diners tornen per on vas "
     "pagar i poden trigar uns dies.\nLa devolució queda anotada al rebut R-2027-000001.\n\nSi"),
    ("devolucio-feta", {**CHARGE, "provider": False, "total": True, "number": "R-2027-000001"},
     "devolucio-feta", "compte del club.\nEl rebut R-2027-000001 queda anul·lat.\n"),
    ("devolucio-feta", {**CHARGE, "provider": False, "total": True, "number": ""},
     "devolucio-feta", "des del compte del club.\n\nSi tens cap dubte"),
    ("recordatori-transferencia", {**CHARGE, "reference": "REF-1"}, "recordatori-transferencia",
     "(55,00 €) amb la referència REF-1."),
    ("alternativa-pagament", ALTERNATIVE, "alternativa-rebut-retornat",
     "El banc ha retornat el rebut domiciliat de «Quota d'exemple» (55,00 €)."),
    ("alternativa-pagament", {**ALTERNATIVE, "mandate_link": "https://exemple.invalid/nou/"},
     "alternativa-mandat-nou", "un altre compte:\nhttps://exemple.invalid/nou/\n"),
    ("alternativa-pagament", {**ALTERNATIVE, "saved_card": True},
     "alternativa-targeta-no-cobrada", "No hem pogut cobrar «Quota d'exemple» (55,00 €)"),
    ("alternativa-pagament", {**ALTERNATIVE, "saved_card": True, "unusable": True},
     "alternativa-targeta-inservible", "ja no es pot fer servir per pagar «Quota d'exemple»"),
    ("torna-a-pagar", {**CHARGE, "other_amount": False}, "torna-a-pagar",
     "Hem revisat el pagament de «Quota d'exemple» i no s'ha cobrat.\n\nPots pagar 55,00 € amb"),
    ("torna-a-pagar", {**CHARGE, "other_amount": True}, "torna-a-pagar-altre-import",
     "Pots pagar l'import correcte, 55,00 €, amb targeta, Bizum o transferència"),
    ("avis-pagament-revisar", {"reason": "Prova.", "attempt_id": 4, "event_id": None},
     "avis-pagament-revisar", "Motiu: Prova.\nIntent de pagament: 4\n\nRevisa'l"),
    ("quota-targeta-revisar", CARD_FEE, "quota-targeta-no-cobrada",
     f"(quota 7, càrrec 9) no s'ha cobrat amb la targeta guardada i continua pendent.\n\n"
     f"Motiu: Prova.\n{TOLD}"),
    ("quota-targeta-revisar", {**CARD_FEE, "reviewed": True, "erased": True},
     "quota-targeta-revisar", "Dades esborrades (RGPD): no s'avisa el soci."),
    ("quota-targeta-revisar",
     {**CARD_FEE, "fee_id": "", "maybe_charged": True, "reviewed": True, "no_email": True},
     "quota-targeta-comprovar", "(càrrec 9): pot ser que s'hagi cobrat amb la targeta guardada"),
    ("quota-targeta-revisar", {**CARD_FEE, "member_told": False}, "quota-targeta-no-cobrada",
     "Motiu: Prova.\n\nAquest correu"),
    ("avis-mandat-revocat-remesa",
     {**MANDATE, "remittances": [{"period": "2027-01", "collection_date": DAY}]},
     "avis-mandat-revocat-remesa", "- Remesa 2027-01, cobrament el 15/01/2027\n"),
    ("avis-liquidacio-rebutjada",
     {"provider": "fals", "external_id": "LIQ-1", "errors": ["No quadra.", "Falta un import."]},
     "avis-liquidacio-rebutjada", "Liquidació: LIQ-1\nMotiu: No quadra. Falta un import.\n"),
]  # fmt: skip


@pytest.mark.parametrize(("template", "context", "name", "expected"), CASES)
def test_each_case_has_one_text_with_its_values(template, context, name, expected):
    keys = [
        key
        for key, entry in email_texts.EMAILS.items()
        if entry.template == template and (entry.when is None or entry.when(context))
    ]
    assert keys == [f"{AREA}.{name}"]
    subject, body, _language = texts.render_email(template, context, "ca")
    assert expected in body and "{" not in subject + body
    assert "&" not in subject  # l'assumpte és text pla: abans hi sortia «Quota d&#x27;exemple»


def test_every_text_has_its_case_its_setting_and_every_variable_is_required():
    """P-383 B: «amb les variables obligatòries […] que el text no pot treure»."""
    names = {f"{AREA}.{name}" for _t, _c, name, _e in CASES}
    assert names == set(email_texts.EMAILS)
    assert names == set(Setting.objects.filter(module=AREA).values_list("key", flat=True))
    for entry in email_texts.EMAILS.values():
        assert set(entry.required) == set(entry.vars)


@pytest.mark.parametrize(
    ("name", "missing"),
    [
        *(("avis-previ-remesa", v)
          for v in ("data", "concepte", "import", "referencia", "creditor", "compte")),
        *(("mandat-signat", v) for v in ("data", "referencia", "creditor", "compte", "enllac")),
        *(("alternativa-rebut-retornat", v) for v in ("concepte", "import", "enllac")),
        *(("recordatori-transferencia", v) for v in ("import", "referencia", "enllac")),
        *(("quota-targeta-comprovar", v) for v in ("referencia", "motiu", "avis_soci")),
    ],
)  # fmt: skip
def test_a_text_without_a_required_variable_is_not_saved(make_admin, name, missing):  # noqa: F811
    key = f"{AREA}.{name}"
    value = texts.current(key).replace(f"{{{missing}}}", "")
    with pytest.raises(ValidationError, match=missing):
        business_settings.change(key, value, make_admin(R.ADMINISTRATOR))
    assert not SettingVersion.objects.exists()


def test_the_saved_text_goes_out_with_the_masked_account_only(sign, make_admin):  # noqa: F811
    mandate = sign()
    mandate.member.person.contact_email = "anna.prova@example.org"
    mandate.member.person.save()
    key, admin = f"{AREA}.mandat-revocat", make_admin(R.ADMINISTRATOR)
    edited = "Fet: {referencia}\n\nJa no farem servir el compte {compte}."
    business_settings.change(key, edited, admin, "Prova inventada")
    entry = AuditEntry.objects.get(action=business_settings.ACTION_CHANGED, field=key)
    assert (entry.old_value, entry.new_value) == ("", edited)

    mandates.mail_member(mandates.REVOKED_TEMPLATE, mandate)
    email = OutgoingEmail.objects.get(template=mandates.REVOKED_TEMPLATE)
    assert email.subject == f"Fet: {mandate.reference}"
    assert email.body_text == f"Ja no farem servir el compte {mandate.bank_account}.\n"
    assert IBAN not in email.body_text  # RN-M05a-06

    business_settings.change(key, "", admin)
    assert texts.current(key).startswith("Mandat de domiciliació {referencia} revocat")


def test_only_who_has_the_area_sees_it_and_only_the_editor_saves(make_admin):  # noqa: F811
    key = f"{AREA}.pagament-confirmat"
    detail = reverse("administration:setting_detail", args=[AREA, key])
    edited = "Rebut {rebut}\n\n{import} per «{concepte}»: {enllac}"
    treasurer = make_admin(R.TREASURER)  # d'inici, només l'administrador (097, P-380)
    assert admin_client(treasurer).get(detail).status_code == 404
    with pytest.raises(Http404):
        business_settings.change(key, edited, treasurer)

    RolePermission.objects.create(
        role=Role.objects.get(code=R.TREASURER), permission_code=CODE, scope="read"
    )
    client = admin_client(make_admin(R.TREASURER))
    assert client.get(detail).status_code == 200  # «Cons.»: el veu i no el desa
    assert client.post(detail, {"value": edited, "note": ""}).status_code == 404

    client = admin_client(make_admin(R.ADMINISTRATOR))
    preview = client.post(detail, {"value": edited, "note": "", "preview": ""}).content.decode()
    assert "Rebut R-2027-000001" in preview and not SettingVersion.objects.exists()
    assert client.post(detail, {"value": edited, "note": ""}).status_code == 302
    assert texts.current(key) == edited
