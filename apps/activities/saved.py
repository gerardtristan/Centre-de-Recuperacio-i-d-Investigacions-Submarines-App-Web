"""Activitats guardades (ENC-167; RN-M02-72): el punt de llibre d'una persona.

- **Guardar:** només una activitat pública (`public`). La que no ho és respon com la que no
  existeix.
- **Les del navegador** (`take_over`): en entrar, les que s'havien guardat sense compte passen a la
  persona. Les que ja no són públiques, o no han existit mai, s'ignoren sense dir quines són.
- **La llista** també ensenya, amb el seu estat, les que s'han fet, cancel·lat o retirat.
- **Ningú més no ho sap:** cap entrada al registre d'activitat, cap recompte i cap pantalla de
  l'administració."""

from django.utils import timezone
from django.utils.translation import gettext as _

from . import enrolment, public, traits
from .models import Activity, SavedActivity

S = Activity.Status
MAX_IDS = 200  # d'una vegada, des del navegador


def saved_pks(person) -> set[int]:
    return set(SavedActivity.objects.filter(person=person).values_list("activity", flat=True))


def _add(person, pks) -> None:
    rows = [SavedActivity(person=person, activity_id=pk) for pk in sorted(pks)]
    SavedActivity.objects.bulk_create(rows, ignore_conflicts=True)


def save(person, pk) -> None:
    """La guarda; dos clics no fan res més. `public.NotFound` si no és pública."""
    if not (found := public.public_pks([pk])):
        raise public.NotFound
    _add(person, found)


def remove(person, pk) -> None:
    """La treu. Si no la tenia guardada, res: tampoc diu si l'activitat existeix."""
    SavedActivity.objects.filter(person=person, activity=pk).delete()


def take_over(person, pks) -> None:
    _add(person, public.public_pks(pks[:MAX_IDS]))


def _status(activity, listed) -> str:
    if activity.status in public.DONE_STATUSES:
        return _("Feta")
    if activity.status == S.CANCELLED:
        return activity.get_status_display()
    if not listed:
        past = activity.ends_on < timezone.localdate()
        return _("Ja ha passat") if past else _("Ja no surt a la web")
    if activity.status == S.IN_PROGRESS or not traits.has(activity, "has_enrolment"):
        return "" if activity.status == S.OPEN else activity.get_status_display()
    is_open = enrolment.is_open(activity)
    return _("Inscripcions obertes") if is_open else _("Inscripcions tancades")


def saved_list(person) -> list[dict]:
    """Les de la persona: primer les que encara es poden mirar, de la més propera a la més
    llunyana. Dues consultes, tingui les que tingui."""
    rows = SavedActivity.objects.filter(person=person).select_related(
        "activity__outing_type", "activity__place"
    )
    activities = [row.activity for row in rows]
    listed = public.public_pks([a.pk for a in activities])
    found = [
        {
            "pk": a.pk,
            "title": a.title,
            "kind_label": traits.label(a),
            "starts_on": a.starts_on,
            "ends_on": a.ends_on,
            "place": a.place_name,
            "status": _status(a, a.pk in listed),
            "listed": a.pk in listed,  # té fitxa pública
        }
        for a in activities
    ]
    return sorted(found, key=lambda a: (not a["listed"], a["starts_on"], a["pk"]))
