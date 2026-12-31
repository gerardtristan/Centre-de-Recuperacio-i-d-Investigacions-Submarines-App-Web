"""Formularis de l'administració del 02 (T-M02-06). Només recullen les dades (imports en euros,
desats en cèntims); els serveis tornen a comprovar totes les regles. Els desplegables només
ofereixen el que es pot triar, mai tot el cens."""

import re

from django import forms
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.utils import timezone
from django.utils.dates import WEEKDAYS
from django.utils.translation import gettext_lazy as _

from apps.core import business_settings, dates, money, persons
from apps.core.club_calendar import check_year
from apps.core.models import Department, Person
from apps.core.money import EuroField
from apps.core.permissions import accounts_with_perm
from apps.website import clients

from . import (
    catalogue,
    custom_fields,
    extensions,
    guardians,
    guests,
    permissions,
    series,
    sessions,
    traits,
)
from .models import (
    Activity,
    CertificationAgency,
    CertificationLevel,
    CustomField,
    EnvironmentalProject,
    EnvironmentalSubtype,
    OutingType,
    Place,
    RequirementsMode,
    Session,
    SpecialitiesRule,
    TrainingCatalogueEntry,
)

DATE_ERROR = _("Escriu una data vàlida, per exemple 14/06/2027.")
MOMENT_ERROR = _("Escriu el dia i l'hora, per exemple 14/06/2027 09:00.")


class PriceField(EuroField):
    """El preu d'una activitat o d'un reforç: zero vol dir gratuït."""

    def __init__(self, **kwargs):
        kwargs.setdefault("help_text", _("Zero vol dir gratuït."))
        super().__init__(**kwargs)


def date_field(label, *, calendar=False, **kwargs):
    """Amb `calendar`, el camp comú amb el calendari del club (ENC-170)."""
    plain = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")
    return forms.DateField(
        label=label,
        input_formats=["%Y-%m-%d", "%d/%m/%Y"],
        widget=dates.DateInput(label, format="%Y-%m-%d") if calendar else plain,
        error_messages={"invalid": DATE_ERROR},
        **kwargs,
    )


def moment_field(label, *, start="", **kwargs):
    return forms.DateTimeField(
        label=label,
        input_formats=["%Y-%m-%dT%H:%M", "%d/%m/%Y %H:%M"],
        widget=dates.DateTimeInput(label, start, format="%Y-%m-%dT%H:%M"),
        error_messages={"invalid": MOMENT_ERROR},
        **kwargs,
    )


def _text(rows=4):
    return forms.Textarea(attrs={"rows": rows})


class _Named(forms.ModelMultipleChoiceField):
    def label_from_instance(self, obj):
        return obj.name


class _EntryChoice(forms.ModelChoiceField):
    def label_from_instance(self, entry):
        return f"{entry.get_kind_display()}: {entry.name}"


class _PlaceChoice(forms.ModelChoiceField):
    """El lloc i el seu preu estàndard d'avui: amb AC7 es veu, també sense AC21 (RN-M02-46)."""

    def label_from_instance(self, place):
        price = catalogue.standard_price_on(place, timezone.localdate())
        if price is None:
            return place.name
        return _("%(place)s (estàndard: %(member)s soci, %(non_member)s no soci)") % {
            "place": place.name,
            "member": money.price(price.price_member_cents),
            "non_member": money.price(price.price_non_member_cents),
        }


def responsible_people():
    """Qui pot ser responsable: només les persones amb un compte amb AC7, mai tot el cens."""
    accounts = accounts_with_perm(permissions.MANAGE, write=True)
    return Person.objects.filter(
        pk__in=[account.person_id for account in accounts], status=Person.Status.ACTIVE
    ).order_by("first_name", "last_name", "pk")


def _keep(queryset, model, pk):
    """El que l'activitat ja té triat s'hi manté encara que ara estigui desactivat."""
    return (queryset | model.objects.filter(pk=pk)).distinct() if pk else queryset


CUSTOM = "propi_"  # el nom dels camps de les dades pròpies: «propi_12»
SHOWN = "propis"  # amagat: els noms dels que s'han ensenyat
_THOUSANDS = re.compile(r"-?[1-9]\d{0,2}(\.\d{3})+(,\d+)?")


class QuantityField(forms.DecimalField):
    """Un nombre com s'escriu aquí: «1.234» són mil dos-cents trenta-quatre, i «12.5», dotze i
    mig. «0.500» no pot ser cap miler: és mig."""

    def __init__(self, **kwargs):
        super().__init__(localize=True, **kwargs)

    def to_python(self, value):
        if isinstance(value, str) and _THOUSANDS.fullmatch(value.strip()):
            value = value.replace(".", "")
        return super().to_python(value)


def _custom_field(field) -> forms.Field:
    """El camp del formulari d'una dada pròpia (RN-M02-71); el servei la torna a comprovar."""
    kinds = CustomField.Kind
    more = {"label": field.label, "help_text": field.help_text, "required": field.required}
    if field.kind == kinds.NUMBER:
        return QuantityField(
            max_digits=custom_fields.MAX_DIGITS, decimal_places=custom_fields.DECIMALS, **more
        )
    if field.kind == kinds.EUROS:
        return EuroField(**more)
    if field.kind == kinds.DATE:
        label = more.pop("label")
        return date_field(label, **more)
    if field.kind in custom_fields.MAX_LENGTH:
        widget = _text(3) if field.kind == kinds.LONG_TEXT else forms.TextInput
        return forms.CharField(
            max_length=custom_fields.MAX_LENGTH[field.kind], widget=widget, **more
        )
    options = [(option, option) for option in field.options.splitlines()]
    if field.kind == kinds.CHOICES:
        widget = forms.CheckboxSelectMultiple
        return forms.MultipleChoiceField(choices=options, widget=widget, **more)
    if field.kind == kinds.YES_NO:
        options = list(custom_fields.YES_NO.items())
    return forms.ChoiceField(choices=[("", "—"), *options], **more)


