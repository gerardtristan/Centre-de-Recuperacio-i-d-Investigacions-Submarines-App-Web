"""Inscripció presencial per passos (ENC-144, decisió 134; RN-M02-11 i RN-M02-35): persona,
material, opcions i resum. Fa el que faria el participant, menys pagar.

- **Permís:** AC5 sobre l'activitat («les seves activitats» inclòs), a cada pas; sense, «no trobat».
- **Res no es desa fins a «Confirma la inscripció».** El que s'ha escrit viatja a la sessió del
  servidor, mai a l'adreça ni al registre d'activitat, i se'n va en confirmar, en descartar-ho o
  quan la sessió caduca (`accounts.tasks.forget_expired_sessions`).
- **Les regles són les del servei** (`guests`): cada pas fa la inscripció de debò i la desfà
  (`_rehearse`). Així els errors, el preu i la llista d'espera són els que sortiran en confirmar.
- **Una persona, només si la cerca l'ha ensenyat:** un id escrit a mà no diu res de ningú.
- **`id`** canvia a cada pas i torna amb el formulari: el d'una altra pestanya no desa res.
- **Confirmar** torna a calcular el preu i la plaça amb l'activitat bloquejada: si no són els que
  s'ensenyaven, avisa i no desa. Dues pulsacions fan una sola inscripció (`done`), i un esborrany
  que torna després de confirmar-lo tampoc no en fa cap altra (`key`, al registre d'activitat).
- **Consentiments:** el club no els accepta per ningú; se'n registra el dia que es van signar en
  paper. Cap dada de salut.
"""

import uuid

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.shortcuts import render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.accounts.email_login_views import mask_email
from apps.core import mail
from apps.core.models import AuditEntry
from apps.core.permissions import has_perm, permission_required
from apps.core.texts import short_date
from apps.members import services as people
from apps.website import clients

from .. import enrolment, guardians, guests
from ..forms import BirthDateForm, GuardianForm, GuestEnrolmentForm, date_field
from ..models import Enrolment
from ..permissions import ENROL_IN_PERSON, MANAGE, require
from . import see_other
from .admin_activities import SHOWN_PEOPLE, _activity
from .member_enrolment import _form

URL = "administration:activity_desk_enrolment"
KEY = "desk_enrolment"
PERSON, MATERIAL, OPTIONS, SUMMARY = "persona", "material", "opcions", "resum"
STEPS = {
    PERSON: gettext_lazy("Persona"),
    MATERIAL: gettext_lazy("Material"),
    OPTIONS: gettext_lazy("Opcions"),
    SUMMARY: gettext_lazy("Resum"),
}
EQUIPMENT = "equipment_needs__"  # els camps de la secció del 03 al formulari de `_form`
DONE = gettext_lazy("Inscripció feta. Si es paga, la persona rebrà al correu l'enllaç per pagar.")
WAITING = gettext_lazy("La persona és a la llista d'espera. Si s'allibera una plaça, l'avisarem.")
LOST = gettext_lazy(
    "Aquesta inscripció ja no és a mitges o ha canviat en una altra pestanya, i no s'ha desat res. "
    "Revisa-la abans de continuar."
)
ALREADY = gettext_lazy("Aquesta inscripció ja està feta.")
CHANGED = gettext_lazy(
    "El preu o les places han canviat mentre feies la inscripció, i no s'ha desat res. "
    "Revisa el resum i torna a confirmar."
)


class NewPersonForm(GuestEnrolmentForm):
    """Un no soci nou. La política de privacitat no l'accepta qui atén: es registra el dia que la
    persona, o el representant d'un menor de 14 anys, la va signar en paper."""

    accept_privacy = None
    privacy_signed_on = date_field(
        gettext_lazy("Dia que ha signat en paper la política de privacitat"),
        help_text=gettext_lazy(
            "La signa la persona o, si té menys de 14 anys, el pare, la mare o el tutor legal. "
            "El club guarda el paper."
        ),
    )

    def __init__(self, data=None, *, activity):
        super().__init__(data, activity=activity)
        del self.fields[clients.FIELD]  # és al pas «Opcions»

    def clean_privacy_signed_on(self):
        signed_on = self.cleaned_data["privacy_signed_on"]
        guests.check_signed_on(signed_on)
        return signed_on

    def raw(self):
        """El que s'ha escrit. D'un menor de 14 anys, ni correu ni telèfon."""
        fields = [*self.shown_fields(), *self.guardian_fields()]
        return {field.name: self.data.get(field.name, "") for field in fields}


