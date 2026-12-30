"""Quant triga una llicència que demana el club (ENC-173): demanada, tramitada a la federació i
vigent. Només lectura i només moments. Una de cancel·lada o no tramitada a temps no compta."""

from apps.core.durations import Cases, ended_within

from .models import IN_PROGRESS, Licence


def licence_cases(starts_on, ends_on) -> Cases:
    licences = Licence.objects.filter(origin=Licence.Origin.CLUB)
    done = licences.filter(ended_within("activated_at", starts_on, ends_on))
    return Cases(
        list(done.values_list("created_at", "filed_at", "activated_at")),
        licences.filter(status__in=IN_PROGRESS).count(),
    )
