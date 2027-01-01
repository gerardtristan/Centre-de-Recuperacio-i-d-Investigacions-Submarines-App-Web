"""Comptes del conjunt «any» (docs/guies/dades-demo-any.md, apartat 2)."""

import datetime

from django.utils import timezone

from apps.accounts import emergency
from apps.accounts.models import Account, AccountInvitation
from apps.core import demo_year
from apps.core.models import AccountRole


def check_els_comptes_d_administracio(year):
    """Tots els de la taula 2.1, actius, amb el rol, el TOTP i una fitxa de soci activa."""
    roles = dict(AccountRole.objects.values_list("admin_account__login", "role__code"))
    for row in demo_year.table("2.1"):
        login = row["Usuari"].strip("`")
        account = Account.objects.select_related("person__member").get(login=login)
        assert (account.kind, account.status) == ("admin", "active"), login
        assert account.has_totp, login
        assert login in roles, login
        assert account.notification_email == account.person.contact_email, login
        assert account.person.member.status == "active", login
    assert roles["tresorer-demo"] == "treasurer"
    assert roles["instructor3-demo"] == "instructor"


def check_els_altres_comptes_d_administracio(year):
    """4.2: un compte de cada estat; els d'emergència, a punt."""
    admins = {a.login: a for a in Account.objects.filter(kind=Account.Kind.ADMIN)}
    assert admins["jordi.bonet"].status == Account.Status.DISABLED
    assert admins["helena.ribas"].status == Account.Status.PENDING
    assert admins["gerard.esteve"].must_change_password
    assert {a.login for a in emergency.ready_accounts()} == {
        row["Usuari"] for row in demo_year.table("4.2") if "emergència" in row["Què passa"]
    }


def check_els_comptes_personals_en_cada_estat(year):
    personal = Account.objects.filter(kind=Account.Kind.PERSONAL)
    assert set(personal.values_list("status", flat=True)) == set(Account.Status.values)
    invitations = AccountInvitation.objects.filter(invalidated_at=None)
    now = timezone.make_aware(datetime.datetime.combine(year.today, datetime.time(23)))
    assert invitations.filter(used_at__isnull=False).exists()
    assert invitations.filter(used_at=None, expires_at__lt=now).exists()
    accounts = {year.get("person", code).accounts.count() for code in ("G01", "G05", "G08", "G09")}
    assert accounts == {1}