def _url(activity, step) -> str:
    return reverse(URL, args=[activity.pk] if step == PERSON else [activity.pk, step])


def _go(activity, step):
    return see_other(_url(activity, step))


def _missing(draft) -> str:
    """El primer pas que falta fer."""
    if "new" not in draft and "pk" not in draft:
        return PERSON
    return next((step for step in (MATERIAL, OPTIONS) if step not in draft), SUMMARY)


def _name(draft) -> str:
    if "new" in draft:
        return f"{draft['new']['first_name']} {draft['new']['last_name']}"
    return (people.person_choice(draft["pk"]) or {}).get("nom", "") if "pk" in draft else ""


def _questions(activity, draft):
    return _form(activity, None, {**draft.get(MATERIAL, {}), **draft.get(OPTIONS, {})})


def _enrol(request, activity, draft) -> Enrolment:
    """La inscripció de l'esborrany, amb les regles del servei. Als passos d'abans del resum,
    amb el que ja s'ha respost."""
    questions = _questions(activity, draft)
    if questions.errors and _missing(draft) == SUMMARY:  # el material de l'activitat ha canviat
        raise ValidationError(
            _("Les preguntes d'aquesta activitat han canviat. Torna al pas «Material».")
        )
    answers = {
        section.key: {name: questions.cleaned_data[key] for key, name in names.items()}
        for section, names in questions.sections
        if not set(names) & set(questions.errors)
    }
    how = {"by": request.user, "answers": answers, "request": request}
    how["draft"] = draft.get("key", "")
    if "new" in draft:
        form = NewPersonForm(draft["new"], activity=activity)
        if not form.is_valid():
            raise ValidationError(next(iter(form.errors.values()))[0])
        row = guests.enrol_guest(activity, form.cleaned_data, **how)
    else:
        guardian = GuardianForm(draft["guardian"]) if draft.get("guardian") else None
        given = guardian.cleaned_data if guardian and guardian.is_valid() else None
        born = BirthDateForm(draft) if draft.get("birth_date") else None
        birth_date = born.cleaned_data["birth_date"] if born and born.is_valid() else None
        row = guests.enrol_existing(
            activity, draft["pk"], birth_date=birth_date, guardian=given, **how
        )
    if draft.get(OPTIONS, {}).get(clients.FIELD):
        if "new" in draft:  # T-M07-36; d'un menor de 14 anys, el correu del representant
            email = "guardian_email" if form.child else "contact_email"
            clients.object_to(form.cleaned_data[email])
        else:
            clients.object_to_person(row.person, request=request)
    return row


def _outlook(row) -> dict:
    return {
        "cents": row.price_cents,
        "waiting": row.status == Enrolment.Status.WAITLISTED,
        "member": row.price_kind == Enrolment.PriceKind.MEMBER,
    }


def _seen(outlook) -> str:
    return f"{outlook['cents']}:{outlook['waiting']}"


def _facts(activity, draft, row) -> list[tuple]:
    """Qui és i on aniran els correus, tal com quedaria: `row` és la inscripció assajada. El correu
    d'algú que ja té fitxa surt emmascarat: AC5 no dona accés a les seves dades de contacte."""
    facts, person, guardian = [], row.person, getattr(row, "guardian", None)
    if "new" in draft or draft.get("birth_date"):
        facts.append((_("Data de naixement"), short_date(person.birth_date)))
    if "new" in draft:
        form = NewPersonForm(draft["new"], activity=activity)
        signed_on = form.is_valid() and form.cleaned_data["privacy_signed_on"]
        facts.append((_("Política de privacitat signada en paper"), short_date(signed_on)))
    if guardian:
        facts.append((_("Representant"), guardian.name))
        facts.append((_("Telèfon del representant"), guardian.phone))
    email = mail.recipient_for(person)
    if email and not guardian and "new" not in draft:
        email = mask_email(email)
    return [*facts, (_("Correu per als avisos i per pagar"), email or _("No en té"))]


