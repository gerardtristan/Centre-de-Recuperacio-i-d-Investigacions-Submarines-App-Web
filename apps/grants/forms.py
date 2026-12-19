"""Formularis de les pantalles dels ajuts (T-M09A-18). Només recullen les dades (imports en
euros, desats en cèntims); els serveis tornen a comprovar totes les regles."""

from django import forms
from django.utils.translation import gettext_lazy as _

from apps.activities.forms import EuroField, date_field
from apps.core.models import Department, Person
from apps.treasury.models import CostCentre

from .models import GrantCall
from .services import CALL_FIELDS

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
