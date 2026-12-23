"""Contacte (T-M07-11 i T-M07-12; CA-M07-11 i 12, RN-M07-07, 08 i 14). Només dades inventades."""

import time

import pytest
from django.core import signing
from django.urls import reverse

from apps.core import business_settings
from apps.core.models import AuditEntry, LegalText, OutgoingEmail, Role, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.website import contact, tasks
from apps.website.models import ContactMessage, ContactReason

pytestmark = pytest.mark.django_db
R = Role.Code
URL = "/contacte/"


@pytest.fixture
def enabled():
    Setting.objects.filter(key=contact.ENABLED).update(initial_value=True)


@pytest.fixture
def privacy():
    return LegalText.objects.create(kind="privacy", version=1, content="Política inventada")


def _started(seconds_ago=10):
    return signing.dumps(time.time() - seconds_ago, salt=contact._SALT)


def _data(**extra):
    data = {
        "reason": ContactReason.objects.get(name="Quotes").pk,
        "name": "Nom Inventat",
        "email": "inventat@example.com",
        "body": "Quan es paga la quota?",
        "accept_privacy": "on",
        "web": "",
        "started": _started(),
    }
    return {**data, **extra}


def test_the_initial_reasons_go_to_the_secretary():
    names = list(ContactReason.objects.values_list("name", flat=True))
    assert names == ["Cursos", "Sortides", "Quotes", "Llicències", "Altres"]
    for reason in ContactReason.objects.all():
        assert list(reason.roles.values_list("code", flat=True)) == [R.SECRETARY]


def test_switched_off_the_form_is_not_found(client, privacy):
    assert business_settings.get(contact.ENABLED) is False
    assert client.get(URL).status_code == 404
    assert client.post(URL, _data()).status_code == 404
    assert not ContactMessage.objects.exists()


def test_ca_m07_11_a_message_is_saved_without_ip_and_the_answer_is_generic(
    client, enabled, privacy
):
    response = client.post(URL, _data())
    assert response.status_code == 303
    assert response["Location"] == reverse("website:contact")
    message = ContactMessage.objects.get()
    assert message.reason.name == "Quotes" and message.privacy_text == privacy
    assert not any("ip" in field.name for field in ContactMessage._meta.fields)
    page = client.get(URL).content.decode()
    assert (
        "Missatge enviat" in page
        and "Torna a la portada" in page
        and "inventat@example.com" not in page
    )


@pytest.mark.parametrize(
    "robot", [{"web": "http://spam.example"}, {"started": "massa ràpid"}, {"started": "fals"}]
)
def test_ca_m07_11_a_robot_gets_the_same_answer_and_nothing_is_saved(
    client, enabled, privacy, robot
):
    if robot.get("started") == "massa ràpid":
        robot = {"started": _started(1)}
    response = client.post(URL, _data(**robot))
    assert response.status_code == 303 and response["Location"] == reverse("website:contact")
    assert "Missatge enviat" in client.get(URL).content.decode()
    assert not ContactMessage.objects.exists()


def test_ca_m07_11_too_many_requests_from_one_origin_save_nothing(
    client, enabled, privacy, settings
):
    settings.JOIN_FORM_ORIGIN_MAX = 1
    client.post(URL, _data())
    response = client.post(URL, _data(body="Un altre"))
    assert response.status_code == 303
    assert ContactMessage.objects.count() == 1


def test_without_a_privacy_text_nobody_can_write(client, enabled):
    page = client.get(URL).content.decode()
    assert "no es pot escriure al club" in page and "<form" not in page
    client.post(URL, _data())
    assert not ContactMessage.objects.exists()


def test_the_form_has_the_honeypot_and_the_signed_time(client, enabled, privacy):
    page = client.get(URL).content.decode()
    assert 'name="web"' in page and 'name="started"' in page