def _rehearse(request, activity, draft) -> tuple[dict, list]:
    """Què passarà en confirmar i què en dirà el resum: la inscripció es fa i es desfà sencera, amb
    els correus de la cua i el registre. Llança el mateix error que donaria."""
    with transaction.atomic():
        row = _enrol(request, activity, draft)
        outlook, facts = _outlook(row), _facts(activity, draft, row)
        transaction.set_rollback(True)
    return outlook, facts


def _advance(request, activity, draft, step):
    """Desa el pas a la sessió i va al següent."""
    outlook, _said = _rehearse(request, activity, draft)
    request.session[KEY] = {
        "key": uuid.uuid4().hex, **draft,
        "activity": activity.pk, "id": uuid.uuid4().hex, "outlook": outlook,
    }  # fmt: skip
    steps = list(STEPS)
    return _go(activity, steps[steps.index(step) + 1])


def _page(request, activity, draft, step, **context):
    steps = list(STEPS)
    details = {} if step == PERSON else {PERSON: _name(draft)}
    if step == MATERIAL:
        details[MATERIAL] = _("Què porta i què necessita")
    context |= {
        "activity": activity,
        "step": step,
        "etiqueta": _("Passos de la inscripció"),
        "passos": [
            {
                "titol": title,
                "estat": "ara" if name == step
                else "fet" if steps.index(name) < steps.index(step) else "pendent",
                "detall": details.get(name, ""),
            }
            for name, title in STEPS.items()
        ],
        "draft": bool(draft),
        "id": draft.get("id", ""),
        "detail_link": has_perm(request.user, MANAGE),
    }  # fmt: skip
    return render(request, "activities/desk_enrolment.html", context)


def _same_person(old, new) -> bool:
    """Corregir una dada no perd els altres passos. Si en canvien dues o més de les que diuen qui
    és, és una altra persona i comença de zero."""
    return sum(old[name] != new[name] for name in ("first_name", "last_name", "birth_date")) < 2


def _person_step(request, activity, draft):
    asked = request.GET.get("nou", "")
    written = None if asked == "1" else draft.get("new")  # «Crea un no soci»: un altre, en blanc
    creating = activity.open_to_non_members and (asked == "1" or bool(written and asked != "0"))
    data = request.POST if request.method == "POST" else None
    form = born = guardian = given = None
    chosen, error = draft.get("pk", ""), ""
    if creating:
        form = NewPersonForm(data or written, activity=activity)
        if data and form.is_valid():
            given = {"new": form.raw()}
        kept = bool(written and given) and _same_person(written, given["new"])
    else:
        chosen = data.get("persona", "") if data else chosen
        kept = bool(chosen) and chosen == draft.get("pk")
        shown = request.session.get(SHOWN_PEOPLE, [])
        if not kept and not (chosen.isdecimal() and int(chosen) in shown):
            chosen, error = "", _("Tria la persona de la llista de la cerca.") if data else ""
        # La data i el representant són els d'aquesta persona, mai els escrits per a una altra.
        theirs = data if chosen and data and data.get("dades_de") == chosen else {}
        if "birth_date" in theirs:
            born = BirthDateForm(theirs)
        elif kept and draft.get("birth_date"):
            born = BirthDateForm(draft)
        if "guardian_name" in theirs:
            guardian = GuardianForm(theirs)
        elif kept and draft.get("guardian"):
            guardian = GuardianForm(draft["guardian"])
        if guardian and (born is None or born.is_valid()):  # només per a un menor de 14 anys
            person = people.selectable_person(chosen)
            typed = born and born.cleaned_data["birth_date"]
            if person is None or not guardians.under_14(person.birth_date or typed):
                guardian = None
        if chosen and data and (born is None or born.is_valid()):
            given = {"pk": chosen}
            if born:
                given |= {"birth_date": born.data["birth_date"]}
            if guardian:
                names = GuardianForm.base_fields
                given |= {"guardian": {name: guardian.data.get(name, "") for name in names}}
    if given:
        rest = {name: draft[name] for name in (MATERIAL, OPTIONS, "key") if kept and name in draft}
        try:
            return _advance(request, activity, {**rest, **given}, PERSON)
        except guests.BirthDateNeeded as problem:
            born, error = BirthDateForm(), problem.messages[0]
        except enrolment.GuardianNeeded as problem:
            guardian, error = guardian or GuardianForm(), problem.messages[0]
        except ValidationError as problem:
            error = problem.messages[0]
        if creating:
            form.add_error(None, error)
    return _page(
        request, activity, draft, PERSON, creating=creating, form=form, error=error,
        born=born, guardian=guardian, chosen=people.person_choice(chosen) if chosen else None,
    )  # fmt: skip


