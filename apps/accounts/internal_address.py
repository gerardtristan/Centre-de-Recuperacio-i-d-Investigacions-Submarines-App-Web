"""Una adreça de l'administració que un compte desa: les dreceres (ENC-154) i, després, les
pestanyes (ENC-155 i ENC-156).

- `clean` treu el domini, si és el nostre, i deixa el camí i els filtres coneguts. La resta de
  paràmetres no es desa: el text d'una cerca (un nom, un correu, un document) no ha de
  quedar enlloc.
- `openable` diu quines es poden obrir ara. La llista és tancada: les pantalles del menú i les
  fitxes registrades a `page_titles`, que són les que se sap quin permís demanen. L'entrada, la
  sortida i les rutes de només POST no hi són mai."""

import re
from urllib.parse import parse_qsl, urlencode, urlsplit

from apps.core import page_titles

from .sessions import safe_next

MAX_LENGTH = 500

# Els filtres dels llistats i de les altres pantalles del menú. Un de nou s'hi afegeix; mai un camp
# de text lliure (`test_dreceres_enc154.py` ho comprova amb els formularis dels llistats).
FILTERS = frozenset(
    "account action agrupacio carpeta categoria cost_centre data departament department des_de "
    "espera estat etiqueta fins_a mes metode modul mostra motiu on ordre pagaments pagina "
    "periode places projecte quota rol sense_comprovar sense_compte sense_data sentit subtipus "
    "target_type tipus tram venciment".split()
)
_CODE = re.compile(r"[\w.:-]{1,64}")  # un codi, un número o una data; mai una frase ni un correu


def clean(request, url: str) -> str | None:
    """El camí i els filtres d'un enllaç del mateix domini o d'un camí intern; si no, `None`."""
    if not safe_next(request, url):  # un altre domini, «//», «/\\», «javascript:»
        return None
    parts = urlsplit(url)
    if not parts.path.startswith("/"):
        return None
    filters = [
        (key, value)
        for key, value in parse_qsl(parts.query)
        if key in FILTERS and _CODE.fullmatch(value)
    ]
    address = parts.path + (f"?{urlencode(filters)}" if filters else "")
    return address if len(address) <= MAX_LENGTH else None


def openable(addresses, account, permissions, **options) -> dict[str, page_titles.Result]:
    """De les adreces desades, les que el compte pot obrir ara, amb el títol i la icona de la
    pantalla. El títol pot portar un nom: no es desa ni es fa servir per omplir cap camp."""
    paths = {address: address.partition("?")[0] for address in addresses}
    found = page_titles.for_paths(dict.fromkeys(paths.values()), account, permissions, **options)
    pages = {page.url: page for page in found}
    return {address: pages[path] for address, path in paths.items() if path in pages}
