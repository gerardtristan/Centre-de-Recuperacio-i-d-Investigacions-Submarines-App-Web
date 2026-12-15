"""T-M00-17 (decisió 116): la migració de dades `members/0028` porta el darrere del carnet a
cris@cris1954.cat només si el valor desat és el per defecte antic, i el desfà igual."""

import importlib

import pytest
from django.apps import apps as django_apps

from apps.core import business_settings
from apps.core.models import Role, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members import settings as values

pytestmark = pytest.mark.django_db

MIGRATION = importlib.import_module("apps.members.migrations.0028_card_back_domain_116")
EDITED = "Carnet personal. Si el trobes, porta'l al club."


def _stored(value):
    Setting.objects.filter(key=values.CARD_BACK_TEXT).update(initial_value=value)


def test_a_new_database_has_the_new_address():
    assert values.card_back_text() == MIGRATION.NEW


def test_the_old_default_changes_to_the_new_address():
    _stored(MIGRATION.OLD)
    MIGRATION.load(django_apps, None)
    assert values.card_back_text() == MIGRATION.NEW


def test_a_value_edited_from_the_app_is_not_touched(make_admin):  # noqa: F811
    _stored(MIGRATION.OLD)
    admin = make_admin(Role.Code.ADMINISTRATOR)
    business_settings.change(values.CARD_BACK_TEXT, MIGRATION.OLD, admin)
    MIGRATION.load(django_apps, None)
    assert Setting.objects.get(key=values.CARD_BACK_TEXT).initial_value == MIGRATION.OLD
    assert values.card_back_text() == MIGRATION.OLD


def test_another_initial_value_is_not_touched():
    _stored(EDITED)
    MIGRATION.load(django_apps, None)
    assert values.card_back_text() == EDITED


def test_the_reverse_restores_only_the_new_default():
    _stored(MIGRATION.NEW)
    MIGRATION.unload(django_apps, None)
    assert values.card_back_text() == MIGRATION.OLD
    _stored(EDITED)
    MIGRATION.unload(django_apps, None)
    assert values.card_back_text() == EDITED
