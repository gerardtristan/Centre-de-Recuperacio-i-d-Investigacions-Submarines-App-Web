"""R18-12 (P-1108; RN-M01-109; decisió 126): les persones sense fitxa de soci (alumnes, convidats,
llicències d'un dia, comptes sense fitxa), en una pantalla de només lectura sota el permís P24.

No és un tipus de soci: cap acció d'edició ni de conversió. Només el que el permís cobreix: nom,
correu, activitats i pagaments. Mai el document, la data de naixement, el telèfon ni l'adreça. Una
persona anonimitzada (RGPD) hi surt amb la seva referència i sense correu. No hi surten la persona
tècnica d'un compte d'emergència ni qui té un compte d'administrador (P-1118 B, decisió 131). Les
dades segueixen el bloqueig i l'anonimització de la P-941.
"""

from django.core.paginator import Paginator
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from apps.accounts.models import Account
from apps.core.models import Person
from apps.core.permissions import permission_required

from ..permissions import P24

PER_PAGE = 50


@never_cache
@permission_required(P24)
@require_GET
def non_members_view(request):
    people = (
        Person.objects.filter(member__isnull=True)
        .exclude(origin=Person.Origin.TECHNICAL)
        .exclude(accounts__kind=Account.Kind.ADMIN)
        .select_related("member")  # ENC-122: l'etiqueta `persona` no fa cap consulta per fila
        .prefetch_related("activity_enrolments__activity", "charges")
        .order_by("last_name", "first_name", "pk")
    )
    page = Paginator(people, PER_PAGE).get_page(request.GET.get("pagina"))
    return render(request, "members/non_members.html", {"page": page})
