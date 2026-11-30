"""Capçaleres de la baixa d'un clic (T-M07-33; 108, C.5; RFC 2369 i 8058): `queue_email` les
desa, `deliver` les posa al missatge i es buiden amb el cos. Només dades inventades."""

import pytest
from django.core import mail as django_mail

from apps.core import mail
from apps.core.models import OutgoingEmail

pytestmark = pytest.mark.django_db

HEADERS = {
    "List-Unsubscribe": "<https://cris1954.cat/butlleti/baixa/testimoni-inventat/>",
    "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
}


def test_the_headers_reach_the_message_and_are_emptied_after_sending():
    email = mail.queue_email("prova", to="anna@example.org", headers=HEADERS)
    assert email.headers == HEADERS
    mail.deliver(email.pk)
    [message] = django_mail.outbox
    for name, value in HEADERS.items():
        assert message.extra_headers[name] == value
        assert f"{name}: {value}" in message.message().as_string()
    email.refresh_from_db()
    assert (email.status, email.headers) == (OutgoingEmail.Status.SENT, {})


def test_without_headers_the_message_has_none():
    mail.deliver(mail.queue_email("prova", to="anna@example.org").pk)
    assert "List-Unsubscribe" not in django_mail.outbox[0].message().as_string()


@pytest.mark.parametrize(
    "headers",
    [
        {"Bcc": "algu@example.org"},
        {"List-Unsubscribe": "<https://cris1954.cat/>\r\nBcc: algu@example.org"},
    ],
)
def test_only_the_unsubscribe_headers_without_line_breaks_are_accepted(headers):
    with pytest.raises(ValueError):
        mail.queue_email("prova", to="anna@example.org", headers=headers)
    assert not OutgoingEmail.objects.exists()
