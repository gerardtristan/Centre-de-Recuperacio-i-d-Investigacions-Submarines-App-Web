"""Peça comuna d'ajustos (decisió 055; planning.md, «peça comuna d'ajustos», RN-AJ-01 a 04).

- `get(key, at)`: el valor vigent a la data `at` (RN-AJ-01). Cap mòdul escriu un valor de
  negoci al codi: el llegeix d'aquí.
- `change(key, value, user, note, effective_from)`: comprova al servidor el permís (RN-RP-22:
  `settings.section.<apartat>` amb «Sí», o `settings.edit.<clau>` amb l'apartat amb «Cons.»;
  sense permís, «no trobat», i amb «Cons.» la petició queda al registre), el tipus i el rang,
  la data i la nota dels valors de diners (RN-AJ-03), i crea la versió i l'entrada del
  registre d'activitat dins la mateixa transacció (RN-AJ-02).
- `notify_money_change(...)`: l'avís per correu dels canvis de diners al tresorer i a la junta
  (RN-AJ-04). El fa servir `change` i el criden els catàlegs i les tarifes dels mòduls.

La pantalla és de la T-AJ-02 (`views/business_settings.py`). L'apartat és el `module` de
l'ajust. Les claus les crea cada mòdul amb una migració; els permisos, el catàleg.
"""

import datetime
import re

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.db import transaction
from django.http import Http404
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _

from . import audit, mail, notices, permissions
from .models import Role, Setting, SettingVersion
from .money import euros
from .permissions import has_perm

ACTION_CHANGED = "settings.changed"
ACTION_DENIED = "settings.change_denied"
EMAIL_TEMPLATE = "avis-canvi-diners"
# VC-99 (MAN-91): fins a quants dies una sessió o una activitat és «propera» a l'Inici.
WORK_QUEUE_DAYS = "core.work_queue_days"

T = Setting.ValueType


# Regla d'un sol valor que depèn d'un altre mòdul (P-360): la registra el mòdul al seu `ready`.
EXTRA_CHECKS: dict = {}
NORMALISERS: dict = {}
LOCK_WITH: dict = {}


def register_check(key: str, check, *, normalise=None, lock_with=()) -> None:
    """`normalise`: forma canònica del valor, abans de validar-lo i desar-lo. `lock_with`: claus
    que la comprovació llegeix; es bloquegen amb la que es desa, en ordre de clau (P-291)."""
    EXTRA_CHECKS[key] = check
    if normalise is not None:
        NORMALISERS[key] = normalise
    if lock_with:
        LOCK_WITH[key] = tuple(lock_with)


def normalise(key: str, value):
    """La forma que es desa; la fa servir també la vista prèvia dels textos (T-M00-08e)."""
    function = NORMALISERS.get(key)
    return function(value) if function else value


# Llistes de codis en un ajust de text (P-291, P-123): separats per comes, espais o punts i
# comes, i desats en majúscules, ordenats i separats per «, ».
LIST_SEPARATORS = re.compile(r"[\s,;]+")


def split_list(value: str) -> list[str]:
    return [code for code in LIST_SEPARATORS.split(value.upper()) if code]


def canonical_list(value):
    """Forma canònica d'una llista de codis. Un valor que no és un text el rebutja la validació."""
    return ", ".join(sorted(split_list(value))) if isinstance(value, str) else value


# Famílies de claus amb un sol permís (`<prefix>.<sufix>` → `settings.edit.<prefix>`), per als
# valors que es creen des de l'app (T-M01-52). `label(sufix)` dona el nom de la fila.
FAMILIES: dict = {}
# P-131: famílies que, a més, demanen un codi TOTP nou (la pantalla), nota i avís al tresorer.
TOTP_FAMILIES: set = set()
NOTICES: dict = {}  # família → plantilla pròpia de l'avís (P-131b)


def register_family(prefix: str, label, *, totp: bool = False, notice: str = "") -> None:
    FAMILIES[prefix] = label
    if totp:
        TOTP_FAMILIES.add(prefix)
    if notice:
        NOTICES[prefix] = notice


def needs_totp(setting: Setting) -> bool:
    return family_of(setting.key) in TOTP_FAMILIES


def family_of(key: str) -> str | None:
    return next((p for p in FAMILIES if key.startswith(f"{p}.")), None)


def permission_code(key: str) -> str:
    return f"settings.edit.{family_of(key) or key}"


def section_code(section: str) -> str:
    return f"settings.section.{section}"


