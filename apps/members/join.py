"""Sol·licitud d'alta: formulari web «Fer-se soci» (P1) i alta presencial (P2). T-M01-13;
P-M01-A passos 1 a 3b; CA-M01-01 i CA-M01-02; RN-M01-02 i RN-M01-03.

- Es crea (o es troba pel document) la persona i la sol·licitud «pendent», amb la data de
  naixement i, si és menor, les dades del representant (068). **No** es crea cap soci, número,
  quota, activació ni carnet (T-M01-14, T-M01-18).
- **Regla uniforme (06/11/2026, CA-M01-01):** cap `core.Consent` a la persona, ni nova ni
  existent. Les acceptacions queden a la sol·licitud (`JoinAcceptance`) amb el text i la versió,
  qui les fa (sol·licitant adult o representant d'un menor), per a qui i el canal. Què se'n fa en
  aprovar l'alta és de la T-M01-14. Abans d'aquesta regla, es creaven consentiments a la persona.
- Mateix document: la sol·licitud va a la persona existent, que no es modifica ni rep cap
  acceptació; l'avís és per a la secretaria (`duplicate_warning`) i el visitant veu la mateixa
  resposta (CA-M01-02, RN-M01-66). Correu o nom i telèfon iguals: persona nova i avís; mai es
  fusionen (V-03).
- Si la persona ja té una alta pendent, no se'n crea cap altra ni cap acceptació; la resposta
  al visitant és la mateixa.
- Textos legals: els tipus de REQUIRED_TEXTS; l'autorització del representant només s'accepta
  per a un menor. Els que crea `seed_demo_data` són **de prova**: amb aquests textos no es pot
  posar en producció (checklist H1, Q-16).

T-M01-41 (072: Q-011, Q-017, Q-031 i Q-044; 074: punts 13 a 16, RN-M01-78):
- Butlletí i imatges (OPTIONAL_TEXTS): caselles opcionals, desmarcades, només si hi ha un text
  vigent publicat d'aquell tipus. Una casella marcada és una acceptació més de la sol·licitud: la
  dona el representant d'un menor de 14 anys i, a partir dels 14, la mateixa persona (posició del
  responsable; Q-016 resolta per la 085, A-5, i confirmada per la 115).
  En aprovar l'alta passen a `core.Consent` (`admissions`), excepte el butlletí d'un menor de
  14 anys, que es queda a la sol·licitud (072: les imatges són l'única excepció a la Q-044).
- Menors: el correu i el telèfon del representant són obligatoris; els del menor, opcionals.
- El rebut va a l'adreça de `receipt_address` (la regla de `recipients`, amb les adreces escrites).
- Passaport: només a l'alta presencial, també el del representant; la web el rebutja.
"""

from dataclasses import dataclass

from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.utils.translation import gettext as _

from apps.core import audit, consents, mail, persons
from apps.core.models import LegalText, Person
from apps.core.normalization import normalize_email, normalize_phone
from apps.core.permissions import has_perm
from apps.core.persons import check_birth_date, create_or_get
from apps.website import clients

from . import fee_rules, recipients
from .models import JoinAcceptance, Member, MemberRequest

# Tots publicats perquè el formulari es pugui fer servir [A validar: quins són obligatoris, Q-16].
REQUIRED_TEXTS = ("privacy", "membership_terms", "guardian_authorization")
GENERAL_TEXTS = ("privacy", "membership_terms")
GUARDIAN_TEXT = "guardian_authorization"
GUARDIAN_DATA = (
    "guardian_first_name",
    "guardian_last_name",
    "guardian_id_document_type",
    "guardian_id_document_number",
    "guardian_email",
    "guardian_phone",
)
# Consentiments opcionals (Q-031): cadascun amb la seva casella `accept_<tipus>`.
OPTIONAL_TEXTS = ("newsletter", "images")
# L'únic que el representant d'un menor de 14 anys dona a la persona del menor (072, Q-044 opció A).
GUARDIAN_CONSENT_TEXT = "images"
RECEIPT_TEMPLATE = "rebut-sollicitud-alta"
IN_PERSON_PERMISSION = "members.create_in_person"  # P2