class CustomFieldsMixin:
    """Un formulari amb les dades pròpies d'una activitat (RN-M02-71)."""

    unsaved = ()  # els camps que ja no es demanen i on s'ha escrit alguna cosa que no es desa
    version = None  # l'empremta del que s'ha ensenyat (P-1346); la porta el formulari, amagada

    def custom(self):
        return [field for field in self if field.name.startswith(CUSTOM)]

    def _add_custom(self, place, asked, held, typed=None) -> None:
        """`held`, el que hi ha desat ({id: valor}); `typed`, el que ha enviat el navegador. D'un
        camp que no s'havia ensenyat no se'n sap res: buit no vol dir esborrat. No es toca, tret
        que sigui obligatori i no tingui valor: llavors surt i s'ha d'omplir."""
        typed = typed or {}
        shown = set(forms.MultipleHiddenInput().value_from_datadict(typed, {}, SHOWN) or ())
        for field in asked:
            name, value = f"{CUSTOM}{field.pk}", held.get(field.pk)
            if self.is_bound and name not in shown and not (field.required and value is None):
                continue
            self.fields[name] = made = _custom_field(field)
            if name in shown and not self.is_bound:  # es redibuixa: el que ja s'havia escrit
                value = made.widget.value_from_datadict(typed, {}, name)
            self.initial[name] = value
        ids = {name.removeprefix(CUSTOM) for name in shown - self.fields.keys()}
        gone = CustomField.objects.filter(
            pk__in=[int(pk) for pk in ids if pk.isdecimal() and len(pk) < 10], shown_in=place
        )
        self.unsaved = [f.name for f in gone if self._was_typed(f, held.get(f.pk), typed)]

    def show_saved(self, activity, place) -> None:
        """Algú altre les ha canviat: el que s'ha escrit es queda, i cada camp on no coincideix diu
        què hi ha ara. Tornar a desar ja compara amb això."""
        self.version = custom_fields.version(activity, place)
        held = custom_fields.initial(activity, place)
        for field, text in custom_fields.shown(activity, place):
            name = f"{CUSTOM}{field.pk}"
            if name in self.fields and self.fields[name].has_changed(
                held.get(field.pk), self[name].data
            ):
                self.add_error(name, _("Ara hi ha «%(value)s».") % {"value": text or "—"})

    @staticmethod
    def _was_typed(field, value, typed) -> bool:
        made = _custom_field(field)
        return made.has_changed(
            value, made.widget.value_from_datadict(typed, {}, f"{CUSTOM}{field.pk}")
        )


def _take_custom(data: dict) -> dict:
    """Treu les dades pròpies de `data` i les torna com les espera el servei."""
    names = [name for name in data if name.startswith(CUSTOM)]
    return {int(name.removeprefix(CUSTOM)): data.pop(name) for name in names}


COPIED_REQUIREMENT = _("Si no hi poses res, es copia de la fitxa del catàleg.")


def automatic_title(level, place) -> str:
    """El títol que es fa sol quan queda buit (MILLORES C3): «Nivell · Lloc», amb el que hi hagi."""
    return " · ".join(item.name for item in (level, place) if item)[:140]


# RN-M02-70: què demana cada característica. Un camp que surt a dues les necessita totes dues.
ASKED_BY = {
    "is_diving": (
        "place", "required_level", "min_level", "required_specialities", "specialities_rule",
        "licence_required", "forecast_url", "price_override_note",
    ),
    "has_enrolment": (
        "registration_closes_at", "max_places", "open_to_non_members", "min_age",
        "requirements_mode",
    ),
    "has_price": (
        "price_member_cents", "price_non_member_cents", "price_override_note",
        "payment_window_hours",
    ),
    "is_environmental": ("subtype", "project"),
}  # fmt: skip
# El valor que queda a l'activitat quan el tipus nou no demana el camp. Els altres no es toquen: la
# data límit la posa el servei, i el mode i els terminis no fan res sense inscripció ni preu.
NOT_ASKED = {
    "place": None, "place_text": "", "required_level": "", "min_level": None,
    "required_specialities": [], "licence_required": False, "forecast_url": "",
    "price_override_note": "", "max_places": 0, "open_to_non_members": False, "min_age": None,
    "price_member_cents": 0, "price_non_member_cents": 0, "subtype": None, "project": None,
}  # fmt: skip


def hidden_fields(outing_type) -> set[str]:
    """Els camps que un tipus no demana. Encara sense tipus, tots menys el tipus."""
    if outing_type is None:
        return set(ActivityForm.base_fields) - {"outing_type"}
    hidden = {"catalogue_entry"} | ({"place_text"} if outing_type.is_diving else set())
    return hidden.union(*(f for name, f in ASKED_BY.items() if not getattr(outing_type, name)))


