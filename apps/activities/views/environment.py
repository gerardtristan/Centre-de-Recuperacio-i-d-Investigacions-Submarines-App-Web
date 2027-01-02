"""«Impacte ambiental», pestanya de la fitxa d'una activitat (ENC-146): resultats, comentaris amb
fitxers i fotos. Amb AC7 i sense AC14, només el fil de comentaris (`comments.py`). I la fitxa de
projecte (T-M02-20b; AC14; CA-M02-21; RN-M02-23).

Amb «Cons.» (la junta) només es veu; amb edició es registra i es corregeix. El servei
(`environment.py`) torna a comprovar el permís i les regles. No es publica res.

Fotos (CA-M02-22; P-41 oberta): només amb `activities.environment_photos_enabled` encès; pujar-les
(autor i permís d'ús obligatoris) i retirar-les amb motiu, amb AC14; la junta les veu. S'obren
per la vista de fitxers privats, que torna a comprovar el permís i l'interruptor. El permís de
l'autor és per publicar-la a la web del club amb el seu nom de crèdit (P-845, decisió 111); una
foto pujada amb el text antic, AC14 registra que l'autor ho ha tornat a autoritzar.

Si hi surten menors (P-1050 B, decisió 128; ENC-024), AC14 amb edició diu quines persones hi surten
i veu si cadascuna té el consentiment d'imatges registrat; la junta («Cons.») només veu si en falta
algun, sense cap nom."""

import uuid
from decimal import Decimal

from django import forms
from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.http import Http404, HttpResponse, HttpResponseForbidden, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from apps.core import business_settings
from apps.core.listing import Listing, ListingForm, between, by_label, matches
from apps.core.permissions import permission_required, require_perm
from apps.members import services as people
from apps.members.roster import to_csv

from .. import (
    comments,
    custom_fields,
    environment,
    environment_photos,
    research_documents,
    states,
    tabs,
)
from ..forms import EnvironmentalResultForm
from ..models import (
    Activity,
    ActivityComment,
    EnvironmentalPhoto,
    EnvironmentalProject,
    EnvironmentalSubtype,
    ResearchDocument,
)
from ..permissions import ENVIRONMENT, can
from . import see_other, warn_unsaved

AUTHOR_HELP = gettext_lazy(
    "Si la foto es publica a la web, hi sortirà «Foto: nom de l'autor». Si no se sap, deixa-ho "
    "buit o escriu-hi «%(unknown)s»: el crèdit serà «Foto: %(unknown)s»."
)


# P-845 (decisió 111, provisional): el permís que dona l'autor.
WEB_PERMISSION = gettext_lazy(
    "L'autor ha donat permís perquè la foto es publiqui a la web del club amb el seu nom com a "
    "crèdit. Si no vol que hi surti el nom, sortirà «Foto: %(unknown)s»."
)


def _unknown_author() -> str:
    return business_settings.get(environment_photos.UNKNOWN_AUTHOR)


