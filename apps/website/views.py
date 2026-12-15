"""Vistes públiques del 07 (RN-M07-01: declarades amb `login_not_required`, amb CSRF).

Contacte (T-M07-11; P-M07-D, CA-M07-11): «no trobat» mentre `website.contact_enabled` és apagat
(P-486). POST, 303 i GET: la resposta és sempre la mateixa, també per a un robot o un origen
limitat, que no desen res.

Butlletí (T-M07-13; P-M07-E, CA-M07-06, 07, 09 i 10): «no trobat» mentre
`website.newsletter_enabled` és apagat (P-42). Subscriure's respon igual per a tothom (RN-M07-08);
confirmar i donar-se de baixa funcionen sense sessió amb l'enllaç del correu.
"""

from functools import wraps

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_not_required
from django.db import transaction
from django.http import Http404, HttpResponse
from django.shortcuts import redirect, render
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt, csrf_protect
from django.views.decorators.http import require_http_methods, require_POST

from apps.accounts import limits
from apps.accounts.models import Account
from apps.accounts.security import client_ip
from apps.accounts.sessions import signed_in_member_goes_to
from apps.core import business_settings, consents
from apps.core.models import Consent

from . import contact, newsletter
from .models import ContactReason

SENT_KEY = "website_contact_sent"
SUBSCRIBED_KEY = "website_newsletter_sent"
PRIVACY = "privacy"


class ContactForm(forms.Form):
    reason = forms.ModelChoiceField(
        label=gettext_lazy("Motiu"),
        queryset=ContactReason.objects.filter(active=True),
        empty_label=gettext_lazy("Tria un motiu"),
    )
    name = forms.CharField(label=gettext_lazy("Nom"), max_length=150)
    email = forms.EmailField(label=gettext_lazy("Correu electrònic"), max_length=254)
    body = forms.CharField(label=gettext_lazy("Missatge"), max_length=5000, widget=forms.Textarea)
    accept_privacy = forms.BooleanField(
        label=gettext_lazy("Política de privacitat"),
        error_messages={"required": gettext_lazy("Cal acceptar la política de privacitat.")},
    )


def switched_on(key):
    """«No trobat» amb l'interruptor apagat, abans de mirar el mètode (revisió de la #580)."""

    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if not business_settings.get(key):
                raise Http404
            return view(request, *args, **kwargs)

        return wrapped

    return decorator


@login_not_required
@never_cache
@switched_on(contact.ENABLED)
@require_http_methods(["GET", "POST"])
def contact_view(request):
    text = consents.current_text(PRIVACY)
    context = {"text": text, "club_contact": business_settings.get("website.club_contact")}
    if request.method == "GET" and request.session.pop(SENT_KEY, False):
        return render(request, "website/contact.html", {**context, "sent": True})
    form = ContactForm(request.POST or None)
    if request.method == "POST" and text is not None and form.is_valid():
        robot = contact.looks_like_a_robot(
            request.POST.get("web", ""), request.POST.get("started", "")
        )
        if not robot:
            contact.submit(form.cleaned_data, ip=client_ip(request), privacy_text=text)
        request.session[SENT_KEY] = True
        response = redirect("website:contact")
        response.status_code = 303
        return response
    context.update(form=form, started=contact.keep_started(request.POST.get("started", "")))
    return render(request, "website/contact.html", context)


class NewsletterForm(forms.Form):
    email = forms.EmailField(label=gettext_lazy("Correu electrònic"), max_length=254)
    accept_newsletter = forms.BooleanField(
        label=gettext_lazy("Butlletí del club"),
        error_messages={"required": gettext_lazy("Cal acceptar el text del butlletí.")},
    )


@login_not_required
@never_cache
@switched_on(newsletter.ENABLED)
@require_http_methods(["GET", "POST"])
@signed_in_member_goes_to("website:my_newsletter")  # F13 (T-DX-225): ja té la seva pàgina
def newsletter_view(request):
    text = consents.current_text(newsletter.TEXT_KIND)
    if request.method == "GET" and request.session.pop(SUBSCRIBED_KEY, False):
        return render(request, "website/newsletter.html", {"text": text, "sent": True})
    form = NewsletterForm(request.POST or None)
    if request.method == "POST" and text is not None and form.is_valid():
        with transaction.atomic():
            # shortcut: el límit per origen del «Fer-se soci», com el contacte (T-M07-11).
            accepted = limits.start_join(client_ip(request))
            if accepted is not None:
                email = form.cleaned_data["email"]
                subscription, needs = newsletter.subscribe(email, legal_text=text)
                # T-M07-13b: a la cua i amb el límit per destinatari, com el rebut d'una alta.
                if needs and limits.join_receipt_allowed(accepted, subscription.email):
                    newsletter.send_confirmation(subscription)
        request.session[SUBSCRIBED_KEY] = True
        response = redirect("website:newsletter")
        response.status_code = 303
        return response
    return render(request, "website/newsletter.html", {"text": text, "form": form})


@login_not_required
@never_cache
@switched_on(newsletter.ENABLED)
@require_http_methods(["GET", "POST"])
def newsletter_confirm_view(request, token):
    """Confirmar demana prémer el botó (POST): un programa que obre els enllaços del correu
    per revisar-los no subscriu ningú."""
    if request.method == "GET":
        return render(request, "website/newsletter_link.html", {"ask": True})
    confirmed = newsletter.confirm(token) is not None
    return render(request, "website/newsletter_link.html", {"confirmed": confirmed})


