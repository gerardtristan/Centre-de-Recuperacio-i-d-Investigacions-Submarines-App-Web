"""Comptes del conjunt «any» (docs/guies/dades-demo-any.md, apartats 2, 4.2, 6.6, 7 i 19.5)."""

import datetime
import re
from collections import Counter

from django.contrib.auth import hashers
from django.utils import timezone

from apps.accounts import demo_year as accounts_year
from apps.accounts import emergency
from apps.accounts.models import Account, AccountInvitation
from apps.core import demo_year
from apps.core.management.commands import seed_demo_data
from apps.core.models import AccountRole, LegalText


def check_els_comptes_d_administracio(year):
    """Tots els de la taula 2.1, actius, amb el rol, el TOTP i una fitxa de soci activa."""
    for row in demo_year.table("2.1"):
        login = row["Usuari"]
        account = Account.objects.select_related("person__member").get(login=login)
        assert (account.kind, account.status) == ("admin", "active"), login
        assert account.has_totp, login
        assert account.notification_email == account.person.contact_email, login
        assert account.person.member.status == "active", login


def check_cada_compte_d_administracio_te_el_seu_rol(year):
    """El que diuen les taules 2.1 i 4.2, i cap altre rol ni cap altre compte."""
    written = {
        (row["Usuari"], accounts_year.ROLES[row["Rol"]])
        for row in (*demo_year.table("2.1"), *demo_year.table("4.2"))
    }
    given = AccountRole.objects.values_list("admin_account__login", "role__code")
    assert sorted(given) == sorted(written)
    admins = Account.objects.filter(kind=Account.Kind.ADMIN)
    assert sorted(admins.values_list("login", flat=True)) == sorted(login for login, _ in written)


def check_la_contrasenya_de_la_demostracio_entra_a_cada_compte_actiu(year):
    """Tots comparteixen el mateix resum, i comprovar-ne un és comprovar-los tots. En queden fora
    els d'emergència i el que té la contrasenya acabada de restablir (4.2)."""
    last = {row["Usuari"]: row["Què passa"] for row in demo_year.table("4.2")}
    others = [login for login, what in last.items()
              if what in ("Contrasenya restablerta", "Compte d'emergència")]  # fmt: skip
    active = Account.objects.filter(status=Account.Status.ACTIVE).exclude(
        kind=Account.Kind.ADMIN, login__in=others
    )
    (shared,) = set(active.values_list("password", flat=True))
    assert hashers.check_password(seed_demo_data.demo_password(), shared)
    for account in Account.objects.filter(login__in=others):
        assert account.password != shared, account.login


def check_els_altres_comptes_d_administracio(year):
    """4.2: un compte de cada estat; els d'emergència, a punt."""
    admins = {a.login: a for a in Account.objects.filter(kind=Account.Kind.ADMIN)}
    assert admins["jordi.bonet"].status == Account.Status.DISABLED
    assert admins["helena.ribas"].status == Account.Status.PENDING
    assert admins["gerard.esteve"].must_change_password
    assert {a.login for a in emergency.ready_accounts()} == {
        row["Usuari"] for row in demo_year.table("4.2") if "emergència" in row["Què passa"]
    }


def check_els_comptes_personals_actius(year):
    """Els dels socis de la taula 4, tret dels «sense compte», i els dels no socis que en tenen des
    del primer dia (7) o que han acceptat la invitació (6.6). Cadascun, amb el seu correu."""
    done = {(row["Qui"].split()[0], row["Gestió"]) for row in demo_year.table("6.6")}
    first_day = re.search(r"Les (.+?) tenen compte des del primer dia", demo_year.text("7"))[1]
    owners = {row["Núm."]: row["Correu"] for row in demo_year.table("4")
              if "ense compte" not in row["Nota"]}  # fmt: skip
    for row in demo_year.table("7"):
        who = row["Ref."]
        if who in first_day or (who, "Crea el compte amb la invitació") in done:
            if (who, "Esborrat fet") not in done:
                owners[who] = row["Correu"]
    active = Account.objects.filter(kind=Account.Kind.PERSONAL, status=Account.Status.ACTIVE)
    expected = Counter((year.get("person", who).pk, email) for who, email in owners.items())
    found = Counter(active.values_list("person", "login"))
    assert found == expected, f"de més {found - expected}, falten {expected - found}"


def check_els_textos_legals(year):
    """Valen des del primer dia, i cada fila de 19.5 en publica una versió nova."""
    assert {"privacy", "membership_terms", "sepa_mandate"} <= set(
        LegalText.objects.values_list("kind", flat=True)
    )
    found = {True: [], False: []}
    for text in LegalText.objects.all():
        found[text.version == 1].append((timezone.localdate(text.published_at), text.kind))
    assert {day for day, _kind in found[True]} == {demo_year.START}
    rows = demo_year.table("19.5")
    assert sorted(found[False]) == sorted((year.day(row["Data"]), row["Text"]) for row in rows)


def check_els_comptes_personals_en_cada_estat(year):
    personal = Account.objects.filter(kind=Account.Kind.PERSONAL)
    assert set(personal.values_list("status", flat=True)) == set(Account.Status.values)
    invitations = AccountInvitation.objects.filter(invalidated_at=None)
    now = timezone.make_aware(datetime.datetime.combine(year.today, datetime.time(23)))
    assert invitations.filter(used_at__isnull=False).exists()
    assert invitations.filter(used_at=None, expires_at__lt=now).exists()
    accounts = {year.get("person", code).accounts.count() for code in ("G01", "G05", "G08", "G09")}
    assert accounts == {1}