class PhotoForm(forms.Form):
    photo = forms.FileField(label=gettext_lazy("Foto (JPEG o PNG)"))
    author = forms.CharField(label=gettext_lazy("Autor de la foto"), max_length=120, required=False)
    # P-849 (decisió 111) i P-880 B (decisió 112): la persona triada al selector (T-DX-205), també
    # amb la drecera «Soc jo». El servidor la torna a comprovar com qualsevol altre id.
    author_person = forms.IntegerField(required=False, widget=forms.HiddenInput)
    usage_permission = forms.BooleanField(
        error_messages={"required": gettext_lazy("Cal el permís d'ús de l'autor.")},
    )
    shows_people = forms.BooleanField(label=gettext_lazy("S'hi veuen persones"), required=False)
    # ENC-024 (P-1050 B, decisió 128)
    shows_minors = forms.BooleanField(
        label=gettext_lazy("Hi surten menors d'edat"),
        required=False,
        help_text=gettext_lazy(
            "Després de desar la foto, digues quines persones hi surten: només es pot publicar si "
            "totes tenen el consentiment d'imatges registrat."
        ),
    )
    people_consent = forms.BooleanField(
        label=gettext_lazy("Tinc el consentiment de les persones que hi surten"),
        required=False,
        help_text=gettext_lazy("Si hi surten menors d'edat, aquesta casella no compta."),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        unknown = _unknown_author()
        self.fields["author"].help_text = AUTHOR_HELP % {"unknown": unknown}
        self.fields["usage_permission"].label = WEB_PERMISSION % {"unknown": unknown}

    def clean_author_person(self):
        pk = self.cleaned_data["author_person"]
        if pk is None:
            return None
        person = people.selectable_person(pk)
        if person is None:
            raise ValidationError(_("L'autor ha de ser una persona activa de la plataforma."))
        return person


class ReauthoriseForm(forms.Form):
    confirm = forms.BooleanField(
        label=gettext_lazy("Confirmo que l'autor ha autoritzat el text nou"),
        error_messages={"required": gettext_lazy("Cal confirmar-ho.")},
    )


class RetireForm(forms.Form):
    reason = forms.CharField(label=gettext_lazy("Motiu de la retirada"), max_length=300)


def _environmental(pk):
    activity = get_object_or_404(
        Activity.objects.select_related("outing_type", "project", "place"), pk=pk
    )
    if not environment.is_environmental(activity):
        raise Http404
    return activity


def _thread(request, activity, text, error, wrong) -> dict:
    """Els comentaris i, amb AC14, els documents d'abans, per ordre de data (sistema de disseny,
    §6.46). Dels documents no se'n diu qui els va pujar: només el departament."""
    user = request.user
    withdraws = can(user, ENVIRONMENT)

    def row(kind, item, autor, data, text, fitxers):
        return {
            "id": f"{kind}-{item.pk}", "autor": autor, "data": data, "text": text,
            "fitxers": [
                {"nom": name, "imatge": file.content_type.startswith("image/"),
                 "url": reverse("administration:private_file", args=[file.pk])}
                for name, file in fitxers
            ],
            "document": kind == "document",
            "pot_retirar": withdraws,
            "retira_url": reverse(
                "administration:activity_environment",
                kwargs={"pk": activity.pk, f"{kind}_id": item.pk},
            ),
        } | (wrong if wrong.get("id") == f"{kind}-{item.pk}" else {})  # fmt: skip

    rows = [
        row("comment", comment, str(comment.author.person), comment.created_at,
            comment.text, [(each.name, each.file) for each in comment.files.all()])
        for comment in comments.for_activity(activity)
    ]  # fmt: skip
    if can(user, ENVIRONMENT, write=False):
        rows += [
            row("document", document, document.department.name,
                document.uploaded_at, document.title,
                [(document.file.download_name, document.file)])
            for document in research_documents.for_activity(activity)
        ]  # fmt: skip
    extensions = comments.extensions()
    return {
        "comentaris": sorted(rows, key=lambda each: each["data"]),
        "pot_publicar": comments.can_publish(user, activity),
        "publicar_url": reverse(
            "administration:activity_environment", args=[activity.pk, uuid.uuid4()]
        ),
        "accept": ",".join(f".{each}" for each in extensions).replace(".jpg", ".jpg,.jpeg"),
        "ajuda_fitxers": _(
            "Fins a %(files)s fitxers, de %(mb)s MB cada un com a màxim: %(types)s. Un vídeo, amb "
            "un enllaç. Res d'això no es publica. No hi posis cap dada de salut."
        ) % {"files": comments.MAX_FILES, "mb": settings.UPLOAD_MAX_BYTES // (1024 * 1024),
             "types": ", ".join(extensions)},
        "text": text,
        "error": error,
    }  # fmt: skip


@never_cache
@require_http_methods(["GET", "POST"])
def results_view(request, pk):
    activity = _environmental(pk)
    if request.method == "GET":
        return _tab(request, activity)
    require_perm(request, ENVIRONMENT, write=True)
    form = EnvironmentalResultForm(request.POST, activity=activity)
    form.version = request.POST.get("versio", "")
    warn_unsaved(request, form)
    if form.is_valid():
        try:
            environment.record_results(
                activity, by=request.user, request=request, seen=form.version,
                **form.service_data(),
            )  # fmt: skip
        except ValidationError as error:
            form.add_error(None, error)
            if getattr(error, "code", None) == custom_fields.CHANGED:
                form.version = None  # tornar a desar ja compara amb el que s'ensenya ara
        else:
            messages.success(request, _("Resultats desats."))
            return see_other("administration:activity_environment", activity.pk)
    return _tab(request, activity, form=form)


def _tab(request, activity, *, form=None, text="", error="", wrong=None):
    """La pestanya. Els resultats i les fotos, només amb AC14. `wrong`: la retirada que no val."""
    if not comments.can_see(request.user, activity):
        raise Http404
    context = {
        "activity": activity,
        "tabs": tabs.of(request.user, activity, "activity_environment"),
        "fil": _thread(request, activity, text, error, wrong or {}),
        "reads_results": can(request.user, ENVIRONMENT, write=False),
    }
    if context["reads_results"]:
        context |= _results(request, activity, form)
        context["fil"]["secundari"] = context["form"] is not None  # D19: un sol botó principal
    return render(request, "activities/environment_results.html", context)


def _results(request, activity, form) -> dict:
    version = environment.version(activity)  # abans de llegir res: un canvi d'entremig es nota
    result = environment.results_for(activity)
    if form is None and environment.can_record(activity) and can(request.user, ENVIRONMENT):
        initial = {"species": "", "observations": ""}
        if result is not None:
            grams = result.waste_grams
            initial = {"kilos": None if grams is None else Decimal(grams) / 1000,
                       "species": result.species, "observations": result.observations}  # fmt: skip
        form = EnvironmentalResultForm(activity=activity, initial=initial)
    if form is not None and form.version is None:
        form.version = version
    context = {
        "result": result,
        "custom": custom_fields.shown(activity, custom_fields.RESULTS),
        "kilos": environment.kilos(result.waste_grams) if result else "",
        "form": form,
        "not_yet": not environment.can_record(activity),
        # El primer dia que es pot marcar com a feta (RN-M02-20), si encara no ha arribat
        "results_from": day if (day := states.last_day(activity)) > timezone.localdate() else None,
    }
    if environment_photos.enabled():
        writer = can(request.user, ENVIRONMENT)
        context["photos"] = list(environment_photos.photos_for(activity))
        minors = [photo for photo in context["photos"] if photo.shows_minors]
        for photo in minors:
            photo.minors_ok = environment_photos.people_ok(photo)
            if writer:  # els noms, només per a qui els gestiona
                photo.named = environment_photos.named_people(photo)
        context["minors"] = minors if writer else []
        context["photo_form"] = PhotoForm() if writer and result is not None else None
        context["writer"] = writer
        if context["photo_form"] is not None:
            context["me"] = people.person_choice(request.user.person_id)
        if writer:  # un formulari per fila, amb identificadors propis (revisió T-M02-58)
            for photo in context["photos"]:
                photo.retire_form = RetireForm(auto_id=f"retira-{photo.pk}-%s")
                photo.reauthorise_form = ReauthoriseForm(auto_id=f"reautoritza-{photo.pk}-%s")
    return context


@never_cache
@permission_required(ENVIRONMENT)
@require_GET
def project_view(request, pk):
    project = get_object_or_404(EnvironmentalProject.objects.select_related("department"), pk=pk)
    context = {
        "project": project,
        "summary": environment.project_summary(project),
        "documents": research_documents.for_project(project),
        "upload_form": _upload_form(request.user, project.department_id, project.pk),
    }
    return render(request, "activities/project_detail.html", context)


@never_cache
@permission_required(ENVIRONMENT, write=True)
@require_POST
def photo_upload_view(request, pk):
    activity = _environmental(pk)
    form = PhotoForm(request.POST, request.FILES)
    if form.is_valid():
        data = form.cleaned_data
        try:
            environment_photos.upload(
                activity, data["photo"], by=request.user, author=data["author"],
                usage_permission=data["usage_permission"], shows_people=data["shows_people"],
                shows_minors=data["shows_minors"],
                people_consent=data["people_consent"], request=request,
                author_person=data["author_person"],
            )  # fmt: skip
        except ValidationError as error:
            messages.error(request, " ".join(error.messages))
        else:
            messages.success(
                request,
                _("Foto desada. Digues quines persones hi surten.")
                if data["shows_minors"]
                else _("Foto desada."),
            )
    else:
        messages.error(request, " ".join(e for errors in form.errors.values() for e in errors))
    return see_other("administration:activity_environment", activity.pk)


@never_cache
@require_POST
def comment_publish_view(request, pk, submission):
    """ENC-146 (RN-M02-68): AC14 o AC7 amb «Sí»; el permís i els fitxers els mira el servei. Si
    alguna cosa falla, no es desa res i el text escrit es queda al formulari."""
    activity = _environmental(pk)
    text = request.POST.get("text", "")
    try:
        comments.publish(
            activity, by=request.user, text=text, uploads=request.FILES.getlist("fitxers"),
            submission=submission, request=request,
        )  # fmt: skip
    except ValidationError as error:
        message = " ".join(error.messages)
        if comments.can_publish(request.user, activity):
            return _tab(request, activity, text=text, error=message)
        messages.error(request, message)  # cancel·lada: ja no hi ha formulari on dir-ho
    else:
        messages.success(request, _("Comentari publicat."))
    return see_other("administration:activity_environment", activity.pk)


def _withdraw(request, activity, item, kind, withdraw, done):
    """Retira un comentari o un document del fil. Si el motiu no val, el text no es perd."""
    reason = request.POST.get("motiu", "")
    try:
        withdraw(item, by=request.user, reason=reason, request=request)
    except ValidationError as error:
        message = " ".join(error.messages)
        if getattr(error, "code", None) != "withdrawn":
            wrong = {"id": f"{kind}-{item.pk}", "motiu": reason, "error": message}
            return _tab(request, activity, wrong=wrong)
        messages.error(request, message)  # ja no és al fil: no hi ha on dir-ho
    else:
        messages.success(request, done)
    return see_other("administration:activity_environment", activity.pk)


@never_cache
@permission_required(ENVIRONMENT, write=True)
@require_POST
def comment_withdraw_view(request, pk, comment_id):
    activity = _environmental(pk)
    comment = get_object_or_404(ActivityComment, pk=comment_id, activity=activity)
    return _withdraw(
        request, activity, comment, "comment", comments.withdraw, _("Comentari retirat.")
    )


@never_cache
@permission_required(ENVIRONMENT, write=True)
@require_POST
def attachment_withdraw_view(request, pk, document_id):
    """ENC-078 (P-1133 C): retira un document d'abans, amb motiu. El fitxer no s'esborra."""
    activity = _environmental(pk)
    document = get_object_or_404(ResearchDocument, pk=document_id, activity=activity)
    return _withdraw(
        request, activity, document, "document", research_documents.withdraw,
        _("Document retirat."),
    )  # fmt: skip


@never_cache
@require_POST
def author_search_view(request, pk):
    """T-M02-61 (P-880 B, decisió 112): el selector de l'autor, amb AC14 sobre la sortida. Sense
    permís, 403 (contracte del selector, sistema de disseny §6.32); sense sessió, la redirecció a
    l'entrada de sempre (`LoginRequiredMiddleware`). La cerca i els seus límits són del servei.
    T-M02-62 (P-895, decisió 113): per POST amb CSRF, perquè el text no quedi a cap adreça."""
    if not can(request.user, ENVIRONMENT):
        return HttpResponseForbidden()
    if not environment_photos.enabled():
        raise Http404
    activity = _environmental(pk)
    if not can(request.user, ENVIRONMENT, activity):
        return HttpResponseForbidden()
    context = people.search_people(request.POST.get("q", ""), account=request.user)
    return render(request, "_selector_persones_resultats.html", context)


@never_cache
@permission_required(ENVIRONMENT, write=True)
@require_POST
def photo_retire_view(request, pk, photo_id):
    if not environment_photos.enabled():  # apagat, com la resta de les fotos: «no trobat»
        raise Http404
    activity = _environmental(pk)
    photo = get_object_or_404(EnvironmentalPhoto, pk=photo_id, result__activity=activity)
    form = RetireForm(request.POST)
    try:
        if not form.is_valid():
            raise ValidationError(_("Cal el motiu de la retirada."))
        environment_photos.retire(
            photo, by=request.user, reason=form.cleaned_data["reason"], request=request
        )
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, _("Foto retirada."))
    return see_other("administration:activity_environment", activity.pk)


