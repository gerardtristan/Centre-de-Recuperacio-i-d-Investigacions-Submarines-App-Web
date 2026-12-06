"""Claus d'accés a l'entrada personal i a «Seguretat del compte» (T-M01-55; decisió 108, D.3).
Apagat (`accounts.passkeys_enabled`): «no trobat».

- Entrar: dues rutes públiques declarades (POST amb CSRF) que fa servir `static/js/clau-acces.js`:
  el repte i la resposta del dispositiu. Mai substitueix una sessió oberta. La clau verifica la
  persona (Face ID, empremta o PIN) i ja compta com a doble factor: no es demana el codi (P-792
  B). Un compte desactivat o bloquejat no entra, amb el mateix missatge que una clau desconeguda.
- Gestionar (només el compte personal de la sessió; les claus d'un altre, «no trobat»): afegir
  demana haver entrat fa 5 minuts o menys, o la contrasenya (i el codi, amb doble factor);
  anomenar i treure deixen registre.
"""

import json

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_not_required
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.html import strip_tags
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from apps.core import audit

from . import passkeys, reauth
from .models import Account, Passkey
from .security import AREA_PERSONAL, TOO_MANY_ATTEMPTS, client_ip, ip_is_blocked, record_failure
from .sessions import complete_login, safe_next

REAUTH_MINUTES = 5  # seguretat: afegir una manera d'entrar, com canviar la contrasenya
MAX_BODY = 16 * 1024


class PasskeyNameForm(forms.Form):
    name = forms.CharField(label=gettext_lazy("Nom de la clau"), max_length=60)


class PasskeyAddForm(PasskeyNameForm):
    password = forms.CharField(
        label=gettext_lazy("Contrasenya"), required=False, strip=False, widget=forms.PasswordInput
    )
    code = forms.CharField(label=gettext_lazy("Codi de l'aplicació"), required=False)


def _enabled():
    if not passkeys.enabled():
        raise Http404


def _body(request) -> dict:
    if len(request.body) > MAX_BODY:
        return {}
    try:
        data = json.loads(request.body)
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _too_many():
    return JsonResponse({"error": str(TOO_MANY_ATTEMPTS)}, status=429)


def _options(content):
    return HttpResponse(content, content_type="application/json")


@login_not_required
@never_cache
@require_POST
def passkey_login_options_view(request):
    _enabled()
    if ip_is_blocked(client_ip(request)):
        return _too_many()
    return _options(passkeys.login_options(request))


@login_not_required
@never_cache
@require_POST
def passkey_login_view(request):
    _enabled()
    if request.user.is_authenticated and request.user.kind == Account.Kind.PERSONAL:
        return JsonResponse({"redirect": reverse("core:home")})
    if ip_is_blocked(client_ip(request)):
        return _too_many()
    data = _body(request)
    passkey = passkeys.authenticate(request, json.dumps(data.get("credential")))
    account = passkey.account if passkey else None
    if (
        account is None
        or account.status != Account.Status.ACTIVE
        or account.is_locked(timezone.now())
    ):
        # Compta per al límit de l'origen, com l'entrada amb contrasenya; no bloqueja el compte.
        record_failure(request, AREA_PERSONAL, None, "passkey")
        return JsonResponse({"error": _("No s'ha pogut entrar amb aquesta clau.")}, status=400)
    # P-792 B (decisió 109): `authenticate` només torna la clau si ha verificat la persona (UV),
    # i això ja és el doble factor: no es demana el codi. Sense UV, l'entrada es rebutja (400),
    # no passa al codi. L'administració no hi entra.
    details = {"passkey": passkey.pk, "user_verified": True, "totp_skipped": account.has_totp}
    audit.record(passkeys.USED, actor=account, target=account, details=details, request=request)
    next_url = data.get("next")
    next_url = safe_next(request, next_url if isinstance(next_url, str) else None)
    complete_login(request, account, AREA_PERSONAL)
    return JsonResponse({"redirect": next_url or reverse("core:home")})


@never_cache
@require_GET
def passkeys_view(request):
    _enabled()
    context = {
        "passkeys": request.user.passkeys.all(),
        "form": PasskeyAddForm(),
        "needs_password": not reauth.is_recent(request, REAUTH_MINUTES),
        "has_totp": request.user.has_totp,
        "has_password": request.user.has_usable_password(),  # T-M01-54: creat amb Google
    }
    return render(request, "accounts/passkeys.html", context)


@never_cache
@require_POST
def passkey_register_options_view(request):
    _enabled()
    form = PasskeyAddForm(request.POST)
    if not form.is_valid():
        return JsonResponse({"error": _("Posa un nom a la clau.")}, status=400)
    data = form.cleaned_data
    error = reauth.require_recent_auth(
        request, REAUTH_MINUTES, password=data["password"], code=data["code"]
    )
    if error is not None:
        return JsonResponse({"error": strip_tags(error)}, status=403)  # el JS el posa com a text
    return _options(passkeys.registration_options(request, request.user))


@never_cache
@require_POST
def passkey_register_view(request):
    _enabled()
    data = _body(request)
    form = PasskeyNameForm({"name": data.get("name")})
    passkey = None
    if form.is_valid():
        credential = json.dumps(data.get("credential"))
        passkey = passkeys.register(request, request.user, credential, form.cleaned_data["name"])
    if passkey is None:
        return JsonResponse(
            {"error": _("No s'ha pogut afegir la clau. Torna-ho a provar.")}, status=400
        )
    messages.success(request, _("Clau d'accés afegida."))
    return JsonResponse({"redirect": reverse("accounts:passkeys")})


@never_cache
@require_POST
def passkey_rename_view(request, pk):
    _enabled()
    passkey = get_object_or_404(Passkey, pk=pk, account=request.user)
    form = PasskeyNameForm(request.POST)
    if form.is_valid():
        passkeys.rename(passkey, form.cleaned_data["name"], request=request)
        messages.success(request, _("Nom canviat."))
    return redirect("accounts:passkeys")


@never_cache
@require_POST
def passkey_remove_view(request, pk):
    _enabled()
    passkeys.remove(get_object_or_404(Passkey, pk=pk, account=request.user), request=request)
    messages.success(request, _("Clau d'accés treta. Ja no podràs entrar amb aquest dispositiu."))
    return redirect("accounts:passkeys")