def can_view(user, section: str, *, perms=None) -> bool:
    """RN-RP-22: «Cons.» o «Sí» de l'apartat. Un apartat que no és al catàleg és un error."""
    return has_perm(user, section_code(section), permissions=perms)


def can_edit(user, setting: Setting, *, perms=None) -> bool:
    """RN-RP-22: «Sí» de l'apartat, o `settings.edit.<clau>` amb l'apartat amb «Cons.»
    (RN-RP-03; el motor no dedueix cap permís, per això es demanen tots dos)."""
    if has_perm(user, section_code(setting.module), write=True, permissions=perms):
        return True
    code = permission_code(setting.key)
    return (
        code in permissions.CATALOG
        and can_view(user, setting.module, perms=perms)
        and has_perm(user, code, write=True, permissions=perms)
    )


def choice_labels(setting: Setting) -> dict:
    """Les opcions d'un ajust de llista, en ordre: `[codi, nom]` (P1-2a, decisió 117: el nom en
    català és una dada) o, si encara no en té, només el codi. Es desa el codi."""
    return dict(c if isinstance(c, list) else (c, c) for c in setting.choices)


def _in_range(setting: Setting, number: int) -> bool:
    return (setting.min_value is None or number >= setting.min_value) and (
        setting.max_value is None or number <= setting.max_value
    )


def _range_error(setting: Setting) -> ValidationError:
    if setting.min_value is not None and setting.max_value is not None:
        message = _("El valor ha d'estar entre %(min)s i %(max)s.")
    elif setting.min_value is not None:
        message = _("El valor ha de ser com a mínim %(min)s.")
    else:
        message = _("El valor ha de ser com a màxim %(max)s.")
    return ValidationError(message % {"min": setting.min_value, "max": setting.max_value})


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _day_month_number(value) -> int | None:
    """ "MM-DD" → MMDD, si és un dia real (el 29 de febrer hi val)."""
    if not isinstance(value, str) or len(value) != 5 or value[2] != "-":
        return None
    try:
        datetime.date(2000, int(value[:2]), int(value[3:]))
    except ValueError:
        return None
    return int(value[:2]) * 100 + int(value[3:])


def validate_value(setting: Setting, value) -> None:
    """Tipus i rang (RN-AJ-02). Aixeca `ValidationError` amb un missatge per a la persona."""
    kind = setting.value_type
    if kind in (T.INTEGER, T.CENTS):
        if not _is_int(value):
            raise ValidationError(_("El valor ha de ser un nombre enter."))
        if not _in_range(setting, value):
            raise _range_error(setting)
    elif kind == T.BOOLEAN:
        if not isinstance(value, bool):
            raise ValidationError(_("El valor ha de ser sí o no."))
    elif kind in (T.TEXT, T.URL):
        if not isinstance(value, str):
            raise ValidationError(_("El valor ha de ser un text."))
        if setting.max_length is not None and len(value) > setting.max_length:
            raise ValidationError(
                _("El text pot tenir com a màxim %(max)s caràcters.") % {"max": setting.max_length}
            )
        if kind == T.URL:
            try:
                URLValidator(schemes=["https"])(value)
            except ValidationError:
                raise ValidationError(
                    _("Ha de ser una adreça web que comenci per https://.")
                ) from None
    elif kind == T.CHOICE:
        if value not in choice_labels(setting):
            raise ValidationError(_("El valor no és cap de les opcions permeses."))
    elif kind == T.CHOICE_LIST:
        if not isinstance(value, list) or not value:
            raise ValidationError(_("Tria almenys una opció."))
        if any(v not in choice_labels(setting) for v in value):
            raise ValidationError(_("Algun valor no és cap de les opcions permeses."))
        if len(set(value)) != len(value):
            raise ValidationError(_("La llista no pot tenir valors repetits."))
    elif kind == T.DAY_MONTH:
        number = _day_month_number(value)
        if number is None:
            raise ValidationError(_("El valor ha de ser un dia i un mes vàlids (MM-DD)."))
        if not _in_range(setting, number):
            raise _range_error(setting)
    elif kind == T.INTEGER_LIST:
        if not isinstance(value, list) or not value or not all(_is_int(v) for v in value):
            raise ValidationError(_("El valor ha de ser una llista d'enters."))
        if not all(_in_range(setting, v) for v in value):
            raise _range_error(setting)
        if len(set(value)) != len(value):
            raise ValidationError(_("La llista no pot tenir valors repetits."))
        # A la llista, `max_length` és el nombre màxim de valors (091, VC-02: d'1 a 10).
        if setting.max_length is not None and len(value) > setting.max_length:
            raise ValidationError(
                _("La llista pot tenir com a màxim %(max)s valors.") % {"max": setting.max_length}
            )
    else:  # pragma: no cover - el tipus és una llista tancada
        raise ValidationError(_("Tipus d'ajust desconegut."))
    if check := EXTRA_CHECKS.get(setting.key):
        check(value)