@never_cache
@permission_required(ENVIRONMENT, write=True)
@require_POST
def photo_people_view(request, pk, photo_id):
    """ENC-024 (P-1050 B): afegeix (`person`) o treu (`remove`) una persona que surt a la foto."""
    if not environment_photos.enabled():
        raise Http404
    activity = _environmental(pk)
    photo = get_object_or_404(EnvironmentalPhoto, pk=photo_id, result__activity=activity)
    removed = request.POST.get("remove")
    try:
        environment_photos.change_person(
            photo, removed or request.POST.get("person"), add=not removed, by=request.user,
            request=request,
        )  # fmt: skip
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, _("Persones de la foto desades."))
    return see_other("administration:activity_environment", activity.pk)


@never_cache
@permission_required(ENVIRONMENT, write=True)
@require_POST
def photo_reauthorise_view(request, pk, photo_id):
    """T-M02-58 (P-845): «L'autor ha autoritzat el text nou», amb confirmació i registre."""
    if not environment_photos.enabled():
        raise Http404
    activity = _environmental(pk)
    photo = get_object_or_404(EnvironmentalPhoto, pk=photo_id, result__activity=activity)
    try:
        if not ReauthoriseForm(request.POST).is_valid():
            raise ValidationError(_("Cal confirmar que l'autor ha autoritzat el text nou."))
        environment_photos.reauthorise(photo, by=request.user, request=request)
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, _("Permís per a la web desat."))
    return see_other("administration:activity_environment", activity.pk)


