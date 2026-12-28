"""Qui no és soci (alumnes, assistents, llicències d'un dia, comptes sense fitxa): el llistat, sota
P24 (RN-M01-109; decisions 126 i 134, ENC-138).

Només el que el permís cobreix: nom, correu, data d'alta i el que té per pagar. Mai el document, la
data de naixement, el telèfon ni l'adreça. Una persona anonimitzada (RGPD) hi surt amb la seva
referència, sense correu, i cap cerca no la troba. No hi surten la persona tècnica d'un compte
d'emergència ni qui té un compte d'administrador (P-1118 B, decisió 131).
"""

from django import forms
from django.db.models import Exists, OuterRef, Q, Sum
from django.db.models.functions import Coalesce
from django.shortcuts import redirect
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from apps.accounts.models import Account
from apps.core.listing import Listing, ListingForm, between, full_name, matches
from apps.core.models import Person
from apps.core.permissions import permission_required

from ..fees import UNPAID_CHARGE
from ..permissions import P24

ORDERS = {
    "nom": ["last_name", "first_name"],
    "alta": ["created_at"],
    "pagaments": ["owed_cents"],
}


class NonMemberFilterForm(ListingForm):
    pagaments = forms.ChoiceField(
        label=_("Pagaments"),
        required=False,
        choices=[("", _("Tots")), ("pendents", _("Pendents")), ("al-dia", _("Al dia"))],
    )
    sense_compte = forms.BooleanField(label=_("Sense compte"), required=False)


def non_members():
    return (
        Person.objects.filter(member__isnull=True)
        .exclude(origin=Person.Origin.TECHNICAL)
        .exclude(accounts__kind=Account.Kind.ADMIN)
    )


@never_cache
@permission_required(P24)
@require_http_methods(["GET", "POST"])  # el POST només porta la cerca (ENC-120)
def non_members_view(request):
    form = NonMemberFilterForm(request, search_label=_("Nom o correu"), date_label=_("Data d'alta"))
    data = form.filters
    people = (
        non_members()
        .filter(between(data, "created_at__date"))
        .annotate(
            owed_cents=Coalesce(
                Sum("charges__amount_cents", filter=Q(charges__status__in=UNPAID_CHARGE)), 0
            )
        )
    )
    if data.get("pagaments"):
        owes = Q(owed_cents__gt=0)
        people = people.filter(owes if data["pagaments"] == "pendents" else ~owes)
    if data.get("sense_compte"):  # els mateixos que a «Enllaços de convidat» (`guest_links`)
        personal = Account.objects.filter(person=OuterRef("pk"), kind=Account.Kind.PERSONAL)
        people = people.filter(~Exists(personal), status=Person.Status.ACTIVE)
    if text := data.get("q"):
        people = people.alias(full_name=full_name("")).filter(
            matches(text, "full_name", "contact_email"), status=Person.Status.ACTIVE
        )
    # ENC-122: amb `member` carregat, l'etiqueta `persona` no fa cap consulta per fila.
    found = Listing(request, form, people.select_related("member"), orders=ORDERS, default="-alta")
    return found.render("members/non_members.html", {})


@never_cache
@permission_required(P24)
@require_GET
def old_address_view(request):
    return redirect("administration:non_members")
