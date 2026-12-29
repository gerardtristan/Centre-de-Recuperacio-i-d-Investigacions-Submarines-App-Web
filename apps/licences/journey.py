"""«Com va» d'una llicència (ENC-172; design-system §6.42): les del club que encara no són actives,
a partir de l'estat i del càrrec. Només lectura. Una de cancel·lada o no tramitada a temps ja no és
oberta: l'estat és a «La meva llicència» (P-1299)."""

from django.utils.translation import gettext as _

from apps.members.journey import payment, stages, with_action

from .models import IN_PROGRESS, Licence

TEXT = "texts-licences.recorregut-"


def licence_journeys(person, *, payable=None) -> list[dict]:
    """Una per llicència, de la més antiga a la més nova. `payable`, com a `join_journey`."""
    licences = (
        Licence.objects.filter(person=person, origin=Licence.Origin.CLUB, status__in=IN_PROGRESS)
        .select_related("licence_type", "charge")
        .prefetch_related("charge__payments__cancellation")
        .order_by("created_at", "pk")
    )
    found = []
    for licence in licences:
        rows = [(TEXT + "demanada", _("Demanada"), True, licence.created_at)]
        if licence.charge:  # la inclosa en un curs no es paga (CA-M06-35)
            rows.append((TEXT + "pagada", _("Pagada"), *payment(licence.charge)))
        filed = licence.status == Licence.Status.FILED
        rows += [
            (TEXT + "tramitada", _("Tramitada"), filed, licence.filed_at),
            (TEXT + "activa", _("Activa"), False, None),
        ]
        journey = {
            "id": f"recorregut-llicencia-{licence.pk}",
            "titol": _("Llicència %(type)s") % {"type": licence.licence_type.name},
            "etapes": stages(rows),
        }
        found.append(with_action(journey, licence.charge, payable, _("Paga la llicència")))
    return found
