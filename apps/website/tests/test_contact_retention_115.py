"""Conservació dels missatges de contacte (decisió 115; P-486, P-620 A, P-623; RN-M07-07,
CA-M07-12): a la safata fins a `website.contact_retention_months` (12) després de respondre'ls o
tancar-los, bloquejats `website.contact_blocked_months` (36) més, només per a qui té WP11, i
després anonimitzats, no esborrats. Només dades inventades."""

import datetime
import importlib

import pytest
from django.apps import apps as django_apps
from django.core.exceptions import PermissionDenied, ValidationError
from django.urls import reverse
from django.utils import timezone

from apps.core import business_settings
from apps.core.models import AuditEntry, Role, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.payments.expiry import months_after
from apps.website import contact
from apps.website.models import ContactMessage
from apps.website.tests.test_contact_07 import _message

pytestmark = pytest.mark.django_db
R = Role.Code
SECOND = datetime.timedelta(seconds=1)
# Marge dels missatges que han de quedar dins del termini: el servei torna a calcular el límit
# amb l'hora de la petició, i un segon s'acaba en una màquina carregada.
INSIDE = datetime.timedelta(hours=1)
BLOCKED_LIST = reverse("administration:website_contact_blocked")
LOCKED_DATA = reverse("administration:locked_data")


def _blocked_url(message):
    return reverse("administration:website_contact_blocked_detail", args=[message.pk])


@pytest.fixture
def now():
    return timezone.now()


@pytest.fixture
def limits(now):
    """La data a partir de la qual un missatge acabat és bloquejat, i la de l'anonimització."""
    blocked = months_after(now, -12)
    return blocked, months_after(blocked, -36)


def test_the_terms_are_settings_that_only_the_administrator_edits(make_admin):  # noqa: F811
    retention = Setting.objects.get(key=contact.RETENTION_MONTHS)
    blocked = Setting.objects.get(key=contact.BLOCKED_MONTHS)
    assert (business_settings.get(retention.key), retention.min_value, retention.max_value) == (
        12,
        1,
        24,
    )
    assert (business_settings.get(blocked.key), blocked.min_value, blocked.max_value) == (36, 0, 36)
    assert business_settings.can_edit(make_admin(R.ADMINISTRATOR), blocked)
    for role in (R.SECRETARY, R.PRESIDENT, R.TREASURER):
        assert not business_settings.can_edit(make_admin(role), blocked)


def test_p620_answered_or_closed_leave_the_inbox_the_day_after_the_term(
    make_admin,  # noqa: F811
    now,
    limits,
):
    blocked_since, _anonymise_since = limits
    answered_in = _message(status="answered", finished_at=blocked_since + INSIDE)
    answered_out = _message(status="answered", finished_at=blocked_since - SECOND)
    closed_out = _message(status="closed", finished_at=blocked_since - SECOND)
    new_old = _message()
    ContactMessage.objects.filter(pk=new_old.pk).update(created_at=now - datetime.timedelta(1500))
    secretary = make_admin(R.SECRETARY)

    assert set(contact.visible_to(secretary)) == {answered_in, new_old}
    assert set(contact.blocked()) == {answered_out, closed_out}
    # Fora de la safata també vol dir que la fitxa és «no trobat».
    client = admin_client(secretary)
    url = reverse("administration:website_contact_message", args=[answered_out.pk])
    assert client.get(url).status_code == 404


def test_the_term_is_the_setting(make_admin, now):  # noqa: F811
    message = _message(status="closed", finished_at=now - datetime.timedelta(days=40))
    assert not contact.blocked().exists()
    business_settings.change(contact.RETENTION_MONTHS, 1, make_admin(R.ADMINISTRATOR))
    assert list(contact.blocked()) == [message]


def test_past_the_blocking_term_they_are_anonymised_once_and_kept(now, limits):
    _blocked_since, anonymise_since = limits
    kept = _message(
        status="answered", answer="Resposta inventada", finished_at=anonymise_since + SECOND
    )
    old = _message(status="closed", closed_reason="Resolt", finished_at=anonymise_since - SECOND)
    new_old = _message()
    ContactMessage.objects.filter(pk=new_old.pk).update(created_at=now - datetime.timedelta(3000))

    assert contact.anonymise_expired(now) == 1
    old.refresh_from_db()
    assert (old.name, old.email, old.body, old.answer, old.closed_reason) == ("",) * 5
    assert (old.reason.name, old.status, old.anonymised_at) == ("Quotes", "closed", now)
    assert old.created_at and old.finished_at == anonymise_since - SECOND
    kept.refresh_from_db()
    assert (kept.name, kept.answer, kept.anonymised_at) == (
        "Nom Inventat",
        "Resposta inventada",
        None,
    )
    assert list(contact.blocked()) == [kept]
    new_old.refresh_from_db()
    assert new_old.body == "Text" and new_old.anonymised_at is None
    entry = AuditEntry.objects.get(action=contact.ACTION_ANONYMISED)
    assert entry.actor_kind == AuditEntry.ActorKind.SYSTEM and entry.target_id == str(old.pk)
    assert "Inventat" not in str(entry.details) and "Text" not in str(entry.details)
    # Idempotent.
    assert contact.anonymise_expired(now) == 0
    assert AuditEntry.objects.filter(action=contact.ACTION_ANONYMISED).count() == 1


