"""P1-2b (1a part): cap codi intern ni valor tècnic a les pantalles del dashboard, dels pagaments,
de les remeses i del registre d'activitat. Només dades inventades."""

import re
from datetime import datetime

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_audit_log import client_for
from apps.dashboard.indicators import CATALOG
from apps.licences import day
from apps.members import admissions
from apps.payments import campaigns, expiry
from apps.payments.models import ProviderEvent

pytestmark = pytest.mark.django_db
R = Role.Code
# Codis del pla i de les decisions: RN-M01-07, VC-41, CA-M03-15, P-230, Q-16, T-M07-37…
CODE = re.compile(r"\b(RN-M?\d|VC-\d|CA-M\d|P-\d|Q-\d|T-M\d|T-DX)")


def test_el_dashboard_explica_els_indicadors_sense_codis():
    for indicator in CATALOG.values():
        assert not CODE.search(str(indicator.definition)), indicator.code


def test_els_motius_que_queden_al_registre_no_porten_codis():
    for reason in (expiry.REASON, day.REASON, admissions.EXEMPT_REASON):
        assert not CODE.search(reason), reason


def test_la_campanya_diu_que_falta_sense_codis(settings):
    settings.MANDATE_SIGNING_ENABLED = True
    settings.SEPA_CREDITOR_IDENTIFIER = ""
    assert campaigns.blocking_reason() == "Falta l'identificador de creditor del banc."


def test_pagaments_proveidor_i_tipus_en_catala(make_admin):  # noqa: F811
    ProviderEvent.objects.create(
        provider_code="fake",
        payload_hash="2" * 64,
        event_type="paid",
        order_id="ORD-PROVA-2",
        amount_cents=3500,
        result=ProviderEvent.Result.TO_REVIEW,
    )
    page = client_for(make_admin(R.TREASURER)).get(reverse("administration:payments_list"))
    table = page.content.decode().split('id="notificacions-sense-intent"', 1)[1]
    table = table.split("</table>", 1)[0]
    assert ">Proveïdor de proves<" in table and ">Pagat<" in table
    assert ">fake<" not in table and ">paid<" not in table


def test_remeses_sense_codis(make_admin):  # noqa: F811
    page = client_for(make_admin(R.TREASURER)).get(reverse("administration:payments_remittances"))
    assert page.status_code == 200
    assert "per exemple «2026-12»" in page.content.decode()
    assert not CODE.search(page.content.decode().split("<main", 1)[1])


def test_registre_accions_objectes_i_valors_llegibles(make_admin):  # noqa: F811
    admin = make_admin(R.ADMINISTRATOR)
    when = timezone.make_aware(datetime(2026, 11, 3, 10))
    common = {"actor_kind": "account", "actor_account": admin, "created_at": when}
    AuditEntry.objects.create(
        action="auth.login_succeeded",
        target_type="accounts.account",
        target_id=str(admin.pk),
        **common,
    )
    AuditEntry.objects.create(
        action="settings.changed",
        target_type="core.setting",
        target_id="111",
        field="website.contact_enabled",
        old_value=False,
        new_value=True,
        **common,
    )
    AuditEntry.objects.create(action="prova.accio_sense_etiqueta", **common)
    page = client_for(admin).get(reverse("administration:audit_log")).content.decode()
    assert ">Ha entrat<" in page and ">Ajust canviat<" in page
    assert "Compte " in page and "Ajust 111" in page
    assert ">Sí<" in page and ">No<" in page
    # La clau només com a valor de l'opció del filtre, mai com a text.
    assert ">auth.login_succeeded<" not in page and ">True<" not in page and ">False<" not in page
    assert ">prova.accio_sense_etiqueta<" in page  # sense etiqueta, la clau tal com és
