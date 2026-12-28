"""Qui no és soci (alumnes, assistents, llicències d'un dia, comptes sense fitxa): el llistat i la
fitxa, sota P24 (RN-M01-109; decisions 126 i 134, ENC-138). Què veu cada compte: `non_members`.

Al llistat, només el que el permís cobreix: nom, correu, data d'alta i el que té per pagar. Mai el
document, la data de naixement, el telèfon ni l'adreça. Una persona anonimitzada (RGPD) hi surt amb
la seva referència, sense correu, i cap cerca no la troba. No hi surten la persona tècnica d'un
compte d'emergència ni qui té un compte d'administrador (P-1118 B, decisió 131).
"""

from types import SimpleNamespace

from django import forms
from django.db.models import Exists, OuterRef, Q, Sum
from django.db.models.functions import Coalesce
from django.http import Http404, HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _now
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from apps.accounts.models import Account
from apps.core import audit, charges, persons
from apps.core.listing import Listing, ListingForm, between, full_name, matches
from apps.core.models import Person
from apps.core.permissions import has_perm, permission_required, request_permissions

from .. import non_members, roster
from ..fees import UNPAID_CHARGE
from ..models import Member, MemberRequest
from ..permissions import P3A, P24, P25
from . import admin_member_sections as shared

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


@never_cache
@permission_required(P24)
@require_http_methods(["GET", "POST"])  # el POST només porta la cerca (ENC-120)
def non_members_view(request):
    form = NonMemberFilterForm(request, search_label=_("Nom o correu"), date_label=_("Data d'alta"))
    data = form.filters
    people = (
        non_members.people()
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


# --- La fitxa -------------------------------------------------------------------------------------


def _activities(request, who, vis, perms, shown):
    """AC7 i AC8, com a la fitxa del soci; sense P24, només les de les seves activitats."""
    from apps.activities.reports import enrolments_of  # el 02 importa el 01

    found = enrolments_of(who.person, viewer=request.user, perms=perms)
    if found is None:
        return None
    if not vis.full:
        found = found.filter(activity__responsible=request.user.person)
    found = list(found)
    return {"rows": found[:shown], "total": len(found)}


def _payments(request, who, vis, perms, shown):
    """B6: el que té per pagar i, com a la fitxa del soci, cada intent de pagament."""
    section = shared._payments(request, who, vis, perms, shown) if vis.full else None
    if section is None:
        return None
    unpaid = who.person.charges.filter(status__in=UNPAID_CHARGE).order_by("created_at", "pk")
    owed = [
        {
            "charge": charge,
            "amount": charges.euros(charge.amount_cents),
            "can_pay": who.person.status == Person.Status.ACTIVE
            and charges.can_record_manual_payment(request.user, charge, permissions=perms),
        }
        for charge in unpaid
    ]
    total = charges.euros(sum(row["charge"].amount_cents for row in owed))
    summary = _now("%(amount)s pendents") % {"amount": total} if owed else ""
    return section | {"owed": owed, "summary": summary}


SCREEN = shared.Screen(
    {
        "activitats": (
            _("Activitats i cursos"),
            "members/_member_activities.html",
            _activities,
        ),
        "pagaments": (_("Pagaments"), "members/_non_member_payments.html", _payments),
        "consentiments": (_("Consentiments"), "members/_member_consents.html", shared._consents),
    },
    "administration:non_member_detail",
    "administration:non_member_section",
)


def _open(request, pk):
    """El que se'n veu, la persona i els permisos. Si ja és sòcia, `None` i el soci: la seva fitxa
    és l'altra. Sense permís sobre la persona, «no trobat», com si no existís."""
    perms = request_permissions(request)
    if not any(has_perm(request.user, code, permissions=perms) for code in (P24, P25)):
        raise Http404
    member = Member.objects.filter(person_id=pk).first()
    if member is not None:
        if not has_perm(request.user, roster.LIST, permissions=perms):
            raise Http404
        return None, member, perms
    person = get_object_or_404(non_members.people(), pk=pk)
    vis = non_members.visibility_for(request.user, person, perms)
    if vis is None:
        from apps.activities.permissions import OUT_OF_SCOPE  # CA-M02-16

        audit.record(
            OUT_OF_SCOPE, actor=request.user, target=person,
            details={"permission": P25}, request=request,
        )  # fmt: skip
        raise Http404
    return vis, person, perms


def _who(person):
    """La persona, com les seccions compartides esperen el soci."""
    return SimpleNamespace(pk=person.pk, person=person, person_id=person.pk)


@never_cache
def non_member_view(request, pk):
    return _file(request, *_open(request, pk))  # el permís es comprova abans que el mètode


@require_GET
def _file(request, vis, person, perms):
    if vis is None:
        return redirect("administration:member_detail", person.pk)
    can_see_joins = vis.full and has_perm(request.user, P3A, permissions=perms)
    context = {
        "person": person,
        "vis": vis,
        "active": person.status == Person.Status.ACTIVE,
        "account": person.accounts.filter(kind=Account.Kind.PERSONAL).first() if vis.full else None,
        "document": roster.document_label(person) if vis.identity else "",
        # Sense C1, només la franja d'edat; la data no arriba a la plantilla (RN-M01-48).
        "birth_date": person.birth_date if vis.birth_date else None,
        "age_band": persons.age_band(person) if vis.full and not vis.birth_date else None,
        "pending_join": can_see_joins
        and person.member_requests.filter(
            kind=MemberRequest.Kind.JOIN, status=MemberRequest.Status.PENDING
        ).first(),
        "sections": shared.sections_for(request, _who(person), vis, perms, SCREEN),
    }
    return render(request, "members/non_member_detail.html", context)


@never_cache
def non_member_section_view(request, pk, key):
    vis, person, perms = _open(request, pk)
    if vis is None:
        raise Http404
    rows = shared.section_rows(request, _who(person), vis, perms, key, SCREEN)
    return rows if request.method == "GET" else HttpResponseNotAllowed(["GET"])
