"""«Costos i preus» a la pestanya «Material» d'una activitat (ENC-151 b): `?costos=`, una fila per
tipus i origen, i `?costos=<fila>`, un per participant. Qui la crida ha comprovat
MT7 per a l'activitat; aquí, MT12, C4 i algun dels permisos per canviar-ho (`prices.can_change`), i
sense, «no trobat». Els imports els llegeix i els comprova `prices`."""

from urllib.parse import urlencode

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.utils.translation import ngettext

from apps.activities import tabs, traits
from apps.core.money import format_amount

from . import bulk, prices
from .models import EquipmentAssignment

RENTED = EquipmentAssignment.Origin.RENTED


def _shown(line, name) -> str:
    if name in line.raw:
        return line.raw[name][0]
    cents = getattr(line, name)
    return "" if cents is None else format_amount(cents)


def _piece_line(line, one_by_one, url) -> dict:
    row, cost, price = line.rows[0], line.amount("cost"), line.amount("price")
    origin = row.centre.name if row.origin == RENTED else row.get_origin_display()
    if row.enrolment.price_kind == row.enrolment.PriceKind.NON_MEMBER:
        origin = _("%(origin)s, preu de no soci") % {"origin": origin}
    if one_by_one and row.item:
        origin = f"{origin} · {row.item.code}"
    gain = None if cost is None or price is None else price - cost
    return {
        "id": line.key,
        "material": str(row.enrolment.person) if one_by_one else row.equipment_type.name,
        "origen": origin,
        "unitats": len(line.rows),
        "cost": _shown(line, "cost"),
        "preu": _shown(line, "price"),
        "guany_centims": gain if gain is not None and gain >= 0 else None,
        "perdua_centims": -gain if gain is not None and gain < 0 else None,
        "error_cost": line.errors.get("cost"),
        "error_preu": line.errors.get("price"),
        "bloqueig": line.lock,
        "nota": line.note,
        "preu_bloquejat": line.price_lock,
        "un_a_un_url": "" if one_by_one else f"{url}?{urlencode({'costos': line.key})}",
    }


def prices_view(request, activity, group):
    if not prices.can_change(request.user, activity):
        raise Http404
    url = reverse("administration:equipment_activity_assignments", args=[activity.pk])
    if request.method == "POST":
        try:
            done, screen = prices.save(
                activity, request.POST, by=request.user, group=group,
                token=request.GET.get("empremta", ""), confirmed=request.GET.get("confirma", ""),
            )  # fmt: skip
        except ValidationError as wrong:  # s'ha pagat mentre es desava: no se n'ha desat cap
            done, screen = 0, prices.screen(activity, by=request.user, group=group)
            screen.error = _("No s'ha desat res. %(why)s") % {"why": " ".join(wrong.messages)}
        if done:
            text = ngettext(
                "S'han desat els imports d'%(count)s assignació.",
                "S'han desat els imports de %(count)s assignacions.",
                done,
            )
            messages.success(request, text % {"count": done})
            if screen.asked:
                text = ngettext(
                    "%(count)s participant ha d'acceptar el preu nou. Fins llavors val el d'abans.",
                    "%(count)s participants han d'acceptar el preu nou. Fins llavors val el "
                    "d'abans.",
                    screen.asked,
                )
                messages.info(request, text % {"count": screen.asked})
            response = redirect(f"{url}?costos=")
            response.status_code = 303
            return response
    else:
        screen = prices.screen(activity, by=request.user, group=group)
        if group and not screen.lines:
            raise Http404
    can_save = bulk.allowed(activity) and any(line.free for line in screen.lines)
    action = {"costos": group, "empremta": screen.token, "confirma": screen.confirm}
    context = {
        "activity": activity,
        "one_by_one": screen.lines[0].rows[0].equipment_type if group and screen.lines else None,
        "back": f"{url}?costos=" if group else url,
        "costos": {
            "accio_url": f"{url}?{urlencode(action)}" if can_save else "",
            "error": screen.error or ("" if bulk.allowed(activity) else prices.CLOSED),
            "apagat": not screen.charges,
            "linies": [_piece_line(line, bool(group), url) for line in screen.lines],
            "motiu": screen.reason,
            "error_motiu": screen.reason_error,
            "confirmar": bool(screen.confirm),
            "per_participant": bool(group),
        },
        "type_label": traits.label(activity),
        "tabs": tabs.of(request.user, activity, "equipment_activity_assignments"),
    }
    return render(request, "equipment/activity_prices.html", context)
