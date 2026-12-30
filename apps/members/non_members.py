"""Qui no és soci (RN-M01-109; decisió 134, ENC-138): qui surt al llistat i què en veu cada compte.

- P24 obre la fitxa. El telèfon i l'adreça demanen P25; el document i els consentiments, C2, i la
  data de naixement, C1.
- Sense P24, qui té P25 només obre la de qui té una inscripció viva a una activitat de la qual és
  responsable, i només en veu el nom, el correu, el contacte i aquestes inscripcions. Qualsevol
  altra persona és «no trobat», com si no existís.
"""

from dataclasses import dataclass

from django.db import transaction
from django.db.models import Q
from django.http import Http404

from apps.accounts.models import Account
from apps.core import search
from apps.core.listing import full_name, matches
from apps.core.models import Person
from apps.core.normalization import normalize_document
from apps.core.permission_catalog import SCOPE_ALL
from apps.core.permissions import effective_permissions, has_perm, scope_for

from . import member_edit, roster
from .permissions import M2, P24, P25

CONTACT_FIELDS = ("phone", "landline", "address", "postal_code", "city", "province")  # P25


@dataclass(frozen=True)
class Visibility:
    full: bool  # P24: tot, menys el que té permís propi
    contact: bool  # P25: telèfon i adreça
    identity: bool  # C2: document i consentiments
    birth_date: bool  # C1


def people():
    """Ni qui té fitxa de soci, ni la persona tècnica d'un compte d'emergència, ni qui té un compte
    d'administrador (P-1118)."""
    return (
        Person.objects.filter(member__isnull=True)
        .exclude(origin=Person.Origin.TECHNICAL)
        .exclude(accounts__kind=Account.Kind.ADMIN)
    )


def matching(people, text, *, contact=False, identity=False):
    """La cerca, pel nom i el correu; a la global (RN-M01-110), també pel telèfon, amb P25, i pel
    document, amb C2. Una persona anonimitzada no la troba."""
    found = matches(text, "full_name", "contact_email")
    if contact:
        found |= search.has_phone("", text)
    if identity and (document := normalize_document(text)):
        found |= Q(id_document_number=document)
    return people.alias(full_name=full_name("")).filter(found, status=Person.Status.ACTIVE)


def own_enrolments(viewer, person):
    """Les inscripcions vives de la persona a les activitats que porta `viewer`."""
    from apps.activities.models import Enrolment  # el 02 importa el 01

    rows = Enrolment.objects.filter(person=person, activity__responsible=viewer.person)
    return rows.exclude(status__in=Enrolment.ENDED)


def visibility_for(viewer, person, perms) -> Visibility | None:
    """El que `viewer` veu de la fitxa de `person`, o `None` si no la pot obrir."""
    full = has_perm(viewer, P24, permissions=perms)
    contact = scope_for(viewer, P25, permissions=perms)
    if contact and (contact != SCOPE_ALL or not full):
        contact = own_enrolments(viewer, person).exists()
    if not full and not contact:
        return None
    return Visibility(
        full=full,
        contact=bool(contact),
        identity=full and has_perm(viewer, roster.IDENTITY, permissions=perms),
        birth_date=full and has_perm(viewer, roster.BIRTH_DATE, permissions=perms),
    )


def editable_fields(viewer, vis, perms) -> tuple[str, ...]:
    """M2 amb edició i P24: el nom i el correu i, amb el permís que els deixa veure, la resta."""
    if not (vis.full and has_perm(viewer, M2, write=True, permissions=perms)):
        return ()
    return (
        *member_edit.NAME_FIELDS,
        "contact_email",
        *(CONTACT_FIELDS if vis.contact else ()),
        *(("id_document_type", "id_document_number") if vis.identity else ()),
        *(member_edit.BIRTH_DATE_FIELDS if vis.birth_date else ()),
    )


def edit(person, *, by, fields, request=None) -> list[str]:
    """Torna els camps que han canviat. Sense el permís d'algun camp, o si la persona ja té fitxa de
    soci, «no trobat». Ningú no hi edita les seves: qui té compte d'administrador no té fitxa."""
    perms = effective_permissions(by)
    vis = visibility_for(by, person, perms)
    allowed = editable_fields(by, vis, perms) if vis else ()
    if not allowed or set(fields) - set(allowed) or not people().filter(pk=person.pk).exists():
        raise Http404
    with transaction.atomic():
        changed = member_edit.save_person(person, by=by, fields=fields, request=request)
        # Si l'alta s'ha aprovat mentrestant, el canvi es desfà: ja és la fitxa d'un soci (P5).
        if not people().filter(pk=person.pk).exists():
            raise Http404
    return changed


def join_initial(person, vis) -> dict:
    """«Fes-lo soci»: el que la fitxa ja sap, i qui fa l'alta pot veure, per omplir el formulari."""
    names = [*member_edit.NAME_FIELDS, "contact_email"]
    names += ["phone", "address"] if vis.contact else []
    names += member_edit.BIRTH_DATE_FIELDS if vis.birth_date else []
    known = {name: getattr(person, name) for name in names}
    if vis.identity:
        passport = person.id_document_type == Person.DocumentType.PASSPORT
        known["id_document"] = person.id_document_number
        known["id_document_kind"] = person.id_document_type if passport else ""
    return known


def has_file(request, person) -> bool:
    """Si la persona, que no és sòcia, té fitxa: per no enllaçar-ne cap que respondria «no trobat».
    Els comptes d'administrador es llegeixen una vegada per petició, i no una per fila."""
    if person.status != Person.Status.ACTIVE or person.origin == Person.Origin.TECHNICAL:
        return False
    if not hasattr(request, "_admin_people"):
        admins = Account.objects.filter(kind=Account.Kind.ADMIN)
        request._admin_people = set(admins.values_list("person_id", flat=True))
    return person.pk not in request._admin_people
