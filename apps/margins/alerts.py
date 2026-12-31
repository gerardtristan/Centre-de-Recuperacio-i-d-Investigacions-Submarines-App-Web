"""Avís de marge baix (T-M09-13; RN-M09-14, CA-M09-12).

Quan es desa la previsió d'una activitat (els costos previstos, T-M09-09) o se'n tanquen les
inscripcions, a mà o pel rellotge (P-1397 B, decisió 141), i el marge previst queda per sota del
llindar (`margin.low_margin_threshold_cents`, VC-31; d'inici 0 €, S-M09-04), el responsable de
l'activitat i el tresorer reben un correu. Un sol avís per cada previsió: si el marge previst no
canvia, no se'n repeteix cap (`LowMarginAlert`).

El mateix avís va a la safata «Avisos» (ENC-035, MAN-47) dels comptes d'administrador del
responsable i del tresorer, també sense correu. L'enllaç al marge, només si el compte té MG6 sobre
l'activitat.

Si les inscripcions es tanquen sense cap inscripció viva, el marge no es mira (P-1354 B, decisió
142): si l'activitat té algun cost, un altre avís diu això, als mateixos i pels mateixos camins, un
de sol per activitat (`NoEnrolmentsAlert`)."""

from django.urls import reverse
from django.utils.translation import gettext as _

from apps.core import audit, business_settings, mail, notices
from apps.core.charges import euros
from apps.core.permissions import accounts_with_perm, has_perm
from apps.members import recipients

from . import services
from .models import LowMarginAlert, NoEnrolmentsAlert

THRESHOLD = "margin.low_margin_threshold_cents"  # VC-31
TEMPLATE = "avis-marge-baix"
EMPTY_TEMPLATE = "avis-sense-inscrits"
PAY_EXPENSES = "expenses.pay"  # MG2: qui rep els avisos del tresorer (P-473)
MARGIN_VIEW = "expenses.margin.view"  # MG6: qui pot obrir l'enllaç de l'avís
ALERT_SENT = "margins.low_margin_alert_sent"
EMPTY_ALERT_SENT = "margins.no_enrolments_alert_sent"


def on_registration_closed(sender, *, activity, **kwargs) -> None:
    if services.has_live_enrolments(activity):
        check_forecast(activity)
    else:
        _closed_empty(activity)


def _closed_empty(activity) -> None:
    """A la transacció de qui tanca, amb l'activitat bloquejada: dues alhora no el repeteixen."""
    cost = services.cost_with_nobody(activity)
    if not cost or NoEnrolmentsAlert.objects.filter(activity=activity).exists():
        return
    NoEnrolmentsAlert.objects.create(activity=activity, cost_cents=cost)
    context = {"activity": activity.title, "cost": euros(cost)}
    text = _(
        "«%(activity)s»: les inscripcions s'han tancat sense cap inscrit i té %(cost)s de costos "
        "previstos."
    )
    emails = _send(
        activity, EMPTY_TEMPLATE, context, _("Inscripcions tancades sense cap inscrit"), text
    )
    audit.record(
        EMPTY_ALERT_SENT,
        actor=audit.system("margins"),
        target=activity,
        details={"cost": cost, "emails": emails},
    )


def check_forecast(activity) -> bool:
    """A la transacció de qui desa la previsió o tanca les inscripcions. Torna si s'ha avisat."""
    forecast = services.activity_margin(activity)
    margin, material = forecast.margin_cents, forecast.breakdown["material"]
    missing = sorted({*material.missing, *material.unpriced})
    threshold = business_settings.get(THRESHOLD)
    if margin >= threshold:
        return False
    last = LowMarginAlert.objects.filter(activity=activity).order_by("-pk").first()
    if last is not None and last.margin_cents == margin:
        return False
    LowMarginAlert.objects.create(activity=activity, margin_cents=margin, threshold_cents=threshold)
    context = {"activity": activity.title, "margin": euros(margin), "threshold": euros(threshold)}
    if forecast.breakdown["places_if_full"]:  # P-1364: cap ingrés no és segur encara
        context["margin"] += _(" si s'omple")
    if missing:  # RN-M09-06: un cost que falta es diu, també al correu
        context["margin"] += _(" (falta el cost de %(types)s)") % {"types": ", ".join(missing)}
    text = _("«%(activity)s»: el marge previst és de %(margin)s i el llindar, de %(threshold)s.")
    emails = _send(activity, TEMPLATE, context, _("Marge previst per sota del llindar"), text)
    audit.record(
        ALERT_SENT,
        actor=audit.system("margins"),
        target=activity,
        details={"margin": margin, "threshold": threshold, "emails": emails},
    )
    return True


def _send(activity, template, context, title, text) -> int:
    """Al responsable i al tresorer, per correu i a la safata. Torna quants correus ha enviat."""
    sent = set()
    responsible = recipients.email_for(activity.responsible)
    if responsible:
        mail.queue_email(template, to=responsible, person=activity.responsible, context=context)
        sent.add(responsible)
    treasurers = accounts_with_perm(PAY_EXPENSES, write=True)
    for account in treasurers:
        address = account.notification_email
        if address and address not in sent:
            mail.queue_email(template, to=address, person=account.person, context=context)
            sent.add(address)
    for account in {*activity.responsible.accounts.filter(kind="admin"), *treasurers}:
        url = ""
        if has_perm(account, MARGIN_VIEW, activity):
            url = reverse("administration:activity_margin", args=[activity.pk])
        notices.create(account, title, text % context, url=url)
    return len(sent)
