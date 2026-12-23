"""Dades inicials del 06 (T-M06-21; addenda de la 058; decisió 123, P-1201): els sis tipus, la
llicència d'un dia apagada, l'obertura l'1/12 i el camp `card_format`. Només dades inventades."""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor

from apps.core import business_settings
from apps.core.models import Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.licences import types
from apps.licences.models import LicencePrice, LicenceType
from conftest import CommittedDataTestCase

SIX = {
    ("Aficionat (any natural)", "amateur", "calendar_year", True),
    ("Aficionat (365 dies)", "amateur", "days_365", True),
    ("Aficionat (un dia)", "amateur", "single_day", False),
    ("Tècnic (any natural)", "technical", "calendar_year", True),
    ("Tècnic (365 dies)", "technical", "days_365", True),
    ("Tècnic (un dia)", "technical", "single_day", False),
}


def seeded():
    return LicenceType.objects.filter(name__in=[t[0] for t in SIX])


@pytest.mark.django_db
def test_ca_m06_31_six_types_and_the_day_licence_off():
    """CA-M06-31, amb la 123: els sis tipus hi són; la d'un dia, apagada i els seus tipus,
    desactivats; l'obertura de l'any següent, l'1/12."""
    rows = set(seeded().values_list("name", "category", "validity_rule", "active"))
    assert rows == SIX
    assert business_settings.get("licences.day_enabled") is False
    assert business_settings.get("licences.next_year_opens_on") == "12-01"


@pytest.mark.django_db
def test_a_day_type_is_switched_on_only_after_the_option(make_admin):  # noqa: F811
    """P-1201 = A: qui té el permís encén l'opció a «Ajustos» i llavors activa el tipus."""
    admin = make_admin(Role.Code.ADMINISTRATOR)
    day = seeded().get(name="Aficionat (un dia)")
    with pytest.raises(ValidationError, match="un dia"):
        types.set_active(day, True, actor=admin)
    business_settings.change("licences.day_enabled", True, admin, note="Prova inventada")
    assert types.set_active(day, True, actor=admin).active


@pytest.mark.django_db
def test_ca_m06_30_the_surcharge_is_added_only_for_non_members(price_setter):
    licence_type = seeded().get(name="Aficionat (any natural)")
    price = LicencePrice.objects.create(
        licence_type=licence_type, federation_cost_cents=7531, non_member_surcharge_cents=2000,
        valid_from=datetime.date(2027, 1, 1), note="Preu inventat", created_by=price_setter,
    )  # fmt: skip
    assert price.amount_cents(LicencePrice.Kind.MEMBER) == 7531
    assert price.amount_cents(LicencePrice.Kind.NON_MEMBER) == 9531


@pytest.mark.django_db
def test_the_card_format_is_empty_or_one_of_two(make_licence):
    licence = make_licence()
    assert licence.card_format is None
    licence.card_format = "digital"
    licence.save()
    with pytest.raises(IntegrityError), transaction.atomic():
        type(licence).objects.filter(pk=licence.pk).update(card_format="paper")


class TestTheMigrationCanBeUndone(CommittedDataTestCase):
    """Desfer la 0010 treu els tipus sense preu ni llicència i el camp; refer-la els torna."""

    BEFORE = [("licences", "0009_first_licence_type_setting")]

    def test_undo_and_redo(self):
        leaves = MigrationExecutor(connection).loader.graph.leaf_nodes()
        try:
            MigrationExecutor(connection).migrate(self.BEFORE)
            assert not seeded().exists()
        finally:
            MigrationExecutor(connection).migrate(leaves)
        assert set(seeded().values_list("name", "category", "validity_rule", "active")) == SIX
