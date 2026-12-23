"""Compte personal ràpid (T-M01-53; decisió 108, D.1 i D.4; spec 00, «Compte personal»).

- Una sola pantalla: nom, cognoms, correu, contrasenya, la casella del butlletí (no marcada) i
  l'acceptació de la política de privacitat. Res més: les dades de soci es demanen a «Fer-se
  soci» (o a l'activitat), quan calen.
- Crea la persona i el compte personal **pendent** fins que es confirma el correu (RN-18); el
  compte no obté sessió abans. La privacitat i, si es marca, el butlletí queden com a
  consentiments de la 00 amb la versió exacta mostrada (`text_versions`). Amb la casella marcada,
  el 07 la subscriu en confirmar el correu (T-M07-32, senyal `email_verified`; darrere de
  `website.newsletter_enabled`).
- La resposta és la mateixa en tots els casos (no revela si el correu té compte), i fa la mateixa
  feina de càlcul (la contrasenya sempre es resumeix):
  - adreça amb un compte actiu: un avís sense enllaç que deixi entrar;
  - adreça amb un compte pendent: l'enllaç de verificació de nou, que des d'un altre navegador
    obliga a triar una contrasenya nova (revisió A: ningú no ocupa l'adreça d'una altra persona);
  - una persona activa amb aquest correu i sense compte personal (un soci importat, un
    convidat): cap persona nova; rep la invitació per crear el compte (revisió C).
- La verificació d'un compte creat aquí només l'activa amb la contrasenya de l'alta si es fa des
  del mateix navegador; si no, cal triar-ne una de nova (`email_links.confirm_email`).
- Els comptes pendents d'aquesta pantalla que no es confirmen en el termini de la verificació
  s'anonimitzen amb la persona (`purge_expired`, cada dia) i l'adreça queda lliure.
- Límits per origen i per destinatari amb el mecanisme del «Fer-se soci» (comptadors propis).
"""

import logging

from django.contrib.auth.hashers import make_password
from django.db import transaction
from django.utils import timezone

from apps.core import audit, consents, mail
from apps.core import privacy as core_privacy
from apps.core.models import AuditEntry, Consent, OutgoingEmail, Person
from apps.core.normalization import normalize_email
from apps.core.persons import anonymous_ref_for
from apps.website import clients

from . import email_links, invitations, limits, tokens
from . import privacy as accounts_privacy
from .models import Account
from .security import client_ip

logger = logging.getLogger("cris.security")
CREATED = "accounts.signup.created"
LIMITED = "accounts.signup.limited"
RECLAIMED = "accounts.signup.reclaimed"
EXISTING_TEMPLATE = "compte-existent"
TEXT_KINDS = ("privacy", "newsletter")  # el butlletí, només si n'hi ha un text vigent
# Compte creat en aquest navegador: la seva verificació no demana contrasenya nova (revisió A).
SESSION_KEY = "signup_account"


def current_texts() -> dict | None:
    """Versió vigent de la privacitat (obligatòria) i del butlletí (opcional). Sense privacitat
    publicada, no es pot crear cap compte."""
    texts = {kind: consents.current_text(kind) for kind in TEXT_KINDS}
    if texts["privacy"] is None:
        return None
    return {kind: text for kind, text in texts.items() if text}


def created_here(account) -> bool:
    return AuditEntry.objects.filter(
        action=CREATED, target_type="accounts.account", target_id=str(account.pk)
    ).exists()


def _person_without_account(email: str):
    """Una sola persona activa amb aquest correu i sense compte personal, o None."""
    people = [
        person
        for person in Person.objects.filter(
            status=Person.Status.ACTIVE, contact_email__iexact=email
        )
        if not invitations.has_personal_account(person)
    ]
    return people[0] if len(people) == 1 else None


def create_account(request, data: dict, texts: dict) -> bool:
    """`data` és el `cleaned_data` de `SignupForm`. Torna False si l'origen està limitat (no es
    desa res); True en tots els altres casos, amb compte nou o sense."""
    email = normalize_email(data["email"])
    with transaction.atomic():
        accepted = limits.start_join(client_ip(request), limits.SIGNUP)
        if accepted is None:
            audit.record(LIMITED, actor=audit.ANONYMOUS, request=request)
            return False
        if data.get(clients.FIELD):
            # T-M07-36e (108, C.3; P-693): el «no» es desa sempre, també si l'adreça ja té compte
            # (com a «Fer-se soci»): no revela res. Si rebia el butlletí, el deixa de rebre.
            clients.object_to(email, notify=True)
        # Bloqueja l'adreça: dues altes alhora amb el mateix correu no en creen dues.
        allowed = limits.join_receipt_allowed(accepted, email)
        existing = Account.objects.select_for_update().filter(login=email).first()
        known = _person_without_account(email) if existing is None else None
        if existing is not None or known is not None:
            make_password(data["password"])  # revisió B: la mateixa feina que crear el compte
            if not allowed:
                return True
            if known is not None:
                invitations.send(known, request=request)
            elif existing.status == Account.Status.PENDING:
                email_links.send_verification(existing)
            else:
                mail.queue_email(EXISTING_TEMPLATE, to=email)
            return True
        person = Person.objects.create(
            origin=Person.Origin.WEB,
            first_name=data["first_name"],
            last_name=data["last_name"],
            contact_email=email,
        )
        account = Account.objects.create_personal(person, email, data["password"])
        # P-1076 A (decisió 130): el «no» de la mateixa pantalla també val per al butlletí.
        newsletter = data.get("accept_newsletter") and not data.get(clients.FIELD)
        wanted = ["privacy"] + (["newsletter"] if newsletter else [])
        for kind in wanted:
            consents.grant_accepted(
                person, texts[kind], channel=Consent.Channel.WEB, by=account, request=request
            )
        audit.record(
            CREATED,
            actor=account,
            target=account,
            details={"newsletter": "newsletter" in wanted},
            request=request,
        )
        request.session[SESSION_KEY] = account.pk
        if allowed:
            email_links.send_verification(account)
    return True


