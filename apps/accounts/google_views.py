"""«Continua amb Google» a l'entrada personal i a «Crea el compte» (T-M01-54; decisió 108, D.2).
Rutes públiques declarades. Apagat (ajust o sense les variables d'entorn): «no trobat».

- Començar és un POST amb CSRF (ningú no pot fer començar l'entrada des d'una altra web).
- La tornada no substitueix mai una sessió oberta. Amb un compte enllaçat, s'entra (amb el codi,
  si té doble factor). Si no, la identitat de Google es desa a la sessió 10 minuts per a un
  dels dos passos següents, que no accepten cap correu del navegador:
  - el correu ja té un compte personal actiu: cal escriure'n la contrasenya per enllaçar-lo
    (amb els límits de l'entrada; P-790);
  - no en té: el compte ràpid (nom, la privacitat i el butlletí sense marcar).
- On tornar (`next`) es valida en començar i en acabar (`safe_next`).
"""

import logging

from authlib.common.errors import AuthlibBaseError
from django.contrib import messages
from django.contrib.auth.decorators import login_not_required
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods, require_POST
from joserfc.errors import JoseError
from requests import RequestException

from apps.core import audit

from . import google, invitations, signup
from .forms import GoogleLinkForm, GoogleSignupForm
from .models import Account
from .security import AREA_PERSONAL, check_credentials
from .sessions import complete_login, end_other_sessions, safe_next, start_pending

logger = logging.getLogger("cris.security")
NEXT_KEY = "google_next"
TEMPLATE = "accounts/google.html"
# Errors del protocol: `state` o `nonce` incorrectes, testimoni no vàlid, Google no respon...
PROVIDER_ERRORS = (AuthlibBaseError, JoseError, RequestException, RuntimeError, ValueError)


def _enabled():
    if not google.enabled():
        raise Http404


def _page(request, state, status=200, **context):
    return render(request, TEMPLATE, {"state": state, **context}, status=status)


def _failed(request, error):
    # Només el tipus d'error: mai el testimoni, el codi ni la resposta de Google.
    logger.warning("google_login_failed reason=%s", type(error).__name__)
    google.forget(request)
    return _page(request, "failed", status=400)


def _enter(request, account, link_sub=None):
    """`link_sub`: el compte de Google que s'enllaça; amb doble factor, quan el codi és correcte
    (`views._finish`), mai abans."""
    google.forget(request)
    next_url = request.session.pop(NEXT_KEY, None)
    if account.status != Account.Status.ACTIVE or account.is_locked(timezone.now()):
        return _page(request, "unavailable", status=403)
    if account.has_totp:
        start_pending(request, account, AREA_PERSONAL, next_url)
        if link_sub:
            google.remember_pending_link(request, account, link_sub)
        return redirect("accounts:login_totp")
    if link_sub and not google.link(account, link_sub, request=request):
        return _page(request, "already_linked", status=409)
    audit.record(google.USED, actor=account, target=account, request=request)
    complete_login(request, account, AREA_PERSONAL)
    return redirect(safe_next(request, next_url) or reverse("core:home"))


@login_not_required
@never_cache
@require_POST
def google_start_view(request):
    _enabled()
    if request.user.is_authenticated:
        return redirect("core:home")
    request.session[NEXT_KEY] = safe_next(request, request.POST.get("next"))
    callback = request.build_absolute_uri(reverse("accounts:google_return"))
    try:
        return google.client().authorize_redirect(request, callback)
    except PROVIDER_ERRORS as error:
        return _failed(request, error)


@login_not_required
@never_cache
@require_GET
def google_return_view(request):
    _enabled()
    if request.user.is_authenticated:
        return redirect("core:home")
    try:
        token = google.authorize(request)
    except PROVIDER_ERRORS as error:
        return _failed(request, error)
    identity = google.identity_from(token)
    if identity is None:
        return _page(request, "unverified", status=400)
    account = google.linked_account(identity["sub"])
    if account is not None:
        return _enter(request, account)
    existing = google.personal_account(identity["email"])
    if existing is not None and existing.status == Account.Status.ACTIVE:
        google.remember(request, identity)
        return redirect("accounts:google_link")
    if existing is not None:
        # Pendent: el camí de «Crea el compte» (l'enllaç del correu); desactivat: no s'entra.
        state = "pending" if existing.status == Account.Status.PENDING else "unavailable"
        return _page(request, state)
    known = signup._person_without_account(identity["email"])
    if known is not None:
        invitations.send(known, request=request)  # com a «Crea el compte»: cap persona nova
        return _page(request, "invited")
    google.remember(request, identity)
    return redirect("accounts:google_signup")


@login_not_required
@never_cache
@require_http_methods(["GET", "POST"])
def google_link_view(request):
    _enabled()
    identity = google.remembered(request)
    account = google.personal_account(identity["email"]) if identity else None
    if request.user.is_authenticated or account is None or account.status != Account.Status.ACTIVE:
        google.forget(request)
        return redirect("core:home" if request.user.is_authenticated else "accounts:login")
    form = GoogleLinkForm(request.POST or None)
    error = None
    if request.method == "POST" and form.is_valid():
        password = form.cleaned_data["password"]
        result = check_credentials(request, AREA_PERSONAL, identity["email"], password)
        if result.account is not None:
            return _enter(request, result.account, link_sub=identity["sub"])
        error = result.error
    return _page(request, "link", form=form, error=error, email=identity["email"])


@never_cache
@require_POST
def google_unlink_view(request):
    """«Desenllaça Google» a «Seguretat del compte» (compte personal de la sessió)."""
    google.unlink(request.user, reason="user", request=request)
    end_other_sessions(request, request.user)  # qui hi hagi entrat amb Google en surt
    messages.success(request, _("Google desenllaçat. Ja no s'hi pot entrar amb Google."))
    return redirect("accounts:security")


@login_not_required
@never_cache
@require_http_methods(["GET", "POST"])
def google_signup_view(request):
    _enabled()
    identity = google.remembered(request)
    if request.user.is_authenticated or identity is None:
        return redirect("core:home" if request.user.is_authenticated else "accounts:login")
    texts = signup.current_texts()
    if texts is None:
        return _page(request, "unavailable", status=503)
    initial = {"first_name": identity["first_name"], "last_name": identity["last_name"]}
    form = GoogleSignupForm(request.POST or None, texts=texts, initial=initial)
    if request.method == "POST" and form.is_valid():
        account = google.create_account(request, identity, form.cleaned_data, texts)
        if account is None:
            google.forget(request)
            return _page(request, "retry")
        return _enter(request, account)
    return _page(request, "signup", form=form, texts=texts, email=identity["email"])
