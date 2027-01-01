"""Comptes del conjunt «any» (docs/guies/dades-demo-any.md, apartat 2)."""

from apps.accounts.models import Account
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
