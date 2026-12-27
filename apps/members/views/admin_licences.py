"""Corregir el registre mínim de llicència des de la fitxa (T-M01-23; RN-M01-29, P19).

El permís (P19 sencer i P4) es comprova abans que el mètode i, de nou, al servei
(`apps/members/licences.py`), que també comprova el conflicte d'interès: amagar un enllaç no és
cap control. Sense permís, o si el registre no és d'aquest soci, sempre «no trobat».

ENC-133 (decisió 134; 052): un registre ja no s'afegeix aquí, amb el tipus escrit a mà. La
llicència s'afegeix amb el formulari del 06 («Ja en té una», LC3), i l'adreça antiga hi porta.
Corregir i confirmar es queda per als registres antics que encara no han passat al 06
(RN-M01-77).
"""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.utils.translation import ngettext
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.core.models import Person
from apps.core.permissions import has_perm, permission_required, request_permissions
from apps.members import licences
from apps.members.models import LicenceRecord, Member
from apps.members.services import OwnMemberChange

LICENCES_FILE = "licences.file"  # LC5: el codi, sense importar el 06 (052)


def _member(request, pk):
    if not licences.can_manage(request.user, request_permissions(request)):
        raise Http404  # RN-RP-21: també P4
    return get_object_or_404(Member.objects.select_related("person"), pk=pk)


def _to_detail(member):
    url = reverse("administration:member_detail", args=[member.pk])
    response = redirect(f"{url}?obre=llicencia")  # ENC-123: la secció, oberta
    response.status_code = 303
    return response


def _handle(request, member, form, title, save):
    own = member.person_id == request.user.person_id
    if request.method == "POST":
        try:
            if own:
                licences.authorize(member, request.user, request=request)
            if form.is_valid():
                if save(form):
                    messages.success(request, _("Llicència desada. Queda al registre d'activitat."))
                else:
                    messages.info(request, _("No hi havia cap canvi per desar."))
                return _to_detail(member)
        except OwnMemberChange as error:
            messages.error(request, error.args[0])
            return _to_detail(member)
        except ValidationError as error:
            form.add_error(None, error)
    context = {
        "member": member,
        "person": member.person,
        "form": form,
        "title": title,
        "own": own,
        "anonymised": member.person.status != Person.Status.ACTIVE,
    }
    return render(request, "members/licence_form.html", context)


def _data(form):
    return {
        "licence_type": form.cleaned_data["licence_type"],
        "issued_on": form.cleaned_data["issued_on"],
        "expires_on": form.cleaned_data["expires_on"],
    }


@never_cache
@permission_required(licences.DECLARE, write=True)
@require_http_methods(["GET", "POST"])
def licence_add_view(request, pk):
    """L'adreça antiga d'«Afegeix una llicència» porta al formulari del 06 amb el soci de la
    fitxa (ENC-133). No mira res del soci: allà es torna a comprovar tot."""
    if not licences.can_add(request.user, request_permissions(request)):
        raise Http404  # també P4
    return redirect(f"{reverse('administration:licences_declare')}?soci={pk}")


@never_cache
@permission_required(licences.MANAGE, write=True)
@require_http_methods(["GET", "POST"])
def licence_edit_view(request, pk, record_pk):
    member = _member(request, pk)
    # Per objecte; les que ja són al 06 no es corregeixen aquí (el 06 n'és la font).
    record = get_object_or_404(LicenceRecord, pk=record_pk, member=member, licence_ref__isnull=True)
    form = licences.LicenceRecordForm(
        request.POST if request.method == "POST" else None, record=record
    )

    def save(form):
        return licences.correct_record(record, by=request.user, request=request, **_data(form))

    return _handle(request, member, form, _("Corregeix la llicència"), save)


@never_cache
@permission_required(licences.MANAGE, write=True)
@require_http_methods(["GET", "POST"])
def licence_bulk_confirm_view(request):
    """Confirmació en bloc de les caducitats d'any natural pendents (T-M01-36; RN-M01-56).
    ENC-028 (052): qui té LC5 les veu a la llista única del 06, amb aquest mateix formulari; la
    pàgina d'aquí queda per a un enviament amb errors i per a un compte sense LC5."""
    perms = request_permissions(request)
    if not licences.can_manage(request.user, perms):
        raise Http404  # RN-RP-21: també P4
    if request.method == "GET" and has_perm(
        request.user, LICENCES_FILE, write=True, permissions=perms
    ):
        return redirect(f"{reverse('administration:licences_unconfirmed')}#registres-de-la-fitxa")
    if request.method == "POST":
        form = licences.BulkConfirmForm(request.POST)
        if form.is_valid():
            year = form.cleaned_data["year"]
            try:
                count = licences.confirm_in_bulk(
                    [record.pk for record in form.cleaned_data["records"]],
                    year=year,
                    by=request.user,
                    request=request,
                )
            except OwnMemberChange as error:
                messages.error(request, error.args[0])
            except ValidationError as error:
                form.add_error(None, error)
            else:
                messages.success(
                    request,
                    ngettext(
                        "Confirmada %(count)s llicència amb caducitat el 31/12/%(year)s. "
                        "Queda al registre d'activitat.",
                        "Confirmades %(count)s llicències amb caducitat el 31/12/%(year)s. "
                        "Queda al registre d'activitat.",
                        count,
                    )
                    % {"count": count, "year": year},
                )
                response = redirect("administration:licence_bulk_confirm")
                response.status_code = 303
                return response
    else:
        form = licences.BulkConfirmForm(initial={"year": timezone.localdate().year})
    selected = {str(pk) for pk in form["records"].value() or []}
    context = {
        "form": form,
        "records": licences.pending_records(request.user),
        "selected": selected,
    }
    return render(request, "members/licence_bulk_confirm.html", context)