class PreferenceForm(forms.Form):
    choice = forms.ChoiceField(label=gettext_lazy("Què vols rebre"), widget=forms.RadioSelect)

    def __init__(self, alternatives, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["choice"].choices = [(a, a) for a in alternatives]
        if alternatives:
            self.fields["choice"].initial = alternatives[0]


class UnsubscribeLinkForm(forms.Form):
    email = forms.EmailField(label=gettext_lazy("Correu electrònic"), max_length=254)


ONE_CLICK = ("List-Unsubscribe", "One-Click")  # RFC 8058: l'únic cos que s'accepta sense CSRF


@login_not_required
@csrf_exempt  # només la baixa d'un clic del programa de correu; la resta va per `_unsubscribe_page`
@never_cache
@require_http_methods(["GET", "POST"])
def newsletter_unsubscribe_view(request, token):
    """Funciona sempre, també amb el butlletí apagat: els correus de seguiment (T-M07-35) porten
    l'enllaç i `List-Unsubscribe` (LSSI; revisió del lot 3).

    T-M07-33 (108, C.5): obrir l'enllaç (GET) només mostra la pàgina, perquè els antivirus i
    les previsualitzacions obren els enllaços sols. La baixa és el POST del botó (amb CSRF) o el
    POST d'un clic del programa de correu (RFC 8058), i és idempotent."""
    if request.method == "POST" and request.POST.get(ONE_CLICK[0]) == ONE_CLICK[1]:
        newsletter.unsubscribe(token)
        return HttpResponse(status=200)
    return _unsubscribe_page(request, token)


@csrf_protect
def _unsubscribe_page(request, token):
    if not newsletter.known_token(token):
        return _unsubscribe_link_form(request)
    page = "website/newsletter_link.html"
    form = PreferenceForm(newsletter.alternatives(), request.POST or None)
    if request.method == "POST" and request.POST.get("accio") == "preferencia":
        if form.is_valid():
            newsletter.set_preference(token, form.cleaned_data["choice"])
            return render(request, page, {"preference": form.cleaned_data["choice"]})
    elif request.method == "POST" and request.POST.get("accio") == "baixa":
        newsletter.unsubscribe(token)
        # El mateix tant si era activa com si ja era de baixa (RN-M07-08).
        return render(request, page, {"unsubscribed": True})
    return render(request, page, {"unsubscribe_ask": True, "form": form})


def _unsubscribe_link_form(request):
    """Enllaç no vàlid: l'adreça, i la mateixa resposta tant si rep el butlletí com si no. Els
    límits per origen i per destinatari, com el formulari del butlletí."""
    page = "website/newsletter_link.html"
    form = UnsubscribeLinkForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            accepted = limits.start_join(client_ip(request))
            subscription = accepted and newsletter.active_subscription(form.cleaned_data["email"])
            if subscription and limits.join_receipt_allowed(accepted, subscription.email):
                newsletter.send_unsubscribe_link(subscription)
        return render(request, page, {"invalid": True, "link_sent": True})
    return render(request, page, {"invalid": True, "link_form": form})


@never_cache
@switched_on(newsletter.ENABLED)
@require_http_methods(["GET", "POST"])
def my_newsletter_view(request):
    """Àrea del soci (T-M07-13; P-492, opció A): subscriure's o donar-se de baixa amb el compte
    personal. Subscriure's és immediat amb el correu d'entrada, que és verificat, i el
    consentiment de la 00 (108, C.2, que substitueix la P-631). Sessió obligatòria."""
    account = request.user
    if getattr(account, "kind", None) != Account.Kind.PERSONAL:
        raise Http404
    text = consents.current_text(newsletter.TEXT_KIND)
    if request.method == "POST" and text is not None:
        if request.POST.get("accio") == "baixa":
            newsletter.unsubscribe_member(account, request=request)
            messages.success(
                request,
                _(
                    "T'has donat de baixa del butlletí. Els avisos de les teves quotes i "
                    "activitats continuaran arribant: no són el butlletí."
                ),
            )
        elif request.POST.get("accio") == "preferencia":
            # T-M07-33 (P-428): les mateixes alternatives que la pàgina de baixa.
            subscription = newsletter.member_subscription(account)
            choice = request.POST.get("choice", "")
            if subscription is not None and choice in newsletter.alternatives():
                newsletter.set_preference(subscription.token, choice)
                messages.success(
                    request, _("Desat. Cada butlletí continua portant l'enllaç de baixa.")
                )
        elif request.POST.get("accept_newsletter"):
            # 108 (C.2; substitueix la P-631): el correu d'entrada és verificat, subscriu ara.
            consents.grant_accepted(
                account.person, text, channel=Consent.Channel.WEB, by=account, request=request
            )
            newsletter.subscribe_verified(account, source="area", request=request)
            messages.success(request, _("Ja reps el butlletí."))
        else:
            messages.error(request, _("Cal acceptar el text del butlletí."))
        response = redirect("website:my_newsletter")
        response.status_code = 303
        return response
    subscription = newsletter.member_subscription(account)
    status = subscription.status if subscription is not None else ""
    context = {"text": text, "status": status, "email": account.login}
    if status == "confirmed":
        initial = {"choice": subscription.preference} if subscription.preference else None
        context["form"] = PreferenceForm(newsletter.alternatives(), initial=initial)
    return render(request, "website/my_newsletter.html", context)


@never_cache
@require_POST
def newsletter_notice_dismiss_view(request):
    """T-M07-34: tanca l'avís de l'inici per a aquest compte personal i hi torna. Sessió
    obligatòria (no és pública); un compte d'administrador, «no trobat»."""
    if getattr(request.user, "kind", None) != Account.Kind.PERSONAL:
        raise Http404
    newsletter.dismiss_member_notice(request.user)
    response = redirect("core:home")
    response.status_code = 303
    return response
