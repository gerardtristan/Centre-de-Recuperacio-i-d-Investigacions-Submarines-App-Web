"""Pantalles d'administració del contacte (WP5 i WP8; P-M07-D, RN-M07-07 i 14). S'inclouen a
`accounts/admin_urls.py` des de `admin_urls.py`.

- Safata (WP5, `website.contact`): els missatges dels motius que té algun rol del compte
  (`contact.visible_to`), amb la barra comuna dels llistats (ENC-121); la fitxa, respondre i tancar
  amb motiu. Un missatge fora de l'abast és «no trobat», també en respondre'l o tancar-lo (ho tornen
  a mirar els serveis).
- Bloquejats (decisió 115; WP11 `website.contact_blocked.view`, com les dades bloquejades): la
  llista només mostra el motiu, les dates i l'estat; el contingut només surt a la resposta d'un POST
  amb un motiu, que queda al registre. Sense WP11, «no trobat».
- Motius (WP8, `website.contact_reasons`): crear, canviar el nom, l'ordre i els rols que el reben,
  i activar-lo o desactivar-lo. No s'esborra: els missatges hi apunten (PROTECT). Cada canvi
  queda al registre amb el valor anterior.
- Butlletí (WP6, `website.newsletter`; P-M07-F, CA-M07-08 i 10): la llista, redactar un esborrany
  amb vista prèvia i el nombre de destinataris, enviar-lo amb confirmació i els recomptes. Mai cap
  correu de subscriptor. Amb `website.newsletter_enabled` apagat, «no trobat».
- Subscriptors (WP7, `website.subscribers`; ENC-030 i 139): qui rep el butlletí o encara no ha
  confirmat, amb l'enllaç a la fitxa de qui fa servir el correu, i el CSV, amb registre.
"""

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from apps.core import audit, business_settings
from apps.core.listing import Listing, ListingForm, between, by_label, matches
from apps.core.models import Role
from apps.core.permissions import (
    active_role_codes,
    has_perm,
    permission_required,
    request_permissions,
    require_perm,
)
from apps.core.views.locked_data import ConsultForm
from apps.members import roster

from . import contact, newsletter
from .models import ContactMessage, ContactReason, Newsletter
from .models import NewsletterSubscription as Subscription

REASONS = "website.contact_reasons"  # WP8
ACTION_REASON = "website.contact_reason_changed"
INBOX = "administration:website_contact"
REASON_LIST = "administration:website_contact_reasons"


class ReplyForm(forms.Form):
    answer = forms.CharField(
        label=gettext_lazy("Resposta"), max_length=5000, widget=forms.Textarea(attrs={"rows": 6}),
        help_text=gettext_lazy("Surt per correu des de l'adreça del club."),
    )  # fmt: skip


class CloseForm(forms.Form):
    reason = forms.CharField(
        label=gettext_lazy("Motiu del tancament"), max_length=300,
        help_text=contact.CLOSE_REASON_HELP,
    )  # fmt: skip


