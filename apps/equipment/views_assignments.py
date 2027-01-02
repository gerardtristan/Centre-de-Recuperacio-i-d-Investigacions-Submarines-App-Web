"""Material dels participants d'una activitat (ENC-006 b; T-M03-08, 09 i 12; P-M03-D): assignar
material (del club, llogat o propi), lliurar-lo, retornar-lo, marcar-lo com a no fet servir i
treure'n una assignació encara no lliurada, amb motiu (ENC-116). El d'una activitat és la pestanya
«Material» de la seva fitxa (ENC-150): la graella (`grid`), una sola cel·la (`?casella=`) i les
accions en bloc (`?bloc=`, `bulk`).

- Veure la pantalla: MT7 per a l'activitat (l'instructor, les seves sessions); sense, «no trobat».
- Assignar, lliurar, retornar i treure: MT6; no fet servir: MT10. Els serveis els tornen a comprovar
  per objecte. El càrrec del lloguer al participant continua darrere del seu interruptor
  (RN-M03-11).
- Lloguer puntual (MT6b; CA-M03-20; ENC-032): qui el registra escriu el cost del centre; sense
  MT6, el formulari només ofereix això. Del material llogat es veu el preu per a l'alumne, només
  amb C4; mai el cost ni el marge, que són de MT12.
- El que un participant va demanar es canvia a la casella (MT6; `need_changes`; ENC-150, criteri 3).
  Si ja en té d'assignat, la pantalla avisa: res no es treu sol.
- Una peça no pot ser en dues assignacions vives amb dies que es toquin: ho garanteix la base de
  dades (RN-M03-02) i la pantalla en mostra el missatge.
"""

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Exists, OuterRef, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy, ngettext
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from apps.activities import tabs, traits
from apps.activities.models import Activity, Enrolment
from apps.core import mail
from apps.core.money import EuroField
from apps.core.permissions import has_perm, request_permissions
from apps.core.quick_add import offer

from . import (
    assignments,
    bulk,
    grid,
    handover,
    need_changes,
    needs,
    prices,
    rental_charges,
    rentals,
    views_prices,
)
from .access import require
from .detail import PARTICIPANTS
from .measures import same_measure
from .models import DiveCentre, EquipmentAssignment, EquipmentItem, EquipmentType, RentalList
from .views_centres import CENTRE
from .views_kinds import TYPE

STUDENT_PRICE = "equipment.field.participant_price"  # C4
ORIGIN = EquipmentAssignment.Origin
A = EquipmentAssignment.Status
UNRETURNED = "no-retornat"  # ENC-029: `?estat=no-retornat`
TO_PREPARE = "per-preparar"  # MAN-91: `?estat=per-preparar`