def test_the_consent_shows_plain_text_and_the_version_only_in_the_window(client, enabled, privacy):
    """P2 de T-DX-220: la casella i la llegenda, sense «Textos legals (versió N)»; la versió és al
    títol de la finestra que obre el text."""
    page = client.get(URL).content.decode()
    label = page.split('<label class="casella">', 1)[1].split("</label>", 1)[0]
    assert "versió" not in label and "Política de privacitat" in label
    assert "<legend>Privacitat</legend>" in page
    assert "(versió 1)" in page.split('id="text-privacy-titol"', 1)[1].split("</h3>", 1)[0]


def _message(reason="Quotes", **fields):
    privacy = LegalText.objects.get_or_create(kind="privacy", version=1, defaults={"content": "P"})
    return ContactMessage.objects.create(
        reason=ContactReason.objects.get(name=reason), name="Nom Inventat",
        email="inventat@example.com", body="Text", privacy_text=privacy[0], **fields,
    )  # fmt: skip


def test_rn_m07_07_the_inbox_only_shows_the_reasons_of_the_account_roles(make_admin):  # noqa: F811
    quotes, courses = _message("Quotes"), _message("Cursos")
    ContactReason.objects.get(name="Cursos").roles.set([Role.objects.get(code=R.TREASURER)])
    assert list(contact.visible_to(make_admin(R.SECRETARY))) == [quotes]
    # L'administrador té WP5, però cap motiu no és del seu rol fins que el reparteix (WP8).
    assert not contact.visible_to(make_admin(R.ADMINISTRATOR)).exists()
    # El tresorer és al rol del motiu, però no té WP5.
    assert not contact.visible_to(make_admin(R.TREASURER)).exists()
    assert courses.pk


def test_closing_needs_a_reason_and_is_recorded(make_admin):  # noqa: F811
    from django.core.exceptions import ValidationError

    secretary, message = make_admin(R.SECRETARY), _message()
    with pytest.raises(ValidationError):
        contact.close(message, actor=secretary, reason=" ")
    contact.close(message, actor=secretary, reason="Resolt per telèfon")
    message.refresh_from_db()
    assert message.status == ContactMessage.Status.CLOSED and message.finished_at
    entry = AuditEntry.objects.get(action=contact.ACTION_CLOSED)
    assert (entry.old_value, entry.new_value, entry.reason) == (
        "new",
        "closed",
        "Resolt per telèfon",
    )
    with pytest.raises(ValidationError):
        contact.close(message, actor=secretary, reason="Un altre cop")


def test_closing_out_of_scope_is_not_found(make_admin):  # noqa: F811
    with pytest.raises(ContactMessage.DoesNotExist):
        contact.close(_message(), actor=make_admin(R.ADMINISTRATOR), reason="Fora d'abast")
    with pytest.raises(ContactMessage.DoesNotExist):
        contact.close(_message(), actor=make_admin(R.TREASURER), reason="Sense permís")


def test_the_purge_runs_every_day():
    periodic = tasks.app.periodic_registry.periodic_tasks[("website.purge_contact_messages", "")]
    assert periodic.cron == "35 3 * * *"


def test_a_visitor_who_fixes_an_error_quickly_is_not_taken_for_a_robot(client, enabled, privacy):
    """Revisió de la #580: el formulari amb errors torna amb la mateixa hora d'obertura, i
    corregir-lo en menys de 3 segons no perd el missatge."""
    import re

    page = client.post(URL, _data(body="")).content.decode()
    started = re.search(r'name="started" value="([^"]+)"', page).group(1)
    client.post(URL, _data(started=started))
    assert ContactMessage.objects.count() == 1


@pytest.mark.parametrize("method", ["head", "put"])
def test_switched_off_any_method_is_not_found(client, method):
    assert getattr(client, method)(URL).status_code == 404


# --- Correus (T-M07-13b) ---------------------------------------------------------------------


def _with_email(account, address):
    account.notification_email = address
    account.save(update_fields=["notification_email"])
    return account


