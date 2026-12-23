"""Textos editables dels correus de les activitats (ENC-018; T-M00-08; RN-M02-19). El que és comú a
totes les àrees (variables, HTML, vista prèvia, línies) és a `apps/core/tests/test_texts.py`. Només
dades inventades."""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.http import Http404
from django.urls import reverse

from apps.activities import certificates, email_texts, notifications
from apps.activities.models import Activity
from apps.core import business_settings, texts
from apps.core.models import AuditEntry, OutgoingEmail, Role, RolePermission, SettingVersion
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client

from .test_attendance import course, manager  # noqa: F401 (fixtures)
from .test_notifications import with_email

pytestmark = pytest.mark.django_db

R = Role.Code
AREA = email_texts.AREA
CODE = f"settings.section.{AREA}"
PASSED = f"{AREA}.resultat-curs-apte"
EDITED = "Enhorabona: {activitat}\n\nHola!\n\nJa tens el curs «{activitat}» aprovat.\n"
DAY = datetime.date(2027, 1, 15)
AT = datetime.datetime(2027, 1, 15, 9, 5)
CLASSES = [
    {"day": DAY, "time": "10:00", "place": "Piscina"},
    {"day": DAY, "time": "12:00", "place": "Port"},
]
TITLE = "Curs d'iniciació"

# El context que posa `notifications` a cada correu, un cop per cas, i el text que li toca.
CASES = [
    ("recordatori-activitat", {"day": DAY, "time": "10:00", "place": "Port"},
     "recordatori-activitat", "«Curs d'iniciació».\nHora: 10:00\nLloc: Port\n\nSi no hi pots"),
    ("recordatori-activitat", {"day": DAY, "time": "", "place": ""},
     "recordatori-activitat", "el 15/01/2027 tens «Curs d'iniciació».\n\nSi no hi pots"),
    ("resultat-curs", {"passed": True}, "resultat-curs-apte", "Has superat el curs"),
    ("resultat-curs", {"passed": False}, "resultat-curs-no-apte", "és «no apte»"),
    ("certificat-emes", {"number": "2027-1"}, "certificat-emes", "amb el número 2027-1."),
    ("reforc-confirmat", {"sessions": CLASSES, "amount": "30,00 €"}, "reforc-confirmat-amb-preu",
     ":\n\n- 15/01/2027 10:00 · Piscina\n- 15/01/2027 12:00 · Port\n\nPreu: 30,00 €."),
    ("reforc-confirmat", {"sessions": CLASSES, "amount": ""}, "reforc-confirmat-sense-cost",
     "No tenen cap cost."),
    ("confirmacio-inscripcio", {"starts_on": DAY}, "confirmacio-inscripcio",
     "Comença el 15/01/2027."),
    ("termini-pagament", {"amount": "45,00 €", "due_at": AT, "link": "https://exemple.invalid/1/"},
     "termini-pagament", "paga 45,00 € abans del 15/01/2027 09:05;"),
    ("oferta-placa", {"expires_at": AT}, "oferta-placa", "abans del 15/01/2027 09:05;"),
    ("cancellacio-inscripcio", {"by_club": True, "reason": "Mala mar"}, "cancellacio-activitat",
     "El club ha cancel·lat «Curs d'iniciació».\nMotiu: Mala mar\n"),
    ("cancellacio-inscripcio", {"by_club": False, "reason": ""}, "cancellacio-inscripcio",
     "s'ha cancel·lat.\nSi ja l'havies pagada, el club revisarà"),
    ("resposta-baixa-activitat", {"accepted": True, "reason": "D'acord"},
     "resposta-baixa-acceptada", "queda cancel·lada.\nMotiu: D'acord\nSi ja l'havies pagada"),
    ("resposta-baixa-activitat", {"accepted": False, "reason": "Ja és feta"},
     "resposta-baixa-no-acceptada", "la inscripció continua.\nMotiu: Ja és feta\n"),
    ("canvi-programa", {"day": DAY, "time": "10:00", "place": "Port", "cancelled": False},
     "canvi-programa", "ara és el 15/01/2027 a les 10:00, Port."),
    ("canvi-programa", {"day": DAY, "time": "10:00", "place": "Port", "cancelled": True},
     "canvi-programa-cancellada", "S'ha cancel·lat la sessió del 15/01/2027"),
    ("canvi-programa", {"starts_on": DAY, "ends_on": DAY, "place": "Port", "meeting_point": ""},
     "canvi-programa-activitat", "queda així:\nDia: 15/01/2027\nLloc: Port\n\nTrobaràs"),
    ("missatge-activitat", {"subject": "Canvi d'hora", "body": "Ens veiem al moll.",
                            "sender": "Pau Exemple"},
     "missatge-activitat", "Ens veiem al moll.\n\n— Pau Exemple, de part del club"),
]  # fmt: skip


