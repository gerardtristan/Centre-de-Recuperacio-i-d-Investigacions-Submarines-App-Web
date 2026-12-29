"""Inscripció de qui no és soci: convidat pel formulari públic o presencial amb AC5 (T-M02-14;
RN-M02-11, decisió 021, RN-30 a RN-33 de la 00; CA-M02-10 i CA-M02-11).

`enrol_guest(activitat, dades, by=None)`:

- **Convidat** (`by=None`): el visitant del formulari públic, sense compte. La vista és pública i
  ho declara; aquí l'actor del registre és «sense identificar».
- **Presencial** (`by` = un compte amb AC5 per a aquesta activitat): qui atén la persona al club.
  No accepta la política de privacitat per ningú: registra el dia que la persona la va signar en
  paper (`privacy_signed_on`; ENC-144, decisió 134). El consentiment queda amb aquest compte.

En tots dos casos: l'activitat ha de ser oberta a no socis (si no, el missatge diu com fer-se
soci, CA-M02-10); dades mínimes (nom, cognoms, correu i data de naixement, RN-M01-53);
política de privacitat acceptada amb la versió vigent; la persona es
crea amb `persons.create_or_get` (mai es fusiona amb cap altra, encara que el correu coincideixi)
i s'inscriu amb `enrolment.enrol` (preu de no soci, requisits i places). Si queda pendent de
pagament, rep al correu l'enllaç de convidat de la 00 per pagar el càrrec, que només obre aquell
càrrec (CA-M02-11, CA-02.2). I rep la invitació per crear el compte, una sola vegada
(`invitations.invite_new`; ENC-140, decisió 134). La resposta no diu mai si el correu ja era d'algú.

**Edat (T-M02-63; RN-M02-35; P-458, decisió 115):** la data de naixement és obligatòria i, si
l'activitat té edat mínima, cal tenir-la complerta el dia que comença (`too_young`). Ja no hi ha la
casella «Soc major d'edat» (T-M02-34): els consentiments que se'n van desar es queden com són.

**Persona que ja existeix (ENC-013; P-1203 = A, propietari 19/12/2026):** `enrol_existing` inscriu
al taulell la persona triada amb el selector del 00 (soci o no soci amb fitxa), sense crear-ne cap
de nova, amb el preu de `enrolment.enrol` (RN-M02-04). Si queda pendent de pagament i no té compte
personal actiu, rep l'enllaç de convidat, com al formulari; si no és soci, també la invitació.

**Menors de 14 anys (ENC-025; P-1052 B, decisió 128):** un convidat de menys de 14 anys només
s'inscriu al taulell, amb les dades i l'autorització del representant (`guardians`). Del menor no
se'n desa ni correu ni telèfon: tots els correus van al representant (`members.recipients`), que és
qui accepta la política de privacitat. `record_guardian` el registra o el corregeix en una
inscripció que ja hi és.

`answers` (les respostes ja validades d'altres mòduls, com el material del 03) i `draft`
(l'esborrany del taulell), com a `enrolment.enrol`.

**Fora d'aquesta peça:** les pantalles i el límit de
peticions del formulari públic (vistes).
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy as _lazy

from apps.accounts.invitations import has_active_personal_account, invite_new
from apps.core import audit, consents, guest_links, mail, persons
from apps.core.models import Consent, Person
from apps.core.texts import short_date
from apps.members import services as members

from . import enrolment as enrolments
from . import guardians, permissions
from .models import Enrolment

PRIVACY = "privacy"
# Sense ús des de la T-M02-63 (P-458): `seed_demo_data` (nucli) encara publica aquest text de
# prova; treure'l d'allà i d'aquí quan el nucli es pugui tocar. El tipus continua a `consents`.
ADULT = "adult_declaration"
ADULT_PROPOSAL = (
    "Declaro que soc major d'edat (tinc 18 anys o més). De moment el club no admet inscripcions "
    "de menors d'edat a les activitats."
)
LINK_ACTOR = audit.system("activities.guest_enrolment")
FIELDS = ("first_name", "last_name", "contact_email", "phone", "birth_date")
BIRTH_DATE_SOURCE = "activity_enrolment"  # d'on ve la data, al registre d'activitat (mai la data)
BIRTH_DATE_REQUIRED = _lazy("Escriu la data de naixement.")
PRIVACY_SIGNED_REQUIRED = _lazy(
    "Escriu el dia que ha signat en paper la política de privacitat. No pot ser posterior a avui."
)
BIRTH_DATE_HELP = _lazy("Per comprovar l'edat mínima de l'activitat. No es mostra a ningú més.")


def check_signed_on(signed_on, now=None) -> None:
    """El paper ha de ser de la versió vigent de la política (P-1306): ni posterior a avui ni
    anterior al dia que es va publicar."""
    if signed_on is None or signed_on > timezone.localdate(now):
        raise ValidationError(PRIVACY_SIGNED_REQUIRED)
    text = consents.current_text(PRIVACY)
    published = text and timezone.localdate(text.published_at)
    if published and signed_on < published:
        raise ValidationError(
            _("Aquesta versió de la política de privacitat és del %(day)s; cal signar-la de nou.")
            % {"day": short_date(published)}
        )


class BirthDateNeeded(enrolments.EnrolmentError):
    """RN-M02-35: un no soci que ja té fitxa, sense data de naixement."""


def too_young(activity, birth_date) -> str:
    """RN-M02-35 (P-458): el missatge si no té l'edat mínima el dia que comença l'activitat; buit
    si hi arriba o si l'activitat no en té. Mai diu l'edat calculada ni quant hi falta."""
    if activity.min_age and persons.age_on(birth_date, activity.starts_on) < activity.min_age:
        return _(
            "Aquesta activitat demana tenir com a mínim %(age)s anys el dia que comença. Amb "
            "aquesta data de naixement no s'hi pot inscriure."
        ) % {"age": activity.min_age}
    return ""


def _clean(activity, data, now=None, *, desk=False) -> dict:
    fields = {key: data.get(key) for key in FIELDS if data.get(key) not in (None, "")}
    if fields.get("birth_date") is None:
        raise ValidationError(BIRTH_DATE_REQUIRED)
    persons.check_birth_date(fields["birth_date"])
    child = guardians.under_14(fields["birth_date"], timezone.localdate(now))
    if child:  # tot va al representant (minimització)
        fields = {k: v for k, v in fields.items() if k not in ("contact_email", "phone")}
    for key in ("first_name", "last_name", *(() if child else ("contact_email",))):
        if not str(fields.get(key, "")).strip():
            raise ValidationError(
                _("Cal el nom i els cognoms.")
                if child
                else _("Cal el nom, els cognoms i el correu electrònic.")
            )
    if message := too_young(activity, fields["birth_date"]):
        raise ValidationError(message)
    if desk:
        check_signed_on(data.get("privacy_signed_on"), now)
    elif data.get("accept_privacy") is not True:
        raise ValidationError(_("Cal acceptar la política de privacitat."))
    return fields


def enrol_guest(
    activity, data, *, by=None, answers=None, draft="", now=None, request=None
) -> Enrolment:
    """Crea la persona i la inscriu. `data`: els camps de `FIELDS` i `accept_privacy` (al
    taulell, `privacy_signed_on`); per a un menor de 14 anys, també `guardian_name`,
    `guardian_email`, `guardian_phone` i `guardian_authorised`."""
    desk = by is not None
    if desk:
        permissions.require(by, permissions.ENROL_IN_PERSON, activity, request=request)
    text = consents.current_text(PRIVACY)
    if text is None:
        raise ValidationError(_("Ara no es poden fer inscripcions. Torna-ho a provar més tard."))
    with transaction.atomic():
        locked = enrolments.lock(activity)
        if not enrolments.is_open(locked, now):
            raise enrolments.ActivityNotOpen(_("Aquesta activitat no té les inscripcions obertes."))
        if not locked.open_to_non_members:
            raise enrolments.NonMembersNotAllowed(
                _(
                    "Aquesta activitat és només per a socis. Si vols participar-hi, primer t'has "
                    "de fer soci del club."
                )
            )
        fields = _clean(locked, data, now, desk=desk)
        child = guardians.under_14(fields["birth_date"], timezone.localdate(now))
        if child and not desk:
            raise enrolments.GuardianNeeded(guardians.CONTACT_CLUB)
        person, _created, _check = persons.create_or_get(origin=Person.Origin.GUEST, **fields)
        actor = by if desk else audit.ANONYMOUS
        consents.grant_accepted(
            person,
            text,
            channel=Consent.Channel.IN_PERSON if desk else Consent.Channel.WEB,
            recorded_by=by,
            by=actor,
            request=request,
            given_by=Consent.GivenBy.GUARDIAN if child else Consent.GivenBy.PERSON,
            source={"signed_on_paper": data["privacy_signed_on"].isoformat()} if desk else None,
        )
        channel = Enrolment.Channel.DESK if desk else Enrolment.Channel.GUEST
        row = enrolments.enrol(
            locked, person, channel=channel, actor=actor, guardian=data,
            answers=answers if desk else answers or {},  # al web sempre s'ha preguntat
            draft=draft, now=now, request=request,
        )  # fmt: skip
        if row.charge_id:
            # T-DX-265 (P-944, B): qui omple el formulari o el taulell pot no ser la persona.
            guest_links.create(person, row.charge, by=LINK_ACTOR, request=request, third_party=True)
        invite_new(person)
    return row


def enrol_existing(
    activity,
    person_pk,
    *,
    by,
    birth_date=None,
    guardian=None,
    answers=None,
    draft="",
    request=None,
) -> Enrolment:
    """ENC-013: inscriu al taulell la persona `person_pk` del selector. No es refia de l'id del
    navegador: ha de ser una persona activa i no tècnica (`selectable_person`). Un no soci ha de
    tenir l'edat mínima (RN-M02-35); `birth_date`, només si no en té cap: s'hi desa."""
    permissions.require(by, permissions.ENROL_IN_PERSON, activity, request=request)
    person = members.selectable_person(person_pk)
    if person is None:
        raise ValidationError(_("Tria la persona de la llista de la cerca."))
    with transaction.atomic():
        # Primer l'activitat i després la persona, com `reassign` i la inscripció des del web. Amb
        # la persona bloquejada, no es trepitja la data que una altra petició acabi de desar.
        activity = enrolments.lock(activity)
        person = Person.objects.select_for_update(no_key=True).get(pk=person.pk)
        # Si l'activitat és només per a socis, ho diu `enrol` sense demanar cap dada.
        if activity.open_to_non_members and not members.is_member(person):
            if person.birth_date is None:
                if birth_date is None:
                    raise BirthDateNeeded(BIRTH_DATE_REQUIRED)
                persons.set_birth_date(
                    person, birth_date, by=by, request=request, source=BIRTH_DATE_SOURCE
                )
            if message := too_young(activity, person.birth_date):
                raise ValidationError(message)
        row = enrolments.enrol(
            activity, person, channel=Enrolment.Channel.DESK, actor=by, answers=answers,
            guardian=guardian, draft=draft, request=request,
        )  # fmt: skip
        if row.charge_id and mail.recipient_for(person) and not has_active_personal_account(person):
            guest_links.create(person, row.charge, by=LINK_ACTOR, request=request, third_party=True)
        invite_new(person)
    return row


def record_guardian(enrolment, data, *, by, request=None) -> None:
    """ENC-025: el taulell (AC5) registra o corregeix el representant d'una inscripció viva d'un
    convidat menor de 14 anys. Si encara s'ha de pagar i el correu és nou, li envia l'enllaç per
    pagar; l'enllaç anterior deixa de funcionar."""
    # Fora de la transacció: si no, el 404 desfaria la fila de l'intent (CA-M02-16).
    permissions.require(by, permissions.ENROL_IN_PERSON, enrolment.activity, request=request)
    with transaction.atomic():
        row = Enrolment.objects.select_for_update(of=("self",)).get(pk=enrolment.pk)
        if row.status not in Enrolment.LIVE or not guardians.needed(row.person):
            raise ValidationError(_("Aquesta inscripció no necessita cap representant."))
        before = "" if guardians.missing(row) else mail.recipient_for(row.person)
        guardians.save(row, data, by=by, request=request)
        if (
            row.status == Enrolment.Status.PENDING_PAYMENT
            and row.charge_id
            and mail.recipient_for(row.person) != before
            and not has_active_personal_account(row.person)
        ):
            guest_links.create(
                row.person, row.charge, by=LINK_ACTOR, request=request, third_party=True
            )