class AssignForm(forms.Form):
    inscripcio = forms.ModelChoiceField(
        label=gettext_lazy("Participant"), queryset=Enrolment.objects.none(),
        empty_label=gettext_lazy("Tria…"),
    )  # fmt: skip
    origen = forms.ChoiceField(
        label=gettext_lazy("D'on surt"), initial=ORIGIN.CLUB,
        choices=[(o.value, o.label) for o in (ORIGIN.CLUB, ORIGIN.RENTED, ORIGIN.OWN)],
        widget=forms.RadioSelect,
    )  # fmt: skip
    peca = forms.ModelChoiceField(
        label=gettext_lazy("Peça del club"), required=False,
        queryset=EquipmentItem.objects.exclude(status=EquipmentItem.Status.RETIRED),
        empty_label=gettext_lazy("Tria…"),
        help_text=gettext_lazy("Només les lliures aquells dies i amb la revisió al dia."),
    )  # fmt: skip
    tipus = forms.ModelChoiceField(
        label=gettext_lazy("Tipus de material"), required=False,
        queryset=EquipmentType.objects.filter(active=True), empty_label=gettext_lazy("Tria…"),
        help_text=gettext_lazy("Per al material llogat o propi."),
    )  # fmt: skip
    centre = forms.ModelChoiceField(
        label=gettext_lazy("Centre"), required=False,
        queryset=DiveCentre.objects.filter(active=True),
        empty_label=gettext_lazy("El centre habitual del lloc"),
        help_text=gettext_lazy("Per al material llogat."),
    )  # fmt: skip
    cost = EuroField(
        label=gettext_lazy("Cost del centre"), required=False,
        help_text=gettext_lazy(
            "Només si és un lloguer puntual: el que ha cobrat el centre. Si ho deixes en "
            "blanc, val el cost de la tarifa."
        ),
    )  # fmt: skip
    nota = forms.CharField(label=gettext_lazy("Nota"), required=False)

    def __init__(self, *args, activity, can_assign, can_adhoc, cell=None, **kwargs):
        super().__init__(*args, **kwargs)
        if not can_adhoc:
            del self.fields["cost"]
        if not can_assign:  # només MT6b: un lloguer puntual, sempre amb el cost escrit
            del self.fields["peca"]
            self.fields["origen"].choices = [(ORIGIN.RENTED.value, ORIGIN.RENTED.label)]
            self.fields["origen"].initial = ORIGIN.RENTED
            self.fields["cost"].required = True
            self.fields["cost"].help_text = _("El que ha cobrat el centre.")
        self.fields["inscripcio"].queryset = bulk.confirmed(activity)
        self.fields["inscripcio"].label_from_instance = lambda e: str(e.person)
        kinds = EquipmentType.objects.filter(active=True)
        if cell:  # el participant i el tipus ja són triats
            for name, chosen in (("inscripcio", cell["enrolment"]), ("tipus", cell["type"])):
                field = self.fields[name]
                field.queryset = field.queryset.filter(pk=chosen.pk)
                field.initial, field.widget = chosen.pk, forms.HiddenInput()
            kinds = kinds.filter(pk=cell["type"].pk)
        if not can_assign:
            return
        if cell:
            self.fields["peca"].queryset = self.fields["peca"].queryset.filter(type=cell["type"])
        # La validació accepta qualsevol peça que no és de baixa, perquè el servei pugui dir per
        # què no es pot (ocupada aquells dies, en revisió); el selector només ofereix les lliures.
        free = [
            (item, kind) for kind in kinds for item in assignments.available_items(activity, kind)
        ]
        need = cell and cell["need"]

        def first_the_size(pair):  # la mida que va demanar, primer
            return (not (need and same_measure(pair[0], need)), pair[0].code)

        self.fields["peca"].choices = [("", _("Tria…"))] + [
            (item.pk, f"{item.code} · {kind.name} {item.size or item.litres or ''}".strip())
            for item, kind in sorted(free, key=first_the_size)
        ]

    def clean(self):
        data = super().clean()
        origin = data.get("origen")
        if origin == ORIGIN.CLUB and not data.get("peca"):
            self.add_error("peca", _("Tria la peça del club."))
        if origin in (ORIGIN.RENTED, ORIGIN.OWN) and not data.get("tipus"):
            self.add_error("tipus", _("Tria el tipus de material."))
        if origin != ORIGIN.RENTED and data.get("cost") is not None:
            self.add_error("cost", _("Només per al material llogat."))
        return data


def _with_material(activity):
    """Els confirmats i qui encara té material lliurat, encara que s'hagi cancel·lat: ha de
    tornar."""
    out = EquipmentAssignment.objects.filter(activity=activity, status=A.DELIVERED)
    return (
        Enrolment.objects.filter(activity=activity)
        .filter(Q(status=Enrolment.Status.CONFIRMED) | Q(pk__in=out.values("enrolment_id")))
        .select_related("person")
        .order_by("person__last_name", "person__first_name", "pk")
    )


def _activity_for(request, activity_id):
    activity = get_object_or_404(Activity, pk=activity_id)
    if not has_perm(request.user, PARTICIPANTS, activity, permissions=request_permissions(request)):
        raise Http404
    return activity


