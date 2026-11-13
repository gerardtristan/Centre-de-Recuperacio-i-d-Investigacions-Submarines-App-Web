"""Informes operatius (T-M02-24; AC20): participants d'una activitat, horari per imprimir i
ocupació de les activitats.

- **Permís i abast.** AC20. Amb l'abast «les seves sessions» (l'instructor), només les activitats
  on fa classe; fora, «no trobat» i registre.
- **Mateixa minimització que a la pantalla de participants** (`participants.listing`): l'instructor
  només hi veu els confirmats, amb nom, titulacions i llicència sí o no (C3); sense AC19 no surt
  qui ha pagat ni cap import. Cap correu, telèfon, document ni adreça en cap informe.
- **CSV:** UTF-8 amb BOM i «;», com la resta d'exportacions de la plataforma, i les cel·les que un
  full de càlcul podria llegir com una fórmula porten un apòstrof davant.
- **L'horari** no porta cap nom de persona: sessions o blocs del programa, amb l'hora i el lloc.
"""

import codecs
import csv
import io
from dataclasses import dataclass

from django.utils.translation import gettext as _

from apps.core.permission_catalog import SCOPE_OWN_SESSIONS
from apps.core.permissions import scope_for

from . import enrolment as enrolments
from . import participants, permissions
from .models import Activity, Enrolment

FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
A = Activity.Status
S = Enrolment.Status


def csv_cell(value) -> str:
    text = "" if value is None else str(value)
    return "'" + text if text.startswith(FORMULA_PREFIXES) else text


def to_csv(headers, rows) -> bytes:
    out = io.StringIO()
    writer = csv.writer(out, delimiter=";")
    for row in [headers, *rows]:
        writer.writerow([csv_cell(value) for value in row])
    return codecs.BOM_UTF8 + out.getvalue().encode("utf-8")


def _yes_no(value) -> str:
    return str(_("Sí") if value else _("No"))


def participants_report(activity, *, viewer, request=None) -> tuple[list[str], list[list]]:
    """Capçaleres i files de l'informe de participants que `viewer` pot veure."""
    listing = participants.listing(
        activity, viewer=viewer, request=request, code=permissions.REPORTS
    )
    if listing.limited:
        headers = [_("Nom"), _("Titulacions"), _("Llicència vigent")]
        rows = [
            [row.name, ", ".join(row.certifications or ()), _yes_no(row.licence_valid)]
            for row in listing.inside
        ]
        return [str(h) for h in headers], rows
    headers = [_("Nom"), _("Inscripció"), _("Posició a la llista d'espera"), _("Canal")]
    headers.append(_("Requisits per revisar"))
    if listing.show_payment:
        headers += [_("Preu"), _("Tipus de preu")]
    rows = []
    for row in (*listing.inside, *listing.waiting, *listing.ended):
        cells = [
            row.name,
            row.status_label,
            row.waitlist_position or "",
            row.channel,
            "; ".join(str(check.label) for check in row.warnings),
        ]
        if listing.show_payment:
            cells += [row.price, row.price_kind]
        rows.append(cells)
    return [str(h) for h in headers], rows


@dataclass(frozen=True)
class Occupancy:
    activity: Activity
    occupied: int
    free: int
    waiting: int
    percent: int


def _visible_activities(viewer):
    rows = Activity.objects.exclude(status=A.DRAFT).order_by("-starts_on", "-id")
    if scope_for(viewer, permissions.REPORTS) == SCOPE_OWN_SESSIONS:
        rows = rows.filter(
            sessions__instructors=viewer.person_id, sessions__cancelled=False
        ).distinct()
    return rows


def occupancy(*, viewer) -> list[Occupancy]:
    """Places ocupades, lliures i en llista d'espera de cada activitat publicada. Només
    recomptes: cap dada de cap persona."""
    permissions.require(viewer, permissions.REPORTS, write=False)
    rows = []
    for activity in _visible_activities(viewer):
        taken = enrolments.occupied(activity)
        rows.append(
            Occupancy(
                activity=activity,
                occupied=taken,
                free=max(0, activity.max_places - taken),
                waiting=enrolments.waitlist(activity).count(),
                percent=round(100 * taken / activity.max_places) if activity.max_places else 0,
            )
        )
    return rows


def occupancy_csv(*, viewer) -> bytes:
    headers = [
        _("Activitat"),
        _("Data d'inici"),
        _("Estat"),
        _("Places"),
        _("Ocupades"),
        _("Lliures"),
        _("En llista d'espera"),
        _("Ocupació (%)"),
    ]
    rows = [
        [
            row.activity.title,
            row.activity.starts_on.strftime("%d/%m/%Y"),
            row.activity.get_status_display(),
            row.activity.max_places,
            row.occupied,
            row.free,
            row.waiting,
            row.percent,
        ]
        for row in occupancy(viewer=viewer)
    ]
    return to_csv([str(h) for h in headers], rows)


def schedule(activity, *, viewer, request=None) -> dict:
    """L'horari per imprimir: les sessions del grup (curs) o el programa del dia (sortida). Cap
    nom de persona."""
    permissions.require(viewer, permissions.REPORTS, activity, write=False, request=request)
    return {
        "sessions": activity.sessions.filter(cancelled=False, reinforcement_for=None)
        if activity.kind == Activity.Kind.COURSE
        else (),
        "blocks": activity.programme_blocks.all() if activity.kind == Activity.Kind.OUTING else (),
    }
