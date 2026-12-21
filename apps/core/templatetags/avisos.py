"""La targeta «Avisos» de l'Inici (ENC-004; design-system §6.36), a l'àrea del soci i a
l'administració: només els avisos del compte de la sessió."""

from django import template
from django.urls import reverse

from .. import notices

register = template.Library()

LATEST = 3  # mida de presentació de la targeta (§6.36), no un valor de negoci


@register.inclusion_tag("core/_safata_inici.html", takes_context=True)
def safata_inici(context):
    account = context["request"].user
    zone = "administration" if account.kind == "admin" else "core"
    unread = notices.unread(account)
    return {
        "latest": unread[:LATEST],
        "unread_count": unread.count(),
        "any": notices.for_account(account).exists(),
        "url": reverse(f"{zone}:notices"),
    }
