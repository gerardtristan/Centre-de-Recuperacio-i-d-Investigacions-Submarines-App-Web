"""Catàlegs de cursos i d'especialitats a l'administració (T-M02-05b; P-M02-A; RN-M02-01 i 05;
CA-M02-01 i 26; AC6).

- **Permís:** AC6 (`activities.catalogue.manage`) per veure-ho i editar-ho; sense, «no trobat».
  Els serveis de `catalogue` el tornen a comprovar.
- Un preu nou és una versió amb data d'entrada en vigor (avui o després) i motiu; no canvia cap
  activitat ja creada i el servei avisa el tresorer i la junta (RN-AJ-04).
- Una fitxa no s'esborra: es desactiva i deixa de sortir en crear activitats.
"""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core import business_settings, money
from apps.core.models import Setting
from apps.core.permissions import permission_required, request_permissions
from apps.core.quick_add import DEPARTMENT, Catalogue, offer

from .. import catalogue, traits
from ..forms import (
    AgencyForm,
    CataloguePriceForm,
    EntryForm,
    LevelForm,
    OutingTypeForm,
    OutingTypeTraitsForm,
    ProjectForm,
    QuickOutingTypeForm,
    SubtypeForm,
)
from ..models import (
    CertificationAgency,
    CertificationLevel,
    EnvironmentalProject,
    EnvironmentalSubtype,
    OutingType,
    RequirementsMode,
    TrainingCatalogueEntry,
)
from ..permissions import CATALOGUE, ENVIRONMENT, FIRST_LICENCE_VIEW, can
from ..services import REQUIREMENTS_MODE_KEY
from . import see_other


def _quick(title, model, form, create, key, **more) -> Catalogue:
    """ENC-126: un element nou des d'un desplegable, amb AC6 i el servei d'aquesta pantalla."""
    return Catalogue(
        title=title,
        model=model,
        permission=CATALOGUE,
        form=form,
        create=lambda data, request: create(by=request.user, request=request, **data),
        add_url=f"administration:{key}_quick_add",
        list_url="administration:catalogue",
        **more,
    )


OUTING_TYPE = _quick(
    _("Tipus d'activitat nou"), OutingType, QuickOutingTypeForm, catalogue.create_outing_type,
    "outing_type",
)  # fmt: skip
SUBTYPE = _quick(
    _("Subtipus de medi ambient nou"), EnvironmentalSubtype, SubtypeForm,
    catalogue.create_subtype, "subtype",
)  # fmt: skip
PROJECT = _quick(
    _("Projecte de medi ambient nou"), EnvironmentalProject, ProjectForm,
    catalogue.create_project, "project",
    usable=lambda project: project.status == EnvironmentalProject.Status.ACTIVE,
)  # fmt: skip
LEVEL = _quick(_("Nivell nou"), CertificationLevel, LevelForm, catalogue.create_level, "level")


LABELS = {
    "is_diving": _("Busseig"),
    "has_enrolment": _("Inscripció"),
    "has_price": _("Preu"),
    "is_environmental": _("Medi ambient"),
    "on_web": _("Web"),
}


def _prices(row) -> dict:
    reinforcement = row.reinforcement_price_cents
    return {
        "includes_first_licence": getattr(row, "includes_first_licence", False),
        "member": money.price(row.price_member_cents),
        "non_member": money.price(row.price_non_member_cents),
        "reinforcement": None if reinforcement is None else money.price(reinforcement),
    }


def _attempt(request, form, action, success) -> bool:
    """Desa amb el servei; una regla que no es compleix surt al formulari, sense desar res."""
    if not form.is_valid():
        return False
    try:
        action(form.cleaned_data)
    except ValidationError as error:
        form.add_error(None, error)
        return False
    messages.success(request, success)
    return True


