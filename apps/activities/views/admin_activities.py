"""Activitats a l'administració (T-M02-06a i 06b; vistes portades de la branca aparcada sobre els
serveis de `master`): llistat i fitxa (06a), i crear i editar un curs o una sortida amb el lloc, el
preu estàndard i el motiu del preu diferent (06b; vistes de la T-M02-40, RN-M02-40 i 41).

- **Permís:** AC7 (`activities.manage`). El decorador el comprova abans que res i el servei, de
  nou. Sense permís, sempre «no trobat», també per a una activitat que no existeix.
- **Dades personals:** la fitxa només mostra el nom de la persona responsable i el dels
  instructors; cap inscrit. La llista de responsables només ofereix qui pot gestionar activitats.
- Publicar, tancar, cancel·lar, sessions, programa i duplicar són de la T-M02-06c.
- **Dos llistats** (ENC-143): «Cursos» i «Activitats», la mateixa vista per a cada classe. Una
  adreça desada d'abans (`?classe=…`, `?estat=reforc`) porta al llistat bo amb els altres filtres.
"""

import datetime

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models.functions import Coalesce
from django.http import Http404, HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST

from apps.core import business_settings, dates, money
from apps.core.charges import euros
from apps.core.listing import Listing, ListingForm, between, by_label, matches
from apps.core.permissions import has_perm, permission_required
from apps.core.quick_add import DEPARTMENT, offer
from apps.members import services as people
from apps.website import clients

from .. import (
    cancellation,
    closing,
    duplicate,
    enrolment,
    environment,
    guests,
    material_cost,
    reinforcement,
    services,
    sessions,
    states,
    stats,
    traits,
)
from ..forms import (
    ActivityForm,
    BlockForm,
    GuardianForm,
    GuestEnrolmentForm,
    MaterialCostForm,
    SessionForm,
)
from ..models import Activity, OutingType, SpecialitiesRule, TrainingCatalogueEntry
from ..permissions import (
    CATALOGUE,
    ENROL_IN_PERSON,
    ENVIRONMENT,
    MANAGE,
    MATERIAL_COST,
    MATERIAL_COST_FIELD,
    MESSAGE,
    PARTICIPANTS,
    PLACES_VIEW,
    REPORTS,
    can,
    require,
)
from . import see_other
from .admin_catalogue import LEVEL, OUTING_TYPE, PROJECT, SUBTYPE
from .admin_places import PLACE

MARGIN_VIEW = "expenses.margin.view"  # MG6: el marge és del 09; aquí només l'enllaç
TYPICAL_EQUIPMENT = "equipment.typical.manage"  # MT5: el material és del 03; només l'enllaç
S = Activity.Status
K = Activity.Kind
ADD_TITLES = {K.COURSE: _("Curs nou"), K.ACTIVITY: _("Activitat nova")}
ADDED = _("Activitat creada en esborrany. Afegeix-hi les sessions o el programa i publica-la.")
SAVED = _("Canvis desats. Queden al registre d'activitat amb el valor anterior.")
OTHER_TYPE = _(
    "Encara no s'ha desat res: ara el formulari demana el que fa falta per a «%(name)s». Revisa'l "
    "i torna a desar."
)
UNCHANGED = _("No hi havia cap canvi per desar.")
DUPLICATED = _("Còpia creada en esborrany. Revisa-la i publica-la quan sigui a punt.")
SCHEDULE_DONE = _("Desat. El canvi queda al registre d'activitat.")
STATE_DONE = _("Estat desat. Queda al registre d'activitat.")
DESK_DONE = _("Inscripció feta. Si es paga, la persona rebrà al correu l'enllaç per pagar.")
ALL = "totes"
FILTERS = (
    ("", _("En preparació o en marxa")),  # sense triar res, les que encara s'han de fer
    (ALL, _("Totes")),
    *((status.value, status.label) for status in S),
)
FREE, LOW = "lliures", "poques"  # ENC-129: les mateixes consultes que les xifres del dashboard


# ENC-143: d'on surt el «Tipus» de cada llistat.
TYPES = {K.COURSE: TrainingCatalogueEntry, K.ACTIVITY: OutingType}
TYPE_FIELDS = {K.COURSE: "catalogue_entry", K.ACTIVITY: "outing_type"}
LISTS = {K.COURSE: "administration:courses", K.ACTIVITY: "administration:activities"}


