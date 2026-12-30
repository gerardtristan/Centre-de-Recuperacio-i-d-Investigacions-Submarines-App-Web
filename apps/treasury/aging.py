"""Pendents per antiguitat (ENC-166; decisió 134)."""

from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _

BUCKETS = "treasury.aging_buckets"  # VC-94


def check_buckets(value) -> None:
    if value != sorted(value):
        raise ValidationError(_("Escriu els dies de menys a més."))