@pytest.mark.parametrize(("template", "context", "name", "expected"), CASES)
def test_each_case_has_one_text_with_its_values(template, context, name, expected):
    context = {"title": TITLE} | context
    keys = [
        key
        for key, entry in email_texts.EMAILS.items()
        if entry.template == template and (entry.when is None or entry.when(context))
    ]
    assert keys == [f"{AREA}.{name}"]
    subject, body, _language = texts.render_email(template, context, "ca")
    assert expected in body and TITLE in body
    # L'assumpte és text pla: abans hi sortia «Curs d&#x27;iniciació».
    assert "&" not in subject and (TITLE in subject or subject == "Canvi d'hora")


def test_every_email_to_a_participant_is_editable_and_the_internal_notice_is_not():
    assert {f"{AREA}.{name}" for _t, _c, name, _e in CASES} == set(email_texts.EMAILS)
    edited = {entry.template for entry in email_texts.EMAILS.values()}
    assert edited == set(notifications.NOTICE_TITLES)  # els que van als participants
    assert notifications.LEAVE_REQUEST not in texts.TEMPLATES  # P-383, decisió 130


def test_the_saved_text_goes_out_and_saving_it_empty_goes_back(
    course, make_admin  # noqa: F811
):  # fmt: skip
    admin = make_admin(R.ADMINISTRATOR)
    business_settings.change(PASSED, EDITED, admin, "Prova inventada")
    entry = AuditEntry.objects.get(action=business_settings.ACTION_CHANGED, field=PASSED)
    assert (entry.old_value, entry.new_value) == ("", EDITED)

    with_email(course.student, "alumna@example.org")
    certificates.record_outcome(course.student, result="pass", by=course.own)
    email = OutgoingEmail.objects.get(template=notifications.OUTCOME)
    title = Activity.objects.get(pk=course.activity.pk).title
    assert email.subject == f"Enhorabona: {title}"
    assert email.body_text == f"Hola!\n\nJa tens el curs «{title}» aprovat.\n"

    business_settings.change(PASSED, "", admin)
    assert texts.current(PASSED).startswith("Resultat del curs: {activitat}")
    assert SettingVersion.objects.latest("pk").previous_value.startswith("Enhorabona")


@pytest.mark.parametrize("missing", ["activitat", "import", "termini", "enllac"])
def test_the_payment_email_cannot_lose_its_variables(make_admin, missing):  # noqa: F811
    key = f"{AREA}.termini-pagament"
    value = texts.current(key).replace(f"{{{missing}}}", "")
    with pytest.raises(ValidationError, match=missing):
        business_settings.change(key, value, make_admin(R.ADMINISTRATOR))
    assert not SettingVersion.objects.exists()


def _url(name="setting_detail", *args):
    return reverse(f"administration:{name}", args=[AREA, *args])


def test_only_who_has_the_area_sees_it_and_only_the_editor_saves(make_admin):  # noqa: F811
    detail = _url("setting_detail", PASSED)
    for role in (R.SECRETARY, R.COURSES_MANAGER):  # d'inici, només l'administrador (097, P-380)
        client = admin_client(make_admin(role))
        assert client.get(_url("settings_section")).status_code == 404
        assert client.post(detail, {"value": EDITED, "note": ""}).status_code == 404
    RolePermission.objects.create(
        role=Role.objects.get(code=R.TREASURER), permission_code=CODE, scope="read"
    )
    reader = make_admin(R.TREASURER)
    client = admin_client(reader)
    assert client.get(detail).status_code == 200  # «Cons.»: el veu i no el desa
    assert client.post(detail, {"value": EDITED, "note": ""}).status_code == 404
    with pytest.raises(Http404):
        business_settings.change(PASSED, EDITED, reader)
    assert not SettingVersion.objects.exists()

    client = admin_client(make_admin(R.ADMINISTRATOR))
    assert "Resultat del curs: apte" in client.get(_url("settings_section")).content.decode()
    preview = client.post(detail, {"value": EDITED, "note": "", "preview": ""}).content.decode()
    assert "Enhorabona: Sortida inventada a la costa" in preview
    assert not SettingVersion.objects.exists()  # la vista prèvia no desa res
    assert client.post(detail, {"value": EDITED, "note": ""}).status_code == 302
    assert texts.current(PASSED) == EDITED.rstrip("\n")