def test_with_no_blocking_term_they_are_anonymised_right_after_the_retention(make_admin, now):  # noqa: F811
    business_settings.change(contact.BLOCKED_MONTHS, 0, make_admin(R.ADMINISTRATOR))
    _message(status="closed", finished_at=months_after(now, -12) - SECOND)
    assert contact.anonymise_expired(now) == 1


def test_only_wp11_sees_the_blocked_messages_and_each_look_is_recorded(make_admin, limits):  # noqa: F811
    blocked_since, _anonymise_since = limits
    message = _message(
        status="answered", answer="Resposta inventada", finished_at=blocked_since - SECOND
    )
    active = _message(status="closed", finished_at=blocked_since + INSIDE)
    # Un cos que no surt enlloc més de la pàgina (el menú té «Textos legals», T-DX-236)
    ContactMessage.objects.filter(pk=message.pk).update(body="Cos inventat del missatge")
    # La Secretaria té la safata (WP5) i el Tresorer, M13 (dades bloquejades econòmiques): cap
    # dels dos no té WP11 (decisió 115, minimització).
    for role in (R.SECRETARY, R.TREASURER):
        other = admin_client(make_admin(role))
        for url in (BLOCKED_LIST, _blocked_url(message)):
            assert other.get(url).status_code == 404
        assert other.post(_blocked_url(message), {"reason": "Prova"}).status_code == 404
    page = admin_client(make_admin(R.TREASURER)).get(LOCKED_DATA).content.decode()
    assert BLOCKED_LIST not in page

    admin = make_admin(R.ADMINISTRATOR)
    client = admin_client(admin)
    assert BLOCKED_LIST in client.get(LOCKED_DATA).content.decode()
    page = client.get(BLOCKED_LIST).content.decode()
    assert "Quotes" in page and "Nom Inventat" not in page and "inventat@example.com" not in page
    assert client.get(_blocked_url(active)).status_code == 404
    page = client.get(_blocked_url(message)).content.decode()
    assert "Nom Inventat" not in page and "Cos inventat del missatge" not in page
    page = client.post(_blocked_url(message), {"reason": " "}).content.decode()
    assert "Nom Inventat" not in page and not AuditEntry.objects.filter(
        action=contact.ACTION_BLOCKED_VIEWED
    )
    reason = "Reclamació inventada a l'APDCAT"
    page = client.post(_blocked_url(message), {"reason": reason}).content.decode()
    assert (
        "Nom Inventat" in page and "inventat@example.com" in page and "Resposta inventada" in page
    )
    entry = AuditEntry.objects.get(action=contact.ACTION_BLOCKED_VIEWED)
    assert (entry.reason, entry.target_id, entry.actor_account_id) == (
        reason,
        str(message.pk),
        admin.pk,
    )


def test_the_service_checks_wp11_and_the_reason_again(make_admin, limits):  # noqa: F811
    message = _message(status="closed", finished_at=limits[0] - SECOND)
    for role in (R.SECRETARY, R.TREASURER):
        with pytest.raises(PermissionDenied):
            contact.consult_blocked(message, by=make_admin(role), reason="Prova")
    with pytest.raises(ValidationError):
        contact.consult_blocked(message, by=make_admin(R.ADMINISTRATOR), reason=" ")


# --- La migració de dades (`website/0036`) --------------------------------------------------


def _migration():
    return importlib.import_module("apps.website.migrations.0036_contact_blocking")


def test_the_migration_raises_the_old_default_to_12():
    Setting.objects.filter(key=contact.RETENTION_MONTHS).update(initial_value=6)
    _migration().load(django_apps, None)
    assert business_settings.get(contact.RETENTION_MONTHS) == 12


def test_the_migration_does_not_overwrite_an_edited_value(make_admin):  # noqa: F811
    Setting.objects.filter(key=contact.RETENTION_MONTHS).update(initial_value=6)
    business_settings.change(contact.RETENTION_MONTHS, 6, make_admin(R.ADMINISTRATOR))
    _migration().load(django_apps, None)
    assert Setting.objects.get(key=contact.RETENTION_MONTHS).initial_value == 6
    assert business_settings.get(contact.RETENTION_MONTHS) == 6


def test_the_migration_only_raises_the_old_default():
    Setting.objects.filter(key=contact.RETENTION_MONTHS).update(initial_value=9)
    _migration().load(django_apps, None)
    assert business_settings.get(contact.RETENTION_MONTHS) == 9
