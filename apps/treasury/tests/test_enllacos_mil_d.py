"""MIL-D: enllaços de «Comptes i saldos», «Conciliació» i «Quotes i impagats».

Cap permís nou: cada enllaç només surt amb el permís que la pantalla de destí ja demana.
Només dades inventades."""

import pytest
from django.urls import reverse

from apps.core.imports.bank_statement import PERMISSION as STATEMENT_IMPORT
from apps.core.models import Role, RolePermission
from apps.core.tests.conftest import (
    main_of,
    make_admin,  # noqa: F401 (fixture)
)
from apps.members import roster
from apps.members.tests.test_cards import add_fee, make_member
from apps.treasury.models import TreasuryAccount
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
R = Role.Code
ACCOUNTS = reverse("administration:treasury_accounts")
RECONCILIATION = reverse("administration:treasury_reconciliation")
STATEMENT = reverse("administration:bank_statement")
FEES = reverse("administration:fees")


def page(account, url):
    return main_of(client_for(account).get(url).content.decode())


def test_d2_each_account_row_links_to_its_own_movements(make_admin):  # noqa: F811
    account = TreasuryAccount.objects.first() or TreasuryAccount.objects.create(
        name="Caixa de proves", kind=TreasuryAccount.Kind.CASH
    )
    html = page(make_admin(R.TREASURER), ACCOUNTS)
    assert f'href="{reverse("administration:treasury_movements")}?account={account.pk}"' in html


def test_d3_the_importer_sees_the_statement_link(make_admin):  # noqa: F811
    assert f'href="{STATEMENT}"' in page(make_admin(R.TREASURER), RECONCILIATION)


def test_d3_without_the_import_permission_there_is_no_link(make_admin):  # noqa: F811
    RolePermission.objects.filter(role__code=R.TREASURER, permission_code=STATEMENT_IMPORT).delete()
    assert f'href="{STATEMENT}"' not in page(make_admin(R.TREASURER), RECONCILIATION)


def test_d1_the_member_name_links_to_the_record_only_with_the_list_permission(make_admin):  # noqa: F811
    member = make_member()
    add_fee(member)
    detail = f'href="{reverse("administration:member_detail", args=[member.pk])}"'
    treasurer = make_admin(R.TREASURER)
    assert detail in page(treasurer, FEES)
    RolePermission.objects.filter(role__code=R.TREASURER, permission_code=roster.LIST).delete()
    assert detail not in page(treasurer, FEES)
