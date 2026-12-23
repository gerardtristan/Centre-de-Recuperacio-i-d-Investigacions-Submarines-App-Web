"""Textos legals i consentiments amb versió i canal (spec 00, HU-17, CA-17.1 a CA-17.3, RN-80).

- Publicar un text crea la versió següent del seu tipus; les anteriors no canvien (CA-17.2).
- Donar o retirar un consentiment afegeix una fila; l'estat és el de l'última (CA-17.3).
- Una versió nova no obliga a tornar a donar el consentiment (Q-029): `has_consent` mira
  l'última fila, de qualsevol versió, i cada consentiment queda lligat a la versió acceptada.
- La versió de la junta (decisió 115) és a `legal_texts/`; la publica `publish_board_texts`.
- Decisió 061: una traducció és una fila més de la versió vigent; si no n'hi ha, es mostra el
  català. Publicar traduccions i decidir si cal una fila nova en acceptar la mateixa versió en
  una altra llengua queda per a la primera traducció real (P-49).

Qui pot registrar un consentiment presencial ho comprova la vista que crida el servei (p. ex.
l'alta presencial, P2); publicar, aquí mateix (M12).
"""

import hashlib
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Max, OuterRef, Subquery
from django.http import Http404
from django.urls import reverse
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from . import audit, notices, texts
from .models import Consent, LegalText, Person
from .permissions import has_perm
from .persons import language_for

PUBLISHED = "legal_texts.published"
GRANTED = "consents.granted"
WITHDRAWN = "consents.withdrawn"


PUBLISH_PERMISSION = "core.legal_texts.publish"  # M12
# Tipus que es publiquen a la plataforma, amb el nom que veu la persona (una sola llista: també
# la fan servir l'alta i el perfil). Només aquests surten a la pantalla de M12 (T-M00-08b).
KINDS = {
    "privacy": gettext_lazy("Política de privacitat"),
    "membership_terms": gettext_lazy("Condicions de soci"),
    "guardian_authorization": gettext_lazy("Autorització del pare, la mare o el tutor legal"),
    "newsletter": gettext_lazy("Butlletí del club"),
    "images": gettext_lazy("Ús d'imatges (fotos i vídeos)"),
    "sepa_mandate": gettext_lazy("Text del mandat SEPA"),
    "mandate_campaign_invitation": gettext_lazy("Invitació de la campanya de mandats"),
    # T-M02-34 (RN-M02-35; P-33): la casella dels convidats a les activitats sense edat mínima.
    "adult_declaration": gettext_lazy("Declaració «Soc major d'edat» (activitats)"),
}
# Textos que només porta una importació (071, punt 15): són el que es va acceptar a Cluber i no
# es publiquen mai des de la plataforma.
IMPORTED_IMAGES_KIND = "cluber_images"
IMPORTED_KINDS = frozenset({IMPORTED_IMAGES_KIND})
# ENC-043: es retiren junts (`withdraw_images`). El de Cluber no compta com a donat enlloc més.
IMAGE_KINDS = ("images", IMPORTED_IMAGES_KIND)
# Els noms que es mostren, també dels textos que no es publiquen aquí.
LABELS = {**KINDS, IMPORTED_IMAGES_KIND: gettext_lazy("Ús d'imatges (donat a Cluber)")}
# ENC-026: una versió nova d'aquests avisa qui té donat el consentiment. La resta no afecta ningú
# de fora del moment en què es dona: l'autorització del representant, la declaració d'una
# inscripció, el mandat ja signat (en conserva el text) i la invitació de la campanya.
NOTIFIED_KINDS = ("privacy", "membership_terms", "newsletter", "images")


def normalise(content: str) -> str:
    return texts.normalise_lines(content).strip()


def digest(content: str, note: str = "") -> str:
    """Empremta del que s'ha revisat (text i nota): es publica només això."""
    reviewed = f"{normalise(content)}\0{note.strip()}"
    return hashlib.sha256(reviewed.encode()).hexdigest()


def next_version(kind: str) -> int:
    """La versió següent del tipus, comptant totes les llengües."""
    return (LegalText.objects.filter(kind=kind).aggregate(Max("version"))["version__max"] or 0) + 1


PENDING_MARKS = ("[A validar", "[A verificar")  # P-424


def validate_content(content: str) -> None:
    if not normalise(content):
        raise ValidationError(_("El text no pot ser buit."))
    # Text pla: es mostra escapat, mai com a plantilla; l'HTML no hi té lloc (T-M00-08b).
    if texts.looks_like_html(content):
        raise ValidationError(_("El text no pot portar etiquetes HTML: és text pla."))
    # P-424: un text amb una marca de pendent no es publica; el missatge diu quina cal treure.
    for mark in PENDING_MARKS:
        if mark.casefold() in content.casefold():
            raise ValidationError(
                _("El text encara porta la marca «%(mark)s»: treu-la abans de publicar.")
                % {"mark": mark}
            )


