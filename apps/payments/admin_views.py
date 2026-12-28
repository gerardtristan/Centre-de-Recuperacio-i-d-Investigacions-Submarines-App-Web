"""Pantalles de pagaments de l'administració (05a). «Mètodes i mandats» (T-M05a-14; C6 de
M05a-3; A4 i A9 de M05a-4; RN-M05a-06; wireframe `admin.html#vista-pagaments-mandats`).

- Permís A4 (`payments.mandates.view`) al servidor; sense, «no trobat». Ruta d'administració, amb
  TOTP. Només lectura: l'únic formulari és la barra del llistat (ENC-121; `core.listing`), i el seu
  POST només porta la cerca, els filtres, l'ordre i la pàgina.
- El servidor tria les columnes per l'abast: amb «Cons.» només surt «té mètode: sí/no» i no es
  consulta, no es busca ni s'ordena per cap mandat ni targeta. Amagar columnes a la plantilla no
  és el control.
- L'IBAN, emmascarat (país i quatre darrers, P-121: «…»). No es desxifra mai: el text xifrat ni
  tan sols es llegeix de la base de dades (A9, 044). Revocar (A6, C8): `mandate_revoke_view`.
"""

from django import forms
from django.contrib import messages
from django.db.models import OuterRef, Subquery
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core.listing import Listing, ListingForm, between
from apps.core.permissions import READ_ONLY_SCOPES, has_perm, permission_required, require_perm
from apps.members.models import Member

from . import campaigns, mandates, tasks
from .listings import NAMES, search
from .models import FeeMethod, FeePaymentPreference, SepaMandate

VIEW = "payments.mandates.view"  # A4
NO_ANSWER = "none"


class MethodFilterForm(ListingForm):
    metode = forms.ChoiceField(
        label=_("Mètode"),
        required=False,
        choices=[("", _("Tots")), *FeeMethod.choices, (NO_ANSWER, _("Sense resposta"))],
    )

    def __init__(self, request, *, full, names):
        if full:
            label = _("Soci, número o mandat") if names else _("Número de soci o mandat")
        else:
            label = _("Nom o número de soci") if names else _("Número de soci")
        super().__init__(
            request, search_label=label, date_label=_("Data de signatura") if full else None
        )
        if not full:
            del self.fields["metode"]


def _members(data, *, full, names):
    """Els socis actius dels filtres. El mandat és el de la fila: el darrer (P-305 B)."""
    members = Member.objects.filter(status=Member.Status.ACTIVE).select_related("person")
    fields = []
    if full:
        last = SepaMandate.objects.filter(member=OuterRef("pk")).order_by("-pk")
        members = members.alias(
            mandate_reference=Subquery(last.values("reference")[:1]),
            signed_at=Subquery(last.values("signed_at")[:1]),
        ).filter(between(data, "signed_at__date"))
        fields = ["mandate_reference"]  # mai el compte: ni l'IBAN ni els quatre darrers
        if chosen := data.get("metode"):
            answers = FeePaymentPreference.objects.values("member")
            members = (
                members.exclude(pk__in=answers)
                if chosen == NO_ANSWER
                else members.filter(pk__in=answers.filter(method=chosen))
            )
    person = "person__" if names else None
    return search(members, data.get("q"), *fields, person=person, number="member_number")


@never_cache
@permission_required(VIEW)
@require_http_methods(["GET", "POST"])  # el POST només porta la cerca (ENC-121)
def mandates_view(request):
    full = require_perm(request, VIEW) not in READ_ONLY_SCOPES
    names = has_perm(request.user, NAMES)
    form = MethodFilterForm(request, full=full, names=names)
    orders = {"soci": ["person__last_name", "person__first_name"]}
    if full:
        orders["signatura"] = ["signed_at"]
    listed = _members(form.filters, full=full, names=names)
    # ENC-132: «Mètode de pagament» de la fitxa del soci porta aquí, només amb la seva fila. No és
    # cap camp de la barra: una cerca nova torna a mirar tots els socis.
    chosen = request.GET.get("soci", "")
    if one := chosen.isdecimal() and len(chosen) <= 18:
        listed = listed.filter(pk=chosen)
    found = Listing(request, form, listed, orders=orders, default="-signatura" if full else "soci")
    found.filtered |= one  # «Treu els filtres» torna al llistat sencer
    members = list(found.page)
    preferences = {
        p.member_id: p
        for p in FeePaymentPreference.objects.filter(member__in=members).select_related(
            "saved_card"
        )
    }
    mandates = {}
    if full:
        # P-305 B: el darrer de cada soci, amb el seu estat. Si en té un d'actiu, sempre és aquest.
        mandates = {
            m.member_id: m
            for m in SepaMandate.objects.filter(member__in=members)
            .order_by("member_id", "-pk")
            .distinct("member_id")
            .select_related("bank_account")
            .defer("bank_account__iban_ciphertext")
        }
    rows = []
    for member in members:
        preference = preferences.get(member.pk)
        row = {"member": member, "has_method": preference is not None}
        if full:
            saved = preference is not None and preference.method == FeeMethod.SAVED_CARD
            card = preference.saved_card if saved else None
            row.update(preference=preference, mandate=mandates.get(member.pk), card=card)
        rows.append(row)
    context = {
        "rows": rows,
        "full": full,
        "total": Member.objects.filter(status=Member.Status.ACTIVE).count(),
        "can_revoke": full and has_perm(request.user, REVOKE, write=True),
    }
    return found.render("payments/mandates.html", context)


