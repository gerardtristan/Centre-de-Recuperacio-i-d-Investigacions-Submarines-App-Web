"""L'avís de l'RGPD, art. 14, al rebut de l'alta (T-DX-265; P-944, opció B; decisió 120): «per a
una altra persona» i presencial, sí; «per a mi», no; i el correu següent (l'alta aprovada), no.
Només dades inventades."""

import pytest
from django.conf import settings
from django.urls import reverse

from apps.core.models import OutgoingEmail, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members import admissions
from apps.members.models import MemberRequest
from apps.members.tests.test_join import (  # noqa: F401 (fixture texts)
    IN_PERSON,
    admin_client,
    form_data,
    submit,
    texts,
    visitor,
)

pytestmark = pytest.mark.django_db
POLICY_URL = settings.PUBLIC_SITE_URL + "/politica-de-privacitat/"
OPENING = "Protecció de dades: el responsable de les teves dades és el C.R.I.S."


def receipt():
    return OutgoingEmail.objects.get(template="rebut-sollicitud-alta").body_text


def test_for_another_person_the_receipt_has_the_notice_and_the_next_email_not(make_admin, texts):  # noqa: F811
    assert submit().status_code == 303  # `form_data`: «per a una altra persona»
    body = receipt()
    assert OPENING in body and body.endswith(f"{POLICY_URL}\n")
    admissions.approve_join(MemberRequest.objects.get(), by=make_admin(Role.Code.SECRETARY))
    later = OutgoingEmail.objects.exclude(template="rebut-sollicitud-alta")
    assert later.exists() and not any(OPENING in e.body_text for e in later)


def test_for_me_the_receipt_has_no_notice(texts):  # noqa: F811
    client = visitor()
    data = form_data(for_whom="self", first_name="Visitant", last_name="Prova")
    assert client.post(reverse("members:join"), data).status_code == 303
    body = receipt()
    assert OPENING not in body and POLICY_URL not in body


def test_in_person_the_receipt_has_the_notice(make_admin, texts):  # noqa: F811
    client = admin_client(make_admin(Role.Code.SECRETARY))
    assert client.post(reverse(IN_PERSON), form_data()).status_code == 303
    assert OPENING in receipt() and POLICY_URL in receipt()
