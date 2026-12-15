"""Safata «Per revisar» de l'inici de l'administració (auditoria de disseny P0-6a, F5; P-983 = A,
decisió 117). Un comptador per a cada cosa per revisar del 05b, cadascun només amb el permís de la
pantalla on porta: B6 (`payments.view`) per als pagaments, les notificacions i les transferències;
B4 (`payments.returns`) per als retornats. Amagar-lo no és el control: la pantalla torna a demanar
el permís. Només xifres: cap nom ni import."""

from django import template

from apps.core.charges import RETURNS
from apps.core.permissions import has_perm
from apps.payments import payment_admin_views as views
from apps.payments import return_views, reviews
from apps.payments.models import PaymentAttempt, ProviderEvent

register = template.Library()


@register.inclusion_tag("payments/_safata.html", takes_context=True)
def safata_per_revisar(context):
    user = context["request"].user
    counters = {}
    if has_perm(user, views.VIEW):
        to_review = PaymentAttempt.objects.filter(status=PaymentAttempt.Status.TO_REVIEW)
        counters["review"] = to_review.count() + reviews.open_charge_reviews().count()
        counters["events"] = ProviderEvent.objects.filter(
            result=ProviderEvent.Result.TO_REVIEW
        ).count()
        counters["receipts"] = views.transfers_without_receipt().count()
    if has_perm(user, RETURNS):
        counters["returns"] = return_views.pending_returns().count()
    return {"counters": counters}
