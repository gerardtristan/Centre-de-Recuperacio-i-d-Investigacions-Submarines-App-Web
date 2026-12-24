"""Formularis de les pantalles dels ajuts (T-M09A-18). Només recullen les dades (imports en
euros, desats en cèntims); els serveis tornen a comprovar totes les regles."""

from django import forms
from django.utils.translation import gettext_lazy as _

from apps.activities.forms import EuroField, date_field
from apps.core.charges import euros
from apps.core.models import Department, Person
from apps.expenses.models import Expense
from apps.expenses.views import not_future
from apps.treasury.models import CostCentre
from apps.treasury.services import manual_payment_accounts

from .justification import eligible_expenses
from .models import GrantCall, GrantRequirement
from .services import CALL_FIELDS, responsible_people

NO_PERSONAL_DATA = _("No hi escriguis dades personals de socis ni participants.")


class CallForm(forms.ModelForm):
    """P-M09A-A, pas 1: la convocatòria i els documents que demana, un per línia."""

    opens_on = date_field(_("Obertura"), required=False)
    closes_on = date_field(
        _("Tancament"),
        required=False,
        help_text=_("Sense tancament, oberta tot l'any i sense avisos de tancament."),
    )
    max_amount_cents = EuroField(label=_("Import màxim"), required=False, help_text=_("En euros."))
    rules_url = forms.URLField(
        label=_("Enllaç a les bases"),
        required=False,
        assume_scheme="https",
        help_text=_("La plataforma no el visita."),
    )
    eligible_expenses_from = date_field(_("Despeses subvencionables des de"), required=False)
    eligible_expenses_to = date_field(_("Despeses subvencionables fins a"), required=False)
    justification_due_on = date_field(_("Data de justificació"), required=False)
    documents = forms.CharField(
        label=_("Documents requerits"),
        required=False,
        widget=forms.Textarea(attrs={"rows": 4}),
        help_text=_("Un per línia. Les sol·licituds que ja hi ha no canvien."),
    )

    class Meta:
        model = GrantCall
        fields = CALL_FIELDS
        labels = {
            "body": _("Organisme"),
            "name": _("Nom de la convocatòria"),
            "edition_label": _("Edició"),
            "eligibility_requirements": _("Requisits d'elegibilitat"),
            "max_resolution_days": _("Termini màxim de resolució (dies)"),
            "justification_format": _("Format de la justificació"),
            "amendment_term_days": _("Termini d'esmena (dies)"),
            "accepts_masked_proofs": _("Accepta comprovants amb l'IBAN tapat"),
        }
        help_texts = {
            "edition_label": _("Per distingir les edicions, per exemple 2027."),
            "eligibility_requirements": NO_PERSONAL_DATA,
            "max_resolution_days": _("Només si l'organisme el publica."),
            "justification_format": NO_PERSONAL_DATA,
            "amendment_term_days": _("Si hi és, proposa la data límit d'un requeriment."),
        }
        widgets = {
            "eligibility_requirements": forms.Textarea(attrs={"rows": 4}),
            "justification_format": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            names = self.instance.documents.values_list("name", flat=True)
            self.initial.setdefault("documents", "\n".join(names))

    def document_names(self):
        return self.cleaned_data["documents"].splitlines()


class ApplicationForm(forms.Form):
    """P-M09A-A, pas 2: la sol·licitud «detectada» amb el responsable, el departament (i el centre
    de cost, si cal) i l'import previst."""

    responsible = forms.ModelChoiceField(
        label=_("Persona responsable"),
        queryset=Person.objects.none(),
        help_text=_("Qui té el rol de tresorer, junta o administrador. Rep els avisos."),
    )
    department = forms.ModelChoiceField(
        label=_("Departament"), queryset=Department.objects.filter(active=True).order_by("name")
    )
    cost_centre = forms.ModelChoiceField(
        label=_("Centre de cost"),
        queryset=CostCentre.selectable().order_by("department__name", "name"),
        required=False,
        help_text=_("Opcional. Ha de ser del departament triat."),
    )
    amount_requested_cents = EuroField(
        label=_("Import previst"), required=False, help_text=_("En euros. Opcional.")
    )

    def __init__(self, *args, people, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["responsible"].queryset = people.order_by("first_name", "last_name", "pk")


class SubmitForm(forms.Form):
    """P-M09A-C, pas 2 (RN-M09A-02 i 05): què cal per passar-la a «presentada»."""

    submitted_on = date_field(_("Data de presentació"))
    submission_ref = forms.CharField(label=_("Número de registre d'entrada"), max_length=60)
    amount_requested_cents = EuroField(label=_("Import demanat"), help_text=_("En euros."))
    expected_response_on = date_field(
        _("Resposta prevista"),
        required=False,
        help_text=_("Només si l'organisme no publica el termini de resolució."),
    )


class EligibilityForm(forms.Form):
    """P-M09A-B: la revisió d'una persona (RN-M09A-03), amb el que s'ha mirat de cada requisit."""

    status = forms.ChoiceField(
        label=_("Resultat"),
        choices=[
            ("", _("Tria'n un")),
            (GrantCall.Eligibility.ELIGIBLE, _("Elegible")),
            (GrantCall.Eligibility.NOT_ELIGIBLE, _("No elegible")),
        ],
    )
    notes = forms.CharField(
        label=_("Notes de la revisió"),
        max_length=4000,
        widget=forms.Textarea(attrs={"rows": 4}),
        help_text=_(
            "Cada requisit, complert, no complert o dubtós, i per què. No elegible tanca les "
            "sol·licituds detectades o en preparació."
        ),
    )


# T-M09A-20: les accions de la fitxa d'una sol·licitud després de presentar-la. Els serveis tornen a
# comprovar el permís, l'estat i les dates.
def _reason(label, required=True):
    return forms.CharField(
        label=label,
        required=required,
        max_length=2000,
        widget=forms.Textarea(attrs={"rows": 2}),
        help_text=NO_PERSONAL_DATA,
    )


class ReasonForm(forms.Form):
    """Tancar-la des de «denegada» o «justificada» (AJ8; nota opcional)."""

    reason = _reason(_("Nota (opcional)"), required=False)


class UndoForm(forms.Form):
    """AJ9: desfer l'últim canvi d'estat, sempre amb motiu."""

    reason = _reason(_("Motiu"))


class CopyForm(forms.Form):
    """P-M09A-G: la convocatòria on es copia la sol·licitud denegada."""

    call = forms.ModelChoiceField(label=_("Convocatòria"), queryset=GrantCall.objects.none())

    def __init__(self, *args, application, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["call"].queryset = GrantCall.objects.exclude(pk=application.call_id).order_by(
            "-pk"
        )


class RequirementForm(forms.Form):
    """AJ13 (CA-M09A-17 i 25): un requeriment de l'organisme o del club."""

    origin = forms.ChoiceField(label=_("Origen"), choices=GrantRequirement.Origin.choices)
    origin_reason = _reason(_("Motiu del club"), required=False)
    received_on = date_field(_("Rebut o obert el"))
    due_on = date_field(
        _("Data límit"),
        required=False,
        help_text=_("Si la deixes buida, la calcula el termini d'esmena de la convocatòria."),
    )
    description = _reason(_("Què demana"))
    responsible = forms.ModelChoiceField(
        label=_("Persona responsable"),
        queryset=Person.objects.none(),
        help_text=_("Rep els avisos fins que es respon."),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["origin_reason"].help_text = _("Obligatori si és del club.")
        self.fields["responsible"].queryset = responsible_people().order_by(
            "first_name", "last_name", "pk"
        )


class AnswerForm(forms.Form):
    answered_on = date_field(_("Respost el"))


class DueForm(forms.Form):
    """RN-M09A-22: canviar la data límit d'un requeriment, amb motiu."""

    due_on = date_field(_("Data límit nova"))
    reason = _reason(_("Motiu"))


class ExtensionForm(forms.Form):
    """RN-M09A-20: la pròrroga de la justificació d'aquesta sol·licitud, amb motiu."""

    extended_to = date_field(_("Justificació fins al"))
    reason = _reason(_("Motiu"))


class IncomeForm(forms.Form):
    """AJ6 (RN-M09A-09): un ingrés de l'ajut (bestreta o saldo)."""

    amount_cents = EuroField(label=_("Import rebut"), help_text=_("En euros."))
    account = forms.ModelChoiceField(
        label=_("Compte"), queryset=manual_payment_accounts(), empty_label=_("Tria un compte")
    )
    value_date = date_field(_("Data de valor"), validators=[not_future])
    department = forms.ModelChoiceField(  # L-M09-05
        label=_("Departament"),
        queryset=Department.objects.filter(active=True).order_by("name"),
        required=False,
        empty_label=_("El de la sol·licitud"),
        help_text=_("Si l'ajut cobreix dos departaments, registra un ingrés per a cadascun."),
    )
    key = forms.UUIDField(widget=forms.HiddenInput)  # un doble clic no fa dos ingressos


# T-M09A-20b (P-M09A-E; AJ5): la resolució de l'organisme. El fitxer el comprova i el desa xifrat
# `services.resolve` (tipus i mida, `validate_upload`).
def _resolution_file():
    return forms.FileField(
        label=_("Resolució de l'organisme"),
        help_text=_("PDF o imatge. Es desa xifrada i només l'obren el tresorer i la junta."),
    )


class GrantForm(forms.Form):
    amount_granted_cents = EuroField(label=_("Import concedit"), help_text=_("En euros."))
    resolved_on = date_field(_("Data de la resolució"))
    resolution = _resolution_file()


class DenyForm(forms.Form):
    reason = _reason(_("Motiu de la denegació"))
    resolved_on = date_field(_("Data de la resolució"))
    improvements = _reason(_("Què caldria millorar"))
    resolution = _resolution_file()


# ENC-009 (a3); D-35 (AJ7): lligar despeses a l'ajut. En una sol·licitud justificada, l'alta i la
# baixa porten un requeriment obert (RN-M09A-21); `justification` ho torna a comprovar tot.
class LinkRequirementForm(forms.Form):
    requirement = forms.ModelChoiceField(
        label=_("Requeriment obert"),
        queryset=GrantRequirement.objects.none(),
        required=False,
        empty_label=_("Cap"),
        help_text=_("Un cop justificada, només es canvia amb un requeriment obert."),
    )

    def __init__(self, *args, application, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["requirement"].queryset = application.requirements.filter(
            answered_on__isnull=True
        ).order_by("due_on", "pk")


class ExpenseLinkForm(LinkRequirementForm):
    expense = forms.ModelChoiceField(
        label=_("Despesa"),
        queryset=Expense.objects.none(),
        empty_label=_("Tria una despesa"),
        help_text=_(
            "Del departament de la sol·licitud o d'un que ja tingui un ingrés de l'ajut, dins el "
            "període subvencionable i no anul·lada."
        ),
    )
    amount_cents = EuroField(
        label=_("Import imputat"),
        help_text=_("En euros. Entre tots els ajuts, no pot passar de l'import de la despesa."),
    )
    field_order = ["expense", "amount_cents", "requirement"]

    def __init__(self, *args, application, **kwargs):
        super().__init__(*args, application=application, **kwargs)
        self.fields["expense"].queryset = eligible_expenses(application)
        self.fields["expense"].label_from_instance = lambda item: (
            f"{item.invoice_date:%d/%m/%Y} · {item.supplier} · {item.invoice_number or '—'} · "
            f"{item.description} · {euros(item.amount_cents)}"
        )