@never_cache
@permission_required(CATALOGUE, write=True)
@require_http_methods(["GET", "POST"])
def catalogue_view(request):
    """Les fitxes i, a la mateixa pàgina, els tipus d'activitat, els subtipus de medi ambient, els
    projectes (T-M02-05c), les agències (ENC-045; VC-55) i la llista de nivells (RN-M02-64):
    crear-ne, activar o desactivar tipus, subtipus, agències i nivells, acabar o tornar a obrir un
    projecte (decisió 132), canviar el mode de requisits d'un tipus (RN-M02-29; les activitats ja
    creades no canvien) i, amb `?tipus=`, les seves característiques (RN-M02-70)."""
    post = request.POST if request.method == "POST" else None
    general_mode = _general_mode(request)
    forms_ = {
        "tipus": OutingTypeForm(
            post if post and "nou_tipus" in post else None, general_choice=general_mode["choice"]
        ),
        "subtipus": SubtypeForm(post if post and "nou_subtipus" in post else None),
        "projecte": ProjectForm(post if post and "nou_projecte" in post else None),
        "agencia": AgencyForm(post if post and "nou_agencia" in post else None),
        "nivell": LevelForm(post if post and "nou_nivell" in post else None),
    }
    if request.GET.get("tipus"):  # ENC-142 (b): el tipus que s'edita
        pk = request.GET["tipus"]
        edited = get_object_or_404(OutingType, pk=int(pk) if pk.isdecimal() else 0)
        sent = post if post and "desa_tipus" in post else None
        forms_["canvia"] = OutingTypeTraitsForm(sent, instance=edited, prefix="canvia")
    if post is not None and _post_classification(request, post, forms_):
        return see_other("administration:catalogue")
    today = timezone.localdate()
    # shortcut: una consulta de preu per fitxa; si n'hi ha centenars, anotar-ho a la consulta
    rows = [
        {"entry": entry, **_prices(catalogue.price_on(entry, today))}
        for entry in TrainingCatalogueEntry.objects.order_by("kind", "-active", "name")
    ]
    context = {
        "rows": rows,
        "types": [
            {"type": kind, "traits": [LABELS[name] for name in traits.NAMES if getattr(kind, name)]}
            for kind in OutingType.objects.select_related("default_department").order_by("name")
        ],
        "subtypes": EnvironmentalSubtype.objects.order_by("name"),
        "projects": EnvironmentalProject.objects.select_related("department").order_by("name"),
        "project_links": can(request.user, ENVIRONMENT, write=False),  # la fitxa demana AC14
        "agencies": CertificationAgency.objects.order_by("name"),
        "levels": CertificationLevel.objects.select_related("agency").order_by("rank"),
        "modes": RequirementsMode.choices,
        "forms": forms_,
        "general_mode": general_mode,
    }
    return render(request, "activities/catalogue.html", context)


def _general_mode(request) -> dict:
    """El valor real de l'ajust general (VC-24) i, només a qui veu l'apartat d'ajustos, l'enllaç a
    la seva fitxa (el servidor ja protegeix la fitxa; això només evita un enllaç que dona 404)."""
    setting = Setting.objects.get(key=REQUIREMENTS_MODE_KEY)
    perms = request_permissions(request)
    can_view = business_settings.can_view(request.user, setting.module, perms=perms)
    label = business_settings.display_value(setting, business_settings.get(setting.key))
    return {
        "label": label,
        # R18-01b: la mateixa opció buida a la taula i al formulari de crear un tipus.
        "choice": _("El de l'ajust general (%(mode)s)") % {"mode": label},
        "url": can_view
        and reverse("administration:setting_detail", args=[setting.module, setting.key]),
        "can_edit": business_settings.can_edit(request.user, setting, perms=perms),
    }