@transaction.atomic
def publish_text(kind: str, content: str, *, by, note: str = "") -> LegalText:
    if not has_perm(by, PUBLISH_PERMISSION, write=True):
        raise Http404
    if kind in IMPORTED_KINDS:
        raise ValidationError(_("Aquest text ve d'una importació i no se'n publiquen versions."))
    validate_content(content)
    # shortcut: dues publicacions simultànies del mateix tipus xoquen amb la restricció
    # d'unicitat i una falla sense desar res; amb un sol administrador que publica, n'hi ha prou.
    note = note.strip()
    text = LegalText(
        kind=kind,
        version=next_version(kind),
        content=normalise(content),
        published_by=by,
        note=note,
    )
    text.full_clean()
    text.save()
    audit.record(
        PUBLISHED,
        actor=by,
        target=text,
        reason=note,
        details={"kind": kind, "version": text.version},
    )
    if kind in NOTIFIED_KINDS:
        _notify_new_version(kind)
    return text


def _notify_new_version(kind: str) -> None:
    """ENC-026 (P-1070, opció A): un avís a la safata del compte personal de cada persona que té
    donat aquest consentiment. Només informa: no toca cap consentiment ni en demana cap de nou
    (Q-029). Sense correu; sense compte personal actiu, cap avís."""
    from apps.accounts.models import Account

    last = Consent.objects.filter(person=OuterRef("person"), legal_text__kind=kind)
    accounts = Account.objects.filter(
        kind=Account.Kind.PERSONAL, status=Account.Status.ACTIVE
    ).annotate(last_action=Subquery(last.order_by("-created_at", "-id").values("action")[:1]))
    title = _("Text legal actualitzat: %(name)s") % {"name": KINDS[kind]}
    text = _(
        "El club n'ha publicat una versió nova. La pots llegir al teu perfil, a «Consentiments». "
        "No cal que tornis a acceptar res."
    )
    for account in accounts.filter(last_action=Consent.Action.GRANTED).select_related("person"):
        notices.create(account, title, text, url=reverse("members:profile"))


# Versió de la junta (decisió 115, punt 4; T-M01-16b): un fitxer per tipus, `<tipus>.txt`.
BOARD_TEXTS_DIR = Path(__file__).resolve().parent / "legal_texts"
BOARD_NOTE = (
    "Versió aprovada per la junta (decisió 115, 14/12/2026), revisada contra l'RGPD (art. 13 i "
    "14) i la LSSI (art. 21 i 22) a la T-M01-16b."
)


def board_texts() -> dict[str, str]:
    return {p.stem: p.read_text(encoding="utf-8") for p in sorted(BOARD_TEXTS_DIR.glob("*.txt"))}


@transaction.atomic
def publish_board_texts(*, by) -> list[LegalText]:
    """Publica com a versió nova cada text de la junta que encara no és el vigent. Tornar-ho a
    fer no publica res: les versions anteriors i els consentiments que s'hi van donar no canvien."""
    published = []
    for kind, content in board_texts().items():
        current = current_text(kind)
        if current is None or current.content != normalise(content):
            published.append(publish_text(kind, content, by=by, note=BOARD_NOTE))
    return published


def current_text(kind: str, language: str | None = None) -> LegalText | None:
    """Versió vigent del tipus: la traducció a `language` si existeix i, si no, l'original en
    català. Mai una traducció d'una versió anterior."""
    texts = LegalText.objects.filter(kind=kind)
    latest = texts.filter(language=settings.LANGUAGE_CODE).order_by("-version").first()
    if latest is None or language in (None, latest.language):
        return latest
    return texts.filter(version=latest.version, language=language).first() or latest


def _last(person, kind) -> Consent | None:
    return (
        Consent.objects.filter(person=person, legal_text__kind=kind)
        .select_related("legal_text")
        .order_by("-created_at", "-id")
        .first()
    )


def granted_text(person, kind: str) -> LegalText | None:
    """La versió del text del consentiment donat que té ara la persona, o None si no en té."""
    last = _last(person, kind)
    return last.legal_text if last is not None and last.action == Consent.Action.GRANTED else None


def has_consent(person, kind: str) -> bool:
    last = _last(person, kind)
    return last is not None and last.action == Consent.Action.GRANTED


def _record(
    person,
    text,
    action,
    channel,
    by,
    request,
    old=None,
    *,
    given_by=Consent.GivenBy.PERSON,
    reason="",
) -> Consent:
    from apps.accounts.models import Account

    # CA-17.1: el presencial el registra un compte concret; l'importat de Cluber, el compte que
    # confirma la importació (071, punt 15). Al web, el compte si n'hi ha (el perfil, T-M01-16).
    recorded = channel in (Consent.Channel.IN_PERSON, Consent.Channel.CLUBER)
    recorder = by if isinstance(by, Account) else None
    if recorded and recorder is None:
        raise ValidationError(_("Aquest consentiment necessita el compte que el registra."))
    consent = Consent.objects.create(
        person=person,
        legal_text=text,
        action=action,
        channel=channel,
        recorded_by=recorder,
        given_by=given_by,
    )
    audit.record(
        GRANTED if action == Consent.Action.GRANTED else WITHDRAWN,
        actor=by,
        target=person,
        field=f"consent:{text.kind}",
        old=old,
        new=action,
        reason=reason,
        details={"version": text.version, "channel": channel},
        request=request,
    )
    return consent


