"""Administració: crear un compte d'administrador (P-1107, decisió 126; RN-M01-108; M3).

Només amb M3 (`core.accounts.manage`, protegit i exclusiu de l'administrador): la resta de rols
reben «no trobat» al GET i al POST, abans de mirar res. Dos passos sense cap estat al servidor:
1. les dades (persona, nom d'usuari, correu de notificació opcional i rols), que es tornen a
   comprovar al segon pas i al servei;
2. el resum amb la nota, un codi TOTP nou de qui ho fa i la casella de revisió (el mateix control
   que el restabliment i els rols: RN-M01-60, RN-RP-06), i el servei `roles.create_admin_account`.

La credencial temporal la genera el sistema i es mostra a la mateixa resposta del POST, una sola
vegada i amb `Cache-Control: no-store`: no es desa enlloc, no va a cap missatge, al registre ni al
correu (RN-16, RN-17). Un refresc torna a enviar un codi TOTP ja gastat i no crea res.
"""

from django import forms
from django.core.exceptions import ValidationError
from django.db import OperationalError
from django.http import Http404
from django.shortcuts import render
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST

from apps.core import roles
from apps.core.models import Role
from apps.core.normalization import normalize_email
from apps.core.permissions import permission_required
from apps.core.views.roles import CODE_USED, DATABASE_CONFLICT, ConfirmForm
from apps.members import services as people

from .models import Account, normalize_login, validate_username
from .security import AREA_ADMIN, TEMPORARY_PASSWORD_VALIDITY, WRONG_CODE, confirm_code

MANAGE = "core.accounts.manage"
# Les persones que el selector ha ensenyat a aquesta sessió: només aquestes es poden triar, de
# manera que la cerca (3 lletres, límit per hora, registre) no es pot esquivar amb un id escrit.
SHOWN_PEOPLE = "admin_creation_people"
SHOWN_LIMIT = 50
PICK_PERSON = _("Tria la persona del compte.")


