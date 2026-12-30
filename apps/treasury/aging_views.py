"""«Pendents per antiguitat» (ENC-166 b; decisió 134): els càrrecs pendents i retornats, repartits
en trams (`aging`), amb el recompte i l'import de cada un. T1; el nom de qui ha de pagar només
arriba a la pantalla, a la cerca i a l'ordre amb P4 (P-247). Només lectura, i cap IBAN."""

from django import forms
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core.charges import euros
from apps.core.listing import Listing, ListingForm
from apps.core.models import Charge
from apps.core.permissions import has_perm, permission_required
from apps.members.physical_cards import concept_field
from apps.payments.listings import NAMES, person_name, search

from . import aging

VIEW = "treasury.view"  # T1
S = Charge.Status


class AgingForm(ListingForm):
    tram = forms.ChoiceField(label=_("Antiguitat"), required=False)
    estat = forms.ChoiceField(
        label=_("Estat"),
        required=False,
        choices=[
            ("", _("Pendents i retornats")),
            (S.PENDING.value, _("Pendents")),
            (S.RETURNED.value, _("Retornats")),
        ],
    )

    def __init__(self, request, *, names, buckets):
        label = (
            _("Persona, concepte, import o referència")
            if names
            else _("Concepte, import o referència")
        )
        super().__init__(request, search_label=label)
        self.fields["tram"].choices = [
            ("", _("Tots els trams")),
            *((str(bucket.number), bucket.label) for bucket in buckets),
        ]


@never_cache
@permission_required(VIEW)
@require_http_methods(["GET", "POST"])  # el POST només porta la cerca (ENC-120)
def aging_view(request):
    today, names = timezone.localdate(), has_perm(request.user, NAMES)
    charges, buckets = aging.aging(today)
    form = AgingForm(request, names=names, buckets=buckets)
    data = form.filters
    charges = charges.alias(shown_concept=concept_field("", names))  # P-1295
    if data.get("tram"):
        charges = charges.filter(bucket=int(data["tram"]))
    if data.get("estat"):
        charges = charges.filter(status=data["estat"])
    charges = search(
        charges, data.get("q"), "shown_concept",
        person="person__" if names else None, amount="amount_cents",
        charges=lambda pk: Q(pk=pk),
    )  # fmt: skip
    orders = {
        "antiguitat": ["counts_from"],  # la data més llunyana, primer: la que fa més dies
        "concepte": ["shown_concept"],
        "import": ["amount_cents"],
    }
    if names:
        orders["persona"] = [person_name("person__")]
    charges = charges.select_related("person__member")
    found = Listing(request, form, charges, orders=orders, default="antiguitat")
    total = sum(bucket.cents for bucket in buckets)
    context = {
        "names": names,
        # `share` és el tant per cent del total: és l'amplada de la barra del tram (mínim 1).
        "buckets": [
            {
                "bucket": b,
                "amount": euros(b.cents),
                "share": max(1, round(100 * b.cents / total)) if b.cents else 0,
            }
            for b in buckets
        ],
        "chosen": data.get("tram", ""),
        "total": euros(total),
        "count": sum(bucket.count for bucket in buckets),
        "rows": [
            {
                "charge": charge,
                "amount": euros(charge.amount_cents),
                "days": max((today - charge.counts_from).days, 0),
            }
            for charge in found.page
        ],
    }
    return found.render("treasury/aging.html", context)
