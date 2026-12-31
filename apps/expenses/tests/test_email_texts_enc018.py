"""Textos editables dels correus del mòdul 09 (ENC-018 e; P-383 B, decisió 130; T-M00-08): despeses,
marges, facturació i ajuts, en una sola àrea. El que és comú a totes les àrees és a
`apps/core/tests/test_texts.py`. Només dades inventades."""

import pytest
from django.core.exceptions import ValidationError

from apps.core import business_settings, mail, texts
from apps.core.models import OutgoingEmail, Role, Setting, SettingVersion
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.expenses.email_texts import AREA

pytestmark = pytest.mark.django_db

CALL = {"application_id": 3, "call": "Ajut d'exemple", "body": "Organisme inventat"}
DUE = {**CALL, "due_on": "15/01/2027", "days": 7}
PACKAGE = {**CALL, "version": 2, "expense_id": 5}

# El context que hi posa cada servei, un cop per cas, el text que li toca i un tros del correu.
CASES = [
    ("avis-despesa-sense-factura", {"expense_id": 5}, "avis-despesa-sense-factura",
     "S'ha registrat la despesa 5 sense la factura adjunta."),
    ("avis-document-illegible", {"expense_id": 5, "document": "Factura", "reason": "Tacada."},
     "avis-document-illegible", "«Factura» de la despesa 5 s'ha marcat com a il·legible. Motiu: T"),
    ("avis-marge-baix", {"activity": "Curs d'exemple", "margin": "-1,00 €", "threshold": "0,00 €"},
     "avis-marge-baix", "«Curs d'exemple» és de -1,00 €, per sota del llindar de 0,00 €."),
    ("avis-sense-inscrits", {"activity": "Curs d'exemple", "cost": "100,00 €"},
     "avis-sense-inscrits", "«Curs d'exemple» s'han tancat sense cap inscrit i l'activitat té 100"),
    ("avis-reobertura-periode", {"period": "01/01/2027 – 31/03/2027", "reason": "Prova."},
     "avis-reobertura-periode", "el període 01/01/2027 – 31/03/2027. Motiu: Prova."),
    ("avis-salt-serie-factures", {"series": "F", "expected": 12, "got": 14},
     "avis-salt-serie-factures", "A la sèrie F s'esperava el número 12"),
    ("avis-ajut-tancament", {**CALL, "closes_on": "15/01/2027", "days": 7}, "avis-ajut-tancament",
     "tanca el 15/01/2027, d'aquí a 7 dies"),
    ("avis-ajut-resposta", {**CALL, "submitted_on": "15/10/2026", "expected_on": "15/01/2027"},
     "avis-ajut-resposta", "presentar el 15/10/2026 i la resposta era prevista per al 15/01/2027."),
    ("avis-ajut-justificacio", DUE, "avis-ajut-justificacio", "venç el 15/01/2027, d'aquí a 7"),
    ("avis-ajut-requeriment", {**DUE, "days": 0}, "avis-ajut-requeriment-nou",
     "La data límit és el 15/01/2027."),
    ("avis-ajut-requeriment", DUE, "avis-ajut-requeriment", "i encara no s'ha respost."),
    ("avis-ajut-paquet", {**CALL, "kind": "excluded", "count": 1}, "avis-ajut-despeses-fora",
     "1 despesa n'ha quedat fora (sense factura"),
    ("avis-ajut-paquet", {**CALL, "kind": "excluded", "count": 2}, "avis-ajut-despeses-fora",
     "2 despeses n'han quedat fora (sense factura"),
    ("avis-ajut-paquet", {**PACKAGE, "kind": "annulled", "amount": "10,00 €"},
     "avis-ajut-despesa-anullada", "la despesa 5, de 10,00 €, que és a la versió 2 enviada"),
    ("avis-ajut-paquet", {**PACKAGE, "kind": "illegible", "document": "Factura"},
     "avis-ajut-document-illegible", "el document «Factura» de la despesa 5, que és a la versió 2"),
]  # fmt: skip


def _area():
    return {k: e for k, e in texts.EMAILS.items() if k.startswith(f"{AREA}.")}


@pytest.mark.parametrize(("template", "context", "name", "expected"), CASES)
def test_each_case_has_one_text_with_its_values(template, context, name, expected):
    keys = [
        key
        for key, entry in _area().items()
        if entry.template == template and (entry.when is None or entry.when(context))
    ]
    assert keys == [f"{AREA}.{name}"]
    subject, body, _language = texts.render_email(template, context, "ca")
    assert expected in body and "{" not in subject + body


def test_every_text_has_its_case_and_its_setting():
    names = {f"{AREA}.{name}" for _t, _c, name, _e in CASES}
    assert names == set(_area())
    assert names == set(Setting.objects.filter(module=AREA).values_list("key", flat=True))


@pytest.mark.parametrize(
    ("name", "missing"),
    [
        ("avis-despesa-sense-factura", "despesa"),
        ("avis-document-illegible", "motiu"),
        ("avis-marge-baix", "llindar"),
        ("avis-sense-inscrits", "cost"),
        ("avis-reobertura-periode", "periode"),
        ("avis-salt-serie-factures", "rebut"),
        ("avis-ajut-justificacio", "data"),
        ("avis-ajut-requeriment", "sollicitud"),
        ("avis-ajut-despesa-anullada", "import"),
    ],
)
def test_a_text_without_a_required_variable_is_not_saved(make_admin, name, missing):  # noqa: F811
    key = f"{AREA}.{name}"
    value = texts.current(key).replace(f"{{{missing}}}", "")
    with pytest.raises(ValidationError, match=missing):
        business_settings.change(key, value, make_admin(Role.Code.ADMINISTRATOR))
    assert not SettingVersion.objects.exists()


def test_the_saved_text_goes_out(make_admin):  # noqa: F811
    key = f"{AREA}.avis-ajut-requeriment"
    edited = "Requeriment {sollicitud}\n\n«{convocatoria}»: {data}, falten {dies} dies."
    business_settings.change(key, edited, make_admin(Role.Code.ADMINISTRATOR), "Prova inventada")
    for days in (0, 7):  # l'avís del dia que es registra té el seu text: no canvia
        mail.queue_email("avis-ajut-requeriment", to="t@example.org", context={**DUE, "days": days})
    first, reminder = OutgoingEmail.objects.order_by("pk")
    assert first.subject == "Ajut: requeriment d'esmena nou"
    assert (reminder.subject, reminder.body_text) == (
        "Requeriment 3",
        "«Ajut d'exemple»: 15/01/2027, falten 7 dies.\n",
    )
