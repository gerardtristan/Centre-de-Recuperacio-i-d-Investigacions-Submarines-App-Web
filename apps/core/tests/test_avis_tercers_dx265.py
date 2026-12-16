"""Avís de l'RGPD, art. 14, al primer correu d'una persona les dades de la qual pot haver donat
una altra (T-DX-265; P-944, opció B; decisió 120): el paràgraf editable i la política de
privacitat pública. Els fluxos (alta, inscripció i llicència) tenen la prova a la seva app. Només
dades inventades."""

import datetime

import pytest
from django.conf import settings
from django.core.exceptions import ValidationError
from django.test import Client
from django.urls import reverse

from apps.core import business_settings, mail, texts
from apps.core.models import LegalText, Person, Role, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db

POLICY_URL = settings.PUBLIC_SITE_URL + "/politica-de-privacitat/"
OPENING = "Protecció de dades: el responsable de les teves dades és el C.R.I.S."


def leave(person=None, **kwargs):
    context = {"effective_on": datetime.date(2026, 12, 31)}
    return mail.queue_email(
        "baixa-efectiva", to="anna@example.org", person=person, context=context, **kwargs
    )


def a_person():
    return Person.objects.create(first_name="Anna", contact_email="anna@example.org")


def test_the_notice_is_an_editable_text_with_its_setting_and_a_valid_default():
    setting = Setting.objects.get(key=texts.NOTICE)  # el crea `core/0105`
    assert (setting.module, setting.value_type, setting.initial_value) == (
        "texts-members",
        "text",
        "",
    )
    texts.validate(texts.NOTICE, str(texts.PARAGRAPHS[texts.NOTICE].default))
    assert texts.is_editable(setting) and texts.NOTICE not in texts.EMAILS


def test_without_a_person_the_notice_goes_with_the_policy_link():
    body = leave(third_party=True).body_text
    assert body.endswith(f"{POLICY_URL}\n") and OPENING in body
    assert body.index("31/12/2026") < body.index(OPENING)  # al final del correu


def test_only_the_first_email_of_the_person_has_the_notice():
    person = a_person()
    first = leave(person, third_party=True)
    second = leave(person, third_party=True)
    assert OPENING in first.body_text and POLICY_URL in first.body_text
    assert OPENING not in second.body_text and POLICY_URL not in second.body_text


def test_without_third_party_there_is_no_notice():
    assert OPENING not in leave(a_person()).body_text
    assert OPENING not in leave().body_text


def test_the_edited_notice_is_sent_and_one_without_the_link_is_rejected(make_admin):  # noqa: F811
    secretary = make_admin(Role.Code.SECRETARY)
    business_settings.change(texts.NOTICE, "Text inventat del club.\n{enllac}", secretary)
    assert leave(third_party=True).body_text.endswith(f"Text inventat del club.\n{POLICY_URL}\n")
    for value in ("Sense l'enllaç.", "Amb <a href='x'>HTML</a> {enllac}", "{nom} {enllac}"):
        with pytest.raises(ValidationError):
            texts.validate(texts.NOTICE, value)


def test_the_notice_preview_has_no_subject_line():
    label, body = texts.preview(texts.NOTICE, "")
    assert str(texts.PARAGRAPHS[texts.NOTICE].label) == label
    assert body.startswith(OPENING) and body.endswith("/politica-de-privacitat/")


def test_the_current_privacy_policy_is_public_and_without_one_not_found():
    url = reverse("core:privacy")
    assert url == "/politica-de-privacitat/"
    assert Client().get(url).status_code == 404
    LegalText.objects.create(kind="privacy", version=1, content="Política inventada v1.")
    LegalText.objects.create(kind="privacy", version=2, content="Política inventada v2.")
    html = Client().get(url).content.decode()
    assert "Política inventada v2." in html and "v1." not in html and "Versió 2" in html