class AccountDetailsForm(forms.Form):
    # La persona la tria el selector (només nom i número, des de 3 lletres; decisió 112); aquí
    # arriba un id que el servidor torna a comprovar com qualsevol altre.
    person = forms.IntegerField(widget=forms.HiddenInput, error_messages={"required": PICK_PERSON})
    username = forms.CharField(
        label=_("Nom d'usuari"),
        max_length=50,
        help_text=_(
            "De 3 a 50 caràcters: lletres sense accents, xifres, punts, guions o guions baixos. "
            "És únic i serveix per entrar a l'administració."
        ),
        widget=forms.TextInput(
            attrs={"autocomplete": "off", "autocapitalize": "none", "spellcheck": "false"}
        ),
    )
    notification_email = forms.EmailField(
        label=_("Correu de notificació (opcional)"),
        required=False,
        max_length=254,
        help_text=_(
            "Només per als avisos. No serveix per entrar ni per recuperar la contrasenya, i no "
            "cal que sigui únic."
        ),
        widget=forms.EmailInput(attrs={"autocomplete": "off"}),
    )
    roles = forms.MultipleChoiceField(
        label=_("Rols"),
        widget=forms.CheckboxSelectMultiple,
        error_messages={"required": _("Tria almenys un rol.")},
        help_text=_("Els mateixos rols que es poden assignar des de «Rols» d'un compte."),
    )

    def __init__(self, *args, shown=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.shown = set(shown)
        # Els rols de gestió, com a «Assigna un rol» (`roles.assign_role`).
        self.role_choices = list(Role.objects.filter(is_management=True).order_by("pk"))
        self.fields["roles"].choices = [(role.code, str(role)) for role in self.role_choices]

    def clean_person(self):
        if self.cleaned_data["person"] not in self.shown:  # mai una persona que no s'ha cercat
            raise ValidationError(PICK_PERSON)
        person = people.selectable_person(self.cleaned_data["person"])
        if person is None:
            raise ValidationError(_("Cal una persona activa de la plataforma."))
        if Account.objects.filter(person=person, kind=Account.Kind.ADMIN).exists():
            raise ValidationError(roles.PERSON_HAS_ADMIN)
        return person

    def clean_username(self):
        username = normalize_login(self.cleaned_data["username"])
        validate_username(username)  # la política de sempre (`Account.clean`)
        if Account.objects.filter(login=username).exists():
            raise ValidationError(roles.USERNAME_TAKEN)  # l'únic que es diu del que ja existeix
        return username

    def clean_notification_email(self):
        return normalize_email(self.cleaned_data["notification_email"])


class AccountConfirmForm(AccountDetailsForm, ConfirmForm):
    """Segon pas: les mateixes dades (camps ocults) i el que demana qualsevol canvi de rols."""


DETAILS = ("person", "username", "notification_email", "roles")


def _written(post):
    """El que s'ha escrit al primer pas, tal com arriba (sense validar), per tornar-lo a pintar."""
    return {
        "person": post.get("person", ""),
        "username": post.get("username", ""),
        "notification_email": post.get("notification_email", ""),
        "roles": post.getlist("roles"),
    }


def _shown(request):
    return request.session.get(SHOWN_PEOPLE, [])


def _page(request, form, *, review):
    chosen = set(form["roles"].value() or [])
    try:
        pk = int(form["person"].value() or 0)
    except (TypeError, ValueError):
        pk = 0
    triada = people.person_choice(pk) if pk in _shown(request) else None
    context = {
        "form": form,
        "review": review,
        "chosen_roles": [role for role in form.role_choices if role.code in chosen],
        "triada": triada,
        "search_url": reverse("administration:account_create_person_search"),
        "valid_hours": int(TEMPORARY_PASSWORD_VALIDITY.total_seconds() // 3600),
        "limited": roles.creation_limited(request.user),
    }
    return render(request, "accounts/admin_account_create.html", context)


def _create(request, form):
    """Segon pas, amb les dades i la confirmació vàlides: el límit, el codi TOTP i el servei.
    Torna la pantalla del resultat o `None` (l'error ja és al formulari)."""
    if roles.creation_limited(request.user):  # abans de gastar un codi TOTP
        form.add_error(None, roles.CREATION_LIMITED)
        return None
    error = confirm_code(request, request.user, AREA_ADMIN, form.cleaned_data["code"])
    if error is not None:
        form.add_error("code" if error == WRONG_CODE else None, error)
        return None
    data = form.cleaned_data
    try:
        account, credential = roles.create_admin_account(
            data["person"],
            data["username"],
            role_codes=data["roles"],
            by=request.user,
            note=data["note"],
            notification_email=data["notification_email"],
        )
    except ValidationError as exc:
        form.add_error(None, [*exc.messages, CODE_USED])
    except OperationalError:  # la transacció ja s'ha desfet sencera
        form.add_error(None, [DATABASE_CONFLICT, CODE_USED])
    else:
        context = {
            "account": account,
            "person_name": f"{data['person'].first_name} {data['person'].last_name}".strip(),
            "roles": [role for role in form.role_choices if role.code in data["roles"]],
            "credential": credential,
            "valid_hours": int(TEMPORARY_PASSWORD_VALIDITY.total_seconds() // 3600),
        }
        return render(request, "accounts/admin_account_created.html", context)
    return None


def _creator_only(request):
    """Qui hi pot entrar: M3 (amb escriptura) i mai un compte d'emergència (404)."""
    if request.user.is_emergency:
        raise Http404


@never_cache
@permission_required(MANAGE, write=True)
@require_http_methods(["GET", "POST"])
def account_create_view(request):
    _creator_only(request)
    step = request.POST.get("step", "") if request.method == "POST" else ""
    shown = _shown(request)
    if step == "confirm":
        form = AccountConfirmForm(request.POST, shown=shown)
        if form.is_valid() and (done := _create(request, form)) is not None:
            return done
        # Si el que falla són les dades (algú les ha tocat), es torna al primer pas.
        return _page(request, form, review=not any(name in form.errors for name in DETAILS))
    if step == "details":
        form = AccountDetailsForm(request.POST, shown=shown)
        if form.is_valid():
            return _page(request, AccountConfirmForm(initial=_written(request.POST)), review=True)
        return _page(request, form, review=False)
    if step == "edit":  # «Canvia les dades»: res es valida ni es desa
        return _page(request, AccountDetailsForm(initial=_written(request.POST)), review=False)
    return _page(request, AccountDetailsForm(), review=False)


@never_cache
@permission_required(MANAGE, write=True)
@require_POST
def person_search_view(request):
    """El selector de la persona (decisió 112, §6.32), amb M3. La cerca i els seus límits
    (3 lletres o el número, 10 resultats, només nom i número, registre) són del servei; el que
    torna és el que després es pot triar."""
    _creator_only(request)
    context = people.search_people(request.POST.get("q", ""), account=request.user)
    found = [row["id"] for row in context["resultats"]]
    request.session[SHOWN_PEOPLE] = [*_shown(request), *found][-SHOWN_LIMIT:]
    return render(request, "_selector_persones_resultats.html", context)
