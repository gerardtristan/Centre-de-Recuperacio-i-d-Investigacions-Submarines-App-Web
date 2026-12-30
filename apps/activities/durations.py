"""Quant triguen una homologació i una baixa d'activitat (ENC-173). Només lectura i només moments.
Una sol·licitud rebutjada també és resolta, i compta."""

from apps.core.durations import Cases, ended_within

from . import leave_requests
from .models import CertificationFiling, LeaveRequest


def homologation_cases(starts_on, ends_on) -> Cases:
    filings = CertificationFiling.objects.filter(kind=CertificationFiling.Kind.HOMOLOGATION)
    done = filings.filter(ended_within("closed_at", starts_on, ends_on))
    return Cases(
        list(done.values_list("requested_at", "filed_at", "closed_at")),
        filings.filter(status__in=CertificationFiling.OPEN).count(),
    )


def leave_cases(starts_on, ends_on) -> Cases:
    done = LeaveRequest.objects.filter(ended_within("decided_at", starts_on, ends_on))
    return Cases(
        list(done.values_list("created_at", "decided_at")),
        leave_requests._open().count(),
    )
