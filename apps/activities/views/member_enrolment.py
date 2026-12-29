"""Inscripció d'un soci (o d'una persona amb compte personal) des de la seva àrea (T-M02-11;
M02-8; CA-M02-06, 12, 13, 28 i 29).

- Àrea personal: sessió obligatòria (el middleware) i la persona és sempre la del compte; cap
  identificador de persona a la URL. El servei (`enrolment.enrol`, canal `account`) torna a
  comprovar que el compte és el personal d'aquesta persona.
- Una activitat tancada (P0-4) torna a la fitxa, tret que la persona ja hi sigui inscrita (llavors
  hi veu la seva inscripció).
- Abans d'inscriure's, la persona veu el preu que li toca i els requisits: un requisit que bloqueja
  no deixa enviar res; un avís s'enregistra a la inscripció perquè el revisi el responsable.
- Amb càrrec, porta a la pantalla de pagament del 05b; gratuïta, confirmada; plena, a la llista
  d'espera. Les preguntes d'altres mòduls (el material del 03) surten amb `extensions`; el material,
  amb la peça comuna (`material_choice`, ENC-148).
- Qui no és soci (convidat amb compte, decisió 108) no s'inscriu sense la data de naixement ni
  sota l'edat mínima el dia que comença (T-M02-63; RN-M02-35; P-458). Si la persona encara no la
  té, se li demana i es desa amb el servei del nucli (`persons.set_birth_date`) en inscriure's.
- Un convidat de menys de 14 anys no s'inscriu al web (ENC-025; P-1052 B, decisió 128): el missatge
  diu que es posi en contacte amb el club, sense dir per què. La data que acaba d'escriure no es
  desa. L'inscriu el taulell, amb l'autorització del representant.
"""

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core import persons
from apps.members.services import is_member
from apps.website import clients

from .. import enrolment, extensions, guardians, guests, public, requirements
from ..forms import birth_date_field, check_age
from ..models import Activity, Enrolment
from . import material_choice

S = Enrolment.Status


def _form(activity, person, data=None, *, ask_birth_date=False):
    """Les preguntes de les seccions d'altres mòduls, amb el nom prefixat per la clau."""
    form = forms.Form(data)
    if ask_birth_date:
        form.fields["birth_date"] = birth_date_field(autocomplete="bday")
    form.sections = []
    for section in extensions.enrolment_sections():
        names = {}
        for name, field in section.fields(activity, person).items():
            key = f"{section.key.replace('.', '_')}__{name}"
            form.fields[key], names[key] = field, name
        if names:
            form.sections.append((section, names))
    form.fields[clients.FIELD] = clients.objection_field()  # T-M07-36, la darrera
    return form


def _old_enough(form, activity, person) -> bool:
    """RN-M02-35: la data que acaba d'escriure o, si ja la tenia, la de la persona (sense camp)."""
    if "birth_date" in form.fields:
        return check_age(form, activity, form.cleaned_data["birth_date"])
    return check_age(form, activity, person.birth_date, field=None)


def _answers(form) -> dict:
    return {
        section.key: {name: form.cleaned_data[key] for key, name in names.items()}
        for section, names in form.sections
    }


@never_cache
@require_http_methods(["GET", "POST"])
def member_enrol_view(request, pk):
    person = getattr(request.user, "person", None)
    if person is None:
        raise Http404
    try:
        info = public.get_activity(pk)
    except public.NotFound as error:
        raise Http404 from error
    activity = get_object_or_404(Activity, pk=pk)
    live = Enrolment.objects.filter(activity=activity, person=person, status__in=Enrolment.LIVE)
    current = live.select_related("charge").first()
    if current is None and not info.registration_open:
        return redirect("activities:public_detail", pk)  # P0-4: tancada, ningú no entra al pas 2
    member = is_member(person)
    ask = not member and person.birth_date is None
    form, stale = _form(activity, person, ask_birth_date=ask), False
    if request.method == "POST":
        raw = material_choice.posted(form.fields, request.POST)
        stale = material_choice.is_stale(form.fields, raw)
        form = _form(activity, person, {**request.POST.dict(), **raw}, ask_birth_date=ask)
    material = material_choice.rows(form, speaking=True)
    if (
        request.method == "POST"
        and current is None
        and form.is_valid()
        and not stale
        and not material_choice.has_errors(material)
        and (member or _old_enough(form, activity, person))
    ):
        try:
            with transaction.atomic():
                if ask:
                    enrolment.lock(activity)  # abans que la persona, com `guests.enrol_existing`
                    persons.set_birth_date(
                        person, form.cleaned_data["birth_date"], by=request.user,
                        request=request, source=guests.BIRTH_DATE_SOURCE,
                    )  # fmt: skip
                row = enrolment.enrol(
                    activity, person, channel=Enrolment.Channel.ACCOUNT, actor=request.user,
                    answers=_answers(form), request=request,
                )  # fmt: skip
                if form.cleaned_data.get(clients.FIELD):
                    clients.object_to_person(person, request=request)
        except ValidationError as error:
            form.add_error(None, error.messages[0])
        else:
            if row.status == S.PENDING_PAYMENT and row.charge_id:
                messages.success(request, _("Inscripció feta. Ara pots pagar-la."))
                return redirect("payments:charge", row.charge_id)
            messages.success(request, _("Inscripció feta."))
            response = redirect("activities:member_enrol", pk)
            response.status_code = 303
            return response
    material_choice.take_out(form)
    if stale:
        material["error"] = material_choice.CHANGED
    elif material_choice.has_errors(material):
        material["error"] = _("Revisa el material: falta alguna resposta o n'hi ha una d'errònia.")
    context = {
        "activity": info,
        "material": material if material["obligatori"] or material["opcional"] else None,
        "current": current,
        "form": form,
        "price": info.price_member if member else info.price_non_member,
        "member": member,
        "check": requirements.check(activity, person),
        "can_enrol": current is None and (member or info.open_to_non_members),
        "contact_club": guardians.CONTACT_CLUB if guardians.needed(person) else "",
    }
    return render(request, "activities/member_enrol.html", context)