class ActivityForm(CustomFieldsMixin, forms.Form):
    """Crear o editar un curs o una activitat. En una de nova, les places i els preus es poden
    deixar en blanc: es copien de la fitxa del catàleg (curs) o del lloc (sortida de busseig).

    Una activitat només demana els camps del seu tipus (ENC-142 (b); RN-M02-70): els altres no hi
    són, i per tant ni es desen ni donen error. Amb `redraw` no es valida res: es torna a ensenyar
    per al tipus triat amb el que ja s'havia escrit."""

    catalogue_entry = _EntryChoice(
        label=_("Fitxa del catàleg"),
        queryset=TrainingCatalogueEntry.objects.none(),
        help_text=_("Se'n copien les places, els preus vigents avui i el departament."),
    )
    outing_type = forms.ModelChoiceField(
        label=_("Tipus d'activitat"), queryset=OutingType.objects.none(),
        help_text=_("El formulari demana només el que fa falta per a cada tipus."),
    )  # fmt: skip
    subtype = forms.ModelChoiceField(
        label=_("Subtipus"), queryset=EnvironmentalSubtype.objects.none(), required=False,
        help_text=_("Només per a les sortides de medi ambient, que n'han de tenir."),
    )  # fmt: skip
    project = forms.ModelChoiceField(
        label=_("Projecte"), queryset=EnvironmentalProject.objects.none(), required=False,
        help_text=_("Només per a les sortides de medi ambient. És opcional."),
    )  # fmt: skip
    title = forms.CharField(
        label=_("Títol"), max_length=140, required=False,
        help_text=_("Si ho deixes buit, es farà amb el nivell i el lloc."),
    )  # fmt: skip
    description = forms.CharField(label=_("Descripció o objectiu"), required=False, widget=_text())
    starts_on = date_field(_("Data d'inici"), calendar=True)
    ends_on = date_field(_("Data de final"), calendar=True)
    place = _PlaceChoice(label=_("Lloc"), queryset=Place.objects.none(), required=False)
    place_text = forms.CharField(
        label=_("Lloc"), max_length=140,
        help_text=_("Per exemple, «Local del club» o una adreça."),
    )  # fmt: skip
    meeting_point = forms.CharField(label=_("Punt de trobada"), max_length=140, required=False)
    registration_closes_at = moment_field(
        _("Data límit d'inscripció"),
        start="id_starts_on",  # ENC-170: la data exacta i quants dies abans de l'inici
        help_text=_("Com a molt tard, el dia d'inici."),
    )
    max_places = forms.IntegerField(label=_("Places"), min_value=1, max_value=500)
    price_member_cents = PriceField(label=_("Preu de soci"))
    price_non_member_cents = PriceField(label=_("Preu no soci"))
    price_override_note = forms.CharField(
        label=_("Motiu del preu diferent de l'estàndard"), required=False, widget=_text(2),
        help_text=_("Obligatori si algun preu no és l'estàndard (del catàleg o del lloc)."),
    )  # fmt: skip
    payment_window_hours = forms.IntegerField(
        label=_("Termini de pagament (hores)"), min_value=1, max_value=720, required=False
    )
    open_to_non_members = forms.BooleanField(label=_("Oberta a no socis"), required=False)
    required_level = forms.CharField(
        label=_("Titulació mínima (text)"), max_length=60, required=False,
        help_text=_("Només informatiu. El que es comprova és el nivell mínim."),
    )  # fmt: skip
    min_level = forms.ModelChoiceField(
        label=_("Nivell mínim"), queryset=CertificationLevel.objects.none(), required=False,
        help_text=_("Compleix qui té aquest nivell o un de més alt."),
    )  # fmt: skip
    required_specialities = _Named(
        label=_("Especialitats exigides"), queryset=TrainingCatalogueEntry.objects.none(),
        required=False, widget=forms.CheckboxSelectMultiple,
    )  # fmt: skip
    specialities_rule = forms.ChoiceField(
        label=_("Quantes especialitats calen"),
        choices=SpecialitiesRule.choices,
        required=False,
    )
    min_age = forms.IntegerField(
        label=_("Edat mínima"), min_value=1, max_value=99, required=False,
        help_text=_("En anys. En blanc, sense edat mínima."),
    )  # fmt: skip
    licence_required = forms.BooleanField(label=_("Cal llicència vigent"), required=False)
    requirements_mode = forms.ChoiceField(
        label=_("Si algú no compleix els requisits"),
        choices=RequirementsMode.choices,
        required=False,
    )
    responsible = forms.ModelChoiceField(
        label=_("Persona responsable"), queryset=Person.objects.none()
    )
    department = forms.ModelChoiceField(
        label=_("Departament"), queryset=Department.objects.none(), required=False
    )
    forecast_url = forms.CharField(
        label=_("Enllaç a la previsió marítima"), max_length=200, required=False,
        help_text=_("Una adreça que comenci per https://. Només s'hi posa l'enllaç."),
    )  # fmt: skip

    COURSE_ONLY = ("catalogue_entry",)
    OUTING_ONLY = ("outing_type", "subtype", "project", "place_text")
    COPIED = ("max_places", "price_member_cents", "price_non_member_cents")
    OPTIONAL_DEFAULTS = ("payment_window_hours", "requirements_mode", "department")

    def __init__(self, data=None, *, kind, activity=None, user=None, redraw=False):
        self.kind, self.activity, self.chosen_type = kind, activity, None
        course = kind == Activity.Kind.COURSE
        initial = {}
        if activity is not None:
            initial = {n: getattr(activity, n) for n in self.base_fields if hasattr(activity, n)}
            initial["required_specialities"] = list(
                activity.required_specialities.values_list("pk", flat=True)
            )
        elif user is not None:
            initial = {"responsible": user.person_id}
        typed = data
        if redraw:
            initial |= self._typed(data)
            data = None
        super().__init__(data, initial=initial)
        closes = self.fields["registration_closes_at"].widget
        closes.start_day = dates.parse(self["starts_on"].value())
        for name in self.OUTING_ONLY if course else self.COURSE_ONLY:
            del self.fields[name]
        keep = activity.responsible_id if activity else None
        self.fields["responsible"].queryset = _keep(responsible_people(), Person, keep)
        self.fields["department"].queryset = _keep(
            Department.objects.filter(active=True), Department, activity and activity.department_id
        )
        place = self.fields["place"]
        place.queryset = _keep(
            Place.objects.filter(active=True), Place, activity and activity.place_id
        )
        place.required = not course
        if course:
            place.help_text = _("Opcional: el lloc de cada classe va a la sessió.")
        levels = CertificationLevel.objects.filter(active=True)
        self.fields["min_level"].queryset = _keep(
            levels, CertificationLevel, activity and activity.min_level_id
        ).order_by("rank")
        specialities = TrainingCatalogueEntry.objects.filter(
            kind=TrainingCatalogueEntry.Kind.SPECIALITY, active=True
        )
        if activity is not None:
            specialities = specialities | activity.required_specialities.all()
        self.fields["required_specialities"].queryset = specialities.distinct().order_by("name")
        if activity is None:
            for name in (*self.COPIED, *self.OPTIONAL_DEFAULTS, "specialities_rule"):
                self.fields[name].required = False
            source = _("de la fitxa del catàleg") if course else _("del preu estàndard del lloc")
            for name in self.COPIED:
                self.fields[name].help_text = _("En blanc, es copia %(source)s.") % {
                    "source": source
                }
            if course:
                self.fields["catalogue_entry"].queryset = TrainingCatalogueEntry.objects.filter(
                    active=True
                ).order_by("kind", "name")
                for name in ("min_age", "min_level", "licence_required"):
                    field = self.fields[name]  # RN-M02-64: els requisits de la fitxa es copien
                    field.help_text = f"{field.help_text} {COPIED_REQUIREMENT}".strip()
            else:
                self.fields["max_places"].required = True
                self.fields["max_places"].help_text = ""
        elif course:
            del self.fields["catalogue_entry"]  # la fitxa no es canvia mai
        if not course:
            types = self.fields["outing_type"]
            types.queryset = _keep(
                OutingType.objects.filter(active=True),
                OutingType,
                activity and activity.outing_type_id,
            )
            self.fields["subtype"].queryset = _keep(
                EnvironmentalSubtype.objects.filter(active=True), EnvironmentalSubtype,
                activity and activity.subtype_id,
            )  # fmt: skip
            self.fields["project"].queryset = _keep(
                EnvironmentalProject.objects.filter(status=EnvironmentalProject.Status.ACTIVE),
                EnvironmentalProject, activity and activity.project_id,
            )  # fmt: skip
            self._ask_for(types)
        if course or self.chosen_type:
            self._ask_custom(typed)

    def _ask_custom(self, typed) -> None:
        """Les dades pròpies de la fitxa que toquen al tipus i al subtipus triats (RN-M02-71)."""
        subtype = None
        if "subtype" in self.fields:
            try:
                subtype = self.fields["subtype"].clean(self["subtype"].value())
            except ValidationError:
                pass  # l'error surt al camp
        held = {}
        if self.activity:
            seen = custom_fields.version(self.activity, custom_fields.ACTIVITY)  # abans que `held`
            self.version = seen if typed is None else typed.get("versio", "")
            held = custom_fields.initial(self.activity, custom_fields.ACTIVITY)
        fields = custom_fields.asked(custom_fields.ACTIVITY, self.chosen_type, subtype)
        self._add_custom(custom_fields.ACTIVITY, fields, held, typed)

    def _typed(self, data) -> dict:
        """El que s'ha escrit als camps que es veien (els del tipus `camps_de`), sense validar."""
        shown = data.get("camps_de", "")
        before = OutingType.objects.filter(pk=shown).first() if shown.isdecimal() else None
        return {
            name: self.base_fields[name].widget.value_from_datadict(data, {}, name)
            for name in self.base_fields.keys() - hidden_fields(before)
        }

    def _ask_for(self, types) -> None:
        """Deixa només els camps del tipus triat; si no n'hi ha cap de vàlid, els del que té."""
        try:
            self.chosen_type = types.clean(self["outing_type"].value())
        except ValidationError:
            self.chosen_type = self.activity and self.activity.outing_type
        if self.chosen_type is not None:
            types.empty_label = None
            if not self.chosen_type.is_diving:  # res d'on fer el títol sol ni copiar el preu
                self.fields["title"].help_text = ""
                self.fields["title"].required = True
                for name in ("price_member_cents", "price_non_member_cents"):
                    field = self.fields[name]
                    field.required, field.help_text = True, self.base_fields[name].help_text
        for name in hidden_fields(self.chosen_type):
            self.fields.pop(name, None)

    def clean(self):
        data = super().clean()
        place = data.get("place")
        if "title" in self.fields and not data.get("title") and "title" not in self.errors:
            entry = data.get("catalogue_entry") or (self.activity and self.activity.catalogue_entry)
            level = (entry and entry.official_level) or data.get("min_level")
            data["title"] = automatic_title(level, place)
            if not data["title"]:
                self.add_error(
                    "title", _("Escriu un títol, o tria un nivell o un lloc perquè es faci sol.")
                )
        blank = data.get("price_member_cents") is None or data.get("price_non_member_cents") is None
        if (
            self.activity is None
            and self.kind == Activity.Kind.ACTIVITY
            and place is not None
            and "price_member_cents" in self.fields  # RN-M02-70: un tipus pot no tenir preu
            and blank
            and catalogue.standard_price_on(place, timezone.localdate()) is None
        ):
            self.add_error(
                "price_member_cents", _("Aquest lloc no té preu estàndard: escriu els dos preus.")
            )
        return data

    def service_data(self) -> dict:
        """Les dades tal com les esperen `services.create_*` i `services.update_activity`: el
        que s'ha deixat en blanc perquè es copiï o prengui el valor per defecte no s'hi posa."""
        data = dict(self.cleaned_data)
        if self.activity is None:
            blank = [*self.COPIED, *self.OPTIONAL_DEFAULTS, "specialities_rule", "place"]
            if self.kind == Activity.Kind.COURSE:  # en blanc, els de la fitxa del catàleg
                blank += ("min_age", "min_level")
                if not data.get("licence_required"):
                    del data["licence_required"]
            for name in blank:
                if name in data and data[name] in (None, ""):
                    del data[name]
        elif data.get("specialities_rule") in (None, ""):
            data.pop("specialities_rule", None)
        if self.chosen_type and self.activity:
            data |= {n: v for n, v in NOT_ASKED.items() if n in hidden_fields(self.chosen_type)}
        data["required_specialities"] = list(data.get("required_specialities") or ())
        data["custom"] = _take_custom(data)
        if self.activity:
            data["custom_seen"] = self.version
        return data


