"""Editar les dades d'un soci (P5) i corregir la data d'alta (P6) des de la fitxa (T-M01-15b;
HU-M01-07, RN-M01-22, RN-RP-21, S-M01-22).

- Permís al servidor, també aquí i no només a la vista: P5 o P6, i P4 (RN-RP-21). Sense
  permís, «no trobat».
- Per camp: només s'editen els camps que el compte pot veure a la fitxa (`roster.Visibility`):
  el nom amb P4; el correu i el telèfon amb P4 sencer; el document i l'adreça, també amb C2.
  La data d'alta (P6) demana P4 sencer, perquè «dades mínimes» no la veu.
- Conflicte d'interès (S-M01-22, regla protegida): ningú no edita el seu propi soci des de
  l'administració; l'intent queda registrat (`services.ensure_not_own_member`).
- Les dades de la persona les escriu el servei de la 00 (`persons.update`), amb una entrada per
  camp al registre d'activitat amb el valor anterior. La data d'alta deixa una fila a
  `MemberJoinDateChange` (historial visible a la fitxa) i el registre d'activitat (RN-M01-22).

Decisió 079 (RN-M01-90, CA-M01-99 a 101):
- El **número de soci no es corregeix des de l'app** (A-22): no és cap camp editable, i un camp
  afegit a mà a la petició és «no trobat».
- Corregir la **data d'alta** demana un **motiu obligatori** (A-23), que queda al registre
  d'activitat amb el valor anterior. L'historial de correccions no porta text lliure.
- El **document d'un menor** es pot buidar (A-08) si la data de naixement de la persona diu que
  és menor d'edat, amb P5 i C2 (el permís que ja demana editar el document) i amb el valor
  anterior al registre. El d'un major o el d'algú sense data de naixement, no.

**Retirar el consentiment d'imatges** (ENC-043, MAN-52): amb P5 i C2, per a qualsevol persona que
ho demana al club; la política de privacitat diu que ho pot fer per escrit, i un menor de 14 anys no
té compte. Motiu obligatori. Donar-lo, no.

Fora d'abast: la data de naixement (T-M01-35), el tipus i l'estat (serveis de la T-M01-12 i la
T-M01-17). Mai l'IBAN ni cap dada de salut.
"""

import datetime

from django import forms
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.core import audit, consents, erasure, persons
from apps.core.models import Consent, Person
from apps.core.normalization import normalize_document
from apps.core.permission_catalog import SCOPE_ALL
from apps.core.permissions import effective_permissions, has_perm

from . import roster
from .forms import DOCUMENT_INVALID, clean_phone_value, parse_document
from .models import Member, MemberJoinDateChange
from .services import _check_account_active, ensure_not_own_member

EDIT = "members.edit"  # P5
EDIT_JOIN_DATE = "members.edit_join_date"  # P6
JOIN_DATE_CORRECTED = "members.join_date_corrected"
OWN_MEMBER = _("És el teu soci: no pots editar-ne les dades des de l'administració.")
OWN_IMAGES = _("És el teu soci: retira el consentiment des del teu perfil.")
REASON_MAX = 500

NAME_FIELDS = ("first_name", "last_name")
CONTACT_FIELDS = ("contact_email", "phone", "landline")
# L'adreça desglossada (072, P-58) va amb l'adreça: només amb C2.
BIRTH_DATE_FIELDS = ("birth_date",)
IDENTITY_FIELDS = (
    "id_document_type",
    "id_document_number",
    "address",
    "postal_code",
    "city",
    "province",
)


def editable_fields(user, perms=None) -> tuple[str, ...]:
    """Camps de la persona que el compte pot editar; buit si no té P5 i P4."""
    perms = effective_permissions(user) if perms is None else perms
    if not (has_perm(user, EDIT, permissions=perms) and roster.LIST in perms):
        return ()
    vis = roster.visibility_for(user, perms)
    return (
        NAME_FIELDS
        + (CONTACT_FIELDS if vis.full else ())
        + (IDENTITY_FIELDS if vis.identity else ())
        # T-M01-35 (RN-M01-55): la data de naixement, només amb C1 (protegit, RN-M01-48).
        + (BIRTH_DATE_FIELDS if vis.birth_date else ())
    )


def can_correct_join_date(user, perms=None) -> bool:
    perms = effective_permissions(user) if perms is None else perms
    return has_perm(user, EDIT_JOIN_DATE, permissions=perms) and perms.get(roster.LIST) == SCOPE_ALL


def can_withdraw_images(user, perms=None) -> bool:
    """ENC-043: P5 amb edició i C2 («consentiments d'altres»), que demana P4 sencer."""
    perms = effective_permissions(user) if perms is None else perms
    return (
        has_perm(user, EDIT, write=True, permissions=perms)
        and roster.visibility_for(user, perms).identity
    )


