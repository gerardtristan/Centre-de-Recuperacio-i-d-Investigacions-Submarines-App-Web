"""Qui no és soci (alumnes, assistents, llicències d'un dia, comptes sense fitxa): el llistat i la
fitxa, sota P24 (RN-M01-109; decisions 126 i 134, ENC-138). Què veu cada compte: `non_members`.

Al llistat, només el que el permís cobreix: nom, correu, data d'alta i el que té per pagar. Mai el
document, la data de naixement, el telèfon ni l'adreça. Una persona anonimitzada (RGPD) hi surt amb
la seva referència, sense correu, i cap cerca no la troba. No hi surten la persona tècnica d'un
compte d'emergència ni qui té un compte d'administrador (P-1118 B, decisió 131).
"""

from types import SimpleNamespace

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Q, Sum
from django.db.models.functions import Coalesce
from django.http import Http404, HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _now
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from apps.accounts import invitations
from apps.core import audit, business_settings, charges, guest_links, persons
from apps.core.listing import Listing, ListingForm, between, full_name, matches
from apps.core.models import Person
from apps.core.permissions import has_perm, permission_required, request_permissions

from .. import join, member_edit, non_members, roster
from ..fees import UNPAID_CHARGE
from ..models import Member
from ..permissions import M2, P2, P3A, P24, P25
from . import admin_member_sections as shared

CERTIFICATIONS = "activities.certifications.manage"  # AC29, del 02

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
    if data.get("sense_compte"):  # els mateixos que a «Pagaments de persones sense compte»
        people = people.filter(pk__in=guest_links.without_account())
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


def _more(first, total) -> str:
    """La línia plegada: la primera fila i quantes n'hi ha més."""
    more = _now(" · %(n)s més") % {"n": total - 1} if total > 1 else ""
    return f"{first}{more}"


def _licences(request, who, vis, perms, shown):
    """LC4 i, per a la caducitat i el número, C6: ho decideix el llistat del 06."""
    from apps.licences import listing  # el 06 importa el 01

    if not vis.full or not has_perm(request.user, listing.LIST_PERMISSION, permissions=perms):
        return None
    found = listing.found(request.user).filter(person=who.person).order_by("-starts_on", "-pk")
    total = found.count()
    rows = listing.rows(request.user, found[:shown])
    return {
        "rows": rows,
        "total": total,
        "details": has_perm(request.user, listing.DETAILS_FIELD, permissions=perms),
        "summary": _more(rows[0].licence_type, total) if rows else _now("Cap llicència"),
    }


def _certifications(request, who, vis, perms, shown):
    """AC29; carregar-les i verificar-les es fa a la pantalla del 02, que ho torna a comprovar."""
    from apps.activities import certifications  # el 02 importa el 01

    if not vis.full or not has_perm(request.user, CERTIFICATIONS, permissions=perms):
        return None
    found = [
        {"certification": c, "origin": certifications.ORIGIN_LABELS[certifications.origin(c)]}
        for c in certifications.of(who.person, with_rejected=True)
    ]
    return {
        "rows": found[:shown],
        "total": len(found),
        "summary": _more(found[0]["certification"], len(found)) if found else _now("Cap titulació"),
    }


SCREEN = shared.Screen(
    {
        "activitats": (
            _("Activitats i cursos"),
            "members/_member_activities.html",
            _activities,
        ),
        "pagaments": (_("Pagaments"), "members/_non_member_payments.html", _payments),
        "llicencies": (_("Llicències"), "members/_non_member_licences.html", _licences),
        "titulacions": (
            _("Titulacions"),
            "members/_non_member_certifications.html",
            _certifications,
        ),
        "consentiments": (_("Consentiments"), "members/_member_consents.html", shared._consents),
    },
    "administration:non_member_detail",
    "administration:non_member_section",
)


def open_file(request, pk):
    """El que se'n veu, la persona i els permisos. Si ja és sòcia, `None` i el soci: la seva fitxa
    és l'altra. Sense permís sobre la persona, «no trobat», com si no existís."""
    perms = request_permissions(request)
    if not any(has_perm(request.user, code, permissions=perms) for code in (P24, P25)):
        raise Http404
    # A `?persona=` hi pot haver qualsevol text, i un número que no cap a la base de dades.
    if not str(pk).isdecimal() or len(str(pk)) > 18:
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