def birth_date_field(**attrs):
    """Data de naixement d'un no soci (T-M02-63; RN-M02-35; P-458): obligatòria i mai futura."""
    field = date_field(
        _("Data de naixement"), help_text=guests.BIRTH_DATE_HELP,
        validators=[persons.check_birth_date],
    )  # fmt: skip
    field.error_messages["required"] = guests.BIRTH_DATE_REQUIRED
    field.widget.attrs.update(attrs)
    return field


def check_age(form, activity, birth_date, field="birth_date") -> bool:
    """L'error «massa jove» de `guests.too_young`, lligat al camp de la data (WCAG 3.3.1)."""
    message = guests.too_young(activity, birth_date) if birth_date else ""
    if message:
        form.add_error(field, message)
    return not message


class BirthDateForm(forms.Form):
    """La data de naixement d'un no soci que ja té fitxa i no en té cap (RN-M02-35)."""

    birth_date = birth_date_field()


class GuardianForm(forms.Form):
    """El representant d'un convidat menor de 14 anys i la seva autorització per a l'activitat
    (ENC-025; P-1052 B, decisió 128). El servei (`guardians.clean`) ho torna a comprovar."""

    guardian_name = forms.CharField(label=_("Nom i cognoms del representant"), max_length=200)
    guardian_email = forms.EmailField(label=_("Correu electrònic del representant"), max_length=254)
    guardian_phone = forms.CharField(label=_("Telèfon del representant"), max_length=30)
    guardian_authorised = forms.BooleanField(
        label=_("El pare, la mare o el tutor legal autoritza la inscripció a aquesta activitat"),
        error_messages={"required": _("Cal l'autorització del representant.")},
    )