def _value_at(setting: Setting, at: datetime.date):
    versions = setting.versions.all()
    if setting.effective_dated:
        versions = versions.filter(effective_from__lte=at).order_by(
            "-effective_from", "-changed_at", "-id"
        )
    else:
        versions = versions.order_by("-changed_at", "-id")
    latest = versions.values_list("value", flat=True).first()
    # `values_list` torna None també quan no hi ha cap versió; cap valor desat és null.
    return setting.initial_value if latest is None else latest


def get(key: str, at: datetime.date | None = None):
    """RN-AJ-01: la versió amb la `effective_from` més gran que no passa de `at` (avui, si no
    se'n dona cap); amb la mateixa data, la creada més tard. Sense versions, el valor inicial.
    Un ajust sense data d'entrada en vigor torna l'últim valor desat."""
    return _value_at(Setting.objects.get(key=key), at or timezone.localdate())


def _check_dates_and_note(setting: Setting, note: str, effective_from):
    """RN-AJ-03. Torna la data d'entrada en vigor que es desa (o `None`)."""
    if not setting.effective_dated:
        if effective_from is not None:
            raise ValidationError(_("Aquest valor no té data d'entrada en vigor."))
        return None
    if setting.affects_money:
        if effective_from is None:
            raise ValidationError(_("Cal la data d'entrada en vigor."))
        if not note:
            raise ValidationError(_("Cal una nota que expliqui el canvi."))
    today = timezone.localdate()
    effective_from = effective_from or today
    if effective_from < today:
        raise ValidationError(_("La data d'entrada en vigor no pot ser anterior a avui."))
    return effective_from


def change(key: str, value, user, note: str = "", effective_from=None) -> SettingVersion:
    """RN-AJ-02 i 03. Sense permís o amb una clau que no existeix, «no trobat» (Http404); qui
    veu l'apartat però no pot editar el valor també rep «no trobat», i la petició queda al
    registre (RN-RP-22; fora de la transacció, perquè no es desfaci). Fora de tipus o de rang,
    `ValidationError` i no es desa res. Tornar al valor inicial és un canvi més. El correu dels
    canvis de diners va per la cua: si falla, el canvi es manté."""
    setting = Setting.objects.filter(key=key).first()
    perms = permissions.effective_permissions(user)
    if setting is None or not can_view(user, setting.module, perms=perms):
        raise Http404
    if not can_edit(user, setting, perms=perms):
        deny(user, setting)
    return _save(setting.pk, value, user, note, effective_from)


def deny(user, setting: Setting, request=None):
    """RN-RP-22: una edició de qui només veu l'apartat queda al registre i és «no trobat»."""
    audit.record(ACTION_DENIED, actor=user, target=setting, field=setting.key, request=request)
    raise Http404


@transaction.atomic
def _save(pk, value, user, note, effective_from) -> SettingVersion:
    key = Setting.objects.values_list("key", flat=True).get(pk=pk)
    # Sempre en ordre de clau: dos canvis del mateix grup s'esperen i no es bloquegen entre ells.
    keys = sorted({key, *LOCK_WITH.get(key, ())})
    locked = Setting.objects.select_for_update().filter(key__in=keys).order_by("key")
    setting = next(s for s in locked if s.pk == pk)
    value = normalise(key, value)
    note = (note or "").strip()
    validate_value(setting, value)
    effective_from = _check_dates_and_note(setting, note, effective_from)
    if needs_totp(setting) and not note:
        raise ValidationError(_("Cal una nota que expliqui el canvi."))

    previous = _value_at(setting, effective_from or timezone.localdate())
    version = SettingVersion.objects.create(
        setting=setting,
        value=value,
        effective_from=effective_from,
        changed_by=user,
        previous_value=previous,
        note=note,
    )
    audit.record(
        ACTION_CHANGED,
        actor=user,
        target=setting,
        field=setting.key,
        old=previous,
        new=value,
        reason=note,
        details={"effective_from": effective_from, "version_id": version.pk},
    )
    family = family_of(setting.key)
    if setting.affects_money or needs_totp(setting):
        notify_money_change(
            what=setting_label(setting.key),
            setting=setting,
            template=NOTICES.get(family, EMAIL_TEMPLATE),
            previous=display_value(setting, previous),
            new=display_value(setting, value),
            changed_by=user,
            note=note,
            effective_from=effective_from,
        )
    return version


