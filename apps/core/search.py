"""La cerca global de l'administració (ENC-153; RN-M01-110; decisions 134 i 140).

Cada mòdul registra les seves fonts a l'`AppConfig.ready()`, com el menú registra les entrades:

- `needs`: grups de permisos, com els del menú (n'hi ha prou amb un grup sencer). Es comproven
  ABANS de cridar `find`: d'una font sense permís no se'n fa cap consulta.
- `find(account, permissions, words, limit)`: com a màxim `limit` `Result`. Hi aplica el permís
  d'objecte, amb la mateixa consulta que el llistat, i el de cada dada més sensible (el document,
  el telèfon, un import): sense, ni s'hi busca ni surt. `words` ja ve sense accents ni majúscules;
  `words.text` és el que s'ha escrit, sencer, per a un import, una referència o un document.
- `more`: la ruta del llistat, si n'hi ha. Mai no es diu que hi ha resultats amagats.

El text que es busca no es desa ni s'escriu enlloc. Un error d'una font només diu quina i de quin
tipus és, perquè un error de la base de dades cita la consulta amb el text."""

import re
import traceback
from collections.abc import Callable
from dataclasses import dataclass, replace
from difflib import SequenceMatcher

from django.contrib.postgres.search import TrigramStrictWordSimilarity
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.db.models import F, Func, Q, TextField, Value
from django.db.models.functions import Replace
from django.db.models.lookups import Contains
from django.urls import reverse
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from . import business_settings, texts
from .listing import fold, full_name, words_of
from .models import Setting
from .permission_catalog import CATALOG

MIN_LETTERS = 2
MAX_LENGTH = 100
PER_GROUP = "core.search_results_per_group"  # VC-90
SYNONYMS = "core.search_synonyms"  # VC-91
# «Gracia» i «Garcia» només tenen 0,27 de semblança (pg_trgm), menys que «Gracia» i «Grau» (0,33).
# Per això la base de dades en tria els candidats i `closeness` decideix, lletra per lletra.
SIMILAR = 0.2
CLOSE = 0.8
CANDIDATES = 50  # shortcut: els més semblants; si mai en són pocs, `fuzzystrmatch` al PostgreSQL
SIMILAR_LETTERS = 4  # d'una paraula més curta, gairebé qualsevol nom és semblant
PHONE_DIGITS = 5  # amb menys, un número de soci trobaria mig llistat


class SearchError(Exception):
    """Ha fallat una font. El missatge no porta mai el text que es buscava."""


class Words(list):
    """Les paraules que es busquen; a `text`, el que s'ha escrit."""

    def __init__(self, text):
        super().__init__(words_of(fold(text)))
        self.text = text.strip()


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


def has_phone(path, text) -> Q:
    """El telèfon o el fix de la persona del camí (`"person__"`), amb els espais i el prefix com
    sigui. Només per a qui els pot veure."""
    digits = re.sub(r"\D", "", text)
    if len(digits) < PHONE_DIGITS or re.search(r"[^\d\s+().-]", text):
        return Q(pk__in=[])
    found = Q()
    for name in ("phone", "landline"):  # el fix es desa tal com s'ha escrit
        number = Replace(F(f"{path}{name}"), Value(" "), Value(""))
        found |= Q(Contains(number, digits[-9:]))
    return found


def closeness(words, name) -> float:
    """Com s'assembla el nom a les paraules, d'1 (hi són totes) a 0 (alguna no s'hi assembla)."""
    name = fold(name)
    parts, worst = name.split(), 1.0
    for word in words:
        if word not in name:
            best = max((SequenceMatcher(None, word, part).ratio() for part in parts), default=0)
            if best < CLOSE or not _can_be_similar(word):
                return 0
            worst = min(worst, best)
    return worst


def _can_be_similar(word) -> bool:
    return word.isalpha() and len(word) >= SIMILAR_LETTERS


def with_similar(exact, rows, path, words, limit) -> list:
    """Les files d'`exact` i, si hi caben, les de `rows` amb un nom semblant («Gracia» troba
    «Garcia»), la més semblant primer. `path`: el camí de la persona. Només el nom: mai un document,
    un telèfon, un correu ni un import. `rows` no hi ha de portar cap persona anonimitzada."""
    found = list(exact[:limit])
    near = {
        f"near_{i}": TrigramStrictWordSimilarity(
            word, Func(full_name(path), function="UNACCENT", output_field=TextField())
        )
        for i, word in enumerate(words)
        if _can_be_similar(word)
    }
    if len(found) == limit or not near:
        return found
    rows = rows.alias(full_name=full_name(path), **near)
    for i, word in enumerate(words):
        same = Q(full_name__unaccent__icontains=word)
        if f"near_{i}" in near:
            same |= Q(**{f"near_{i}__gte": SIMILAR})
        rows = rows.filter(same)
    rows = rows.exclude(pk__in=[row.pk for row in found])
    closest = sum((F(name) for name in near), Value(0.0)).desc()
    order = [closest, f"{path}last_name", f"{path}first_name", "pk"]
    marked = []
    for row in rows.order_by(*order)[:CANDIDATES]:
        person = row.person if path else row
        if close := closeness(words, person):
            marked.append((close, row))
    marked.sort(key=lambda pair: -pair[0])  # si empaten, l'ordre que tenien
    return found + [row for _close, row in marked[: limit - len(found)]]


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

    words = Words(text)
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


def _synonyms(text) -> list[tuple]:
    """Les línies «paraula = nom de la pantalla»: `(número, paraula, pantalla)`."""
    lines = [
        (n, *line.partition("=")) for n, line in enumerate(text.splitlines(), 1) if line.strip()
    ]
    return [(n, word.strip(), screen.strip()) for n, word, _equals, screen in lines]


def check_synonyms(text) -> None:
    """Una paraula per línia, una sola vegada, i una pantalla del menú."""
    from apps.accounts import navigation

    names = {fold(label) for _name, label, _children in navigation.ENTRIES}
    seen, errors = set(), []
    for number, word, screen in _synonyms(text):
        error = ""
        if len(words_of(word)) != 1 or len(word) < MIN_LETTERS or not screen:
            error = _("escriu una paraula, un igual i el nom de la pantalla: cobrar = Pagaments.")
        elif fold(word) in seen:
            error = _("«%(word)s» ja hi és.") % {"word": word}
        elif fold(screen) not in names:
            error = _(
                "cap pantalla del menú no es diu «%(name)s». Escriu el nom com surt a la cerca."
            ) % {"name": screen}
        if error:
            errors.append(_("Línia %(n)s: %(error)s") % {"n": number, "error": error})
        seen.add(fold(word))
    if errors:
        raise ValidationError(errors)


def _find_screens(account, permissions, words, limit):
    """Pel nom, el lloc del menú o un sinònim, que no obre res: `screens` ja mira el permís."""
    from apps.accounts import navigation

    synonyms = {}
    for _number, word, screen in _synonyms(business_settings.get(SYNONYMS)):
        synonyms.setdefault(fold(screen), []).append(word)

    screens = navigation.screens(account, permissions)
    return _by_name(
        [
            Result(str(s.label), s.url, s.place, s.icon)
            for s in screens
            if found_in(words, s.label, s.place, *synonyms.get(fold(s.label), ()))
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

    business_settings.register_check(SYNONYMS, check_synonyms)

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
