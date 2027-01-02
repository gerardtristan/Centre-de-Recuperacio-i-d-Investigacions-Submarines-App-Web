import re
from contextlib import contextmanager
from io import StringIO
from types import SimpleNamespace

import pytest
from django.core.management import call_command
from django.db import transaction
from django.test import override_settings
from django.utils import timezone

from apps.accounts.models import Account, TotpDevice
from apps.core import mail
from apps.core.crypto import encrypt
from apps.core.models import AccountRole, OutgoingEmail, Person, Role, RolePermission


@contextmanager
def loaded_demo(django_db_blocker, folder, settings=None):
    """`seed_demo_data` carregat un sol cop per a totes les proves d'un fitxer o d'una classe
    (decisió 127): la càrrega tarda mig minut. Cada prova desfà el que hi canvia, i en acabar no en
    queda res. La fixture que el fa servir ha de demanar `django_db_setup`."""
    settings = settings or override_settings(SETTINGS_MODULE="config.settings.dev", DEBUG=True)
    out, path = StringIO(), folder / "cluber.csv"
    with django_db_blocker.unblock(), transaction.atomic():
        today = timezone.localdate()  # abans de la càrrega: el dia que hi fan servir els socis
        with settings:
            call_command("seed_demo_data", "--cluber-file", str(path), stdout=out)
        yield SimpleNamespace(output=out.getvalue(), cluber_path=path, today=today)
        transaction.set_rollback(True)


@pytest.fixture
def email_templates(tmp_path, settings, monkeypatch):
    """Plantilles inventades en una carpeta temporal, abans de les del projecte. Cada una
    declara la seva prioritat (RN-A8); amb `priority=None`, no en declara cap."""
    folder = tmp_path / "emails"
    folder.mkdir()

    def write(
        name, language, subject, body, html=None, priority=OutgoingEmail.Priority.CONFIRMATION
    ):
        (folder / f"{name}.{language}.subject.txt").write_text(subject, encoding="utf-8")
        (folder / f"{name}.{language}.txt").write_text(body, encoding="utf-8")
        if html is not None:
            (folder / f"{name}.{language}.html").write_text(html, encoding="utf-8")
        if priority is not None:
            monkeypatch.setitem(mail.TEMPLATE_PRIORITIES, name, priority)

    templates = [dict(settings.TEMPLATES[0])]
    templates[0]["DIRS"] = [tmp_path, *templates[0]["DIRS"]]
    settings.TEMPLATES = templates
    return write


@pytest.fixture
def make_admin(db):
    """Compte d'administrador amb els rols indicats. Per defecte, operatiu (amb TOTP).
    `without`: permisos que algú ha tret a aquests rols a l'editor. L'administrador neix amb tots
    els editables (RN-RP-23), i la prova que el vol sense un el demana així."""
    counter = iter(range(1, 10_000))

    def make(*roles, username=None, totp=True, emergency=False, person=None, without=()):
        n = next(counter)
        person = person or Person.objects.create(first_name=f"Admin{n}", origin="in_person")
        account = Account.objects.create_admin(person, username or f"admin{n}")
        if emergency:
            account.is_emergency = True
            account.save()
        if totp:
            TotpDevice.objects.create(
                account=account,
                secret_encrypted=encrypt("JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"),
                confirmed_at=timezone.now(),
            )
        for code in roles:
            AccountRole.objects.create(admin_account=account, role=Role.objects.get(code=code))
        RolePermission.objects.filter(role__code__in=roles, permission_code__in=without).delete()
        return account

    return make


def main_of(html):
    """Només el contingut de la pàgina (`<main>`), sense la navegació comuna: el menú porta el
    formulari de «Surt» (T-M01-46), que no és cap acció sobre les dades de la pantalla."""
    return re.search(r"<main\b.*</main>", html, re.S).group(0)