@never_cache
@require_GET
def assignments_view(request):
    """Les activitats amb material per gestionar: les que no han acabat i les que encara tenen
    material previst o lliurat. «Avisa el centre» també surt si s'ha tret un lloguer que el centre
    ja té a la llista (MAN-86). Una de cancel·lada només hi surt si ja s'havia enviat una llista de
    lloguer (cal avisar el centre, RN-M03-22) o si encara té material lliurat, que ha de tornar.
    Només les que el compte pot veure (MT7 per objecte)."""
    perms = request_permissions(request)
    if not has_perm(request.user, PARTICIPANTS, permissions=perms):
        raise Http404
    filtered = {UNRETURNED: handover.unreturned_activities, TO_PREPARE: handover.to_prepare}
    if (shown := request.GET.get("estat")) in filtered:
        context = {"activities": filtered[shown](request.user), "shown": shown}
        return render(request, "equipment/assignments.html", context)
    live = EquipmentAssignment.objects.filter(status__in=EquipmentAssignment.LIVE)
    # shortcut: sense paginar; si n'hi ha massa, filtrar per dates
    sent = RentalList.objects.filter(sent_at__isnull=False, activity=OuterRef("pk"))
    cancelled = Q(status=Activity.Status.CANCELLED)
    candidates = (
        Activity.objects.annotate(tell_centre=Q(cancelled, Exists(sent)))
        .filter(
            ~cancelled
            | Q(tell_centre=True)
            | Q(pk__in=live.filter(status=A.DELIVERED).values("activity_id"))
        )
        .filter(Q(ends_on__gte=timezone.localdate()) | Q(pk__in=live.values("activity_id")))
        .order_by("starts_on", "pk")
    )
    activities = [
        a for a in candidates if has_perm(request.user, PARTICIPANTS, a, permissions=perms)
    ]
    removed = set(rentals.removed().values_list("activity_id", flat=True))
    for activity in activities:
        activity.tell_centre = activity.tell_centre or activity.pk in removed
    blocked = assignments.blocked_activities(timezone.localdate())
    context = {"activities": activities, "blocked": blocked}
    return render(request, "equipment/assignments.html", context)


def _back(activity, enrolment_id):
    """Torna a la fila del participant."""
    url = reverse("administration:equipment_activity_assignments", args=[activity.pk])
    response = redirect(f"{url}#participant-{enrolment_id}")
    response.status_code = 303  # tornar enrere no torna a enviar el formulari
    return response


def _charge_ahead(data) -> dict | None:
    """El càrrec que crearà l'assignació, per dir-lo abans (RN-M03-11). `token` és l'empremta del
    que s'ha dit: no porta l'import, que només es veu amb C4."""
    who, club = data["inscripcio"], data["origen"] == ORIGIN.CLUB
    cents = 0
    if data["origen"] != ORIGIN.OWN:
        cents = assignments.charge_ahead(
            who, item=data["peca"] if club else None, equipment_type=data["tipus"],
            centre=data["centre"],
        )  # fmt: skip
    if not cents:
        return None
    return {
        "person": who.person,
        "cents": cents,
        "told": bool(mail.recipient_for(who.person)),
        "token": salted_hmac("equipment.charge_ahead", f"{who.pk}-{cents}").hexdigest(),
    }


def _assign(request, activity, form) -> int | None:
    """La inscripció, si s'ha assignat; si no, l'error és al formulari."""
    if form is None:  # ni MT6 ni MT6b
        raise Http404
    if not form.is_valid():
        return None
    data, by = form.cleaned_data, request.user
    if ahead := _charge_ahead(data):
        if request.POST.get("carrec") != ahead["token"]:  # primer es diu, com en bloc
            form.charge = ahead
            return None
    try:
        if data["origen"] == ORIGIN.CLUB:
            assignments.assign_club(data["inscripcio"], data["peca"], by=by, note=data["nota"])
        elif data["origen"] == ORIGIN.RENTED:
            assignments.assign_rented(
                data["inscripcio"], data["tipus"], data["centre"], by=by, note=data["nota"],
                cost_cents=data.get("cost"),
            )  # fmt: skip
        else:
            assignments.assign_own(data["inscripcio"], data["tipus"], by=by)
    except ValidationError as error:
        form.add_error(None, error)
        return None
    messages.success(request, _("Material assignat."))
    return data["inscripcio"].pk