def _post_classification(request, post, forms_) -> bool:
    """Una acció sobre els tipus, els subtipus, els projectes, les agències o els nivells.
    Torna si s'ha desat."""
    who = {"by": request.user, "request": request}

    def chosen(model):
        pk = post.get("id", "")
        return get_object_or_404(model, pk=int(pk) if pk.isdecimal() else 0)

    if "actiu" in post:
        models = {
            "tipus": OutingType, "nivell": CertificationLevel, "agencia": CertificationAgency,
        }  # fmt: skip
        model = models.get(post.get("classe"), EnvironmentalSubtype)
        obj = chosen(model)
        try:
            catalogue.set_active(obj, post["actiu"] == "1", **who)
        except ValidationError as error:
            messages.error(request, " ".join(error.messages))
        else:
            done = _("Desat. Les activitats ja creades no canvien.")
            if model is CertificationAgency:
                done = _("Desat. Les titulacions que ja la tenen no canvien.")
            messages.success(request, done)
        return True
    if "acabat" in post:
        project = chosen(EnvironmentalProject)
        finished = post["acabat"] == "1"
        catalogue.set_project_finished(project, finished, **who)
        messages.success(
            request,
            _("Projecte acabat. Ja no es pot triar; les sortides que el tenen no canvien.")
            if finished
            else _("Projecte obert. Ja es pot tornar a triar."),
        )
        return True
    if "mode" in post:
        outing_type = chosen(OutingType)
        try:
            catalogue.set_outing_type_mode(outing_type, post["mode"], **who)
        except ValidationError as error:
            messages.error(request, " ".join(error.messages))
        else:
            messages.success(request, _("Mode desat per a les activitats noves d'aquest tipus."))
        return True
    if "desa_tipus" in post and "canvia" in forms_:
        form = forms_["canvia"]
        chosen_type = OutingType.objects.get(pk=form.instance.pk)  # el formulari canvia el seu
        return _attempt(
            request, form,
            lambda data: catalogue.set_outing_type_traits(chosen_type, **who, **data),
            _("Tipus desat. El canvi queda al registre d'activitat."),
        )  # fmt: skip
    actions = {
        "tipus": lambda data: catalogue.create_outing_type(**who, **data),
        "subtipus": lambda data: catalogue.create_subtype(**who, **data),
        "projecte": lambda data: catalogue.create_project(**who, **data),
        "agencia": lambda data: catalogue.create_agency(**who, **data),
        "nivell": lambda data: catalogue.create_level(**who, **data),
    }
    key = next((key for key in actions if f"nou_{key}" in post), None)
    return key is not None and _attempt(request, forms_[key], actions[key], _("Creat."))


@never_cache
@permission_required(CATALOGUE, write=True)
@require_http_methods(["GET", "POST"])
def entry_add_view(request):
    form = EntryForm(request.POST or None, general_choice=_general_mode(request)["choice"])
    offer(
        request, form, department=DEPARTMENT, level=LEVEL, min_level=LEVEL, instructor_level=LEVEL
    )
    created = []

    def create(data):
        created.append(catalogue.create_entry(by=request.user, request=request, **data))

    if request.method == "POST" and _attempt(request, form, create, _("Fitxa creada.")):
        return see_other("administration:catalogue_entry", created[0].pk)
    return render(request, "activities/catalogue_entry_add.html", {"form": form})


@never_cache
@permission_required(CATALOGUE, write=True)
@require_http_methods(["GET", "POST"])
def entry_detail_view(request, pk):
    entry = get_object_or_404(TrainingCatalogueEntry, pk=pk)
    post = request.POST if request.method == "POST" else None
    entry_form = EntryForm(
        post if post and "desa_fitxa" in post else None,
        entry=entry,
        general_choice=_general_mode(request)["choice"],
    )
    offer(
        request,
        entry_form,
        department=DEPARTMENT,
        level=LEVEL,
        min_level=LEVEL,
        instructor_level=LEVEL,
    )
    price_form = CataloguePriceForm(
        post if post and "nou_preu" in post else None, entry=entry, user=request.user
    )
    if post is not None:
        if "activa" in post:
            active = post["activa"] == "1"
            catalogue.set_active(entry, active, by=request.user, request=request)
            messages.success(request, _("Fitxa activada.") if active else _("Fitxa desactivada."))
            return see_other("administration:catalogue_entry", entry.pk)
        who = {"by": request.user, "request": request}
        if "desa_fitxa" in post:
            saved = _attempt(
                request, entry_form,
                lambda data: catalogue.update_entry(entry, **who, **data),
                _("Canvis desats. Queden al registre amb el valor anterior."),
            )  # fmt: skip
        else:
            saved = _attempt(
                request, price_form,
                lambda data: catalogue.change_prices(entry, **who, **data),
                _("Preus desats. S'ha avisat el tresorer i la junta."),
            )  # fmt: skip
        if saved:
            return see_other("administration:catalogue_entry", entry.pk)
    today = timezone.localdate()
    context = {
        "entry": entry,
        "current": _prices(catalogue.price_on(entry, today)),
        "history": [
            {"row": row, **_prices(row)} for row in entry.prices.order_by("-valid_from", "-pk")
        ],
        "entry_form": entry_form,
        "first_licence": can(request.user, FIRST_LICENCE_VIEW),  # AC27 (RN-M02-57)
        "price_form": price_form,
        "today": today,
    }
    return render(request, "activities/catalogue_entry.html", context)
