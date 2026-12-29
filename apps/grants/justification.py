"""Justificació d'un ajut: despeses lligades (T-M09A-09; P-M09A-F, passos 1 i 2; RN-M09A-10) i,
en una sol·licitud justificada, només amb un requeriment obert (T-M09A-15; RN-M09A-21). El paquet
és de la T-M09A-10. `grants` llegeix les despeses però no hi escriu mai."""

from django.db import IntegrityError, transaction
from django.db.models import Max, Q, Sum
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.core import audit
from apps.core.charges import euros
from apps.core.permissions import has_perm
from apps.expenses.models import Expense

from .models import GrantApplication, GrantExpenseLink, GrantRequirement
from .reminders import VIEW
from .requirements import RequirementNotOpen, is_open
from .services import GrantError, require

JUSTIFY = "grants.justification"  # AJ7
EXPENSE_LINKED = "grants.expense_linked"
EXPENSE_UNLINKED = "grants.expense_unlinked"
S = GrantApplication.Status
FINISHED = (S.CLOSED, S.DENIED)  # ja no es justifica res


class ExpenseOutOfScope(GrantError):
    """La despesa no és d'un departament de l'ajut, és fora del període o és anul·lada."""


class OverImputed(GrantError):
    """La suma imputada d'una despesa entre tots els ajuts passaria del seu import."""


class AlreadyJustified(GrantError):
    """Sol·licitud justificada: les despeses lligades no canvien sense un requeriment obert."""


def _check_status(application, requirement):
    """Torna el requeriment llegit de nou (i bloquejat), si n'hi ha."""
    if requirement is not None:
        requirement = GrantRequirement.objects.select_for_update().get(pk=requirement.pk)
    if requirement is not None and not is_open(requirement, application):
        raise RequirementNotOpen(_("El requeriment no és obert o no és d'aquesta sol·licitud."))
    if application.status == S.JUSTIFIED and requirement is None:
        raise AlreadyJustified(_("La justificació ja s'ha enviat: cal un requeriment obert."))
    if application.status not in (S.GRANTED, S.JUSTIFIED):
        raise GrantError(_("Només es lliguen despeses a un ajut concedit."))
    return requirement


def departments(application) -> set[int]:
    """Els que hi poden justificar despeses: el de la sol·licitud i els que tenen un ingrés
    d'aquest ajut no anul·lat (RN-M09A-10; L-M09-05; P-1247 A, decisió 132)."""
    received = application.incomes.filter(movement__reversal__isnull=True)
    return {application.department_id, *received.values_list("department_id", flat=True)}


def eligible_expenses(application):
    """Les despeses que la fitxa ofereix per lligar (ENC-009 a3): d'un departament de l'ajut, dins
    el període subvencionable, no anul·lades i encara no lligades a aquesta sol·licitud. Només per
    llegir: `link_expense` ho torna a comprovar tot, també la suma imputada."""
    call = application.call
    found = Expense.objects.filter(department__in=departments(application)).exclude(
        status=Expense.Status.ANNULLED
    )
    if call.eligible_expenses_from:
        found = found.filter(invoice_date__gte=call.eligible_expenses_from)
    if call.eligible_expenses_to:
        found = found.filter(invoice_date__lte=call.eligible_expenses_to)
    linked = application.expense_links.filter(removed_at__isnull=True).values("expense_id")
    return found.exclude(pk__in=linked).select_related("supplier").order_by("-invoice_date", "-pk")


def _term(applications) -> tuple:
    if applications.exclude(status__in=FINISHED).exists():
        return True, None
    return False, applications.aggregate(last=Max("transitions__at"))["last"]


def supplier_term(expenses) -> tuple:
    """Mentre alguna despesa és d'una sol·licitud oberta, s'espera: el paquet es pot tornar a
    generar i ha de dir el proveïdor. Després, el termini compta des que es va tancar o denegar
    l'última: qui dona l'ajut encara en pot demanar les factures (RN-M09-31; P-1232 B, 131)."""
    links = GrantExpenseLink.objects.filter(expense__in=expenses, removed_at__isnull=True)
    return _term(GrantApplication.objects.filter(pk__in=links.values("application")))


def income_term(incomes) -> tuple:
    """El mateix per al document d'un ingrés d'ajut, que és la resolució (P-1264 A, 133)."""
    return _term(GrantApplication.objects.filter(incomes__in=incomes))