@transaction.atomic
def grant(person, kind: str, *, channel: str, by=None, request=None) -> Consent:
    """Atorga el consentiment amb la versió vigent del text. `by` és qui actua: un compte, un
    convidat (`audit.guest`) o ningú (visitant del formulari web)."""
    text = current_text(kind, language_for(person))
    if text is None:
        raise ValidationError(
            _("No hi ha cap text publicat del tipus «%(kind)s».") % {"kind": kind}
        )
    last = _last(person, kind)
    if last and last.action == Consent.Action.GRANTED and last.legal_text_id == text.pk:
        return last
    old = last.action if last else None
    return _record(person, text, Consent.Action.GRANTED, channel, by, request, old)


@transaction.atomic
def grant_accepted(
    person,
    text: LegalText,
    *,
    channel: str,
    recorded_by=None,
    by=None,
    request=None,
    source=None,
    given_by=Consent.GivenBy.PERSON,
) -> Consent:
    """Atorga el consentiment amb la versió exacta que la persona va acceptar en una altra
    operació (p. ex. la sol·licitud d'alta, Q-044 de la 072), no amb la vigent. `recorded_by` és
    el compte que va registrar l'acceptació presencial; `by`, qui fa l'operació ara (l'actor del
    registre); `source`, una referència sense dades personals per al registre (p. ex. la
    sol·licitud); `given_by`, qui el dona (el representant d'un menor de 14 anys, T-M01-41). Si
    l'últim consentiment d'aquest tipus ja és aquesta versió atorgada, no fa res."""
    if channel == Consent.Channel.IN_PERSON and recorded_by is None:
        raise ValidationError(_("Aquest consentiment necessita el compte que el registra."))
    last = _last(person, text.kind)
    if last and last.action == Consent.Action.GRANTED and last.legal_text_id == text.pk:
        return last
    consent = Consent.objects.create(
        person=person,
        legal_text=text,
        action=Consent.Action.GRANTED,
        channel=channel,
        recorded_by=recorded_by if channel == Consent.Channel.IN_PERSON else None,
        given_by=given_by,
    )
    audit.record(
        GRANTED,
        actor=by,
        target=person,
        field=f"consent:{text.kind}",
        new=Consent.Action.GRANTED,
        details={
            "version": text.version,
            "channel": channel,
            "given_by": given_by,
            **(source or {}),
        },
        request=request,
    )
    return consent


@transaction.atomic
def withdraw(
    person,
    kind: str,
    *,
    channel: str,
    by=None,
    request=None,
    given_by=Consent.GivenBy.PERSON,
    reason: str = "",
) -> Consent | None:
    """Retira el consentiment: fila nova lligada a la versió que s'havia acceptat; l'anterior
    no canvia i l'efecte és immediat (CA-17.3). Sense consentiment actiu, no fa res. Si el retira
    la secretaria (ENC-043), `given_by` diu qui ho demana i `reason` va al registre."""
    last = _last(person, kind)
    if last is None or last.action != Consent.Action.GRANTED:
        return None
    return _record(
        person,
        last.legal_text,
        Consent.Action.WITHDRAWN,
        channel,
        by,
        request,
        last.action,
        given_by=given_by,
        reason=reason,
    )


@transaction.atomic
def withdraw_images(person, **kwargs) -> Consent | None:
    """ENC-043: retira alhora el consentiment d'imatges de la plataforma i el que va venir de
    Cluber, amb els arguments de `withdraw`. Bloqueja la persona: dos clics alhora no deixen dues
    retirades. Torna l'última fila nova, o None si no n'hi havia cap de donat."""
    Person.objects.select_for_update().get(pk=person.pk)
    withdrawn = [withdraw(person, kind, **kwargs) for kind in IMAGE_KINDS]
    return next((row for row in withdrawn if row), None)


def imported_text(kind: str, content: str, *, language: str, by) -> LegalText:
    """Text que porta una importació, com una versió del seu tipus (071, punt 15): la mateixa
    versió si el contingut no ha canviat; si no, la següent. Sense M12: el publica el servei
    d'importació que el crida, dins de la seva transacció i amb el seu permís."""
    content = content.strip()
    texts = LegalText.objects.filter(kind=kind, language=language)
    same = texts.filter(content=content).order_by("-version").first()
    if same is not None:
        return same
    last = LegalText.objects.filter(kind=kind).aggregate(Max("version"))["version__max"] or 0
    text = LegalText.objects.create(
        kind=kind, version=last + 1, language=language, content=content, published_by=by
    )
    audit.record(PUBLISHED, actor=by, target=text, details={"kind": kind, "version": text.version})
    return text


def grant_imported(person, text: LegalText, *, by) -> Consent:
    """Consentiment atorgat que ve de Cluber, lligat al text de l'exportació (071, punt 15)."""
    return _record(person, text, Consent.Action.GRANTED, Consent.Channel.CLUBER, by, None)
