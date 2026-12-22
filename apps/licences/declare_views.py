"""«Ja en tinc una» en nom d'una altra persona (ENC-045; T-M06-08; RN-M06-14; CA-M06-12; LC3): qui
ho pot fer hi arriba des de «Llicències», tria la persona amb el selector (§6.32) i hi posa el
tipus, el número i la caducitat, com el titular a «La meva llicència». Sense càrrec ni tramitació.
Les regles, el permís i el registre són de `services.declare_existing`."""

from django.contrib import messages
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST

from apps.core.permissions import has_perm, require_perm
from apps.members import services as people

from . import listing, services
from .personal_views import DeclareForm, available_types

# Les persones que la cerca ha ensenyat en aquesta sessió: només se'n pot triar una d'aquestes, de
# manera que la cerca (3 lletres, límit per hora, registre) no es pot esquivar amb un id escrit.
SHOWN_PEOPLE = "licences_declare_people"
SHOWN_LIMIT = 50


def _shown(request) -> list:
    return request.session.get(SHOWN_PEOPLE, [])


@never_cache
@require_http_methods(["GET", "POST"])
def declare_view(request):
    require_perm(request, services.DECLARE_PERMISSION, write=True)
    sent = request.method == "POST"
    form = DeclareForm(request.POST if sent else None, types=available_types(timezone.localdate()))
    person = people.selectable_person(request.POST.get("persona"))
    if person and person.pk not in _shown(request):
        person = None
    if sent and person is None:
        form.add_error(None, _("Tria la persona de la llista de la cerca."))
    elif sent and form.is_valid():
        data = form.cleaned_data
        try:
            services.declare_existing(person, data["tipus"], federation_number=data["numero"],
                                      expires_on=data["venciment"], actor=request.user)  # fmt: skip
        except services.WaitingForDate:  # el text del titular parla de la seva pantalla
            form.add_error(None, _("Aquesta persona ja té una llicència d'aquest tipus que encara "
                                   "no té data: es confirma a «Per confirmar»."))  # fmt: skip
        except services.LicenceRequestError as error:
            form.add_error(None, str(error))
        else:
            messages.success(request, _("Llicència registrada. No cal tramitar-ne cap."))
            return redirect("administration:licences_declare")
    context = {
        "form": form,
        "chosen": person and people.person_choice(person.pk),
        "can_list": has_perm(request.user, listing.LIST_PERMISSION),
    }
    return render(request, "licences/declare.html", context)


@never_cache
@require_POST
def person_search_view(request):
    """El selector de la persona, amb LC3. Contracte de §6.32: sense permís, 403; la cerca, els
    límits i el registre són del servei, que només torna el nom i el número de soci."""
    if not has_perm(request.user, services.DECLARE_PERMISSION, write=True):
        return HttpResponseForbidden()
    context = people.search_people(request.POST.get("q", ""), account=request.user)
    found = [row["id"] for row in context["resultats"]]
    request.session[SHOWN_PEOPLE] = [*_shown(request), *found][-SHOWN_LIMIT:]
    return render(request, "_selector_persones_resultats.html", context)
