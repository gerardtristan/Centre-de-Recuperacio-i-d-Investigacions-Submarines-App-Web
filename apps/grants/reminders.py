"""Avisos dels ajuts per la cua (T-M09A-06; RN-M09A-04, 05, 06 i 20; CA-M09A-01, 02 i 03).

La tasca diària (`tasks.send_reminders`) envia, al responsable de la sol·licitud i al tresorer:
- **tancament:** per a cada tram de `grants.deadline_reminder_days` (VC-36: 30, 14 i 7), les
  sol·licituds detectades o en preparació la convocatòria de les quals tanca just aquell dia de
  distància. Si `closes_on` canvia, l'avís es calcula sobre la data nova; si ja ha passat, no
  surt (només el dia exacte).
- **resposta:** el dia de la resposta prevista, si la sol·licitud encara és «presentada».
- **justificació:** els mateixos trams abans de la data de justificació (o de la pròrroga, si
  n'hi ha) de les concedides [A validar: junta, S-M09A-04].

Cada avís és una fila de `GrantReminder` (només INSERT) amb una restricció única: si la tasca
s'executa dues vegades el mateix dia, el segon intent no envia res.

**Requeriments d'esmena** (T-M09A-15; RN-M09A-19 i 22; CA-M09A-17, 18, 22 i 23): el primer avís,
immediat, en registrar-lo (`requirement_registered`); després, per a cada tram de
`grants.requirement_reminder_days` (VC-37: 7 i 2), els requeriments sense resposta que vencen just
aquell dia de distància. Un avís de requeriment és únic per requeriment i tipus, sigui quina sigui
la data límit: si la data canvia, els que falten es calculen sobre la nova i els ja enviats (també
l'immediat) no es repeteixen.

Cada avís va també a la safata «Avisos» (ENC-035, MAN-47) dels mateixos comptes, també dels que no
tenen correu, amb l'enllaç a la fitxa (AJ3).
"""

import datetime
import logging

from django.db import IntegrityError, transaction
from django.db.models import F
from django.db.models.functions import Coalesce
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from apps.accounts.models import Account
from apps.core import audit, business_settings, mail, notices
from apps.core.permissions import accounts_with_perm, has_perm

from .models import GrantApplication, GrantReminder, GrantRequirement
from .services import responsible_people

logger = logging.getLogger(__name__)

DEADLINE_DAYS = "grants.deadline_reminder_days"  # VC-36
REQUIREMENT_DAYS = "grants.requirement_reminder_days"  # VC-37
REQUIREMENT_TEMPLATE = "avis-ajut-requeriment"
CLOSE_TEMPLATE = "avis-ajut-tancament"
RESPONSE_TEMPLATE = "avis-ajut-resposta"
JUSTIFY_TEMPLATE = "avis-ajut-justificacio"
# El «tresorer» dels avisos: qui configura els dies dels avisos (AJ10; d'inici el Tresorer i
# l'Administrador). Els destinataris surten de la matriu, mai d'un rol escrit al codi (P-503).
TREASURER = "grants.alert_days"
VIEW = "grants.view"  # AJ3: qui pot obrir l'enllaç de l'avís
REMINDER_SENT = "grants.reminder_sent"
NOTICE_TITLES = {
    CLOSE_TEMPLATE: gettext_lazy("Un ajut tanca aviat"),
    RESPONSE_TEMPLATE: gettext_lazy("Avui és la data prevista de resposta d'un ajut"),
    JUSTIFY_TEMPLATE: gettext_lazy("La justificació d'un ajut venç aviat"),
    REQUIREMENT_TEMPLATE: gettext_lazy("Un requeriment d'esmena d'un ajut té data límit"),
}
S = GrantApplication.Status


def _date(value) -> str:
    return value.strftime("%d/%m/%Y")


def accounts(responsible) -> list:
    """Els comptes d'administrador actius del responsable i el tresorer, sense repetir-ne cap. Un
    responsable que ja no té el rol no en rep cap: van al tresorer (L-M09A-05)."""
    own = Account.objects.filter(
        person=responsible,
        person__in=responsible_people(),
        kind=Account.Kind.ADMIN,
        status=Account.Status.ACTIVE,
    )
    return list(dict.fromkeys([*own.select_related("person"), *accounts_with_perm(TREASURER)]))