class ActivityFilterForm(ListingForm):
    tipus = forms.ModelChoiceField(
        label=_("Tipus"), required=False, empty_label=_("Tots"), queryset=None
    )
    estat = forms.ChoiceField(label=_("Estat"), required=False, choices=FILTERS)
    places = forms.ChoiceField(
        label=_("Places a les properes"), required=False,
        choices=[
            ("", _("Totes")),
            (FREE, _("Amb places lliures")),
            (LOW, _("Amb poca ocupació")),
        ],
    )  # fmt: skip

    def __init__(self, request, kind):
        super().__init__(request, search_label=_("Títol o lloc"), date_label=_("Inici"))
        # També els desactivats: les activitats d'abans els conserven.
        self.fields["tipus"].queryset = TYPES[kind].objects.order_by("name")
        if request.method == "GET" and self.data.get("estat") == "vives":
            del self.data["estat"]  # una adreça desada d'abans de l'ENC-121: ara és el filtre buit


ORDERS = {
    "inici": ["starts_on"],
    "titol": ["title"],
    "lloc": [Coalesce("place__name", "place_text")],
    "estat": [by_label("status", S.choices)],
}


def _activity(pk):
    related = ("catalogue_entry", "outing_type", "subtype", "project", "department")
    return get_object_or_404(
        Activity.objects.select_related(*related, "responsible", "min_level", "place"), pk=pk
    )


def _to_detail(activity):
    return see_other("administration:activity_detail", activity.pk)


def _moved(request, kind):
    """On és ara una adreça desada d'abans de l'ENC-143, si no és aquest llistat."""
    data = request.GET.copy()
    if data.get("estat") == "reforc" and reinforcement.sees_courses(request.user):
        return reverse("administration:reinforcements")
    asked = K.read(data.pop("classe", [""])[-1])
    if asked in ("", kind):
        return None
    return reverse(LISTS[asked]) + (f"?{data.urlencode()}" if data else "")


def _list(request, kind):
    if request.method == "GET" and (url := _moved(request, kind)):
        return redirect(url)
    form = ActivityFilterForm(request, kind)
    data = form.filters
    state = data.get("estat")
    activities = Activity.objects.filter(kind=kind).select_related(TYPE_FIELDS[kind], "place")
    if state in S.values:
        activities = activities.filter(status=state)
    elif state != ALL:
        activities = activities.filter(status__in=states.EDITABLE_STATUSES)
    if data.get("tipus"):
        activities = activities.filter(**{TYPE_FIELDS[kind]: data["tipus"]})
    if data.get("q"):
        activities = activities.filter(matches(data["q"], "title", "place__name", "place_text"))
    activities = activities.filter(between(data, "starts_on"))
    free_places = None
    if data.get("places") == FREE:
        activities = activities.filter(pk__in=stats.with_free_places().values("pk"))
        free_places = stats.free_places(stats.with_free_places().filter(pk__in=activities))
    elif data.get("places") == LOW:
        low = stats.low_occupancy(business_settings.get(stats.LOW_OCCUPANCY))
        activities = activities.filter(pk__in=low.values("pk"))
    orders = ORDERS | {"tipus": [f"{TYPE_FIELDS[kind]}__name"]}
    found = Listing(request, form, activities, orders=orders, default="inici")
    context = {
        "courses": kind == K.COURSE,
        "free_places": free_places,
        "places_link": has_perm(request.user, PLACES_VIEW),
        "catalogue_link": has_perm(request.user, CATALOGUE, write=True),
        # ENC-125: «Duplica» a cada fila, amb el permís de la fitxa; el servei el torna a demanar.
        "can_duplicate": has_perm(request.user, MANAGE, write=True),
    }
    return found.render("activities/activity_list.html", context)


@never_cache
@permission_required(MANAGE)
@require_http_methods(["GET", "POST"])  # el POST només porta la cerca (ENC-120)
def courses_view(request):
    return _list(request, K.COURSE)


@never_cache
@permission_required(MANAGE)
@require_http_methods(["GET", "POST"])
def activities_view(request):
    return _list(request, K.ACTIVITY)