def test_ca_m07_11_only_the_accounts_of_the_reason_get_the_notice_without_the_visitor_data(
    client,
    enabled,
    privacy,
    make_admin,  # noqa: F811
):
    _with_email(make_admin(R.SECRETARY), "secretaria@example.com")
    _with_email(make_admin(R.ADMINISTRATOR), "admin@example.com")  # WP5, cap motiu seu
    _with_email(make_admin(R.TREASURER), "tresorer@example.com")  # sense WP5
    client.post(URL, _data())
    email = OutgoingEmail.objects.get()
    assert (email.to_address, email.template) == ("secretaria@example.com", contact.NOTICE_TEMPLATE)
    assert "Quotes" in email.subject
    for private in ("Nom Inventat", "inventat@example.com", "Quan es paga"):
        assert private not in email.subject + email.body_text


def test_a_robot_message_notifies_nobody(client, enabled, privacy, make_admin):  # noqa: F811
    _with_email(make_admin(R.SECRETARY), "secretaria@example.com")
    client.post(URL, _data(web="http://spam.example"))
    assert not OutgoingEmail.objects.exists()


def test_replying_queues_the_answer_to_the_visitor_and_is_recorded(make_admin):  # noqa: F811
    from django.core.exceptions import ValidationError

    secretary, message = make_admin(R.SECRETARY), _message()
    with pytest.raises(ValidationError):
        contact.reply(message, actor=secretary, answer=" ")
    contact.reply(message, actor=secretary, answer="Es paga al gener (inventat).")
    message.refresh_from_db()
    assert (message.status, message.answered_by, message.finished_at is not None) == (
        ContactMessage.Status.ANSWERED, secretary, True,
    )  # fmt: skip
    email = OutgoingEmail.objects.get()
    assert (email.to_address, email.template) == ("inventat@example.com", contact.REPLY_TEMPLATE)
    assert "Es paga al gener" in email.body_text
    entry = AuditEntry.objects.get(action=contact.ACTION_ANSWERED)
    assert (entry.old_value, entry.new_value) == ("new", "answered")
    with pytest.raises(ValidationError):
        contact.reply(message, actor=secretary, answer="Un altre cop")


def test_replying_out_of_scope_is_not_found(make_admin):  # noqa: F811
    for account in (make_admin(R.ADMINISTRATOR), make_admin(R.TREASURER)):
        with pytest.raises(ContactMessage.DoesNotExist):
            contact.reply(_message(), actor=account, answer="Fora d'abast")
    assert not OutgoingEmail.objects.exists()


@pytest.mark.parametrize("template", [contact.NOTICE_TEMPLATE, contact.REPLY_TEMPLATE])
def test_the_subject_is_not_html_escaped(template):
    from apps.core import mail

    email = mail.queue_email(
        template, to="x@example.org", context={"reason": "Cursos & sortides", "answer": "a"}
    )
    assert "Cursos & sortides" in email.subject


def test_the_reply_goes_out_with_the_edited_text_and_the_notice_is_fixed(make_admin):  # noqa: F811
    """ENC-018 (d): la resposta al visitant s'edita; l'avís intern, no (P-383, decisió 130)."""
    from django.core.exceptions import ValidationError

    from apps.core import business_settings, texts

    key, admin = "texts-website.resposta-contacte", make_admin(R.ADMINISTRATOR)
    with pytest.raises(ValidationError, match="resposta"):  # sense la resposta, no es desa
        business_settings.change(key, "Hola\n\nGràcies per escriure'ns.", admin)
    business_settings.change(key, "Sobre «{motiu}»\n\n{resposta}\n\nFins aviat!", admin)
    message = _message()
    contact.reply(message, actor=make_admin(R.SECRETARY), answer="Es paga al gener (inventat).")
    email = OutgoingEmail.objects.get()
    assert email.subject == f"Sobre «{message.reason.name}»"
    assert email.body_text == "Es paga al gener (inventat).\n\nFins aviat!\n"
    assert contact.NOTICE_TEMPLATE not in texts.TEMPLATES