def withdraw_image_consent(member, *, by, reason, request=None) -> Consent | None:
    """La secretaria retira el consentiment d'imatges d'un soci que ho demana. El canal és
    «presencial» també si ho demana per escrit: el motiu ho diu. Torna None si no en tenia cap.
    Les fotos amb menors on consta es retiren soles (`activities.environment_photos`)."""
    _check_account_active(by)
    if not can_withdraw_images(by):
        raise Http404
    ensure_not_own_member(member, by, request=request, message=OWN_IMAGES)
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError(_("Cal el motiu."))
    if len(reason) > REASON_MAX:
        raise ValidationError(
            _("El motiu pot tenir com a màxim %(max)d caràcters.") % {"max": REASON_MAX}
        )
    with transaction.atomic():
        _check_account_active(by, lock=True)
        person = Person.objects.select_for_update().get(pk=member.person_id)
        if person.status != Person.Status.ACTIVE:
            raise ValidationError(persons.ANONYMISED_NOT_EDITABLE)
        under_14 = erasure.is_under_14(person)
        return consents.withdraw_images(
            person,
            channel=Consent.Channel.IN_PERSON,
            by=by,
            given_by=Consent.GivenBy.GUARDIAN if under_14 else Consent.GivenBy.PERSON,
            reason=reason,
            request=request,
        )


def authorize(member, by, permission, *, request=None) -> None:
    """Compte actiu, permís (Http404) i conflicte d'interès (registrat). Abans de cap
    transacció, com diu el contracte d'`ensure_not_own_member`."""
    _check_account_active(by)
    allowed = editable_fields(by) if permission == EDIT else can_correct_join_date(by)
    if not allowed:
        raise Http404
    ensure_not_own_member(member, by, request=request, message=OWN_MEMBER)


def edit_member_data(member, *, by, fields, request=None) -> list[str]:
    """P5. `fields` són camps de la persona; un camp que el compte no pot editar és «no trobat»,
    encara que la petició l'hagi afegit. Torna els camps que han canviat."""
    authorize(member, by, EDIT, request=request)
    if set(fields) - set(editable_fields(by)):
        raise Http404
    return save_person(member.person, by=by, fields=fields, request=request)


def save_person(person, *, by, fields, request=None) -> list[str]:
    """Desa les dades d'una persona, també la de qui no és soci (`non_members.edit`), amb el valor
    anterior al registre. Qui crida ja ha comprovat el permís i els camps."""
    with transaction.atomic():
        _check_account_active(by, lock=True)
        if (
            person.id_document_number
            and fields.get("id_document_number") == ""
            and not may_clear_document(person)
        ):
            raise ValidationError(DOCUMENT_REQUIRED)
        fields = dict(fields)
        changed = []
        if "birth_date" in fields:
            # RN-M01-55: es completa o es corregeix; no es treu. El registre no guarda la data.
            new_date = fields.pop("birth_date")
            if new_date is None and person.birth_date is not None:
                raise ValidationError(BIRTH_DATE_REQUIRED)
            if new_date is not None and persons.set_birth_date(
                person, new_date, by=by, request=request, source="member_edit"
            ):
                changed.append("birth_date")
        return changed + persons.update(person, by=by, request=request, **fields)


BIRTH_DATE_REQUIRED = _("La data de naixement no es pot treure, només corregir.")


DOCUMENT_REQUIRED = _(
    "El document només es pot treure a una persona menor d'edat. Si cal, corregeix-lo."
)


def may_clear_document(person) -> bool:
    """079 (A-08, RN-M01-90): el document és opcional només per als menors (RN-M01-70). Sense
    data de naixement no se sap si ho és, i no es pot buidar."""
    return persons.age_band(person) == persons.AgeBand.MINOR


def correct_join_date(member, *, by, joined_on, approximate, reason, request=None) -> bool:
    """P6 (RN-M01-22). Historial i registre amb el valor anterior; el motiu és obligatori i queda
    al registre d'activitat (079, A-23). Torna si ha canviat res."""
    authorize(member, by, EDIT_JOIN_DATE, request=request)
    reason = (reason or "").strip()
    if not reason:
        raise ValidationError(_("Cal el motiu de la correcció."))
    if not isinstance(joined_on, datetime.date) or isinstance(joined_on, datetime.datetime):
        raise ValidationError(_("Cal la data d'alta."))
    if joined_on > timezone.localdate():
        raise ValidationError(_("La data d'alta no pot ser posterior a avui."))
    with transaction.atomic():
        _check_account_active(by, lock=True)
        locked = Member.objects.select_for_update().get(pk=member.pk)
        # Ja ho garanteix la baixa (T-M01-12): una baixa no és anterior a la data d'alta.
        if locked.left_on and joined_on > locked.left_on:
            raise ValidationError(_("La data d'alta no pot ser posterior a la data de baixa."))
        old = (locked.joined_on, locked.joined_on_is_approximate)
        if old == (joined_on, approximate):
            return False
        MemberJoinDateChange.objects.create(
            member=locked,
            from_joined_on=old[0],
            from_is_approximate=old[1],
            to_joined_on=joined_on,
            to_is_approximate=approximate,
            actor_account=by,  # `authorize` ja exigeix un compte amb P6
        )
        audit.record_changes(
            JOIN_DATE_CORRECTED,
            actor=by,
            target=locked,
            changes={
                "joined_on": (old[0], joined_on),
                "joined_on_is_approximate": (old[1], approximate),
            },
            reason=reason,
            request=request,
        )
        locked.joined_on, locked.joined_on_is_approximate = joined_on, approximate
        locked.save(update_fields=["joined_on", "joined_on_is_approximate", "updated_at"])
    member.refresh_from_db()
    return True