def _offer(request, form):
    """ENC-126: «Afegeix-ne un de nou», a cada catàleg que aquest compte pot editar."""
    offer(
        request, form, place=PLACE, outing_type=OUTING_TYPE, subtype=SUBTYPE, project=PROJECT,
        min_level=LEVEL, department=DEPARTMENT,
    )  # fmt: skip


def _warn_days(request, form):
    """ENC-170: posar-hi un festiu o un dia tancat avisa, però no ho prohibeix. D'una sortida, tots
    els dies; d'un curs, el primer i l'últim: els altres són els de les sessions. També avisa si la
    data límit s'ha quedat a les 00:00."""
    for text in dates.midnights(form, *({"registration_closes_at"} & form.fields.keys())):
        messages.warning(request, text)
    if not {"starts_on", "ends_on"} & set(form.changed_data):
        return
    first, last = form.cleaned_data["starts_on"], form.cleaned_data["ends_on"]
    length = (last - first).days
    days = (0, length) if form.kind == K.COURSE else range(length + 1)
    for text in dates.warnings({first + datetime.timedelta(days=n) for n in days}):
        messages.warning(request, text)


def _form(request, kind, activity=None):
    """El formulari i si s'ha de desar. Si s'ha triat un altre tipus, no: es torna amb els camps
    d'aquell tipus i el que ja s'havia escrit (ENC-142 (b)). Amb HTMX passa en triar-lo; sense
    JavaScript, en prémer el botó, i s'avisa."""
    post = request.POST if request.method == "POST" else None
    form = ActivityForm(post, kind=kind, activity=activity, user=request.user)
    save = post is not None
    if save and form.chosen_type:
        htmx, shown = request.headers.get("HX-Request"), post.get("camps_de")
        if htmx or shown not in (None, str(form.chosen_type.pk)):
            save = False
            form = ActivityForm(post, kind=kind, activity=activity, user=request.user, redraw=True)
            if shown and not htmx:
                messages.warning(request, OTHER_TYPE % {"name": form.chosen_type})
    _offer(request, form)
    return form, save


def _create(request, kind):
    form, save = _form(request, kind)
    if save and form.is_valid():
        create = services.create_course if kind == K.COURSE else services.create_outing
        try:
            activity = create(by=request.user, request=request, **form.service_data())
        except ValidationError as error:  # una regla del servei: al formulari, sense desar res
            form.add_error(None, error)
        else:
            messages.success(request, ADDED)
            _warn_days(request, form)
            return _to_detail(activity)
    context = {"form": form, "title": ADD_TITLES[kind], "activity": None, "list_url": LISTS[kind]}
    return render(request, "activities/activity_form.html", context)


@never_cache
@permission_required(MANAGE, write=True)
@require_http_methods(["GET", "POST"])
def activity_course_add_view(request):
    return _create(request, K.COURSE)


@never_cache
@permission_required(MANAGE, write=True)
@require_http_methods(["GET", "POST"])
def activity_outing_add_view(request):
    return _create(request, K.ACTIVITY)


def _standard(activity):
    """La còpia estàndard del preu, si n'hi ha i és diferent del preu de l'activitat (RN-M02-41)."""
    member, non_member = (
        activity.standard_price_member_cents,
        activity.standard_price_non_member_cents,
    )
    if member is None or (member, non_member) == (
        activity.price_member_cents,
        activity.price_non_member_cents,
    ):
        return None
    return {"member": money.price(member), "non_member": money.price(non_member)}


def _material_cost(request, activity, form=None):
    """C7 per veure el cost previst; AC23 (per objecte) per canviar-lo (RN-M02-43, CA-M02-45)."""
    if not has_perm(request.user, MATERIAL_COST_FIELD, activity):
        return None
    can_change = has_perm(request.user, MATERIAL_COST, activity, write=True)
    if form is None and states.is_editable(activity) and can_change:
        cost = activity.material_cost_cents
        form = MaterialCostForm(initial={"cost": cost, "note": activity.material_cost_note})
    cost, standard = activity.material_cost_cents, activity.standard_material_cost_cents
    new = material_cost.new_cost(activity)  # ENC-056 (P-1072 C): el material ha canviat
    return {
        "new_cents": new,
        "new_cost": None if new is None else euros(new),
        "can_recalculate": can_change,
        "cost": None if cost is None else euros(cost),
        "standard": None if standard is None else euros(standard),
        "differs": standard is not None and cost != standard,
        "form": form,
    }