ACTIONS = {
    "lliura": (lambda row, by, post: handover.deliver(row, by=by), gettext_lazy("Lliurat.")),
    "retorna": (
        lambda row, by, post: handover.give_back(row, by=by, to_review=post.get("revisio") == "1"),
        gettext_lazy("Retornat."),
    ),
    "no_fet_servir": (
        lambda row, by, post: handover.mark_not_used(row, by=by),
        gettext_lazy("Marcat com a no fet servir."),
    ),
}


def _act(request, activity) -> int | None:
    """Lliura, retorna o no fet servir una assignació d'aquesta activitat. En torna la inscripció,
    si el POST en portava cap."""
    for key, (action, done) in ACTIONS.items():
        if key in request.POST:
            pk = request.POST[key]
            row = get_object_or_404(
                EquipmentAssignment, pk=int(pk) if pk.isdigit() else 0, activity=activity
            )
            try:
                action(row, request.user, request.POST)
            except ValidationError as error:
                messages.error(request, " ".join(error.messages))
            else:
                messages.success(request, done)
            return row.enrolment_id
    return None


def _need_form(cell, post=None) -> forms.Form:
    """El que va demanar, amb els camps i les comprovacions d'inscriure's (`needs.fields_for`)."""
    line, need = cell["line"], cell["need"]
    pk, initial = line.equipment_type.pk, {}
    if need:
        choice = needs.OWN if need.brings_own else needs.NEED
        initial = {f"need_{pk}": choice, f"want_{pk}": not need.brings_own,
                   f"size_{pk}": need.size, f"litres_{pk}": need.litres}  # fmt: skip
    form = forms.Form(post, initial=initial, auto_id="demanat_%s")
    form.fields = needs.fields_for([line])
    if line.is_required:
        answer = form.fields[f"need_{pk}"]
        answer.label = _("Què demana")
        answer.choices = ((needs.OWN, _("Porta el seu")), (needs.NEED, _("El necessita")))
    else:
        form.fields[f"want_{pk}"].label = _("El vol")
    return form


def _need_seen(cell) -> str:
    return need_changes.state({cell["type"].pk: cell["need"]} if cell["need"] else {})


def _change_need(request, cell, form) -> int | None:
    """La inscripció, si s'ha desat el que demana o si ja no es pot desar (i es diu per què); si
    no, l'error és al formulari."""
    if cell is None or "vist" not in request.POST:
        return None
    enrolment = cell["enrolment"]
    if form is None:
        require(request.user, assignments.ASSIGN, enrolment.activity)
        messages.error(request, need_changes.why_not_for(enrolment, cell["line"]))
        return enrolment.pk
    if not form.is_valid():
        return None
    try:
        changed = need_changes.change_for(
            enrolment, cell["type"], form.cleaned_data, by=request.user,
            seen=request.POST["vist"], request=request,
        )  # fmt: skip
    except ValidationError as error:
        form.add_error(None, error)
        return None
    if not changed:
        messages.info(request, need_changes.NOTHING)
        return enrolment.pk
    messages.success(request, _("El que demana queda desat."))
    if need_changes.assigned(enrolment).filter(equipment_type=cell["type"]).exists():
        text = _(
            "%(person)s ja té material assignat (%(type)s): no s'ha tret ni s'ha tocat cap càrrec. "
            "Mira si l'has de canviar i, si és llogat, avisa el centre."
        )
        messages.warning(request, text % {"person": enrolment.person, "type": cell["type"].name})
    return enrolment.pk


def _mark_enough(request, cell) -> int | None:
    """«No li cal res més» i «Torna-ho a comptar» (P-1358). El servei torna a comprovar MT6."""
    if cell is None or request.POST.get("prou") not in ("0", "1"):
        return None
    enrolment, enough = cell["enrolment"], request.POST["prou"] == "1"
    try:
        need_changes.mark_enough(enrolment, cell["type"], enough, by=request.user, request=request)
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        done = (
            _("Marcat: no li cal res més.") if enough else _("Torna a comptar tot el que demana.")
        )
        messages.success(request, done)
    return enrolment.pk


def _cell(request, material):
    """La cel·la de `?casella=<inscripció>-<tipus>`; si no és a la graella, «no trobat»."""
    key = request.GET.get("casella")
    if key is None:
        return None
    for person in material["people"]:
        for cell in person["cells"]:
            if cell["key"] == key:
                return cell
    raise Http404


