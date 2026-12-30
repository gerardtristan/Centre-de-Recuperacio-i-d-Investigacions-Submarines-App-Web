"""La cerca global de l'administració (ENC-153; RN-M01-110; decisions 134 i 140).

Cada mòdul registra les seves fonts a l'`AppConfig.ready()`, com el menú registra les entrades:

- `needs`: grups de permisos, com els del menú (n'hi ha prou amb un grup sencer). Es comproven
  ABANS de cridar `find`: d'una font sense permís no se'n fa cap consulta.
- `find(account, permissions, words, limit)`: com a màxim `limit` `Result`. Hi aplica el permís
  d'objecte, amb la mateixa consulta que el llistat, i el de cada dada més sensible (el document,
  el telèfon, un import): sense, ni s'hi busca ni surt. `words` ja ve sense accents ni majúscules.
- `more`: la ruta del llistat, si n'hi ha. Mai no es diu que hi ha resultats amagats.

El text que es busca no es desa ni s'escriu enlloc. Un error d'una font només diu quina i de quin
tipus és, perquè un error de la base de dades cita la consulta amb el text."""

import traceback
from collections.abc import Callable
from dataclasses import dataclass, replace

from django.core.exceptions import ImproperlyConfigured
from django.urls import reverse
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from . import business_settings, texts
from .listing import fold, words_of
from .models import Setting
from .permission_catalog import CATALOG

MIN_LETTERS = 2
MAX_LENGTH = 100
PER_GROUP = "core.search_results_per_group"  # VC-90


class SearchError(Exception):
    """Ha fallat una font. El missatge no porta mai el text que es buscava."""


@dataclass(frozen=True)
class Result:
    title: str
    url: str
    detail: str = ""
    icon: str = ""  # buida, la de la font


@dataclass(frozen=True)
class Source:
    key: str
    label: str
    icon: str
    order: int
    needs: tuple
    find: Callable
    more: str = ""


_SOURCES: dict[str, Source] = {}


def check_needs(name, needs) -> None:
    """Un registre sense permís propi no s'admet: el veuria tothom."""
    if not needs or not all(needs):
        raise ImproperlyConfigured(f"{name}: falta el permís que demana.")


def register(source: Source) -> None:
    check_needs(source.key, source.needs)
    _SOURCES[source.key] = source


def sources() -> list[Source]:
    return sorted(_SOURCES.values(), key=lambda source: source.order)


def found_in(words, *fields) -> bool:
    """Totes les paraules són en algun dels camps, en qualsevol ordre."""
    text = fold(" ".join(str(field) for field in fields))
    return all(word in text for word in words)


def _ask(source, account, permissions, words, limit):
    try:
        return list(source.find(account, permissions, words, limit))
    except Exception as exc:
        at = traceback.extract_tb(exc.__traceback__)[-1]
        error = f"{source.key}: {type(exc).__name__} ({at.filename}:{at.lineno})"
    raise SearchError(error)  # fora de l'`except`: no arrossega l'error d'abans


def search(text, account, permissions) -> list[dict]:
    """Els grups de resultats, per a `core/_cerca_resultats.html`."""
    from apps.accounts import navigation

    words = words_of(fold(text))
    if not words:
        return []
    limit = business_settings.get(PER_GROUP)
    groups = []
    for source in sources():
        if not navigation.groups_met(account, source.needs, permissions):
            continue
        found = _ask(source, account, permissions, words, limit + 1)
        if not found:
            continue
        group = {
            "label": source.label,
            "results": [replace(r, icon=r.icon or source.icon) for r in found[:limit]],
        }
        if len(found) > limit and source.more:
            if navigation.groups_met(account, navigation.route_needs(source.more), permissions):
                group["more"] = {"url": reverse(source.more), "label": _("Obre el llistat")}
        groups.append(group)
    return groups


# --- Les fonts de la 00 ---------------------------------------------------------------------------


def _by_name(results, words, limit):
    """Primer els que ho porten al nom; dins de cada part, l'ordre que tenien."""
    return sorted(results, key=lambda result: not found_in(words, result.title))[:limit]


def _find_screens(account, permissions, words, limit):
    from apps.accounts import navigation

    screens = navigation.screens(account, permissions)
    return _by_name(
        [
            Result(str(s.label), s.url, s.place, s.icon)
            for s in screens
            if found_in(words, s.label, s.place)
        ],
        words,
        limit,
    )


def _setting_name(setting) -> str:
    if texts.is_editable(setting):
        return str(texts.text_entry(setting.key).label)
    return business_settings.setting_label(setting.key)


def _find_settings(account, permissions, words, limit):
    """Els apartats i els ajustos dels apartats que el compte pot veure (RN-RP-22)."""
    prefix = business_settings.section_code("")
    sections = {
        code.removeprefix(prefix): str(perm.description)
        for code, perm in CATALOG.items()
        if code.startswith(prefix)
        and business_settings.can_view(account, code.removeprefix(prefix), perms=permissions)
    }
    results = [
        Result(name, reverse("administration:settings_section", args=[section]), _("Ajustos"))
        for section, name in sections.items()
        if found_in(words, name)
    ]
    for setting in Setting.objects.filter(module__in=sections):
        name, section = _setting_name(setting), sections[setting.module]
        if found_in(words, name, section):
            url = reverse("administration:setting_detail", args=[setting.module, setting.key])
            results.append(Result(name, url, section))
    return _by_name(results, words, limit)


def register_base() -> None:
    from apps.accounts import navigation

    register(
        Source(
            key="screens",
            label=gettext_lazy("Pantalles i accions"),
            icon="layout-dashboard",
            order=50,
            # Algun permís del menú: «Inici» i «Avisos», que no en demanen cap, no compten.
            needs=tuple(
                group
                for name, _label, _children in navigation.ENTRIES
                for group in navigation.route_needs(name)
                if group
            ),
            find=_find_screens,
        )
    )
    register(
        Source(
            key="settings",
            label=gettext_lazy("Ajustos"),
            icon="settings",
            order=60,
            needs=navigation.route_needs("administration:settings"),
            find=_find_settings,
            more="administration:settings",
        )
    )