class AuthorisationForm(forms.Form):
    """ENC-054 (P-1053 B; RN-M02-69): el club té l'autorització del representant d'un menor."""

    authorised = forms.BooleanField(
        label=_(
            "El club té l'autorització del pare, la mare o el tutor legal per a aquesta activitat"
        ),
        help_text=_("Queda registrat qui ho apunta i quan."),
    )


class GuestEnrolmentForm(GuardianForm):
    """Inscripció presencial d'un convidat (T-M02-14; RN-M02-35; CA-M02-10 i 11): dades mínimes i
    la data de naixement, sempre (T-M02-63; P-458). Si té menys de 14 anys (ENC-025), en lloc del
    seu correu i telèfon demana el representant. Les regles i els textos legals vigents els torna a
    comprovar `guests.enrol_guest`."""

    CHILD_WITHOUT = ("contact_email", "phone")
    field_order = ("first_name", "last_name", "birth_date", *CHILD_WITHOUT)

    first_name = forms.CharField(label=_("Nom"), max_length=100)
    last_name = forms.CharField(label=_("Cognoms"), max_length=150)
    contact_email = forms.EmailField(label=_("Correu electrònic"), max_length=254)
    phone = forms.CharField(label=_("Telèfon (opcional)"), max_length=30, required=False)
    birth_date = birth_date_field()  # sense autocompletar: el navegador és el de qui atén
    accept_privacy = forms.BooleanField(
        label=_("Política de privacitat"),
        error_messages={"required": _("Cal acceptar la política de privacitat.")},
    )  # fmt: skip

    def __init__(self, data=None, *, activity, prefix=None):
        super().__init__(data, prefix=prefix)
        self.activity = activity
        self.fields[clients.FIELD] = clients.objection_field()  # T-M07-36
        for name in GuardianForm.base_fields:
            self.fields[name].required = False
        self.child = False

    def clean(self):
        cleaned = super().clean()
        birth_date = cleaned.get("birth_date")
        old_enough = check_age(self, self.activity, birth_date)
        self.child = bool(birth_date and old_enough and guardians.under_14(birth_date))
        if self.child:
            for name in self.CHILD_WITHOUT:
                self.errors.pop(name, None)
                cleaned.pop(name, None)
            for name in GuardianForm.base_fields:
                if not cleaned.get(name) and name not in self.errors:
                    self.add_error(name, self.fields[name].error_messages["required"])
        return cleaned

    def shown_fields(self):
        """Els camps que surten; el representant, a part i només quan cal (`guardian_fields`)."""
        hidden = {*GuardianForm.base_fields, *(self.CHILD_WITHOUT if self.child else ())}
        return [field for field in self if field.name not in hidden]

    def guardian_fields(self):
        return [self[name] for name in GuardianForm.base_fields] if self.child else []


def _coordinate_field(label, limit):
    """Latitud o longitud d'un lloc (RN-M02-63): opcional, decimal amb coma o punt."""
    return forms.DecimalField(
        label=label,
        required=False,
        localize=True,
        min_value=-limit,
        max_value=limit,
        widget=forms.TextInput(attrs={"inputmode": "decimal"}),
        error_messages={
            "invalid": _("Escriu un nombre, per exemple 41,385064."),
            "min_value": _("Ha de ser com a mínim %(limit_value)s."),
            "max_value": _("Ha de ser com a màxim %(limit_value)s."),
        },
    )


class PlaceForm(forms.Form):
    """Nom, notes i ubicació d'un lloc (RN-M02-38 i 63), amb els camps que hi afegeixen altres
    mòduls (`extensions.register_place_section`; el 03, el centre habitual)."""

    name = forms.CharField(label=_("Nom"), max_length=120)
    notes = forms.CharField(
        label=_("Notes internes"), max_length=1000, required=False, widget=_text(3),
        help_text=_("Sense dades personals ni de salut. No surten mai al públic."),
    )  # fmt: skip
    latitude = _coordinate_field(_("Latitud"), 90)
    longitude = _coordinate_field(_("Longitud"), 180)

    def __init__(self, data=None, *, viewer, place=None):
        initial = (
            {
                "name": place.name,
                "notes": place.notes,
                "latitude": place.latitude,
                "longitude": place.longitude,
            }
            if place
            else None
        )
        super().__init__(data, initial=initial)
        self.sections = []
        for section in extensions.place_sections():
            names = {}
            for name, field in section.fields(place, viewer).items():
                key = f"{section.key.replace('.', '_')}__{name}"
                self.fields[key], names[key] = field, name
            if names:
                self.sections.append((section, names))

    def save_sections(self, place, by) -> None:
        for section, names in self.sections:
            section.save(place, {name: self.cleaned_data[key] for key, name in names.items()}, by)


class PlaceNameForm(forms.Form):
    """Un lloc nou des d'un desplegable (ENC-126): el nom; la resta, a la seva fitxa."""

    name = forms.CharField(label=_("Nom"), max_length=120)


