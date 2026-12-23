"""«Gestiona» una inscripció des de Participants (ENC-005 (a) i (c); C-28 i C-31). Una pantalla per
fila amb només les accions que el compte pot fer ara:

- **Llista d'espera** (AC16 amb l'objecte; RN-M02-09): «Mou» (posició i motiu) i «Ofereix la
  plaça» (motiu si no és el primer), només amb una plaça lliure i les inscripcions obertes.
- **Plaça oferta d'un convidat sense compte personal actiu** (AC5): «Accepta la plaça» i «No la
  vull». Qui té compte la respon a «Les meves activitats».
- **Cancel·la en nom del participant** (AC5, amb motiu, abans de la data límit; RN-M02-12).
- **Representant** d'un convidat menor de 14 anys (AC5; ENC-025, P-1052 B): el registra, si la
  inscripció és d'abans i no en té, o el corregeix.
- **Autorització** de la resta de menors (AC5 o el responsable de l'activitat; ENC-054, P-1053 B,
  RN-M02-69): registra que el club la té. Fins llavors no es pot marcar com a assistent.
- **Desfés l'autorització** (P-1221 B, decisió 131): qui la pot registrar, amb motiu, mentre la
  persona no consti com a assistent.

Sense cap acció possible, «no trobat». Els serveis (`waitlist`, `deadlines`, `cancellation`)
tornen a comprovar el permís, l'estat i les regles, i deixen el registre amb el valor anterior.
"""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.accounts.invitations import has_active_personal_account

from .. import cancellation, deadlines, guardians, guests, waitlist
from .. import enrolment as enrolments
from ..forms import AuthorisationForm, GuardianForm
from ..models import Activity, Enrolment
from ..permissions import ENROL_IN_PERSON, WAITLIST, can
from . import see_other

S = Enrolment.Status
PAGE = "administration:activity_participants"
MOVE, OFFER, ACCEPT, DECLINE, CANCEL = "mou", "ofereix", "accepta", "rebutja", "cancella"
GUARDIAN, AUTHORISE, UNDO = "representant", "autoritza", "desfes"
DONE = {
    MOVE: gettext_lazy("Posició desada. Queda al registre amb l'anterior."),
    OFFER: gettext_lazy("Plaça oferta. La persona rep el correu amb el termini per acceptar-la."),
    ACCEPT: gettext_lazy("Plaça acceptada."),
    DECLINE: gettext_lazy("Plaça rebutjada. Passa al següent de la llista."),
    CANCEL: gettext_lazy("Inscripció cancel·lada. Queda al registre amb el motiu."),
    GUARDIAN: gettext_lazy("Representant desat. Els correus de la inscripció li arribaran."),
    AUTHORISE: gettext_lazy("Autorització registrada. Ja es pot marcar com a assistent."),
    UNDO: gettext_lazy("Autorització desfeta. Queda al registre amb el motiu."),
}


def actions(user, activity, row, now=None) -> set[str]:
    """Les accions que `user` pot fer ara sobre `row`. Només per mostrar-les: els serveis ho
    tornen a comprovar."""
    now = now or timezone.now()
    found = set()
    if row.status == S.WAITLISTED and can(user, WAITLIST, activity):
        found.add(MOVE)
        if enrolments.is_open(activity, now) and enrolments.free_places(activity) > 0:
            found.add(OFFER)
    if can(user, ENROL_IN_PERSON, activity):
        if row.status == S.OFFERED and not has_active_personal_account(row.person):
            found |= {ACCEPT, DECLINE}
        if row.status in Enrolment.LIVE and activity.registration_closes_at > now:
            found.add(CANCEL)
        if row.status in Enrolment.LIVE and guardians.needed(row.person):
            found.add(GUARDIAN)
    if (
        row.status in Enrolment.LIVE
        and guardians.unauthorised(row)
        and not guardians.needed(row.person)
        and guardians.can_authorise(user, activity)
    ):
        found.add(AUTHORISE)
    if (
        row.status in Enrolment.LIVE
        and guardians.authorised(row)
        and guardians.can_undo(user, row)
        and not guardians.attended(row)
    ):
        found.add(UNDO)
    return found


def _guardian_form(row, data=None):
    current = getattr(row, "guardian", None)
    initial = {f"guardian_{name}": getattr(current, name, "") for name in guardians.FIELDS}
    return GuardianForm(data, initial=initial, prefix="rep")


def _do(action, row, request, form):
    data, by = request.POST, request.user
    reason = data.get("motiu", "")
    if action == MOVE:
        try:
            position = int(data.get("posicio", ""))
        except ValueError:
            raise ValidationError(_("La posició ha de ser un número.")) from None
        waitlist.move(row, position, by=by, reason=reason, request=request)
    elif action == OFFER:
        waitlist.offer_to(row, by=by, reason=reason, request=request)
    elif action == ACCEPT:
        deadlines.accept_offer(row, actor=by, request=request)
    elif action == DECLINE:
        deadlines.decline_offer(row, actor=by, request=request)
    elif action == GUARDIAN:
        if not form.is_valid():
            raise ValidationError(guardians.REQUIRED)
        guests.record_guardian(row, form.cleaned_data, by=by, request=request)
    elif action == AUTHORISE:
        if not AuthorisationForm(data).is_valid():
            raise ValidationError(_("Marca que el club té l'autorització."))
        guardians.authorise(row, by=by, request=request)
    elif action == UNDO:
        guardians.undo(row, reason=reason, by=by, request=request)
    else:
        cancellation.cancel_enrolment(row, by=by, reason=reason, request=request)


@never_cache
@require_http_methods(["GET", "POST"])
def manage_view(request, pk, enrolment_pk):
    activity = get_object_or_404(Activity, pk=pk)
    row = get_object_or_404(
        Enrolment.objects.select_related("person", "activity", "guardian"),
        pk=enrolment_pk,
        activity=activity,
    )
    allowed = actions(request.user, activity, row)
    if not allowed:
        raise Http404
    error = None
    form = _guardian_form(row) if GUARDIAN in allowed else None
    if request.method == "POST":
        action = request.POST.get("accio")
        # Amb les inscripcions tancades, l'oferta la refusa el servei amb el seu missatge.
        if action not in allowed and not (action == OFFER and MOVE in allowed):
            raise Http404
        if action == GUARDIAN:
            form = _guardian_form(row, request.POST)
        try:
            _do(action, row, request, form)
        except ValidationError as exc:
            error = " ".join(exc.messages)
        else:
            messages.success(request, DONE[action])
            return see_other(PAGE, activity.pk)
    context = {
        "activity": activity,
        "enrolment": row,
        "actions": allowed,
        "last_position": enrolments.waitlist(activity).count(),
        "error": error,
        "data": request.POST,
        "guardian_form": form,
        "guardian_missing": guardians.missing(row),
        "authorisation_form": AuthorisationForm() if AUTHORISE in allowed else None,
    }
    return render(request, "activities/participant_manage.html", context)
