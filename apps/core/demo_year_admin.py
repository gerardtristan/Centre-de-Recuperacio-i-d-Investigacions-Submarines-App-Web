"""L'administració del conjunt «any» (docs/guies/dades-demo-any-administracio.md, apartat 19):
dreceres i pestanyes de cada compte, ajustos amb historial, textos editats, textos legals amb
versions, una prova de permisos que torna enrere i els avisos que cap servei no crea.

És l'últim `plan` de la càrrega: el que fa a D troba fetes les dades de la resta de mòduls."""

import re

from django.http import Http404

from apps.accounts import internal_address, shortcuts, tabs
from apps.treasury import structure
from apps.treasury.models import TreasuryAccount

from . import business_settings, charges, consents, demo_year, notices, permission_matrix
from .models import Role, Setting
from .permissions import effective_permissions

ADMIN = "admin-demo"
ROLES = {str(label): code for code, label in Role.Code.choices}
INITIAL = "Configuració inicial"  # 19.6: la fila que torna el rol a la columna inicial


def plan(year):
    settings, help_texts = demo_year.tables("19.3")
    for row in settings:
        year.at(row["Data"], "19:00", change_setting, year, row)
    for row in help_texts:
        key = f"dashboard.help_text.{row['Indicador']}"
        year.at(row["Data"], "19:10", edit_text, year, row["Qui"], key, row["Text"])
    for row in demo_year.table("19.4"):
        year.at(row["Data"], "19:20", edit_text, year, row["Qui"], row["Text"], row["Contingut"])
    for row in demo_year.table("19.5"):
        year.at(row["Data"], "19:30", publish_legal_text, year, row)
    for row in demo_year.table("19.11"):
        hour = "23:00" if year.day(row["Data"]) == year.today else "19:50"
        year.at(row["Data"], hour, change_structure, year, row)
    before: dict = {}
    for row in demo_year.table("19.6"):
        year.at(row["Data"], "19:40", change_permissions, year, row, before)
    for row in demo_year.table("19.1"):
        year.at(year.today, "23:00", add_shortcut, year, row)
    for row in demo_year.table("19.2"):
        year.at(year.today, "23:00", pin_tab, year, row)
    for row in demo_year.table("19.7"):
        year.at(row["Data"], "20:00", leave_notice, year, row)


def _lines(text):
    """Una cel·la de la guia és d'una sola línia: hi marca els salts amb `<br>`."""
    return text.replace("<br>", "\n")


# --- Ajustos i textos (19.3 i 19.4) -----------------------------------------------------------


def value_of(row):
    kind = Setting.objects.get(key=row["Ajust"]).value_type
    if kind == Setting.ValueType.CENTS:
        return demo_year.cents(row["Valor"])
    return int(row["Valor"]) if kind == Setting.ValueType.INTEGER else _lines(row["Valor"])


def change_setting(year, row):
    starts_on = year.day(row["En vigor des de"]) if row["En vigor des de"] else None
    args = (row["Ajust"], value_of(row), year.get("admin", row["Qui"]), row["Nota"], starts_on)
    if row["Queda"] == "Desat":
        business_settings.change(*args)
        return
    try:
        business_settings.change(*args)
    except Http404:  # RN-RP-22: l'intent queda al registre
        return
    raise ValueError(f"{row['Qui']} no hauria de poder canviar {row['Ajust']}.")


def edit_text(year, login, key, text):
    business_settings.change(key, _lines(text), year.get("admin", login))


# --- Textos legals i permisos (19.5 i 19.6) ---------------------------------------------------


def publish_legal_text(year, row):
    content = f"{consents.current_text(row['Text']).content}\n\n{row['Paràgraf nou']}"
    consents.publish_text(row["Text"], content, by=year.get("admin", ADMIN), note=row["Nota"])


def change_permissions(year, row, before):
    """Un canvi i la tornada enrere, que només toca el rol de la fila: el que els altres rols
    tinguin de més (la web en dona, apartat 14) no es perd."""
    role, current = ROLES[row["Rol"]], permission_matrix.current_cells()
    if going_back := row["Abast"] == INITIAL:
        proposed = {key: scope for key, scope in current.items() if key[0] != role}
        proposed |= {k: s for k, s in permission_matrix.initial_cells().items() if k[0] == role}
    else:
        before.update(current)
        proposed = current | {(role, row["Permís"]): row["Abast"]}
    permission_matrix.save(
        proposed, by=year.get("admin", ADMIN), note=row["Nota"],
        base_version=permission_matrix.latest_version(),
    )  # fmt: skip
    if going_back and permission_matrix.current_cells() != before:
        raise ValueError("La matriu de permisos no ha quedat com era abans de la prova (19.6).")


# --- Departaments, centres de cost i comptes (19.11) --------------------------------------------


def change_structure(year, row):
    """Cada element es troba sempre pel primer nom que va tenir, encara que canviï."""
    what, name, by = row["Què"], row["Nom"], year.get("admin", row["Qui"])
    if what == "Departament nou":
        year.put("department", name, charges.create_department(name, by=by))
    elif what == "Centre nou":
        department, centre = name.split("/")
        created = structure.create_cost_centre(year.get("department", department), centre, by=by)
        year.put("cost_centre", name, created)
    elif what == "Caixa nova":
        account = structure.create_account(name, TreasuryAccount.Kind.CASH, by=by)
        year.put("treasury_account", name, account)
    else:
        kind, service = {
            "Departament amb un altre nom": ("department", charges.rename_department),
            "Departament desactivat": ("department", charges.deactivate_department),
            "Centre amb un altre nom": ("cost_centre", structure.rename_cost_centre),
            "Centre desactivat": ("cost_centre", structure.deactivate_cost_centre),
            "Caixa desactivada": ("treasury_account", structure.deactivate_account),
        }[what]
        new_name = [row["Nom nou"]] if row["Nom nou"] else []
        service(year.get(kind, name), *new_name, by=by)


# --- L'Inici de cada compte (19.1, 19.2 i 19.7) -----------------------------------------------


def address_of(year, written):
    """L'adreça de la guia, amb `{member:131}` canviat per l'identificador de la fitxa."""
    return re.sub(r"\{(\w+):([^}]+)\}", lambda ref: str(year.get(ref[1], ref[2]).pk), written)


def add_shortcut(year, row):
    account, address = year.get("admin", row["Compte"]), row["Pantalla"]
    # Com el formulari de l'Inici: només pantalles que el compte pot obrir.
    if not internal_address.openable([address], account, effective_permissions(account)):
        raise ValueError(f"{row['Compte']} no pot obrir {address}.")
    shortcuts.add(account, name=row["Nom"], url=address, icon=row["Icona"])


def pin_tab(year, row):
    account = year.get("admin", row["Compte"])
    tabs.pin(account, effective_permissions(account), address_of(year, row["Pantalla"]))


def leave_notice(year, row):
    notices.create(year.get("admin", row["Per a"]), row["Avís"], url=row["Pantalla"])