def _material_rows(form) -> list[dict]:
    """Les files de `core/inscripcio/_material.html`. Sense preu: inscriure's només crea el càrrec
    de la inscripció, i el d'un lloguer neix quan es confirma (RN-M03-11)."""
    rows = []
    for name, field in form.fields.items():
        if not name.startswith(f"{EQUIPMENT}need_"):
            continue
        pk = name.removeprefix(f"{EQUIPMENT}need_")
        kind = next((k for k in ("size", "litres") if f"{EQUIPMENT}{k}_{pk}" in form.fields), "")
        measure = f"{EQUIPMENT}{kind}_{pk}"
        choice, size = form.data.get(name, ""), form.data.get(measure, "") if kind else ""
        errors = [*form.errors.get(name, []), *form.errors.get(measure, [])]
        if choice == "need" and kind and not size:
            errors.append(_("Escriu la talla.") if kind == "size" else _("Escriu els litres."))
        rows.append({
            "id": pk, "nom": field.label, "tria": choice, "mida_tipus": kind, "mida": size,
            "preu_centims": None, "error": errors[0] if errors and form.data else "",
        })  # fmt: skip
    return rows


def _material_step(request, activity, draft):
    raw, error = draft.get(MATERIAL, {}), ""
    if request.method == "POST":
        asked = _form(activity, None).fields
        raw = {
            name: request.POST.get(name.removeprefix(EQUIPMENT), "").strip()
            for name in asked if name.startswith(EQUIPMENT)
        }  # fmt: skip
    form = _form(activity, None, raw)
    rows = _material_rows(form)
    if request.method == "POST" and not any(row["error"] for row in rows):
        try:
            return _advance(request, activity, {**draft, MATERIAL: raw}, MATERIAL)
        except ValidationError as problem:
            error = problem.messages[0]
    outlook = draft["outlook"]
    material = {
        "accio_url": f"{request.path}?id={draft['id']}",  # la peça no té cap camp per dur-lo
        "enrere_url": _url(activity, PERSON),
        "error": error,
        "obligatori": rows,
        "resum": {"linies": _lines(outlook), "total_centims": outlook["cents"]},
    }
    return _page(request, activity, draft, MATERIAL, material=material)


def _lines(outlook) -> list[dict]:
    kind = _("preu de soci") if outlook["member"] else _("preu no soci")
    return [{"concepte": _("Inscripció (%(kind)s)") % {"kind": kind}, "centims": outlook["cents"]}]


def _options_step(request, activity, draft):
    data = request.POST if request.method == "POST" else draft.get(OPTIONS)
    form = _form(activity, None, data)
    for name in [name for name in form.fields if name.startswith(EQUIPMENT)]:
        del form.fields[name]  # ja és al pas «Material»
    if request.method == "POST" and form.is_valid():
        raw = {name: data[name] for name in form.fields if name in data}
        try:
            return _advance(request, activity, {**draft, OPTIONS: raw}, OPTIONS)
        except ValidationError as problem:
            form.add_error(None, problem.messages[0])
    return _page(request, activity, draft, OPTIONS, form=form, back=_url(activity, MATERIAL))