# Textos del butlletí i de les imatges (decisió 085, G-4; Q-16 i Q-028). Redactats per l'equip
# a partir de la normativa (RGPD, articles 6, 7 i 13; LSSI, article 21; LOPDGDD, article 7;
# Llei orgànica 1/1982), per delegació del responsable del projecte i **sense revisió d'un
# assessor de protecció de dades**. No es publiquen amb cap migració: els publica
# l'administrador com a text legal amb versió (M12); les proves i l'ordre de dades de prova els
# fan servir tal com són. Canviar-los és publicar-ne una versió nova, no tocar aquest fitxer.
# La versió vigent és la de la junta (decisió 115, T-M01-16b): `apps/core/legal_texts/`.
OPTIONAL_TEXT_CONTENT = {
    "newsletter": (
        "Vull rebre per correu electrònic el butlletí del C.R.I.S., amb notícies i activitats "
        "del club. És opcional: si no l'accepto, puc ser soci igualment i només rebré els "
        "avisos necessaris de la meva condició de soci. Puc retirar aquest consentiment en "
        "qualsevol moment, des del meu perfil o amb l'enllaç de baixa de cada butlletí. El "
        "responsable de les dades és el C.R.I.S.; la resta d'informació és a la política de "
        "privacitat."
    ),
    "images": (
        "Autoritzo el C.R.I.S. a publicar fotos i vídeos on se'm pugui reconèixer, fets en "
        "activitats del club, al web del club, a les seves xarxes socials i a les seves "
        "publicacions (butlletí i memòries), només per donar a conèixer les activitats del "
        "club i sense cap ús comercial. És opcional i gratuït: si no l'accepto, puc ser soci i "
        "participar en les activitats igualment. Puc retirar aquesta autorització en qualsevol "
        "moment des del meu perfil: des d'aleshores no es publicaran imatges noves on se'm "
        "reconegui, i puc demanar que es retirin les que ja hi ha als canals del club. Per a "
        "un menor de 14 anys, l'autorització la dona el pare, la mare o el tutor legal. El "
        "responsable de les dades és el C.R.I.S.; la resta d'informació és a la política de "
        "privacitat."
    ),
}


@dataclass
class JoinOutcome:
    request: MemberRequest | None  # None: la persona ja tenia una alta pendent
    person_created: bool
    duplicate: bool  # mateix document o possible duplicat (avís per a la secretaria)


def current_texts() -> dict[str, LegalText] | None:
    """Versions vigents dels textos obligatoris, i dels opcionals que en tinguin, o None si en
    falta cap d'obligatori: sense tots, el formulari no es pot fer servir."""
    texts = {kind: consents.current_text(kind) for kind in REQUIRED_TEXTS}
    if not all(texts.values()):
        return None
    # Els opcionals, només si n'hi ha un de vigent: sense text, no hi ha casella.
    optional = {kind: consents.current_text(kind) for kind in OPTIONAL_TEXTS}
    return texts | {kind: text for kind, text in optional.items() if text}


def receipt_address(data: dict) -> str:
    """On va el rebut: la regla de `recipients` amb les adreces escrites al formulari (RN-M01-78),
    mai les d'una persona existent (CA-M01-02)."""
    age = fee_rules.age_today(data["birth_date"], data.get("on"))
    return recipients.address_for(
        age,
        normalize_email(data.get("contact_email", "")),
        normalize_email(data.get("guardian_email", "")) if fee_rules.is_minor(age) else "",
    )


def _warnings(check, person, email: str) -> list[dict]:
    """Coincidències per a la secretaria: només el motiu i l'identificador intern."""
    found = []
    if check.same_document is not None:
        found.append({"match": "document", "person_id": person.pk})
    email = normalize_email(email)
    for other in check.possible:
        match = "email" if email and other.contact_email == email else "name_phone"
        found.append({"match": match, "person_id": other.pk})
    return found


def pending(person) -> MemberRequest | None:
    """L'alta pendent de la persona, si en té."""
    return MemberRequest.objects.filter(
        person=person, kind=MemberRequest.Kind.JOIN, status=MemberRequest.Status.PENDING
    ).first()


def _check_existing(person, fields: dict) -> Person:
    """«Fes-lo soci» (ENC-138): l'alta presencial d'una persona que ja hi és. Ni crea cap persona ni
    canvia el que ja en sabem: si el nom, el document o l'adreça no són els de la fitxa, es rebutja
    i es corregeix allà. El correu i el telèfon van per la Q-042, com sempre."""
    person = Person.objects.select_for_update().get(pk=person.pk)
    if person.status != Person.Status.ACTIVE:
        raise ValidationError(persons.ANONYMISED_NOT_EDITABLE)
    if Member.objects.filter(person=person).exists():
        raise ValidationError(_("Aquesta persona ja té fitxa de soci. No s'ha desat res."))
    typed = Person(**fields)
    typed.normalize()
    labels = {
        "first_name": _("nom"), "last_name": _("cognoms"),
        "id_document_number": _("document"), "address": _("adreça"),
    }  # fmt: skip
    different = [
        str(label)
        for name, label in labels.items()
        if getattr(typed, name) and getattr(person, name) not in ("", getattr(typed, name))
    ]
    if different:
        raise ValidationError(
            _(
                "No coincideix amb la fitxa: %(fields)s. Si és un error de la fitxa, corregeix-lo "
                "primer amb «Edita les dades»."
            )
            % {"fields": ", ".join(different)}
        )
    return person