# --- ENC-147 (RN-M02-60 i 68): les tres pestanyes de «Medi ambient» ------------------------------
# AC14, n'hi ha prou amb «Cons.» (la junta), i cap persona. El POST dels llistats només porta la
# cerca o demana el fitxer: no canvia res.

GROUPS = {"projecte": "project", "subtipus": "subtype"}
RESULT_ORDERS = {
    "activitat": ["title"],
    "data": ["starts_on"],
    "subtipus": ["subtype__name"],
    "projecte": ["project__name"],
    "residus": ["environmental_result__waste_grams"],
}


class ResultsForm(ListingForm):
    projecte = forms.ModelChoiceField(
        label=gettext_lazy("Projecte"), required=False, empty_label=gettext_lazy("Tots"),
        queryset=EnvironmentalProject.objects.all(),
    )  # fmt: skip
    subtipus = forms.ModelChoiceField(
        label=gettext_lazy("Subtipus"), required=False, empty_label=gettext_lazy("Tots"),
        queryset=EnvironmentalSubtype.objects.all(),
    )  # fmt: skip
    estat = forms.ChoiceField(  # MAN-91: on porta «Per fer ara»
        label=gettext_lazy("Resultats"), required=False,
        choices=[
            ("", gettext_lazy("Tots")),
            (environment.PENDING, gettext_lazy("Fetes i sense resultats")),
        ],
    )  # fmt: skip
    mostra = forms.ChoiceField(
        label=gettext_lazy("Mostra"), required=False,
        choices=[
            ("", gettext_lazy("Les activitats")),
            ("projecte", gettext_lazy("Els totals per projecte")),
            ("subtipus", gettext_lazy("Els totals per subtipus")),
        ],
    )  # fmt: skip