def _summary_step(request, activity, draft):
    context = {"back": _url(activity, OPTIONS)}
    try:
        outlook, facts = _rehearse(request, activity, draft)
    except ValidationError as problem:
        return _page(request, activity, draft, SUMMARY, error=problem.messages[0], **context)
    context |= {
        "facts": facts, "outlook": outlook, "seen": _seen(outlook),
        "lines": _lines(outlook), "name": _name(draft),
        "material": _material_rows(_questions(activity, draft)),
        "no_information": bool(draft[OPTIONS].get(clients.FIELD)),
    }  # fmt: skip
    return _page(request, activity, draft, SUMMARY, **context)


class _Changed(Exception):
    """El preu o la plaça ja no són els del resum."""


def _confirm(request, activity):
    asked = request.POST.get("id", "")
    try:
        with transaction.atomic():
            enrolment.lock(activity)  # la segona pulsació espera aquí que la primera acabi
            session = type(request.session)(request.session.session_key)
            stored = session.get(KEY) or {}
            if asked and asked == stored.get("done"):
                waiting = stored["waiting"]
            elif (
                asked and asked == stored.get("id")
                and stored["activity"] == activity.pk and _missing(stored) == SUMMARY
            ):  # fmt: skip
                # Una altra petició de la mateixa sessió l'ha pogut tornar a desar.
                if AuditEntry.objects.filter(
                    action=enrolment.CREATED, actor_account=request.user,
                    details__draft=stored["key"],
                ).exists():  # fmt: skip
                    del request.session[KEY]
                    messages.warning(request, ALREADY)
                    return _go(activity, PERSON)
                outlook = _outlook(_enrol(request, activity, stored))
                if _seen(outlook) != request.POST.get("vist"):
                    raise _Changed
                waiting = outlook["waiting"]
            else:
                messages.error(request, LOST)
                return _go(activity, PERSON)
            # A la mateixa transacció: o hi ha inscripció i l'esborrany ja no hi és, o res.
            request.session[KEY] = {"done": asked, "waiting": waiting}
            request.session.save()
    except _Changed:
        messages.warning(request, CHANGED)
        return _go(activity, SUMMARY)
    except ValidationError as problem:
        messages.error(request, problem.messages[0])
        return _go(activity, SUMMARY)
    messages.success(request, WAITING if waiting else DONE)
    return _go(activity, PERSON)


VIEWS = {
    PERSON: _person_step, MATERIAL: _material_step, OPTIONS: _options_step, SUMMARY: _summary_step,
}  # fmt: skip


@never_cache
@permission_required(ENROL_IN_PERSON, write=True)
@require_http_methods(["GET", "POST"])
def desk_enrolment_view(request, pk, step=""):
    activity = _activity(pk)
    require(request.user, ENROL_IN_PERSON, activity, request=request)
    if step not in ("", MATERIAL, OPTIONS, SUMMARY):
        raise Http404
    step = step or PERSON
    discard = "descarta" in request.POST
    if request.method == "POST" and step == SUMMARY and not discard:
        return _confirm(request, activity)
    stored = request.session.get(KEY) or {}
    draft = stored if stored.get("activity") == activity.pk else {}
    if not enrolment.is_open(activity):
        if draft:
            del request.session[KEY]
        return _page(request, activity, {}, PERSON, closed=True)
    if request.method == "POST":
        if request.POST.get("id", request.GET.get("id", "")) != draft.get("id", ""):
            messages.error(request, LOST)
            return _go(activity, _missing(draft))
        if discard:
            request.session.pop(KEY, None)
            return _go(activity, PERSON)
    steps = list(STEPS)
    if steps.index(step) > steps.index(_missing(draft)):
        return _go(activity, _missing(draft))
    return VIEWS[step](request, activity, draft)