def _gone(request, activity):
    """Qui desa el que demana algú des d'una casella que mentrestant ha sortit de la graella."""
    who = request.GET["casella"].partition("-")[0]
    pk = int(who) if who.isdecimal() else 0
    enrolment = get_object_or_404(Enrolment, pk=pk, activity=activity)
    require(request.user, assignments.ASSIGN, activity)
    messages.error(request, need_changes.why_not_for(enrolment, asked=False))
    return _back(activity, enrolment.pk)


def _bulk(request, activity, action):
    """«Els que falten, del centre» i «Assigna peces del club per talla» (ENC-150 b; MT6): primer
    diu què farà; només es desa el que s'ha ensenyat (`bulk`)."""
    if action not in (bulk.CENTRE, bulk.CLUB):
        raise Http404
    require(request.user, assignments.ASSIGN, activity)
    error = ""
    if request.method == "POST":
        try:
            done = bulk.confirm(activity, action, request.POST.get("pla", ""), by=request.user)
        except ValidationError as wrong:
            error = " ".join(wrong.messages)
        else:
            text = ngettext(
                "S'ha assignat %(count)s cosa.", "S'han assignat %(count)s coses.", done
            )
            messages.success(request, text % {"count": done})
            response = redirect("administration:equipment_activity_assignments", activity.pk)
            response.status_code = 303
            return response
    context = {
        "activity": activity,
        "plan": bulk.plan(activity, action),
        "error": error,
        "can_see_price": has_perm(request.user, STUDENT_PRICE, activity),
    }
    return render(request, "equipment/activity_assignments_bulk.html", context)


@never_cache
@require_http_methods(["GET", "POST"])
def activity_assignments_view(request, activity_id):
    activity = _activity_for(request, activity_id)
    if (action := request.GET.get("bloc")) is not None:
        return _bulk(request, activity, action)
    if (group := request.GET.get("costos")) is not None:  # ENC-151 (b)
        return views_prices.prices_view(request, activity, group)
    material = grid.build(activity, _with_material(activity))
    try:
        cell = _cell(request, material)
    except Http404:
        if "vist" not in request.POST:
            raise
        return _gone(request, activity)
    perms = request_permissions(request)
    can_assign = has_perm(request.user, assignments.ASSIGN, activity, write=True, permissions=perms)
    can_mark = has_perm(request.user, handover.ACTUAL, activity, write=True, permissions=perms)
    can_rent = has_perm(request.user, rentals.MANAGE, activity, write=True, permissions=perms)
    can_adhoc = has_perm(request.user, assignments.ADHOC, activity, write=True, permissions=perms)
    post = request.POST if request.method == "POST" else None
    form = None
    if can_assign or can_adhoc:
        form = AssignForm(
            post if post and "inscripcio" in post else None,
            activity=activity, can_assign=can_assign, can_adhoc=can_adhoc, cell=cell,
            auto_id="casella_%s" if cell else "id_%s",  # la pàgina de sota ja en té un
        )  # fmt: skip
        offer(request, form, centre=CENTRE, **({} if cell else {"tipus": TYPE}))
    confirmed_one = bool(cell) and cell["enrolment"].status == Enrolment.Status.CONFIRMED
    need_form = None
    if cell and can_assign and not need_changes.why_not_for(cell["enrolment"], cell["line"]):
        need_form = _need_form(cell, post if post and "vist" in post else None)
    if post is not None:
        # Els serveis tornen a comprovar MT6, MT6b i MT10 per objecte: sense, «no trobat».
        done = _act(request, activity) or _mark_enough(request, cell)
        done = done or _change_need(request, cell, need_form)
        if done or (done := _assign(request, activity, form)):
            return _back(activity, done)
    context = {
        "activity": activity,
        "cell": cell,
        "form": form,
        # Sense cap confirmat (una activitat cancel·lada), no hi ha a qui assignar res més.
        "can_add": any(
            person["enrolment"].status == Enrolment.Status.CONFIRMED
            for person in material["people"]
        ),
        "can_assign": can_assign,
        "can_mark": can_mark,
        "can_see_price": has_perm(request.user, STUDENT_PRICE, activity, permissions=perms),
        "status": A,
    }
    if cell:
        context["can_add"] = confirmed_one and cell["type"].active
        context |= {"need_form": need_form, "need_seen": _need_seen(cell)}
        # P-1358: només a qui li falta alguna cosa, o per desfer-ho.
        enough = bool(cell["need"] and cell["need"].enough)
        if can_assign and confirmed_one and (cell["state"] == grid.MISSING or enough):
            context |= {"can_mark_enough": bulk.allowed(activity), "enough": enough}
        return render(request, "equipment/activity_assignments_cell.html", context)
    actions = []
    if can_assign and bulk.allowed(activity) and grid.missing(material):
        actions = [
            {"text": text, "url": f"?bloc={action}", "dialeg": True}
            for action, text in (
                (bulk.CENTRE, _("Els que falten, del centre de l'activitat")),
                (bulk.CLUB, _("Assigna peces del club per talla")),
            )
        ]
    if bulk.allowed(activity) and prices.can_change(request.user, activity):
        actions.append({"text": _("Costos i preus"), "url": "?costos="})
    if can_rent:
        url = reverse("administration:equipment_rental_list", args=[activity.pk])
        actions.append(
            {"text": _("Llista de lloguer per al centre"), "url": url, "icona": "file-down"}
        )
    context["can_open"] = bool(material["types"] and material["people"] and (form or can_mark))
    context["graella"] = {**grid.piece(material, can_assign), "accions": actions}
    context["club_included"] = rental_charges.club_included(activity)  # P-1371
    context["type_label"] = traits.label(activity)
    context["tabs"] = tabs.of(request.user, activity, "equipment_activity_assignments")
    return render(request, "equipment/activity_assignments.html", context)