# --- Campanya de mandats (T-M05a-13; C5 de M05a-3; A5; P-M05a-E; wireframe
# `admin.html#vista-pagaments-campanya`). Veure els recomptes demana A4; obrir, enviar i tancar,
# A5 (`payments.campaign.send`), comprovat al servidor. Enviar i tancar es confirmen: el primer
# POST només mostra la confirmació. Les invitacions surten per la cua. Cap nom ni dada bancària.

SEND = "payments.campaign.send"  # A5
CAMPAIGN_ERRORS = {
    campaigns.SigningDisabled: _("La signatura del mandat no està activada: no s'envia res."),
    campaigns.NotReady: _("Falta l'identificador de creditor o el text de la invitació publicat."),
    campaigns.AlreadyOpen: _("Ja hi ha una campanya oberta."),
    campaigns.Closed: _("La campanya ja és tancada."),
}


class OpenCampaignForm(forms.Form):
    name = forms.CharField(label=_("Nom de la campanya"), max_length=120)


def _campaign_action(request, campaign):
    """Torna el pas a confirmar ("send" o "close") o None si l'acció s'ha fet."""
    action = request.POST.get("action")
    if action == "open":
        form = OpenCampaignForm(request.POST)
        if form.is_valid():
            campaigns.open_campaign(form.cleaned_data["name"], by=request.user)
            messages.success(request, _("Campanya oberta. Revisa-la i envia les invitacions."))
        else:
            messages.error(request, _("Escriu el nom de la campanya."))
    elif action in ("send", "close") and campaign is None:
        raise campaigns.Closed
    elif action in ("send", "close") and request.POST.get("confirm") != "1":
        return action
    elif action == "send":
        campaigns.check_can_send(campaign)
        # Dins de la transacció de la petició, com `mail.queue_email`: si falla, no queda cap feina.
        tasks.send_campaign_invitations.defer(campaign_id=campaign.pk, account_id=request.user.pk)
        messages.success(request, _("Les invitacions s'estan enviant per la cua de correu."))
    elif action == "close":
        campaigns.close_campaign(campaign, by=request.user)
        messages.success(request, _("Campanya tancada: no s'enviarà cap recordatori més."))
    return None


@never_cache
@permission_required(VIEW)
@require_http_methods(["GET", "POST"])
def campaign_view(request):
    campaign = campaigns.open_campaign_now()
    can_send = has_perm(request.user, SEND, write=True)
    confirm = None
    if request.method == "POST":
        require_perm(request, SEND, write=True)
        try:
            confirm = _campaign_action(request, campaign)
        except tuple(CAMPAIGN_ERRORS) as error:
            messages.error(request, CAMPAIGN_ERRORS[type(error)])
        if confirm is None:
            return redirect("administration:payments_campaign")
    pending = campaigns.to_invite(campaign)
    without_email = sum(1 for _member, address in pending if not address)
    context = {
        "campaign": campaign,
        "status": campaigns.campaign_status(campaign),
        "answered": campaign is not None
        and campaign.recipients.filter(answered_at__isnull=False).exists(),
        "to_invite": len(pending) - without_email,
        "without_email": without_email,
        "reminder_days": campaigns.reminder_days(),
        "blocked": campaigns.blocking_reason(),
        "can_send": can_send,
        "confirm": confirm,
        "form": OpenCampaignForm(),
    }
    return render(request, "payments/campaign.html", context)


# --- Revocar un mandat a petició escrita (T-M05a-10; A6; P-M05a-C). Permís A6 al servidor; sense,
# «no trobat». Motiu obligatori (la petició del soci) i pàgina de confirmació; sense tornar a
# demanar el codi TOTP (P-133, opció per defecte). Un compte d'administrador no revoca el seu
# propi mandat des d'aquí (M05a-4, «Per objecte»): ho fa des del compte personal.
REVOKE = "payments.mandates.revoke"  # A6


class RevokeForm(forms.Form):
    reason = forms.CharField(
        label=_("Motiu"),
        max_length=200,
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text=_(
            "La petició escrita del soci (per exemple, el correu i la data). Queda al mandat i "
            "al registre d'activitat. No hi escriguis dades de salut."
        ),
        error_messages={"required": _("Cal el motiu.")},
    )


@never_cache
@permission_required(REVOKE, write=True)
@require_http_methods(["GET", "POST"])
def mandate_revoke_view(request, mandate_id):
    mandate = get_object_or_404(
        SepaMandate.objects.select_related("member__person", "bank_account").defer(
            "bank_account__iban_ciphertext"
        ),
        pk=mandate_id,
        status=SepaMandate.Status.ACTIVE,
    )
    own = mandate.member.person_id == request.user.person_id
    form = RevokeForm(request.POST or None)
    if request.method == "POST" and not own and form.is_valid():
        mandates.revoke_mandate(mandate.member, by=request.user, reason=form.cleaned_data["reason"])
        messages.success(
            request,
            _("Mandat %(reference)s revocat. El soci pagarà cada quota quan es generi.")
            % {"reference": mandate.reference},
        )
        return redirect("administration:payments_mandates")
    context = {"mandate": mandate, "form": form, "own": own}
    return render(request, "payments/mandate_admin_revoke.html", context)