def _complete(person, fields: dict, by, request) -> list[dict]:
    """Només omple les dades que una persona que ja hi és encara no té (cognoms, telèfon, adreça i
    document); cap no se sobreescriu. Un document que ja és d'una altra persona no s'hi posa i
    queda l'avís per a la secretaria: els perfils no es fusionen sols (RN-07)."""
    names = ("last_name", "phone", "address")
    blank = {n: fields[n] for n in names if fields[n] and not getattr(person, n)}
    warning = []
    number = fields["id_document_number"]
    if number and not person.id_document_number:
        doc = {"id_document_type": fields["id_document_type"], "id_document_number": number}
        other = Person.objects.filter(**doc).exclude(pk=person.pk).first()
        if other is not None:
            warning.append({"match": "document", "person_id": other.pk})
        else:
            blank |= doc
    if blank:
        persons.update(person, by=by, request=request, **blank)
    return warning


def _subscribe(account, request) -> None:
    """T-M07-32 (108, C.2): la casella del butlletí de l'alta «per a mi» subscriu al moment amb el
    correu d'entrada (verificat): el consentiment de la 00 i la subscripció del 07, que no fa res
    amb `website.newsletter_enabled` apagat."""
    from apps.website import newsletter

    text = consents.current_text("newsletter")
    if text is None:
        return
    consents.grant_accepted(account.person, text, channel="web", by=account, request=request)
    newsletter.subscribe_verified(account, source="join", request=request)