DESK_LABELS = {
    "accept_privacy": _("Ha llegit i accepta la política de privacitat"),
}


def _desk_form(request, activity, data=None):
    """Inscripció presencial d'un convidat (T-M02-14; AC5): només si l'activitat és oberta a no
    socis i té les inscripcions obertes. Qui atén demana la data de naixement (P-458)."""
    if data is None and not (
        has_perm(request.user, ENROL_IN_PERSON, write=True)
        and activity.open_to_non_members
        and enrolment.is_open(activity)
    ):
        return None
    form = GuestEnrolmentForm(data, activity=activity, prefix="presencial")
    for name, label in DESK_LABELS.items():
        if name in form.fields:
            form.fields[name].label = label
    return form


def _duplicate(request, activity):
    """T-M02-06c3 (026; RN-M02-21 i 44): una còpia en esborrany que comença el dia que es tria;
    porta a editar-la. El servei comprova AC7, la data i els llocs. ENC-125: el formulari s'envia
    amb HTMX (també des de la finestra del llistat): un error es diu al mateix formulari i, si va
    bé, `HX-Redirect` porta tota la pàgina a la còpia. Sense JavaScript, com sempre."""
    htmx = request.headers.get("HX-Request")
    try:
        new_start = datetime.date.fromisoformat(request.POST.get("nou_inici", ""))
        copy = duplicate.duplicate(activity, new_start, by=request.user, request=request)
    except ValueError:
        error = _("Escriu la data d'inici de la còpia.")
    except ValidationError as invalid:
        error = " ".join(invalid.messages)
    else:
        messages.success(request, DUPLICATED)
        if activity.project_id and not copy.project_id:
            messages.warning(
                request, _("El projecte d'aquesta sortida ja és acabat: la còpia no en té cap.")
            )
        if htmx:  # un 303 el seguiria HTMX i pintaria la pàgina de la còpia dins del formulari
            response = HttpResponse(status=204)
            response["HX-Redirect"] = reverse("administration:activity_edit", args=[copy.pk])
            return response
        return see_other("administration:activity_edit", copy.pk)
    if htmx:
        return _detail(request, activity, duplicate_error=error)
    messages.error(request, error)
    return _to_detail(activity)


def _recalculate(request, activity):
    """ENC-056 (P-1072 C; RN-M02-43): el cost previst amb les dades d'ara. El servei comprova AC23
    i que la xifra sigui la que s'ha confirmat."""
    shown = request.POST["recalcula"]
    try:
        material_cost.recalculate(
            activity, int(shown) if shown.isdecimal() else None, by=request.user, request=request
        )
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, _("Cost de material previst recalculat. No canvia cap càrrec."))
    return _to_detail(activity)


def _state_actions(request, activity) -> list[tuple[str, str]]:
    """Els passos d'estat que el responsable pot fer ara (RN-M02-02). El servei torna a
    comprovar el permís i les condicions; aquí només es decideix quins botons surten. AC7 només
    té l'abast «tot»: qui veu la fitxa també pot canviar l'estat."""
    targets, actions = states.allowed_targets(activity), []
    enrols = traits.has(activity, "has_enrolment")
    if activity.status == S.DRAFT:
        actions.append(("publica", _("Publica")))
    if activity.status == S.OPEN and enrols:
        actions.append(("tanca", _("Tanca les inscripcions")))
    if activity.status == S.REGISTRATION_CLOSED and enrols:
        actions.append(("reobre", _("Reobre les inscripcions")))
    if S.DONE in targets:
        actions.append(("feta", _("Marca-la com a feta")))
    return actions


def _change_state(request, activity):
    """T-M02-06c1: publicar, tancar, reobrir, marcar feta o cancel·lar (amb motiu; les
    inscripcions i els càrrecs, amb `cancellation.cancel_activity`, RN-M02-13)."""
    action, who = request.POST.get("accio"), {"by": request.user, "request": request}
    steps = {
        "publica": lambda: states.publish(activity, **who),
        "tanca": lambda: states.close_registration(activity, **who),
        "reobre": lambda: states.reopen_registration(
            activity, closes_at=_moment(request.POST.get("closes_at")), **who
        ),
        "feta": lambda: states.mark_done(activity, **who),
        "cancella": lambda: cancellation.cancel_activity(
            activity, reason=request.POST.get("motiu", ""), **who
        ),
    }
    if action not in steps:
        raise Http404
    try:
        steps[action]()
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, STATE_DONE)
    return _to_detail(activity)


