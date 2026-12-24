"""`posa_contrasenya_demo` (servidor de proves, decisió 099): amb una base que ja tenia dades, la
contrasenya curta de local/demo.env també val per als comptes inventats. Només a l'entorn de
proves, amb la seva base, i només als comptes inventats."""

from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.test import override_settings

from apps.accounts.models import Account
from apps.core.models import Person

pytestmark = pytest.mark.django_db
OLD = "contrasenya-de-proves-1954"
SHORT = "cris1954"


def staging(**extra):
    values = {
        "SETTINGS_MODULE": "config.settings.staging",
        "DEBUG": False,
        "DEMO_DATA_ALLOWED": True,
        "DEMO_DATA_DB_HOSTS": [connection.settings_dict["HOST"]],
        "DEMO_PASSWORD": SHORT,
    }
    return override_settings(**{**values, **extra})


def person(name):
    return Person.objects.create(first_name=name, last_name="Demo", origin=Person.Origin.IN_PERSON)


@pytest.fixture
def accounts():
    return {
        "admin": Account.objects.create_admin(person("A"), "admin-demo", password=OLD),
        "soci": Account.objects.create_personal(person("S"), "oriol.planas@example.org", OLD),
        "altre_admin": Account.objects.create_admin(person("B"), "gestor", password=OLD),
        "altre_soci": Account.objects.create_personal(person("C"), "algu@cris1954.cat", OLD),
    }


def run():
    out = StringIO()
    call_command("posa_contrasenya_demo", stdout=out)
    return out.getvalue()


def password_of(account):
    account.refresh_from_db()
    return SHORT if account.check_password(SHORT) else OLD if account.check_password(OLD) else None


def test_old_demo_accounts_get_the_short_password(accounts):
    with staging():
        assert "2." in run()
    assert password_of(accounts["admin"]) == SHORT
    assert password_of(accounts["soci"]) == SHORT


def test_accounts_that_are_not_invented_keep_their_password(accounts):
    with staging():
        run()
    assert password_of(accounts["altre_admin"]) == OLD
    assert password_of(accounts["altre_soci"]) == OLD


def test_without_a_short_password_nothing_changes(accounts):
    with staging(DEMO_PASSWORD=""):
        assert "Sense DEMO_PASSWORD" in run()
    assert password_of(accounts["admin"]) == OLD


@pytest.mark.parametrize(
    "extra",
    [
        {"SETTINGS_MODULE": "config.settings.prod"},
        {"DEMO_DATA_ALLOWED": False},
        {"DEMO_DATA_DB_HOSTS": ["db"]},
    ],
)
def test_only_on_the_test_server_database(accounts, extra):
    with staging(**extra), pytest.raises(CommandError):
        run()
    assert password_of(accounts["admin"]) == OLD