class ReasonForm(forms.ModelForm):
    class Meta:
        model = ContactReason
        fields = ["name", "order", "roles", "active"]
        widgets = {"roles": forms.CheckboxSelectMultiple}
        help_texts = {
            "roles": gettext_lazy(
                "Els comptes d'aquests rols que poden veure el contacte reben l'avís i el veuen a "
                "la safata."
            ),
            "active": gettext_lazy("Un motiu inactiu no surt al formulari públic."),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["roles"].queryset = Role.objects.filter(is_management=True).order_by("pk")


def _visible_reasons(account):
    roles = active_role_codes(account)
    return ContactReason.objects.filter(roles__code__in=roles).distinct()


class InboxFilterForm(ListingForm):
    motiu = forms.ChoiceField(label=gettext_lazy("Motiu"), required=False)
    estat = forms.ChoiceField(
        label=gettext_lazy("Estat"), required=False,
        choices=[("", gettext_lazy("Tots")), *ContactMessage.Status.choices],
    )  # fmt: skip

    def __init__(self, request, reasons):
        super().__init__(
            request,
            search_label=gettext_lazy("Motiu, nom o correu"),
            date_label=gettext_lazy("Rebut"),
        )
        # Només els que li arriben: un altre no filtra ni diu si existeix.
        choices = [(str(r.pk), r.name) for r in reasons]
        self.fields["motiu"].choices = [("", gettext_lazy("Tots els motius")), *choices]


INBOX_ORDERS = {
    "data": ["created_at"],
    "motiu": ["reason__name"],
    "nom": ["name"],
    "estat": [by_label("status", ContactMessage.Status.choices)],
}


@never_cache
@require_http_methods(["GET", "POST"])  # el POST només porta la cerca (ENC-121)
def inbox_view(request):
    require_perm(request, contact.PERMISSION)
    reasons = list(_visible_reasons(request.user))
    form = InboxFilterForm(request, reasons)
    data = form.filters
    found = contact.visible_to(request.user).select_related("reason")
    found = found.filter(between(data, "created_at__date"))
    if data.get("motiu"):
        found = found.filter(reason=data["motiu"])
    if data.get("estat"):
        found = found.filter(status=data["estat"])
    if data.get("q"):  # el correu és a la fitxa, que obre qui veu la safata
        found = found.filter(matches(data["q"], "reason__name", "name", "email"))
    listing = Listing(request, form, found, orders=INBOX_ORDERS, default="-data")
    return listing.render("website/admin/contact_inbox.html", {"reasons": reasons})


def _message_page(request, message, *, reply_form=None, close_form=None):
    can_answer = message.status == ContactMessage.Status.NEW and has_perm(
        request.user, contact.PERMISSION, write=True, permissions=request_permissions(request)
    )
    context = {
        "message": message,
        "reply_form": (reply_form or ReplyForm()) if can_answer else None,
        "close_form": (close_form or CloseForm()) if can_answer else None,
    }
    return render(request, "website/admin/contact_message.html", context)


def _visible_or_404(request, pk):
    require_perm(request, contact.PERMISSION)
    return get_object_or_404(contact.visible_to(request.user).select_related("reason"), pk=pk)


@never_cache
@require_GET
def message_view(request, pk):
    return _message_page(request, _visible_or_404(request, pk))


def _act(request, pk, form_class, action, success):
    message = _visible_or_404(request, pk)
    require_perm(request, contact.PERMISSION, write=True)
    form = form_class(request.POST)
    if form.is_valid():
        try:
            action(message, form.cleaned_data)
        except ValidationError as error:  # ja respost o tancat (des d'una altra pestanya)
            messages.error(request, " ".join(error.messages))
            return redirect("administration:website_contact_message", message.pk)
        messages.success(request, success)
        return redirect(INBOX)
    key = "reply_form" if form_class is ReplyForm else "close_form"
    return _message_page(request, message, **{key: form})


@never_cache
@permission_required(contact.BLOCKED_PERMISSION)
@require_GET
def blocked_list_view(request):
    items = contact.blocked().order_by("finished_at", "pk")[:200]
    return render(request, "website/admin/contact_blocked_list.html", {"items": items})


@never_cache
@permission_required(contact.BLOCKED_PERMISSION)
@require_http_methods(["GET", "POST"])
def blocked_detail_view(request, pk):
    message = get_object_or_404(contact.blocked(), pk=pk)
    form = ConsultForm(request.POST if request.method == "POST" else None)
    shown = None
    if form.is_valid():
        try:
            shown = contact.consult_blocked(
                message, by=request.user, reason=form.cleaned_data["reason"], request=request
            )
        except ValidationError as exc:
            form.add_error("reason", exc)
    context = {"message": message, "form": form, "shown": shown}
    return render(request, "website/admin/contact_blocked_detail.html", context)


@never_cache
@require_POST
def reply_view(request, pk):
    return _act(
        request, pk, ReplyForm,
        lambda message, data: contact.reply(message, actor=request.user, answer=data["answer"]),
        _("Resposta enviada."),
    )  # fmt: skip


@never_cache
@require_POST
def close_view(request, pk):
    return _act(
        request, pk, CloseForm,
        lambda message, data: contact.close(message, actor=request.user, reason=data["reason"]),
        _("Missatge tancat."),
    )  # fmt: skip


@never_cache
@require_GET
def reasons_view(request):
    require_perm(request, REASONS)
    context = {
        "reasons": ContactReason.objects.prefetch_related("roles"),
        "can_edit": has_perm(request.user, REASONS, write=True),
    }
    return render(request, "website/admin/contact_reasons.html", context)


def _snapshot(reason) -> dict:
    if reason.pk is None:
        return {}
    roles = sorted(reason.roles.values_list("code", flat=True))
    return {"name": reason.name, "order": reason.order, "active": reason.active, "roles": roles}


@never_cache
@require_http_methods(["GET", "POST"])
def reason_edit_view(request, pk=None):
    require_perm(request, REASONS, write=True)
    reason = get_object_or_404(ContactReason, pk=pk) if pk else ContactReason()
    before = _snapshot(reason)  # abans del formulari: `is_valid` ja copia els valors nous
    form = ReasonForm(request.POST or None, instance=reason)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            reason = form.save()
            audit.record(
                ACTION_REASON, actor=request.user, target=reason, request=request,
                details={"before": before, "after": _snapshot(reason)},
            )  # fmt: skip
        messages.success(request, _("Motiu desat."))
        return redirect(REASON_LIST)
    return render(
        request, "website/admin/contact_reason_form.html", {"form": form, "reason": reason}
    )


# --- Butlletí (WP6) ---------------------------------------------------------------------------

NEWSLETTERS = "administration:website_newsletters"
SUBSCRIBER_ORDERS = {
    "data": ["date"],
    "correu": ["email"],
}


class NewsletterForm(forms.Form):
    subject = forms.CharField(label=gettext_lazy("Assumpte"), max_length=200)
    body = forms.CharField(
        label=gettext_lazy("Text"), max_length=20000, widget=forms.Textarea(attrs={"rows": 12}),
        help_text=gettext_lazy("Text pla: cada línia en blanc separa un paràgraf. L'enllaç de "
                               "baixa s'hi afegeix sol."),
    )  # fmt: skip


class SendForm(forms.Form):
    # P-1073 A i P-1233 B: les alternatives de `website.newsletter_alternatives` i, marcades, les
    # antigues que algú encara té, amb quants.
    preferences = forms.MultipleChoiceField(
        label=gettext_lazy("A qui arriba, segons la preferència que ha triat"),
        help_text=gettext_lazy("Entre parèntesis, quantes subscripcions l'han triada. Qui no n'ha "
                               "triat cap el rep sempre."),
        required=False, widget=forms.CheckboxSelectMultiple,
    )  # fmt: skip
    confirm = forms.BooleanField(
        label=gettext_lazy("Confirmo que l'envio ara: un butlletí enviat no es pot desfer."),
        error_messages={"required": gettext_lazy("Cal confirmar l'enviament.")},
    )

    def __init__(self, *args, counts: dict, **kwargs):
        super().__init__(*args, **kwargs)
        field = self.fields["preferences"]
        current = newsletter.alternatives()
        old = _("preferència antiga")
        field.choices = [
            (name, f"{name} ({total})" if name in current else f"{name} ({total}) · {old}")
            for name, total in counts.items()
        ]
        field.initial = list(counts)
        if not counts:
            del self.fields["preferences"]


DRAFTS = "esborrany"  # MAN-91: `?estat=esborrany`, on porta «Per fer ara»


def _newsletter_access(request, *, write=False):
    if not business_settings.get(newsletter.ENABLED):
        raise Http404
    require_perm(request, newsletter.PERMISSION, write=write)


@never_cache
@require_GET
def newsletters_view(request):
    _newsletter_access(request)
    shown = DRAFTS if request.GET.get("estat") == DRAFTS else ""
    context = {
        "newsletters": newsletter.drafts() if shown else Newsletter.objects.all(),
        "shown": shown,
        "can_write": has_perm(request.user, newsletter.PERMISSION, write=True),
        "can_see_subscribers": has_perm(request.user, newsletter.SUBSCRIBERS),
    }
    return render(request, "website/admin/newsletters.html", context)


class SubscriberFilterForm(ListingForm):
    estat = forms.ChoiceField(
        label=gettext_lazy("Estat"), required=False,
        choices=[("", Subscription.Status.CONFIRMED.label),
                 (Subscription.Status.PENDING.value, Subscription.Status.PENDING.label)],
    )  # fmt: skip


@never_cache
@require_http_methods(["GET", "POST"])
def subscribers_view(request):
    """WP7 (ENC-030 i 139): el llistat i, amb el botó, el fitxer amb les files filtrades. El servei
    torna a mirar el permís. Hi arriben dos formularis: la barra (ENC-121), que sempre envia
    l'ordre, i el botó. Amb un filtre no vàlid o amb els pendents (P-1287) no hi ha fitxer: surt el
    llistat."""
    everyone = newsletter.subscribers(request.user)
    form = SubscriberFilterForm(
        request, search_label=gettext_lazy("Correu"), date_label=gettext_lazy("Data")
    )
    filters = form.filters
    shows_pending = filters.get("estat") == Subscription.Status.PENDING
    exports = request.method == "POST" and "ordre" not in request.POST
    if exports and not form.errors and not shows_pending:
        content = newsletter.export_subscribers(actor=request.user, data=filters, request=request)
        response = HttpResponse(content, content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="subscriptors-butlleti.csv"'
        return response
    pending = Subscription.objects.filter(status=Subscription.Status.PENDING).count()
    listing = Listing(
        request, form, newsletter.subscribers(request.user, filters),
        orders=SUBSCRIBER_ORDERS, default="-data",
    )  # fmt: skip
    persons = newsletter.persons_by_email(row.email for row in listing.page)
    # Amb «dades mínimes», la fitxa del soci no ensenya el correu: l'enllaç diria de qui és.
    member_email = roster.visibility_for(request.user, request_permissions(request)).full
    for row in listing.page:
        person = persons.get(row.email)
        row.person = person if member_email or not hasattr(person, "member") else None
    context = {
        "pending": pending,
        "any": pending or everyone.exists(),
        "shows_pending": shows_pending,
    }
    return listing.render("website/admin/subscribers.html", context)


def _newsletter_page(request, item, form, send_form=None):
    context = {"item": item, "form": form, "send_form": send_form}
    if item is not None and item.status == Newsletter.Status.SENT:
        context["counts"] = newsletter.counts(item, actor=request.user)
    elif item is not None:
        context["recipients"] = newsletter.recipients_count(request.user)
        context["send_form"] = send_form or SendForm(
            counts=newsletter.preference_counts(request.user)
        )
    return render(request, "website/admin/newsletter_form.html", context)


@never_cache
@require_http_methods(["GET", "POST"])
def newsletter_edit_view(request, pk=None):
    _newsletter_access(request)
    item = get_object_or_404(Newsletter, pk=pk) if pk else None
    if item is not None and item.status == Newsletter.Status.SENT:
        if request.method == "POST":
            raise Http404
        return _newsletter_page(request, item, None)  # els recomptes: n'hi ha prou amb veure
    _newsletter_access(request, write=True)
    initial = {"subject": item.subject, "body": item.body} if item else None
    form = NewsletterForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        try:
            item = newsletter.save_draft(actor=request.user, newsletter=item, **form.cleaned_data)
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, _("Esborrany desat."))
            return redirect("administration:website_newsletter_edit", item.pk)
    return _newsletter_page(request, item, form)


@never_cache
@require_POST
def newsletter_send_view(request, pk):
    _newsletter_access(request, write=True)
    item = get_object_or_404(Newsletter, pk=pk)
    form = SendForm(request.POST, counts=newsletter.preference_counts(request.user))
    if not form.is_valid():
        initial = {"subject": item.subject, "body": item.body}
        return _newsletter_page(request, item, NewsletterForm(initial=initial), form)
    try:
        total = newsletter.send(
            item, actor=request.user, preferences=form.cleaned_data.get("preferences"),
            request=request,
        )  # fmt: skip
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
        return redirect("administration:website_newsletter_edit", item.pk)
    messages.success(request, _("Butlletí a la cua per a %(n)s destinataris.") % {"n": total})
    return redirect(NEWSLETTERS)
