"""Inscripció d'un convidat i inscripció presencial (T-M02-14 i T-M02-34; P-M02-C pas 2;
RN-M02-11 i RN-M02-35; CA-M02-10, CA-M02-11 i CA-M02-37; AC2 i AC5; decisió 021).

**Convidat** (`enrol_guest`): una persona sense compte s'inscriu amb les dades mínimes (nom,
cognoms i correu), accepta la política de privacitat i declara que és major d'edat.

- **Major d'edat** (RN-M02-35; P-33 oberta): sense marcar la casella no es pot enviar. Es desa
  com un consentiment de la 00 (text amb versió, data i canal), mai com una data de naixement.
- **Textos obligatoris:** si falta el text vigent de privacitat o el de la declaració, la
  inscripció de convidats no està disponible (com el formulari d'alta de socis).
- Es crea la persona amb el servei de la 00 (`persons.create_or_get`, origen «convidat»). No es
  fusiona mai amb una altra: els possibles duplicats els revisa la secretaria.
- **Amb càrrec:** la 00 li envia l'enllaç de convidat per veure'l i, amb el 05b, pagar-lo. **A la
  llista d'espera o gratuïta:** rep el correu del 02; no hi ha enllaç, perquè els enllaços de la
  00 només són d'un càrrec pendent.
- **Resposta que no revela res.** Si l'adreça ja és d'un compte personal, no es crea res i se li
  envia un correu dient que hi entri. Si aquella adreça ja té una inscripció viva a l'activitat,
  no es fa res. En tots dos casos la pantalla respon igual que quan tot ha anat bé.

**Presencial** (`find_people` i `enrol_desk`; AC5): qui té el permís inscriu una altra persona.
La troba pel correu; si no hi és, la crea amb les mateixes dades mínimes, i és ell qui marca la
privacitat i «és major d'edat» després de preguntar-ho (RN-M02-35). Un soci paga el preu de soci.

**Concrecions d'implementació** (dins de les regles; al diari de la T-M02-14)

- La persona es busca pel correu (de contacte o del compte personal). El 02 no té cap servei del
  01 per buscar per número de soci.
- La casella «és major d'edat» es demana a qui no és soci. A un soci no: el 01 ja en té la data
  de naixement o l'alta d'un menor amb el seu representant (S-M02-19: l'edat dels socis no es
  comprova aquí).
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext as _

from apps.accounts.models import Account
from apps.core import audit, consents, guest_links, persons
from apps.core.models import Charge, Consent, Person
from apps.core.normalization import normalize_email
from apps.members import services as members

from . import enrolment as enrolments
from . import notifications
from .models import Enrolment

PRIVACY_KIND = "privacy"
ADULT_KIND = "adult_declaration"  # «Soc major d'edat» (RN-M02-35)
REQUIRED_TEXTS = (PRIVACY_KIND, ADULT_KIND)
GUEST_ACTOR = enrolments.GUEST_ACTOR
MINORS_MESSAGE = (
    "De moment el club no admet inscripcions de menors d'edat per aquesta via. Parla amb el club."
)


class Unavailable(ValidationError):
    """Falta algun text legal vigent: la inscripció de convidats no es pot fer servir."""


def current_texts() -> dict | None:
    """Els textos vigents que ha d'acceptar un convidat, o `None` si en falta cap."""
    texts = {kind: consents.current_text(kind) for kind in REQUIRED_TEXTS}
    return texts if all(texts.values()) else None


def _check_declarations(accepts_privacy, is_adult) -> None:
    if not is_adult:
        raise ValidationError(_(MINORS_MESSAGE))
    if not accepts_privacy:
        raise ValidationError(_("Per inscriure's cal acceptar la política de privacitat."))


def _has_live_enrolment(activity, email) -> bool:
    return Enrolment.objects.filter(
        activity=activity, status__in=Enrolment.LIVE, person__contact_email=email
    ).exists()


def _send_link(row) -> None:
    """L'enllaç per veure (i, amb el 05b, pagar) el càrrec. L'envia la 00."""
    if row.charge_id and row.charge.status == Charge.Status.PENDING and row.person.contact_email:
        guest_links.create(row.person, row.charge, by=GUEST_ACTOR)