def addresses(responsible) -> dict[str, object]:
    """{adreça: persona} d'aquests comptes. Una adreça, un correu."""
    found = {}
    for account in accounts(responsible):
        if account.notification_email:
            found.setdefault(account.notification_email, account.person)
    return found


def _notify(application, template, due_on, responsible) -> None:
    """L'avís a la safata: només la convocatòria, l'organisme, la referència i la data."""
    text = _("«%(call)s» (%(body)s), sol·licitud %(application_id)s. Data: %(date)s.") % _context(
        application, date=_date(due_on)
    )
    for account in accounts(responsible):
        url = ""
        if has_perm(account, VIEW):
            url = reverse("administration:grant_application", args=[application.pk])
        notices.create(account, NOTICE_TITLES[template], text, url=url)


def remind(application, *, kind, due_on, template, context, responsible, requirement=None) -> bool:
    """Envia un avís un sol cop: la fila de `GrantReminder`, els correus i els avisos de la safata
    van junts; si la fila ja hi és (restricció única), no s'envia res."""
    try:
        with transaction.atomic():
            reminder = GrantReminder.objects.create(
                application=application, requirement=requirement, kind=kind, due_on=due_on
            )
            sent = addresses(responsible)
            for address, person in sent.items():
                mail.queue_email(template, to=address, person=person, context=context)
            _notify(application, template, due_on, responsible)
            audit.record(
                REMINDER_SENT,
                actor=audit.system("grants.reminders"),
                target=reminder,
                details={"kind": kind, "due_on": due_on.isoformat(), "emails": len(sent)},
            )
    except IntegrityError:
        return False
    return True


def _context(application, **extra) -> dict:
    call = application.call
    name = f"{call.name} {call.edition_label}".strip()
    return {"call": name, "body": call.body, "application_id": application.pk, **extra}


def send_due(today: datetime.date | None = None) -> int:
    """Torna quants avisos s'han enviat avui."""
    today = today or timezone.localdate()
    sent = 0
    applications = GrantApplication.objects.select_related("call")
    justify_on = Coalesce("justification_extended_to", F("call__justification_due_on"))
    for days in sorted(set(business_settings.get(DEADLINE_DAYS, today)), reverse=True):
        target = today + datetime.timedelta(days=days)
        for application in applications.filter(
            status__in=(S.DETECTED, S.PREPARING), call__closes_on=target
        ):
            context = _context(application, closes_on=_date(target), days=days)
            sent += _safe(application, f"close_{days}", target, CLOSE_TEMPLATE, context)
        for application in applications.annotate(justify_on=justify_on).filter(
            status=S.GRANTED, justify_on=target
        ):
            context = _context(application, due_on=_date(target), days=days)
            sent += _safe(application, f"justify_{days}", target, JUSTIFY_TEMPLATE, context)
    for days in sorted(set(business_settings.get(REQUIREMENT_DAYS, today)), reverse=True):
        target = today + datetime.timedelta(days=days)
        open_requirements = GrantRequirement.objects.filter(answered_on__isnull=True, due_on=target)
        for requirement in open_requirements.select_related("application__call", "responsible"):
            sent += _safe(
                requirement.application,
                f"requirement_{days}",
                target,
                REQUIREMENT_TEMPLATE,
                _context(requirement.application, due_on=_date(target), days=days),
                requirement=requirement,
            )
    for application in applications.filter(status=S.SUBMITTED, expected_response_on=today):
        context = _context(
            application,
            submitted_on=_date(application.submitted_on),
            expected_on=_date(today),
        )
        sent += _safe(application, "response", today, RESPONSE_TEMPLATE, context)
    return sent


def requirement_registered(requirement) -> bool:
    """CA-M09A-17: el primer avís, immediat, a la transacció de qui registra el requeriment."""
    return remind(
        requirement.application,
        kind="requirement_now",
        due_on=requirement.due_on,
        template=REQUIREMENT_TEMPLATE,
        context=_context(requirement.application, due_on=_date(requirement.due_on), days=0),
        responsible=requirement.responsible,
        requirement=requirement,
    )


def _safe(application, kind, due_on, template, context, requirement=None) -> int:
    try:
        return int(
            remind(
                application,
                kind=kind,
                due_on=due_on,
                template=template,
                context=context,
                responsible=requirement.responsible if requirement else application.responsible,
                requirement=requirement,
            )
        )
    except Exception:  # un avís que falla no atura els altres
        logger.exception("Avís d'ajut %s de la sol·licitud %s", kind, application.pk)
        return 0