@never_cache
@permission_required(ENVIRONMENT)
@require_http_methods(["GET", "POST"])
def overview_view(request):
    """Resultats (P-545, decisió 115): les xifres són les de les files filtrades, i el fitxer porta
    la taula que es veu, sencera."""
    form = ResultsForm(
        request,
        search_label=gettext_lazy("Activitat, lloc o espècie"),
        date_label=gettext_lazy("Data"),
    )
    data = form.filters
    rows = environment.overview_rows().filter(between(data, "starts_on"))
    for name, field in GROUPS.items():
        if data.get(name):
            rows = rows.filter(**{field: data[name]})
    if data.get("estat"):
        rows = environment.without_results(rows)
    if text := data.get("q"):
        rows = rows.filter(
            matches(text, "title", "place__name", "place_text", "environmental_result__species")
        )
    listing = Listing(
        request, form, rows.select_related("project", "subtype", "environmental_result"),
        orders=RESULT_ORDERS, default="-data",
    )  # fmt: skip
    shown = data.get("mostra")
    groups = environment.totals_by(rows, GROUPS[shown]) if shown else None
    if request.POST.get("format") == "csv" and not form.errors:
        return _results_csv(listing, shown, groups)
    for activity in listing.page:
        activity.result = result = getattr(activity, "environmental_result", None)
        activity.kilos = environment.kilos(result.waste_grams) if result else ""
    context = {"totals": environment.totals(rows), "groups": groups, "shown": shown}
    return listing.render("activities/environment_overview.html", context)