class CancelForm(forms.Form):
    ja_no_el_vol = forms.BooleanField(
        label=handover.REFUSED, required=False,
        help_text=gettext_lazy(
            "Les accions en bloc no n'hi tornaran a assignar. No cal escriure cap motiu més."
        ),
    )  # fmt: skip
    motiu = forms.CharField(
        label=gettext_lazy("Motiu"), widget=forms.Textarea(attrs={"rows": 3}),
        help_text=gettext_lazy("Queda al registre d'activitat. No hi posis dades de salut."),
        error_messages={"required": gettext_lazy("Cal el motiu per treure-la.")},
    )  # fmt: skip

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.data.get("ja_no_el_vol"):
            self.fields["motiu"].required = False


@never_cache
@require_http_methods(["GET", "POST"])
def assignment_cancel_view(request, activity_id, pk):
    """«Treu-la» (ENC-116; MAN-67): cancel·la amb motiu una assignació encara no lliurada."""
    activity = _activity_for(request, activity_id)
    row = get_object_or_404(
        EquipmentAssignment.objects.select_related(
            "session", "enrolment__person", "equipment_type", "item", "centre"
        ),
        pk=pk, activity=activity,
    )  # fmt: skip
    require(request.user, assignments.ASSIGN, row.session or activity)  # MT6, com el servei
    back = _back(activity, row.enrolment_id)
    if row.status != A.PLANNED:
        text = _("Ja no es pot treure: l'assignació és «%(status)s».")
        messages.error(request, text % {"status": row.get_status_display()})
        return back
    form = CancelForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        try:
            handover.cancel(
                row, by=request.user, reason=form.cleaned_data["motiu"],
                refused=form.cleaned_data["ja_no_el_vol"],
            )  # fmt: skip
        except ValidationError as error:  # l'han lliurada mentrestant
            form.add_error(None, error)
        else:
            messages.success(request, _("Assignació treta."))
            return back
    sent = RentalList.objects.filter(  # les llistes enviades que ja porten aquest material
        activity=activity, centre=row.centre_id, sent_at__isnull=False,
        generated_at__gte=row.created_at,
    )  # fmt: skip
    context = {"activity": activity, "row": row, "form": form, "sent": sent.exists()}
    return render(request, "equipment/assignment_cancel.html", context)