def display_value(setting: Setting, value) -> str:
    """Valor llegible per al correu i la pantalla."""
    if setting.value_type == T.CENTS and _is_int(value):
        return euros(value)
    if setting.value_type == T.BOOLEAN:
        return _("sí") if value else _("no")
    if setting.value_type == T.CHOICE:
        return str(choice_labels(setting).get(value, value))
    if setting.value_type == T.CHOICE_LIST and isinstance(value, list):
        labels = choice_labels(setting)
        return ", ".join(str(labels.get(v, v)) for v in value)
    if setting.value_type == T.DAY_MONTH and _day_month_number(value):
        return f"{int(value[3:])}/{int(value[:2])}"
    if isinstance(value, list):
        return ", ".join(str(v) for v in value)
    return str(value)


def _money_change_accounts():
    """Els comptes d'administrador actius amb el rol Tresorer o Junta, també sense correu de
    notificació. Un tresorer o membre de la junta sense compte d'administrador no hi pot ser:
    cap dada de la plataforma no diu qui és (P-1071)."""
    from apps.accounts.models import Account

    return (
        Account.objects.filter(
            kind=Account.Kind.ADMIN,
            status=Account.Status.ACTIVE,
            role_assignments__role__code__in=[Role.Code.TREASURER, Role.Code.BOARD],
            role_assignments__removed_at__isnull=True,
        )
        .select_related("person")
        .distinct()
        .order_by("pk")
    )


def money_change_recipients():
    """Els de `_money_change_accounts` que tenen correu de notificació. Una adreça rep un sol
    correu."""
    by_address = {}
    for account in _money_change_accounts().exclude(notification_email=""):
        by_address.setdefault(account.notification_email, account)
    return list(by_address.values())


def setting_label(key: str) -> str:
    """El nom que l'ajust té a la pantalla d'ajustos: «<permís>» o, en una família, «<permís>:
    <sufix>». Sense permís al catàleg, la clau."""
    family, perm = family_of(key), permissions.CATALOG.get(permission_code(key))
    if family:
        return f"{perm.description}: {FAMILIES[family](key.removeprefix(family + '.'))}"
    return str(perm.description) if perm else key


def notify_money_change(
    *,
    what: str,
    previous: str,
    new: str,
    changed_by,
    note: str,
    effective_from,
    template: str = EMAIL_TEMPLATE,
    setting: Setting | None = None,
) -> list:
    """RN-AJ-04: un correu al tresorer i a la junta amb el valor, l'anterior, el nou, qui l'ha
    canviat, la nota i la data d'entrada en vigor. Els catàlegs i les tarifes el criden en desar
    una fila que afecta diners, dins la mateixa transacció. És un avís: no demana cap
    aprovació. Torna els correus posats a la cua.

    ENC-026: el mateix avís, a la safata de cada compte, també del que no té correu. Diu què ha
    canviat i els valors; qui i la nota (dades d'una altra persona) són al correu i al registre. Si
    és un ajust (`setting`), hi posa el nom de la pantalla i hi porta qui la pot obrir."""
    context = {
        "what": what,
        "previous": previous,
        "new": new,
        "changed_by": str(changed_by.person),
        "note": note,
        "effective_from": effective_from,
    }
    emails = []
    for account in money_change_recipients():
        email = mail.queue_email(
            template, to=account.notification_email, person=account.person, context=context
        )
        if email is not None:
            emails.append(email)
    text = _("%(what)s: %(previous)s → %(new)s") % {
        "what": setting_label(setting.key) if setting else what, "previous": previous, "new": new
    }  # fmt: skip
    if effective_from:
        text += _(", des del %(date)s") % {"date": effective_from.strftime("%d/%m/%Y")}
    for account in _money_change_accounts():
        url = ""
        if setting and can_view(account, setting.module):
            url = reverse("administration:setting_detail", args=[setting.module, setting.key])
        notices.create(account, _("Ha canviat un valor de diners"), f"{text}.", url=url)
    return emails