def _newsletter(request, person, vis, perms) -> bool | None:
    """Si rep el butlletí al correu de la fitxa; `None` (no es diu) amb el butlletí apagat o sense
    el permís dels subscriptors, WP7 (P-1279)."""
    from apps.website import newsletter  # el 07 importa el 01

    if not (vis.full and person.contact_email and business_settings.get(newsletter.ENABLED)):
        return None
    if not has_perm(request.user, newsletter.SUBSCRIBERS, permissions=perms):
        return None
    return newsletter.receives_newsletter(person.contact_email)


def _who(person):
    """La persona, com les seccions compartides esperen el soci."""
    return SimpleNamespace(pk=person.pk, person=person, person_id=person.pk)


@never_cache
def non_member_view(request, pk):
    return _file(request, *open_file(request, pk))  # el permís es comprova abans que el mètode


@require_GET
def _file(request, vis, person, perms):
    if vis is None:
        return redirect("administration:member_detail", person.pk)
    who = _who(person)
    active = person.status == Person.Status.ACTIVE
    # Només qui veu les sol·licituds sap que n'hi ha una; el servei no en crea mai cap segona.
    pending = vis.full and has_perm(request.user, P3A, permissions=perms) and join.pending(person)
    account = invitations.account_status(person) if vis.full else None
    can_resend = active and vis.full and invitations.can_resend(request.user, perms)
    context = {
        "person": person,
        "vis": vis,
        "active": active,
        "account": account,
        # ENC-140: per què no se li pot enviar només ho veu qui l'enviaria: hi pot dir si té menys
        # de 14 anys, i sense C1 només es veu la franja d'edat (RN-M01-48).
        "why_not": account.reason if can_resend else "",
        "can_invite": can_resend and not account.has_account and not account.reason,
        "document": roster.document_label(person) if vis.identity else "",
        # Sense C1, només la franja d'edat; la data no arriba a la plantilla (RN-M01-48).
        "birth_date": person.birth_date if vis.birth_date else None,
        "age_band": persons.age_band(person) if vis.full and not vis.birth_date else None,
        "pending_join": pending,
        "newsletter": _newsletter(request, person, vis, perms) if active else None,
        # «Edita les dades» (M2) i «Fes-lo soci» (P2): la ruta i el servei ho tornen a comprovar.
        "can_edit": active and bool(non_members.editable_fields(request.user, vis, perms)),
        "can_join": active
        and vis.full
        and not pending
        and has_perm(request.user, P2, write=True, permissions=perms),
        "member": who,
        "sections": shared.sections_for(request, who, vis, perms, SCREEN),
    }
    return render(request, "members/non_member_detail.html", context)


@never_cache
@permission_required(M2, write=True)
@require_http_methods(["GET", "POST"])
def non_member_edit_view(request, pk):
    """M2 i P24. El servei torna a comprovar el permís i els camps; un camp que el compte no pot
    veure no hi surt, i si la petició el porta, s'ignora."""
    vis, person, perms = open_file(request, pk)
    if vis is None:  # ha passat a ser sòcia mentre s'editava
        messages.error(request, _("Aquesta persona ja és sòcia: edita-la des d'aquí."))
        return redirect("administration:member_detail", person.pk)
    fields = non_members.editable_fields(request.user, vis, perms)
    if not fields:
        raise Http404
    form = member_edit.MemberDataForm(
        request.POST or None, person=person, fields=fields,
        may_lack=("last_name", "contact_email", "phone"),
    )  # fmt: skip
    if request.method == "POST" and form.is_valid():
        try:
            changed = non_members.edit(
                person, by=request.user, fields=form.person_fields(), request=request
            )
        except ValidationError as error:
            form.add_error(None, error)
        else:
            if changed:
                messages.success(request, _("Canvis desats. Queden al registre d'activitat."))
            else:
                messages.info(request, _("No hi havia cap canvi per desar."))
            response = redirect("administration:non_member_detail", person.pk)
            response.status_code = 303
            return response
    context = {
        "person": person,
        "form": form,
        "anonymised": person.status != Person.Status.ACTIVE,
        "back_url": reverse("administration:non_member_detail", args=[person.pk]),
    }
    return render(request, "members/member_edit.html", context)


@never_cache
def non_member_section_view(request, pk, key):
    vis, person, perms = open_file(request, pk)
    if vis is None:
        raise Http404
    rows = shared.section_rows(request, _who(person), vis, perms, key, SCREEN)
    return rows if request.method == "GET" else HttpResponseNotAllowed(["GET"])