def _results_csv(listing, shown, groups) -> HttpResponse:
    """Com l'ocupació (`reports.py`), sense cap persona: no deixa fila al registre."""
    if shown:
        name = _("Projecte") if shown == "projecte" else _("Subtipus")
        none = _("Sense projecte") if shown == "projecte" else _("Sense subtipus")
        headers = [name, _("Activitats"), _("Amb resultats"), _("Residus (kg)")]
        if groups:
            headers += [custom_fields.header(field) for field, *_rest in groups[0]["custom"]]
        rows = [
            [group["name"] or none, group["total"], group["with_results"],
             environment.kilos(group["grams"] or 0).removesuffix(" kg"),
             *(custom_fields.cell(field, value) for field, value, _text in group["custom"])]
            for group in groups
        ]  # fmt: skip
    else:
        headers = [_("Activitat"), _("Data"), _("Lloc"), _("Subtipus"), _("Projecte"),
                   _("Resultats"), _("Residus (kg)"), _("Espècies")]  # fmt: skip
        listed = listing.page.paginator.object_list
        columns, values = custom_fields.columns(), custom_fields.results_of(listed)
        headers += [custom_fields.header(field) for field in columns]
        rows = []
        for activity in listed.select_related("place"):
            held = values.get(activity.pk, {})
            result = getattr(activity, "environmental_result", None)
            rows.append(
                [activity.title, activity.starts_on.strftime("%d/%m/%Y"), activity.place_name,
                 activity.subtype or "", activity.project or "",
                 _("Registrats") if result else _("Pendents"),
                 environment.kilos(result.waste_grams).removesuffix(" kg") if result else "",
                 ", ".join(result.species.splitlines()) if result else "",
                 *(custom_fields.cell(field, held.get(field)) for field in columns)]
            )  # fmt: skip
    response = HttpResponse(to_csv(headers, rows), content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="resultats-ambientals.csv"'
    return response


PROJECT_ORDERS = {
    "projecte": ["name"],
    "estat": [by_label("status", EnvironmentalProject.Status.choices)],
    "activitats": ["activity_count"],
    "residus": ["grams"],
}


@never_cache
@permission_required(ENVIRONMENT)
@require_http_methods(["GET", "POST"])
def projects_view(request, vista):
    form = ListingForm(request, search_label=gettext_lazy("Projecte"))
    rows = environment.projects()
    if text := form.filters.get("q"):
        rows = rows.filter(matches(text, "name", "objective"))
    listing = Listing(request, form, rows, orders=PROJECT_ORDERS, default="projecte")
    for project in listing.page:
        project.kilos = environment.kilos(project.grams or 0)
    return listing.render("activities/environment_projects.html", {})


DOCUMENT_ORDERS = {
    "document": ["title"],
    "data": ["uploaded_at"],
    "departament": ["department__name"],
    "projecte": ["project__name"],
}


@never_cache
@permission_required(ENVIRONMENT)
@require_http_methods(["GET", "POST"])
def documents_view(request, vista):
    form = ListingForm(
        request,
        search_label=gettext_lazy("Títol, departament o projecte"),
        date_label=gettext_lazy("Data"),
    )
    data = form.filters
    rows = research_documents.of_departments().filter(between(data, "uploaded_at__date"))
    if text := data.get("q"):
        rows = rows.filter(matches(text, "title", "department__name", "project__name"))
    listing = Listing(request, form, rows, orders=DOCUMENT_ORDERS, default="-data")
    context = {"upload_form": _upload_form(request.user, research_documents.default_department())}
    return listing.render("activities/environment_documents.html", context)


class ResearchDocumentForm(forms.Form):
    title = forms.CharField(label=gettext_lazy("Títol"), max_length=200)
    department = forms.ModelChoiceField(
        label=gettext_lazy("Departament"), queryset=research_documents.departments()
    )
    project = forms.ModelChoiceField(
        label=gettext_lazy("Projecte"), required=False, empty_label=gettext_lazy("Cap"),
        queryset=EnvironmentalProject.objects.filter(status=EnvironmentalProject.Status.ACTIVE),
        help_text=gettext_lazy("És opcional. El document sortirà també a la fitxa del projecte."),
    )  # fmt: skip
    document = forms.FileField(label=gettext_lazy("Document (PDF)"))


class DocumentProjectForm(forms.Form):
    project = forms.ModelChoiceField(
        label=gettext_lazy("Projecte"), required=False, empty_label=gettext_lazy("Cap"),
        queryset=EnvironmentalProject.objects.all(),
        help_text=gettext_lazy("El document surt també a la fitxa del projecte."),
    )  # fmt: skip

    def __init__(self, *args, document, **kwargs):
        super().__init__(*args, initial={"project": document.project_id}, **kwargs)
        # Els que es poden triar en pujar-lo i el que ja té, encara que sigui acabat.
        offered = Q(status=EnvironmentalProject.Status.ACTIVE) | Q(pk=document.project_id)
        self.fields["project"].queryset = EnvironmentalProject.objects.filter(offered)


def _upload_form(account, department_id, project_id=None):
    """El formulari de pujada, amb el departament i el projecte ja triats, si el compte en pot
    pujar. Un projecte acabat no és a la llista: no en surt cap de triat."""
    if not can(account, ENVIRONMENT):
        return None
    return ResearchDocumentForm(initial={"department": department_id, "project": project_id})


@never_cache
@permission_required(ENVIRONMENT, write=True)
@require_http_methods(["GET", "POST"])
def research_document_upload_view(request):
    """P-545 (RN-M02-60): AC14 amb edició puja un document de recerca. ENC-147: el formulari és a la
    pestanya «Documents» i a la fitxa del projecte; aquí hi ha l'adreça d'abans, que hi porta, i la
    pàgina amb els errors si alguna cosa falla. El servei torna a comprovar el permís."""
    documents = reverse("administration:environment_overview", kwargs={"vista": "documents"})
    if request.method == "GET":
        return redirect(f"{documents}#puja")
    form = ResearchDocumentForm(request.POST, request.FILES)
    if form.is_valid():
        data = form.cleaned_data
        try:
            research_documents.upload(
                data["document"], title=data["title"], department=data["department"],
                project=data["project"], by=request.user, request=request,
            )  # fmt: skip
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, _("Document desat."))
            return HttpResponseRedirect(documents, status=303)
    return render(request, "activities/research_document_form.html", {"form": form})


@never_cache
@permission_required(ENVIRONMENT, write=True)
@require_http_methods(["GET", "POST"])
def research_document_project_view(request, document_id):
    """ENC-181 (P-1373 B): posar, canviar o treure el projecte d'un document del departament. El
    d'un adjunt és el de la seva sortida: «no trobat». El servei torna a comprovar el permís."""
    document = get_object_or_404(research_documents.of_departments(), pk=document_id)
    # Un camp que no s'ha enviat no és «Cap»: es torna a ensenyar el formulari i no canvia res.
    sent = request.POST if "project" in request.POST else None
    form = DocumentProjectForm(sent, document=document)
    if form.is_valid():
        try:
            changed = research_documents.set_project(
                document, form.cleaned_data["project"], by=request.user, request=request
            )
        except ValidationError as error:
            form.add_error("project", error)
        else:
            messages.success(
                request, _("Projecte desat.") if changed else _("No s'ha canviat res.")
            )
            documents = reverse(
                "administration:environment_overview", kwargs={"vista": "documents"}
            )
            return HttpResponseRedirect(documents, status=303)
    context = {"form": form, "document": document}
    return render(request, "activities/research_document_project.html", context)