@transaction.atomic
def submit(
    data: dict, *, channel: str, by=None, request=None, send_receipt=True, account=None, person=None
) -> JoinOutcome:
    """`data` és el `cleaned_data` del formulari. `by`: el compte de l'alta presencial, o None
    al formulari web (visitant sense identificar). L'alta presencial exigeix P2 també aquí, no
    només a la vista (T-M01-37): sense permís, «no trobat». `person`: qui ja hi és i es fa soci
    (ENC-138); la vista ja ha comprovat que `by` en pot obrir la fitxa."""
    if channel != MemberRequest.Channel.WEB and not has_perm(by, IN_PERSON_PERMISSION):
        raise Http404
    if data.get(clients.FIELD):  # P-1076 A (decisió 130): el «no» també val per al butlletí
        data = {**data, "accept_newsletter": False}
    # 079 (A-10): una data de naixement futura es rebutja també al servei, abans de res.
    check_birth_date(data["birth_date"], data.get("on"))
    fields = {
        "first_name": data["first_name"],
        "last_name": data["last_name"],
        "id_document_type": data["id_document_type"],
        "id_document_number": data["id_document_number"],
        "contact_email": data.get("contact_email", ""),
        "phone": data.get("phone", ""),
        "address": data.get("address", ""),
    }
    birth_date = data["birth_date"]
    age = fee_rules.age_today(birth_date, data.get("on"))  # el mateix dia que el formulari
    minor = fee_rules.is_minor(age)
    guardian = {name: data.get(name, "") if minor else "" for name in GUARDIAN_DATA}
    guardian["guardian_email"] = normalize_email(guardian["guardian_email"])
    guardian["guardian_phone"] = normalize_phone(guardian["guardian_phone"])
    # El formulari ja ho valida; el servei ho torna a comprovar (RN-M01-62, RN-M01-64; Q-011).
    if not minor and not data.get("id_document_number"):
        raise ValidationError("Alta d'un adult sense document d'identitat.")
    if not minor and not (data.get("contact_email") and data.get("phone")):
        raise ValidationError("Alta d'un adult sense correu o telèfon.")
    if minor and not (all(guardian.values()) and data.get("guardian_authorization")):
        raise ValidationError("Alta d'un menor sense les dades o l'autorització del representant.")
    if not fee_rules.may_choose(data["membership_type"], age):
        raise ValidationError("Tipus de soci no permès per l'edat.")
    web = channel == MemberRequest.Channel.WEB
    passport = Person.DocumentType.PASSPORT
    if web and passport in (fields["id_document_type"], guardian["guardian_id_document_type"]):
        raise ValidationError("El passaport només s'admet a l'alta presencial (Q-017).")
    origin = Person.Origin.WEB if web else Person.Origin.IN_PERSON
    for_self = account is not None and data.get("for_whom") == "self"
    if for_self:
        # T-M01-53 (108, C.1): l'alta «per a mi» va a la persona del compte personal.
        if age < fee_rules.FULL_TYPE_MIN_AGE:
            raise ValidationError("Alta «per a mi» d'un menor de 14 anys (Q-012).")
        person, created = account.person, False
        warning = _complete(person, fields, account, request)
        if data.get("accept_newsletter") is True:
            _subscribe(account, request)
    elif person is not None:
        person = _check_existing(person, fields)
        created, warning = False, []
        if pending(person):  # no s'omple cap dada ni surt cap altre rebut
            send_receipt = False
        else:
            # Els mateixos avisos que l'alta presencial de sempre, sense la mateixa persona.
            check = persons.find_duplicates(**{n: fields[n] for n in persons.DUPLICATE_FIELDS})
            others = _warnings(check, person, fields["contact_email"])
            warning = _complete(person, fields, by, request)
            warning += [found for found in others if found["person_id"] != person.pk]
    else:
        person, created, check = create_or_get(origin=origin, **fields)
        warning = _warnings(check, person, fields["contact_email"])
    if data.get(clients.FIELD):
        # T-M07-36d (108, C.3; P-693): el «no» es desa sempre, també amb l'interruptor apagat i
        # si ja hi ha una alta pendent: els correus escrits (el rebut d'un menor va al
        # representant) i, «per a mi», tots els de la persona del compte.
        for email in {fields["contact_email"], receipt_address(data)}:
            clients.object_to(email, notify=web)  # P-1230 B: a l'alta presencial, no
        if for_self:
            clients.object_to_person(person, request=request)
    # D'un en un per persona: dues sol·licituds alhora no en creen dues de pendents.
    Person.objects.select_for_update().filter(pk=person.pk).first()
    already = pending(person)

    # Q-042 (072): si la persona ja existia, el contacte escrit no la modifica; es desa a la
    # sol·licitud si és diferent, i la secretaria decideix en aprovar.
    new_contact = {}
    if not created:
        email, phone = normalize_email(fields["contact_email"]), normalize_phone(fields["phone"])
        if email and email != person.contact_email:
            new_contact["new_contact_email"] = email
        if phone and phone != person.phone:
            new_contact["new_contact_phone"] = phone
    join_request = None
    if not already:
        join_request = MemberRequest.objects.create(
            kind=MemberRequest.Kind.JOIN,
            person=person,
            requested_type=data["membership_type"],
            channel=channel,
            duplicate_warning=warning,
            birth_date=birth_date,
            **new_contact,
            **guardian,
        )
        # Qui accepta: la persona adulta o, per a un menor, el representant (RN-M01-63).
        accepted_by = (
            JoinAcceptance.AcceptedBy.GUARDIAN if minor else JoinAcceptance.AcceptedBy.APPLICANT
        )
        kinds = (*GENERAL_TEXTS, GUARDIAN_TEXT) if minor else GENERAL_TEXTS
        # Opcionals: només les caselles marcades (mai per defecte). Un menor de 14 anys, pel
        # representant (Q-044, opció A); de 14 a 17, el mateix menor (RN-M01-78;
        # Q-016, 085 A-5 i 115).
        optional_by = (
            JoinAcceptance.AcceptedBy.GUARDIAN
            if age < fee_rules.FULL_TYPE_MIN_AGE
            else JoinAcceptance.AcceptedBy.APPLICANT
        )
        accepted = [(kind, accepted_by) for kind in kinds] + [
            (kind, optional_by)
            for kind in OPTIONAL_TEXTS
            # Revisió F: a «per a mi» el butlletí ja és consentiment de la 00 (`_subscribe`).
            if data.get(f"accept_{kind}") is True and not (for_self and kind == "newsletter")
        ]
        for kind, who in accepted:
            text = consents.current_text(kind)
            if text is None:
                raise ValidationError(f"No hi ha cap text vigent de «{kind}».")
            JoinAcceptance.objects.create(
                request=join_request,
                legal_text=text,
                accepted_by=who,
                channel=channel,
                recorded_by=None if web else by,
            )
        audit.record(
            audit.Action.JOIN_REQUEST_CREATED,
            actor=by,
            target=join_request,
            details={
                "channel": channel,
                "person_created": created,
                "duplicate_warning": bool(warning),
            },
            request=request,
        )
    to = receipt_address(data)
    if send_receipt and to:
        # A l'adreça escrita i sense cap dada de la persona: el mateix text tant si el document
        # ja existia com si no (CA-M01-02). Si no és «per a mi», amb l'avís de l'RGPD, art. 14
        # (T-DX-265; P-944, B): les dades les pot haver donat una altra persona.
        mail.queue_email(RECEIPT_TEMPLATE, to=to, third_party=not for_self)
    return JoinOutcome(join_request, created, bool(warning))
