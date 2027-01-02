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

from .. import (
    attention,
    cancellation,
    closing,
    custom_fields,
    duplicate,
    enrolment,
    extensions,
    reinforcement,
    services,
    sessions,
    states,
    stats,
    tabs,
    traits,
)
from ..forms import (
    ActivityForm,
    BlockForm,
    ReopenForm,
    SessionForm,
)
from ..models import Activity, OutingType, SpecialitiesRule, TrainingCatalogueEntry
from ..permissions import (
    CATALOGUE,
    ENROL_IN_PERSON,
    MANAGE,
    MATERIAL_COST_FIELD,
    MESSAGE,
    PARTICIPANTS,
    PLACES_VIEW,
    REPORTS,
    can,
    require,
)
from ..search import SEARCHED
from . import see_other, warn_unsaved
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
    mostra = forms.ChoiceField(  # MAN-91: on porta «Per fer ara»
        label=_("Per atendre"), required=False,
        choices=[
            ("", _("Totes")),
            (attention.REVIEW, _("Amb inscripcions per revisar")),
            (attention.WAITING, _("Amb places lliures i gent en espera")),
            (attention.SHORT, _("Amb sessions sense prou instructors")),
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
        activities = activities.filter(matches(data["q"], *SEARCHED))
    activities = activities.filter(between(data, "starts_on"))
    free_places = None
    if data.get("places") == FREE:
        activities = activities.filter(pk__in=stats.with_free_places().values("pk"))
        free_places = stats.free_places(stats.with_free_places().filter(pk__in=activities))
    elif data.get("places") == LOW:
        low = stats.low_occupancy(business_settings.get(stats.LOW_OCCUPANCY))
        activities = activities.filter(pk__in=low.values("pk"))
    if data.get("mostra"):
        activities = activities.filter(pk__in=attention.rows(data["mostra"]).values("pk"))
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
    dates.warn(request, *_programmed(form.kind, first, last))


def _programmed(kind, first, last):
    length = (last - first).days
    days = (0, length) if kind == K.COURSE else range(length + 1)
    return [first + datetime.timedelta(days=n) for n in days]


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
    if save:
        warn_unsaved(request, form)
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


def _material_cost(request, activity):
    """C7 per veure el cost de material previst (RN-M09-06; ENC-149), que surt sol. Tancada o
    cancel·lada ja no hi ha res a preveure."""
    if activity.status in (S.CLOSED, S.CANCELLED) or not has_perm(
        request.user, MATERIAL_COST_FIELD, activity
    ):
        return None
    forecast = extensions.material_forecast(activity)
    return forecast and {"notes": forecast, "total": euros(forecast.total_cents)}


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
        days = _programmed(copy.kind, copy.starts_on, copy.ends_on)
        days += [timezone.localdate(s.starts_at) for s in copy.sessions.all()]
        dates.warn(request, *days)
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
        "reobre": lambda: _reopen(reopen, activity, who),
        "feta": lambda: states.mark_done(activity, **who),
        "cancella": lambda: cancellation.cancel_activity(
            activity, reason=request.POST.get("motiu", ""), **who
        ),
    }
    reopen = ReopenForm(request.POST)
    if action not in steps:
        raise Http404
    try:
        steps[action]()
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, STATE_DONE)
        if action == "reobre" and reopen.cleaned_data["closes_at"]:
            for text in dates.midnights(reopen, "closes_at"):
                messages.warning(request, text)
    return _to_detail(activity)


def _reopen(form, activity, who):
    if not form.is_valid():
        raise ValidationError(form.errors["closes_at"])
    states.reopen_registration(activity, closes_at=form.cleaned_data["closes_at"], **who)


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
    session_form=None,
    block_form=None,
    duplicate_error="",
):
    # P-1383: el mateix que ensenya el quadrant, sessió per sessió
    short = {
        session.pk: session.instructors_needed - session.have
        for session in sessions.sessions_short_of_instructors().filter(activity=activity)
    }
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
            "missing_instructors": short.get(session.pk, 0),
            "unassigned": session.pk in unassigned,
            "asked": request.GET.get("sessio") == str(session.pk),  # s'hi ve del quadrant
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
        "custom": custom_fields.shown(activity, custom_fields.ACTIVITY),  # RN-M02-71
        "has": traits.of(activity),  # RN-M02-70: el que no té no surt
        "price_member": money.price(activity.price_member_cents),
        "price_non_member": money.price(activity.price_non_member_cents),
        "standard": _standard(activity),
        "session_rows": session_rows,
        "missing_instructors": bool(short),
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
        "tabs": tabs.of(request.user, activity, "activity_detail"),  # ENC-146 i 150
        # T-M02-21c: el missatge als inscrits (AC15)
        "can_message": has_perm(request.user, MESSAGE, activity, write=True),
        "material": _material_cost(request, activity),
        # ENC-144: l'enllaç a la inscripció presencial, que torna a comprovar AC5
        "desk_link": can(request.user, ENROL_IN_PERSON, activity) and enrolment.is_open(activity),
        "state_actions": _state_actions(request, activity),
        "reopen_form": ReopenForm(),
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
    """GET: la fitxa. POST: l'estat, la còpia o l'horari."""
    activity = _activity(pk)
    if request.method == "GET":
        return _detail(request, activity)
    if "accio" in request.POST:
        return _change_state(request, activity)
    if "duplica" in request.POST:
        return _duplicate(request, activity)
    if any(key in request.POST for key in SCHEDULE_KEYS):
        require(request.user, MANAGE, request=request)
        return _edit_schedule(request, activity)
    raise Http404


# Les persones que la cerca ha ensenyat a aquesta sessió: només aquestes es poden triar (ENC-144),
# de manera que la cerca (3 lletres, límit per hora, registre) no s'esquiva amb un id escrit.
SHOWN_PEOPLE = "desk_enrolment_people"
SHOWN_LIMIT = 50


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
    shown = [*request.session.get(SHOWN_PEOPLE, []), *(row["id"] for row in context["resultats"])]
    request.session[SHOWN_PEOPLE] = shown[-SHOWN_LIMIT:]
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
            if getattr(error, "code", None) == custom_fields.CHANGED:
                form.show_saved(activity, custom_fields.ACTIVITY)
        else:
            messages.success(request, SAVED if changed else UNCHANGED)
            for notice in (*activity.date_notices, *activity.type_notices):  # ENC-095, P-1350
                messages.warning(request, notice)
            _warn_days(request, form)
            return _to_detail(activity)
    context = {"form": form, "title": _("Edita l'activitat"), "activity": activity}
    return render(request, "activities/activity_form.html", context)