def reclaim(account, data: dict, texts: dict, *, request=None) -> None:
    """Revisió T-M01-53c (4): la confirmació des d'un altre navegador. Dins de la transacció de qui
    crida, amb el compte bloquejat i encara pendent, abans d'activar-lo: es retiren els
    consentiments de l'alta (els va donar qui la va fer), es donen els de qui confirma i el nom
    passa a ser el seu. Així el butlletí només se subscriu si ell ho ha marcat."""
    person = account.person
    for kind in TEXT_KINDS:
        consents.withdraw(person, kind, channel=Consent.Channel.WEB, by=account, request=request)
    wanted = ["privacy"] + (["newsletter"] if data.get("accept_newsletter") else [])
    for kind in wanted:
        consents.grant_accepted(
            person, texts[kind], channel=Consent.Channel.WEB, by=account, request=request
        )
    person.first_name, person.last_name = data["first_name"], data["last_name"]
    person.save(update_fields=["first_name", "last_name", "updated_at"])
    audit.record(
        RECLAIMED,
        actor=account,
        target=account,
        details={"newsletter": "newsletter" in wanted},
        request=request,
    )


# Revisió T-M01-53c (1): el que pot tenir una persona creada només per aquesta pantalla. Qualsevol
# altra fila que hi apunti (soci, sol·licitud, càrrec, enllaç de convidat, fitxer...) la salta.
_SIGNUP_RELATIONS = {"accounts.account", "core.consent", "core.outgoingemail", "core.auditentry"}
_SIGNUP_EMPTY_FIELDS = ("phone", "address", "landline", "postal_code", "city", "province",
                        "id_document_type", "id_document_number", "birth_date")  # fmt: skip
VERIFY_TEMPLATE = "verificacio-correu"


def _only_from_signup(person) -> bool:
    """La persona només té el que va crear «Crea el compte»: nom, correu, un compte i els
    consentiments de la pantalla. Cap mòdul no en descriu res ni en bloqueja l'esborrat (també
    les files del 07 lligades al seu correu, que poden ser d'una altra persona)."""
    if any(getattr(person, name) for name in _SIGNUP_EMPTY_FIELDS):
        return False
    if person.accounts.count() != 1:
        return False
    if Consent.objects.filter(person=person).exclude(legal_text__kind__in=TEXT_KINDS).exists():
        return False
    for relation in person._meta.related_objects:
        if relation.related_model._meta.label_lower in _SIGNUP_RELATIONS:
            continue
        if relation.related_model._base_manager.filter(**{relation.field.name: person}).exists():
            return False
    return not core_privacy.describe(person) and not core_privacy.blockers(person)


def _last_link_at(account):
    """L'últim enllaç de verificació enviat (revisió T-M01-53c, 2), o l'alta."""
    last = (
        OutgoingEmail.objects.filter(person=account.person, template=VERIFY_TEMPLATE)
        .order_by("-created_at")
        .values_list("created_at", flat=True)
        .first()
    )
    return max(filter(None, [last, account.created_at]))


@transaction.atomic
def _purge_one(pk: int, limit) -> bool:
    # Revisió T-M01-53c (3): bloquejat i encara pendent; una confirmació alhora espera o guanya.
    account = (
        Account.objects.select_for_update()
        .filter(pk=pk, kind=Account.Kind.PERSONAL, status=Account.Status.PENDING)
        .first()
    )
    if account is None or _last_link_at(account) >= limit:
        return False
    person = Person.objects.select_for_update().get(pk=account.person_id)
    if person.status != Person.Status.ACTIVE or not _only_from_signup(person):
        logger.info("signup_purge_skipped account=%s", account.pk)
        return False
    # Revisió T-M01-53c (1): cap mòdul (`anonymise_person` no): només la persona i el compte
    # d'aquesta pantalla, i els correus lligats a la persona (els seus enllaços de verificació).
    before = audit.last_entry_id()
    person.status = Person.Status.ANONYMISED
    person.anonymous_ref = anonymous_ref_for(person)
    person.first_name, person.last_name, person.contact_email = person.anonymous_ref, "", ""
    person.save()
    ids = accounts_privacy.anonymise(person, by=None)
    mail.anonymise_recipient(person, ())
    audit.substitute_identity(
        person, {"core.person": [person.pk], "accounts.account": ids}, up_to=before
    )
    return True


def purge_expired(now=None) -> int:
    """Cada dia: els comptes pendents creats aquí sense cap enllaç de verificació vigent (el
    termini compta des de l'últim enviat) s'anonimitzen amb la persona i l'adreça queda lliure.
    Els consentiments, que només s'afegeixen, queden lligats a la persona anonimitzada. Si la
    persona té res més, no es toca i queda al registre de l'aplicació."""
    limit = (now or timezone.now()) - tokens.VERIFY_EMAIL.max_age
    ids = AuditEntry.objects.filter(action=CREATED).values_list("target_id", flat=True)
    candidates = Account.objects.filter(
        kind=Account.Kind.PERSONAL,
        status=Account.Status.PENDING,
        created_at__lt=limit,
        pk__in=[int(pk) for pk in ids if pk.isdigit()],
    ).values_list("pk", flat=True)
    return sum(_purge_one(pk, limit) for pk in list(candidates))