def _moment(value):
    """La data límit nova en reobrir (opcional): `AAAA-MM-DDTHH:MM`, en l'hora local."""
    if not value:
        return None
    try:
        return timezone.make_aware(datetime.datetime.strptime(value, "%Y-%m-%dT%H:%M"))
    except ValueError as error:
        raise ValidationError(_("Escriu el dia i l'hora de la data límit.")) from error


SCHEDULE_KEYS = ("sessio_nova", "edita_sessio", "cancel_sessio", "bloc_nou", "treu_bloc")


def _blocks_data(activity) -> list[dict]:
    return [
        {name: getattr(block, name) for name in sessions.BLOCK_FIELDS}
        for block in activity.programme_blocks.order_by("order")
    ]


def _edit_schedule(request, activity):
    """T-M02-06c2: afegir o cancel·lar una sessió i afegir o treure un bloc del programa;
    T-M02-06c4: canviar una sessió (AC7; els serveis de `sessions` tornen a comprovar el permís
    i les regles)."""
    who, post = {"by": request.user, "request": request}, request.POST
    session_form = block_form = None
    notices = ()
    try:
        if "sessio_nova" in post:
            session_form = SessionForm(post)
            if not session_form.is_valid():
                return _detail(request, activity, session_form=session_form)
            sessions.add_session(activity, **session_form.cleaned_data, **who)
        elif "edita_sessio" in post:
            session = get_object_or_404(activity.sessions, pk=post.get("edita_sessio"))
            session_form = SessionForm(post, session=session)
            if not session_form.is_valid():
                return _detail(request, activity, session_form=session_form)
            data = dict(session_form.cleaned_data)
            people = data.pop("instructors")
            with transaction.atomic():  # o tot o res: els requisits dels instructors poden fallar
                sessions.update_session(session, **data, **who)
                sessions.set_instructors(session, people, **who)
            notices = session.date_notices
        elif "cancel_sessio" in post:
            session = get_object_or_404(activity.sessions, pk=post.get("cancel_sessio"))
            sessions.cancel_session(session, reason=post.get("motiu", ""), **who)
        elif "bloc_nou" in post:
            block_form = BlockForm(post)
            if not block_form.is_valid():
                return _detail(request, activity, block_form=block_form)
            blocks = [*_blocks_data(activity), block_form.cleaned_data]
            sessions.set_programme(activity, blocks, **who)
        else:
            blocks = _blocks_data(activity)
            index = int(post.get("treu_bloc", "0") or 0) - 1
            if not 0 <= index < len(blocks):
                raise Http404
            sessions.set_programme(activity, blocks[:index] + blocks[index + 1 :], **who)
    except ValidationError as error:
        form = session_form or block_form
        if form is None:
            messages.error(request, " ".join(error.messages))
            return _to_detail(activity)
        form.add_error(None, error)
        return _detail(request, activity, session_form=session_form, block_form=block_form)
    messages.success(request, SCHEDULE_DONE)
    for notice in notices:  # ENC-095
        messages.warning(request, notice)
    names = ("starts_at", "ends_at")
    if session_form and set(names) & set(session_form.changed_data):  # ENC-170
        days = {timezone.localdate(session_form.cleaned_data[name]) for name in names}
        for text in dates.warnings(days) + dates.midnights(session_form, *names):
            messages.warning(request, text)
    return _to_detail(activity)