# --- Formularis ----------------------------------------------------------------------------


class MemberDataForm(forms.Form):
    """Només porta els camps de `editable_fields`: la resta de la petició s'ignora."""

    first_name = forms.CharField(label=_("Nom"), max_length=100)
    last_name = forms.CharField(label=_("Cognoms"), max_length=150)
    contact_email = forms.EmailField(label=_("Correu electrònic"), max_length=254)
    phone = forms.CharField(label=_("Telèfon"), max_length=30)
    id_document = forms.CharField(
        label=_("Document d'identitat"),
        max_length=30,
        required=False,
        help_text=_(
            "Un document nou ha de ser un DNI o un NIE vàlid, amb la lletra. Només es pot deixar "
            "buit per a una persona menor d'edat."
        ),
    )
    address = forms.CharField(label=_("Adreça (opcional)"), max_length=255, required=False)
    landline = forms.CharField(label=_("Telèfon fix (opcional)"), max_length=30, required=False)
    postal_code = forms.CharField(label=_("Codi postal (opcional)"), max_length=10, required=False)
    city = forms.CharField(label=_("Població (opcional)"), max_length=100, required=False)
    province = forms.CharField(label=_("Província (opcional)"), max_length=100, required=False)
    # T-M01-35: només amb C1. Una data futura es rebutja (079, A-10).
    birth_date = forms.DateField(
        label=_("Data de naixement"),
        required=False,
        input_formats=["%Y-%m-%d", "%d/%m/%Y"],
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        error_messages={"invalid": _("Escriu una data vàlida, per exemple 12/03/1987.")},
    )

    def __init__(self, data=None, *, person, fields, may_lack=()):
        """`may_lack`: els camps que la persona pot no tenir; si ja en té, no es buiden."""
        self.person = person
        initial = {name: getattr(person, name) for name in fields}
        initial["id_document"] = person.id_document_number
        super().__init__(data, initial=initial)
        keep = {"id_document" if name.startswith("id_document") else name for name in fields}
        for name in list(self.fields):
            if name not in keep:
                del self.fields[name]
        for name in may_lack:
            if name in self.fields and not getattr(person, name):
                field = self.fields[name]
                field.required = False
                field.label = _("%(label)s (opcional)") % {"label": field.label}
        for field in self.fields.values():
            field.widget.attrs["autocomplete"] = "off"  # no les dades de qui edita
        if "id_document" in self.fields:
            self.fields["id_document"].widget.attrs["spellcheck"] = "false"

    def clean_phone(self):
        value = self.cleaned_data["phone"]  # buit, només el de qui no és soci i encara no en té
        return clean_phone_value(value) if value else ""

    def clean_id_document(self):
        """El document actual es pot deixar tal com és (també un passaport). Un de nou ha de ser
        un DNI o un NIE vàlid, com a l'alta. Només es pot buidar el d'una persona menor d'edat
        segons la seva data de naixement (079, A-08; RN-M01-70); el servei ho torna a comprovar."""
        raw = self.cleaned_data["id_document"].strip()
        current = (self.person.id_document_type, self.person.id_document_number)
        if normalize_document(raw) == current[1]:
            return current
        if not raw:
            if may_clear_document(self.person):
                return ("", "")
            raise ValidationError(DOCUMENT_REQUIRED)
        parsed = parse_document(raw)
        if parsed is None:
            raise ValidationError(DOCUMENT_INVALID)
        return parsed

    def clean_birth_date(self):
        value = self.cleaned_data["birth_date"]
        if value is None and self.person.birth_date is not None:
            raise ValidationError(BIRTH_DATE_REQUIRED)
        if value is not None:
            persons.check_birth_date(value)
        return value

    def person_fields(self) -> dict:
        data = dict(self.cleaned_data)
        if "id_document" in data:
            data["id_document_type"], data["id_document_number"] = data.pop("id_document")
        return data


class JoinDateForm(forms.Form):
    joined_on = forms.DateField(
        label=_("Data d'alta"),
        input_formats=["%Y-%m-%d", "%d/%m/%Y"],
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        error_messages={"invalid": _("Escriu una data vàlida, per exemple 12/03/1987.")},
    )
    approximate = forms.BooleanField(
        label=_("La data és aproximada"),
        required=False,
        help_text=_("Marca-ho si no és segura (per exemple, recuperada d'un carnet antic)."),
    )
    reason = forms.CharField(
        label=_("Motiu de la correcció"),
        max_length=REASON_MAX,
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text=_("Queda al registre d'activitat. No hi escriguis dades d'altres persones."),
    )

    def __init__(self, data=None, *, member):
        super().__init__(
            data,
            initial={"joined_on": member.joined_on, "approximate": member.joined_on_is_approximate},
        )
        self.fields["joined_on"].widget.attrs["max"] = timezone.localdate().isoformat()