@transaction.atomic
def enrol_guest(
    activity,
    *,
    first_name,
    last_name,
    email,
    accepts_privacy,
    is_adult,
    answers=None,
    request=None,
    now=None,
) -> Enrolment | None:
    """Inscriu un convidat. Torna la inscripció, o `None` si no s'ha creat res perquè l'adreça ja
    té un compte o ja té una inscripció viva (la pantalla ha de respondre igual)."""
    if current_texts() is None:
        raise Unavailable(_("Ara mateix no es poden fer inscripcions sense compte."))
    _check_declarations(accepts_privacy, is_adult)
    email = normalize_email(email)
    account = Account.objects.filter(login=email, kind=Account.Kind.PERSONAL).first()
    if account is not None:
        if account.status == Account.Status.ACTIVE:
            notifications.has_account(account.person, activity)
        return None
    if _has_live_enrolment(activity, email):
        return None
    person, _created, _duplicates = persons.create_or_get(
        origin=Person.Origin.GUEST,
        first_name=first_name.strip(),
        last_name=last_name.strip(),
        contact_email=email,
    )
    row = enrolments.enrol(
        activity,
        person,
        channel=Enrolment.Channel.GUEST,
        actor=GUEST_ACTOR,
        answers=answers,
        now=now,
        request=request,
    )
    for kind in REQUIRED_TEXTS:
        consents.grant(person, kind, channel=Consent.Channel.WEB, request=request)
    _send_link(row)
    return row


# --- Presencial (AC5) ----------------------------------------------------------------------------


def find_people(email) -> list[Person]:
    """Persones actives amb aquest correu, de contacte o del compte personal. Per a la pantalla
    de la inscripció presencial: qui la fa servir ja ha passat el permís AC5."""
    email = normalize_email(email or "")
    if not email:
        return []
    by_contact = Person.objects.filter(contact_email=email, status=Person.Status.ACTIVE)
    by_account = Person.objects.filter(
        accounts__login=email, accounts__kind=Account.Kind.PERSONAL, status=Person.Status.ACTIVE
    )
    return list((by_contact | by_account).distinct().order_by("last_name", "first_name", "pk"))


def needs_adult_declaration(person) -> bool:
    """A qui no és soci se li ha de preguntar si és major d'edat (RN-M02-35)."""
    return not members.is_member(person)


@transaction.atomic
def enrol_desk(
    activity,
    *,
    by,
    person=None,
    first_name="",
    last_name="",
    email="",
    accepts_privacy=False,
    is_adult=False,
    answers=None,
    request=None,
    now=None,
) -> Enrolment:
    """Inscripció presencial d'una persona que ja existeix (`person`) o d'una de nova. `by` ha
    de tenir AC5 amb edició: ho comprova `enrol`, i abans que res no es desi."""
    from . import permissions

    permissions.require(by, permissions.ENROL_IN_PERSON)
    new = person is None
    declares = new or needs_adult_declaration(person)
    if declares and current_texts() is None:
        raise Unavailable(_("Falten textos legals vigents: no es pot fer la inscripció."))
    if new:
        _check_declarations(accepts_privacy, is_adult)
        if not first_name.strip() or not last_name.strip():
            raise ValidationError(_("Cal el nom i els cognoms de la persona."))
        person, _created, _duplicates = persons.create_or_get(
            origin=Person.Origin.IN_PERSON,
            first_name=first_name.strip(),
            last_name=last_name.strip(),
            contact_email=normalize_email(email or ""),
        )
    elif needs_adult_declaration(person) and not is_adult:
        raise ValidationError(_(MINORS_MESSAGE))
    row = enrolments.enrol(
        activity,
        person,
        channel=Enrolment.Channel.DESK,
        actor=by,
        answers=answers,
        now=now,
        request=request,
    )
    if declares:
        for kind in REQUIRED_TEXTS if new else (ADULT_KIND,):
            consents.grant(person, kind, channel=Consent.Channel.IN_PERSON, by=by, request=request)
    if notifications.personal_account(person) is None:
        _send_link(row)
    audit.record(
        "activities.enrolment.desk",
        actor=by,
        target=row,
        details={"new_person": new},
        request=request,
    )
    return row