def _detail(
    request,
    activity,
    material_form=None,
    desk_form=None,
    session_form=None,
    block_form=None,
    desk_person_error="",
    desk_person_guardian=None,
    desk_person_chosen=None,
    duplicate_error="",
):
    without_instructor = set(
        sessions.sessions_without_instructor(timezone.now())
        .filter(activity=activity)
        .values_list("pk", flat=True)
    )
    editable = states.is_editable(activity) and has_perm(request.user, MANAGE, write=True)
    # RN-M02-62: un curs en esborrany no es publica sense cap sessió ni si una no té instructor
    unassigned = (
        list(states.sessions_missing_instructor(activity).values_list("pk", flat=True))
        if activity.status == S.DRAFT
        else []
    )
    edited = session_form if session_form is not None and session_form.prefix != "sessio" else None
    session_rows = []
    for session in activity.sessions.select_related("place").prefetch_related("instructors"):
        row = {
            "session": session,
            "instructors": list(session.instructors.all()),
            "needs_instructor": session.pk in without_instructor,
            "unassigned": session.pk in unassigned,
        }
        if editable and not session.cancelled:  # T-M02-06c4
            mine = edited is not None and edited.prefix == f"sessio-{session.pk}"
            row["form"] = edited if mine else SessionForm(session=session)
            offer(request, row["form"], place=PLACE)
        session_rows.append(row)
    new_session = SessionForm() if session_form is None or edited else session_form
    new_block = block_form or BlockForm()
    for form in (new_session, new_block):
        offer(request, form, place=PLACE)
    context = {
        "activity": activity,
        "type_label": traits.label(activity),
        "has": traits.of(activity),  # RN-M02-70: el que no té no surt
        "price_member": money.price(activity.price_member_cents),
        "price_non_member": money.price(activity.price_non_member_cents),
        "standard": _standard(activity),
        "session_rows": session_rows,
        "needs_instructor": bool(without_instructor),
        "first_unassigned": unassigned[0] if unassigned and editable else None,
        "blocks_publish": bool(unassigned),
        "missing_sessions": activity.status == S.DRAFT and states.missing_sessions(activity),
        "blocks": activity.programme_blocks.select_related("place"),
        "specialities": [entry.name for entry in activity.required_specialities.all()],
        "any_speciality": activity.specialities_rule == SpecialitiesRule.ANY,
        "editable": states.is_editable(activity),
        "margin_link": has_perm(request.user, MARGIN_VIEW, activity),
        "typical_link": has_perm(request.user, TYPICAL_EQUIPMENT, activity),  # ENC-036
        "participants_link": has_perm(request.user, PARTICIPANTS, activity),  # AC8 (P-1080 B)
        "schedule_link": has_perm(request.user, REPORTS, activity),  # AC20 (T-M02-24b)
        # T-M02-20b: resultats d'una sortida de medi ambient (AC14)
        "environment_link": environment.is_environmental(activity)
        and has_perm(request.user, ENVIRONMENT),
        # T-M02-21c: el missatge als inscrits (AC15)
        "can_message": has_perm(request.user, MESSAGE, activity, write=True),
        "material": _material_cost(request, activity, material_form),
        "desk_form": desk_form or _desk_form(request, activity),
        # ENC-013 (P-1203 = A): primer es busca la persona que ja existeix (AC5, també si
        # l'activitat és només per a socis); el servei torna a comprovar el permís i l'id.
        "desk_person": can(request.user, ENROL_IN_PERSON, activity) and enrolment.is_open(activity),
        "desk_person_error": desk_person_error,
        "desk_person_guardian": desk_person_guardian,  # ENC-025
        "desk_person_chosen": desk_person_chosen,
        "state_actions": _state_actions(request, activity),
        "can_duplicate": has_perm(request.user, MANAGE, write=True),
        "duplicate_error": duplicate_error,  # ENC-125
        "schedule_editable": editable,
        "session_form": new_session,
        "block_form": new_block,
        "can_cancel": S.CANCELLED in states.allowed_targets(activity)
        and has_perm(request.user, MANAGE, write=True),
        # T-M02-22b: «Què falta per tancar» (sense dades personals; el tancament és del 09)
        "blockers": closing.closing_blockers(activity) if activity.status == S.DONE else None,
    }
    return render(request, "activities/activity_detail.html", context)