class PlacePriceForm(forms.Form):
    """Un preu estàndard nou del lloc, vigent des d'avui o més endavant, amb motiu (RN-M02-39)."""

    price_member_cents = PriceField(label=_("Preu de soci"))
    price_non_member_cents = PriceField(label=_("Preu no soci"))
    valid_from = date_field(_("Vigent des del"), help_text=_("Avui o més endavant."))
    note = forms.CharField(label=_("Motiu del canvi"), widget=_text(2))


class CataloguePriceForm(PlacePriceForm):
    """Una versió nova dels preus d'una fitxa del catàleg, amb data i motiu (RN-M02-05)."""

    reinforcement_price_cents = PriceField(label=_("Preu d'una classe de reforç"), required=False)
    field_order = catalogue.PRICE_FIELDS

    def __init__(self, data=None, *, entry=None, user=None):
        super().__init__(data)
        # RN-M02-57 (T-M02-50b): el camp només surt amb AC28; sense, la versió conserva l'anterior.
        if entry is not None and permissions.can(user, permissions.FIRST_LICENCE_MANAGE):
            self.fields["includes_first_licence"] = forms.BooleanField(
                label=_("El preu inclou la primera llicència de l'alumne"), required=False,
                initial=entry.official_level_id is not None,
                help_text=_("Proposat «sí» si la fitxa té nivell oficial (primera estrella)."),
            )  # fmt: skip


def _modes(general_choice) -> list:
    """R18-01b: l'opció buida diu el valor de l'ajust general, no «Cap»."""
    return [("", general_choice), *RequirementsMode.choices]


class EntryForm(forms.ModelForm):
    """Fitxa del catàleg: nova (amb el catàleg i els preus inicials) o les dades que no són preus.
    Els serveis (`catalogue.create_entry` i `update_entry`) ho tornen a comprovar."""

    price_member_cents = PriceField(label=_("Preu de soci"))
    price_non_member_cents = PriceField(label=_("Preu no soci"))
    reinforcement_price_cents = PriceField(label=_("Preu d'una classe de reforç"), required=False)
    NEW_ONLY = ("kind", *catalogue.PRICE_FIELDS)

    class Meta:
        model = TrainingCatalogueEntry
        fields = ("kind", "name", *catalogue.PRICE_FIELDS, *catalogue.EDITABLE_FIELDS[1:])
        widgets = {"description": _text(), "requirements": _text(3)}

    def __init__(self, data=None, *, entry=None, general_choice):
        super().__init__(data, instance=entry)
        if entry is not None:
            for name in self.NEW_ONLY:
                del self.fields[name]
        self.fields["default_requirements_mode"].choices = _modes(general_choice)
        self.fields["department"].queryset = _keep(
            Department.objects.filter(active=True), Department, entry and entry.department_id
        )
        for name in ("level", "min_level", "instructor_level"):  # la llista de nivells (RN-M02-64)
            self.fields[name].queryset = _keep(
                CertificationLevel.objects.filter(active=True), CertificationLevel,
                entry and getattr(entry, f"{name}_id"),
            ).order_by("rank")  # fmt: skip
        official = self.fields["official_level"]  # RN-M02-52
        official.queryset = _keep(
            catalogue.official_levels(), CertificationLevel, entry and entry.official_level_id
        ).order_by("rank")
        official.help_text = _(
            "Quan s'emet el certificat d'un apte, l'alumne surt a «Titulacions i llicències per "
            "tramitar». Amb «Cap», no es tramita res. Només hi ha els nivells de %(agency)s."
        ) % {"agency": business_settings.get(catalogue.TARGET_AGENCY_KEY)}

    def _post_clean(self):
        pass  # sense validar ni tocar el model: les regles són als serveis


class LevelForm(forms.ModelForm):
    """Nivell nou de la llista de nivells (AC6; RN-M02-64). `catalogue.create_level` ho torna a
    comprovar i dona els missatges."""

    class Meta:
        model = CertificationLevel
        fields = ("name", "rank", "agency")
        help_texts = {"rank": _("Un ordre més alt és un nivell més alt. Cada nivell té el seu.")}

    def __init__(self, data=None):
        super().__init__(data, prefix="nivell")
        self.fields["agency"].queryset = CertificationAgency.objects.filter(active=True)

    def _post_clean(self):
        pass  # sense validar ni tocar el model: les regles són al servei


TRAIT_HELP = {
    "is_diving": _(
        "Demana un lloc del catàleg i pot demanar nivell, especialitats, llicència i material. "
        "Si no n'és, el lloc s'escriu."
    ),
    "has_enrolment": _("Té places i data límit, i la gent s'hi pot apuntar."),
    "has_price": _("Qui s'hi apunta paga. Si no en té, és gratuïta."),
    "is_environmental": _("Demana un subtipus i pot tenir projecte, resultats i documents."),
    "on_web": _("En publicar-la, surt a la web del club."),
}


class OutingTypeTraitsForm(forms.ModelForm):
    """Les característiques d'un tipus que ja hi ha (RN-M02-70; AC6)."""

    class Meta:
        model = OutingType
        fields = traits.NAMES
        help_texts = TRAIT_HELP


class OutingTypeForm(forms.ModelForm):
    """Tipus d'activitat nou (AC6). El servei `catalogue.create_outing_type` ho torna a mirar."""

    class Meta:
        model = OutingType
        fields = ("name", "default_department", *traits.NAMES, "default_requirements_mode")
        help_texts = TRAIT_HELP

    def __init__(self, data=None, *, general_choice=None):
        super().__init__(data, prefix="tipus")
        self.fields["default_department"].queryset = Department.objects.filter(active=True)
        if general_choice:
            self.fields["default_requirements_mode"].choices = _modes(general_choice)


class QuickOutingTypeForm(OutingTypeForm):
    """Un tipus nou des d'un desplegable (ENC-126): el mode de requisits, el de l'ajust general."""

    class Meta(OutingTypeForm.Meta):
        fields = ("name", "default_department", *traits.NAMES)