def check_amount(expense, by) -> None:
    """L'import d'una despesa no baixa de la suma que ja té imputada als ajuts (RN-M09A-10; MAN-82,
    decisió 137). El crida el 09 en corregir-la, amb la fila bloquejada: `link_expense` alhora
    s'espera. Quins ajuts ho impedeixen, només a qui els pot veure (AJ3)."""
    links = list(
        GrantExpenseLink.objects.filter(expense=expense, removed_at__isnull=True)
        .select_related("application__call")
        .order_by("pk")
    )
    imputed = sum(link.amount_cents for link in links)
    if expense.amount_cents >= imputed:
        return
    if not has_perm(by, VIEW):
        raise OverImputed(
            _(
                "L'import no pot baixar de %(imputed)s, que és el que té imputat a ajuts. "
                "Demana-ho al tresorer."
            )
            % {"imputed": euros(imputed)}
        )
    grants = "; ".join(
        _("«%(call)s» (%(body)s), sol·licitud núm. %(ref)s: %(amount)s")
        % {
            "call": link.application.call.name,
            "body": link.application.call.body,
            "ref": link.application_id,
            "amount": euros(link.amount_cents),
        }
        for link in links
    )
    raise OverImputed(
        _("L'import no pot baixar de %(imputed)s, que és el que té imputat als ajuts: %(grants)s.")
        % {"imputed": euros(imputed), "grants": grants}
    )


def sees_document(account, file) -> bool:
    """C5 (ENC-032): el fitxer és un document vigent d'una despesa lligada ara a una sol·licitud
    d'ajut, i el compte en veu les despeses (AJ7, també en consulta)."""
    if not has_perm(account, JUSTIFY):
        return False
    current = (
        Q(expense__invoice_file=file)
        | Q(expense__invoice_masked_file=file)
        | Q(expense__payment_proof_file=file)
        | Q(expense__payment_proof_masked_file=file)
    )
    return GrantExpenseLink.objects.filter(current, removed_at__isnull=True).exists()


@transaction.atomic
def link_expense(application, expense, amount_cents, *, by, requirement=None) -> GrantExpenseLink:
    """`grants.link_expense` (CA-M09A-09, 10 i 21)."""
    require(by, JUSTIFY)
    application = (
        GrantApplication.objects.select_for_update().select_related("call").get(pk=application.pk)
    )
    requirement = _check_status(application, requirement)
    # El pany de la despesa: dos ajuts alhora no poden passar-se del seu import.
    expense = Expense.objects.select_for_update().get(pk=expense.pk)
    call = application.call
    if (
        expense.status == Expense.Status.ANNULLED
        or expense.department_id not in departments(application)
        or (call.eligible_expenses_from and expense.invoice_date < call.eligible_expenses_from)
        or (call.eligible_expenses_to and expense.invoice_date > call.eligible_expenses_to)
    ):
        raise ExpenseOutOfScope(
            _(
                "Només despeses del departament de la sol·licitud o d'un que ja tingui un ingrés "
                "de l'ajut, dins el període i no anul·lades."
            )
        )
    if isinstance(amount_cents, bool) or not isinstance(amount_cents, int) or amount_cents <= 0:
        raise GrantError(_("L'import imputat ha de ser més gran que zero."))
    imputed = (
        GrantExpenseLink.objects.filter(expense=expense, removed_at__isnull=True).aggregate(
            total=Sum("amount_cents")
        )["total"]
        or 0
    )
    if imputed + amount_cents > expense.amount_cents:
        raise OverImputed(
            _("Aquesta despesa ja té %(imputed)s imputats de %(total)s.")
            % {"imputed": euros(imputed), "total": euros(expense.amount_cents)}
        )
    try:
        with transaction.atomic():
            link = GrantExpenseLink.objects.create(
                application=application,
                expense=expense,
                amount_cents=amount_cents,
                created_by=by,
                requirement=requirement,
            )
    except IntegrityError as error:
        raise GrantError(_("Aquesta despesa ja és lligada a aquest ajut.")) from error
    audit.record(
        EXPENSE_LINKED,
        actor=by,
        target=link,
        details={
            "application": application.pk,
            "expense": expense.pk,
            "amount_cents": amount_cents,
        },
    )
    return link


@transaction.atomic
def unlink_expense(link, *, by, requirement=None) -> GrantExpenseLink:
    """`grants.unlink_expense`: la baixa d'un enllaç, que es conserva (CA-M09A-21)."""
    require(by, JUSTIFY)
    link = (
        GrantExpenseLink.objects.select_for_update().select_related("application").get(pk=link.pk)
    )
    if link.removed_at is not None:
        raise GrantError(_("Aquesta despesa ja s'ha donat de baixa de l'ajut."))
    requirement = _check_status(link.application, requirement)
    link.removed_at, link.removed_by = timezone.now(), by
    link.removed_requirement = requirement
    link.save()
    audit.record(EXPENSE_UNLINKED, actor=by, target=link, details={"expense": link.expense_id})
    return link