@never_cache
@permission_required(MANAGE)
@require_http_methods(["GET", "POST"])
def activity_detail_view(request, pk):
    """GET: la fitxa. POST: el cost de material previst (AC23 per objecte; T-M02-40c, ENC-056) o la
    inscripció presencial d'un convidat (AC5; T-M02-14)."""
    activity = _activity(pk)
    if request.method == "GET":
        return _detail(request, activity)
    if "inscripcio_presencial" in request.POST:
        return _enrol_at_desk(request, activity)
    if "inscripcio_persona" in request.POST:
        return _enrol_existing(request, activity)
    if "accio" in request.POST:
        return _change_state(request, activity)
    if "duplica" in request.POST:
        return _duplicate(request, activity)
    if "recalcula" in request.POST:
        return _recalculate(request, activity)
    if any(key in request.POST for key in SCHEDULE_KEYS):
        require(request.user, MANAGE, request=request)
        return _edit_schedule(request, activity)
    # Fora del seu abast, «no trobat» i registre (el servei ho torna a mirar)
    require(request.user, MATERIAL_COST, activity, request=request)
    form = MaterialCostForm(request.POST)
    if form.is_valid():
        try:
            material_cost.set_material_cost(
                activity, form.cleaned_data["cost"], by=request.user, request=request,
                note=form.cleaned_data["note"],
            )  # fmt: skip
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, _("Cost de material previst desat. No canvia cap càrrec."))
            return _to_detail(activity)
    return _detail(request, activity, form)


def _enrol_at_desk(request, activity):
    require(request.user, ENROL_IN_PERSON, request=request)
    form = _desk_form(request, activity, request.POST)
    if form.is_valid():
        try:
            guests.enrol_guest(activity, form.cleaned_data, by=request.user, request=request)
            # T-M07-36; un menor de 14 anys no hi té correu (ENC-025): val el del representant
            if form.cleaned_data.get(clients.FIELD):
                email = "guardian_email" if form.child else "contact_email"
                clients.object_to(form.cleaned_data[email])
        except ValidationError as error:
            form.add_error(None, error.messages[0])
        else:
            messages.success(request, DESK_DONE)
            return _to_detail(activity)
    return _detail(request, activity, desk_form=form)


def _enrol_existing(request, activity):
    """ENC-013: la persona triada al selector. Sense AC5, «no trobat» (el servei). ENC-025: si és
    un convidat menor de 14 anys, el servei demana el representant i surten els seus camps."""
    pk = request.POST.get("persona")
    asked = "persona-guardian_name" in request.POST
    form = GuardianForm(request.POST if asked else None, prefix="persona")
    guardian = form.cleaned_data if asked and form.is_valid() else None
    try:
        guests.enrol_existing(activity, pk, by=request.user, guardian=guardian, request=request)
    except enrolment.GuardianNeeded as error:
        return _detail(
            request, activity, desk_person_error=error.messages[0],
            desk_person_guardian=form, desk_person_chosen=people.person_choice(pk),
        )  # fmt: skip
    except ValidationError as error:
        return _detail(request, activity, desk_person_error=error.messages[0])
    messages.success(request, DESK_DONE)
    return _to_detail(activity)


@never_cache
@require_POST
def desk_person_search_view(request, pk):
    """ENC-013: el selector de persones de la inscripció presencial, amb AC5 sobre l'activitat.
    Contracte del selector (sistema de disseny §6.32): sense permís, 403; la cerca, els límits i
    el registre són del servei, que només torna el nom i el número de soci."""
    if not can(request.user, ENROL_IN_PERSON):
        return HttpResponseForbidden()
    if not can(request.user, ENROL_IN_PERSON, _activity(pk)):
        return HttpResponseForbidden()
    context = people.search_people(request.POST.get("q", ""), account=request.user)
    return render(request, "_selector_persones_resultats.html", context)


@never_cache
@permission_required(MANAGE, write=True)
@require_http_methods(["GET", "POST"])
def activity_edit_view(request, pk):
    activity = _activity(pk)
    form, save = _form(request, activity.kind, activity)
    if save and form.is_valid():
        try:
            changed = services.update_activity(
                activity, by=request.user, request=request, **form.service_data()
            )
        except ValidationError as error:
            form.add_error(None, error)
        else:
            messages.success(request, SAVED if changed else UNCHANGED)
            for notice in activity.date_notices:  # ENC-095
                messages.warning(request, notice)
            _warn_days(request, form)
            return _to_detail(activity)
    context = {"form": form, "title": _("Edita l'activitat"), "activity": activity}
    return render(request, "activities/activity_form.html", context)