class SubtypeForm(forms.ModelForm):
    class Meta:
        model = EnvironmentalSubtype
        fields = ("name",)

    def __init__(self, data=None):
        super().__init__(data, prefix="subtipus")


class AgencyForm(forms.ModelForm):
    """Agència de titulació nova (ENC-045; VC-55; AC6)."""

    class Meta:
        model = CertificationAgency
        fields = ("name",)

    def __init__(self, data=None):
        super().__init__(data, prefix="agencia")


class ProjectForm(forms.ModelForm):
    class Meta:
        model = EnvironmentalProject
        fields = ("name", "objective", "department")
        widgets = {"objective": _text(2)}

    def __init__(self, data=None):
        super().__init__(data, prefix="projecte")
        self.fields["department"].queryset = Department.objects.filter(active=True)


class CustomFieldForm(forms.ModelForm):
    """Una dada pròpia, nova o que ja hi ha (ENC-164; RN-M02-71; AC6)."""

    class Meta:
        model = CustomField
        fields = (
            "name", "help_text", "kind", "unit", "options", "shown_in", "outing_types", "subtypes",
            "required", "order",
        )  # fmt: skip
        widgets = {
            "options": _text(4),
            "outing_types": forms.CheckboxSelectMultiple,
            "subtypes": forms.CheckboxSelectMultiple,
        }
        help_texts = {
            "help_text": _("Una frase que surt a sota del camp."),
            "unit": _("Només si és un nombre: m², hores, persones."),
            "options": _("Només si és una llista. Una per línia."),
            "shown_in": _(
                "Els resultats són de les activitats de medi ambient, i els veu qui té accés a "
                "«Medi ambient». La fitxa, qui gestiona les activitats."
            ),
            "outing_types": _("Si no en marques cap, ni cap subtipus, surt a totes."),
            "subtypes": _("Surt a les que tinguin algun dels tipus o dels subtipus marcats."),
            "required": _("Només als resultats: sense aquesta dada no es poden desar."),
            "order": _("Primer surten els nombres més baixos."),
        }

    def __init__(self, data=None, *, field=None):
        super().__init__(data, instance=field)
        for name, model in (("outing_types", OutingType), ("subtypes", EnvironmentalSubtype)):
            held = getattr(field, name).all() if field else model.objects.none()
            self.fields[name].queryset = model.objects.filter(
                Q(active=True) | Q(pk__in=held.values("pk"))
            )
        if field and field.values.exists():
            for name in custom_fields.FIXED:
                self.fields[name].disabled = True
                self.fields[name].help_text = _("Ja té valors: no es pot canviar.")

    def _post_clean(self):
        pass  # sense validar ni tocar el model: les regles són al servei


class _PersonChoices(forms.ModelMultipleChoiceField):
    def label_from_instance(self, person):
        return f"{person.first_name} {person.last_name}".strip()


class SessionForm(forms.Form):
    """Una sessió nova (T-M02-06c2; CA-M02-47) o una que ja existeix (`session`, T-M02-06c4):
    classe, horari, un lloc actiu i instructors. Les regles (lloc obligatori i actiu, horari,
    requisits dels instructors) són de `sessions`. Una sessió conserva el seu lloc encara que
    s'hagi desactivat (P-455)."""

    kind = forms.ChoiceField(label=_("Classe"), choices=Session.Kind.choices)
    starts_at = moment_field(_("Comença"))
    ends_at = moment_field(_("Acaba"))
    place = forms.ModelChoiceField(label=_("Lloc"), queryset=Place.objects.none())
    is_practice = forms.BooleanField(label=_("És una pràctica que s'avalua"), required=False)
    instructors_needed = forms.IntegerField(
        label=_("Quants instructors calen"), min_value=1, max_value=sessions.MAX_NEEDED, initial=1
    )
    instructors = _PersonChoices(
        label=_("Instructors"), queryset=Person.objects.none(), required=False,
        widget=forms.CheckboxSelectMultiple,
    )  # fmt: skip

    def __init__(self, data=None, *, session=None):
        initial, places, people = None, Q(active=True), Q(pk__in=sessions.instructor_people())
        if session is not None:
            initial = {name: getattr(session, name) for name in ("kind", "starts_at", "ends_at",
                       "place", "is_practice", "instructors_needed")}  # fmt: skip
            initial["instructors"] = list(session.instructors.all())
            places |= Q(pk=session.place_id)
            people |= Q(pk__in=[person.pk for person in initial["instructors"]])
        prefix = f"sessio-{session.pk}" if session is not None else "sessio"
        super().__init__(data, prefix=prefix, initial=initial)
        self.fields["place"].queryset = Place.objects.filter(places).order_by("name")
        self.fields["instructors"].queryset = Person.objects.filter(people).order_by(
            "first_name", "last_name"
        )


def _hour(label, **kwargs):
    widget = forms.TimeInput({"type": "time"}, format="%H:%M")
    return forms.TimeField(label=label, widget=widget, **kwargs)


class AvailabilityForm(forms.Form):
    """Quan pot, o no, un instructor (ENC-171). Cap camp per dir per què, i no se n'hi ha de posar
    cap (decisió 141)."""

    can = forms.TypedChoiceField(
        label=_("Disponibilitat"), coerce=lambda value: value == "si", widget=forms.RadioSelect,
        choices=[("si", _("Pot fer classe")), ("no", _("No pot fer classe"))],
    )  # fmt: skip
    starts_on = date_field(_("Dia"), calendar=True, validators=[check_year])
    weekly = forms.BooleanField(label=_("Es repeteix cada setmana"), required=False)
    ends_on = date_field(
        _("Fins al dia"), calendar=True, required=False, validators=[check_year],
        help_text=_("Buit: només aquell dia o, si es repeteix, sense final."),
    )  # fmt: skip
    starts_at = _hour(
        _("Des de les"), required=False, help_text=_("Sense hores, val per a tot el dia.")
    )
    ends_at = _hour(_("Fins a les"), required=False)

    def __init__(self, data=None, *, own):
        super().__init__(data)
        if own:
            self.fields["can"].choices = [
                ("si", _("Puc fer classe")),
                ("no", _("No puc fer classe")),
            ]


class SeriesRuleForm(forms.Form):
    """«Cada dimarts, 6 sessions» (ENC-170). Només serveix per proposar les dates."""

    weekday = forms.TypedChoiceField(label=_("Cada"), coerce=int, choices=list(WEEKDAYS.items()))
    first = date_field(_("A partir del"), calendar=True, validators=[check_year])
    count = forms.IntegerField(label=_("Quantes sessions"), min_value=1, max_value=series.MAX)
    starts = _hour(_("Comencen"))
    ends = _hour(_("Acaben"))

    def clean(self):
        data = super().clean()
        if "starts" in data and "ends" in data and data["ends"] <= data["starts"]:
            text = _(
                "Han d'acabar després de començar. Una que passi de mitjanit s'afegeix a part."
            )
            self.add_error("ends", text)
        return data


class SeriesForm(SessionForm):
    """Les sessions proposades (ENC-170): una data per a cada una, que es pot canviar o treure, i la
    resta com a `SessionForm`, igual per a totes. `moments` són els horaris per desar."""

    def __init__(self, data=None, *, days, starts, ends):
        super().__init__(data)
        del self.fields["starts_at"], self.fields["ends_at"]
        self.hours, self.numbers = (starts, ends), range(1, len(days) + 1)
        for n, day in zip(self.numbers, days, strict=True):
            self.fields[f"day_{n}"] = date_field(
                _("Sessió %(n)s, a les %(hour)s") % {"n": n, "hour": f"{starts:%H:%M}"},
                calendar=True, required=False, initial=day, validators=[check_year],
            )  # fmt: skip
            self.fields[f"out_{n}"] = forms.BooleanField(
                label=_("Treu la sessió %(n)s") % {"n": n}, required=False
            )
        self.order_fields([f"{name}_{n}" for n in self.numbers for name in ("day", "out")])

    def clean(self):
        data, self.moments, seen = super().clean(), [], set()
        for n in self.numbers:
            name = f"day_{n}"
            if data.get(f"out_{n}"):
                self.errors.pop(name, None)
            elif name not in self.errors:
                try:
                    if data[name] is None:
                        raise ValidationError(_("Escriu la data, o treu la sessió."))
                    if data[name] in seen:
                        raise ValidationError(_("Aquest dia ja el té una altra sessió."))
                    seen.add(data[name])
                    self.moments.append([series.moment(data[name], hour) for hour in self.hours])
                except ValidationError as error:
                    self.add_error(name, error)
        if not self.errors and not self.moments:
            raise ValidationError(_("Deixa-hi almenys una sessió."))
        return data

    def session_data(self) -> dict:
        names = ("kind", "place", "is_practice", "instructors_needed", "instructors")
        return {name: self.cleaned_data[name] for name in names}


class ReopenForm(forms.Form):
    """Reobrir les inscripcions: la data límit nova, si l'altra ja ha passat."""

    closes_at = moment_field(
        _("Data límit nova (opcional)"), required=False, start="activitat-inici",
        help_text=_("Si la data límit ja ha passat, en cal una de nova, com a molt tard el dia "
                    "d'inici."),
    )  # fmt: skip


class BlockForm(forms.Form):
    """Un bloc nou al programa del dia (T-M02-06c2): hora, què s'hi fa, el lloc (buit: el de
    l'activitat) i qui se n'encarrega com a funció, mai un nom ni un contacte (M02-6)."""

    starts_at = forms.TimeField(
        label=_("Hora d'inici"), widget=forms.TimeInput(attrs={"type": "time"})
    )
    ends_at = forms.TimeField(
        label=_("Hora de final (opcional)"), required=False,
        widget=forms.TimeInput(attrs={"type": "time"}),
    )  # fmt: skip
    label = forms.CharField(label=_("Què s'hi fa"), max_length=80)
    place = forms.ModelChoiceField(
        label=_("Lloc (opcional)"), queryset=Place.objects.none(), required=False,
        help_text=_("En blanc, el de l'activitat."),
    )  # fmt: skip
    responsible_label = forms.CharField(
        label=_("Qui se n'encarrega (una funció)"), max_length=80, required=False,
        help_text=_("Per exemple, «cap d'immersió». Sense noms, correus ni telèfons."),
    )  # fmt: skip

    def __init__(self, data=None):
        super().__init__(data, prefix="bloc")
        self.fields["place"].queryset = Place.objects.filter(active=True).order_by("name")


class EnvironmentalResultForm(CustomFieldsMixin, forms.Form):
    """Resultats d'una sortida de medi ambient (T-M02-20b; S-M02-14). Els quilos, amb fins a tres
    decimals, es desen en grams; `environment.record_results` ho torna a comprovar. Hi ha també les
    dades pròpies del club que toquen a l'activitat (RN-M02-71)."""

    kilos = QuantityField(
        label=_("Residus recollits (kg)"), required=False, min_value=0, max_digits=9,
        decimal_places=3,
    )  # fmt: skip
    species = forms.CharField(
        label=_("Espècies observades"), required=False, help_text=_("Una per línia."),
        widget=forms.Textarea(attrs={"rows": 4}),
    )  # fmt: skip
    observations = forms.CharField(
        label=_("Observacions"), required=False, help_text=_("Cap dada de salut."),
        widget=forms.Textarea(attrs={"rows": 3}),
    )  # fmt: skip

    def __init__(self, data=None, *, activity, initial=None):
        super().__init__(data, initial=initial)
        fields = custom_fields.asked_of(activity, custom_fields.RESULTS)
        held = custom_fields.initial(activity, custom_fields.RESULTS)
        self._add_custom(custom_fields.RESULTS, fields, held, data)

    def service_data(self) -> dict:
        kilos = self.cleaned_data["kilos"]
        grams = None if kilos is None else int(kilos * 1000)
        return {"waste_grams": grams, "species": self.cleaned_data["species"],
                "observations": self.cleaned_data["observations"],
                "custom": _take_custom(dict(self.cleaned_data))}  # fmt: skip
