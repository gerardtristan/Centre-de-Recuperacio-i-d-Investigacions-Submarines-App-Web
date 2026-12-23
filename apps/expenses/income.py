"""Altres ingressos: ajut, patrocini, donatiu (T-M09-08; M09-6, M09-8; RN-M09-08). El moviment
`other_income` el crea la 04 (`treasury.record_other_income`); el 09 no escriu als seus models."""

from django.db import IntegrityError, transaction
from django.utils.translation import gettext_lazy as _

from apps.core import audit
from apps.treasury import services as treasury

from .models import OtherIncome
from .services import ExpenseRejected, _require

OTHER_INCOME = "expenses.other_income"  # MG4
OTHER_INCOME_RECORDED = "expenses.other_income_recorded"


def _already_sent(key, data, account, value_date) -> OtherIncome | None:
    """L'ingrés que ja ha desat aquest formulari, si n'hi ha; amb unes altres dades, es rebutja."""
    sent = OtherIncome.objects.select_related("movement").filter(request_key=key).first()
    if sent is None:
        return None
    before = {name: getattr(sent, name) for name in data}
    if before != data or (sent.movement.account_id, sent.movement.value_date) != (
        account.pk,
        value_date,
    ):
        raise ExpenseRejected(
            _(
                "Aquest formulari ja s'ha enviat amb unes altres dades. Torna a obrir la pàgina "
                "per registrar un altre ingrés."
            )
        )
    return sent


@transaction.atomic
def record_other_income(
    *,
    kind,
    payer,
    amount_cents,
    account,
    value_date,
    department,
    by,
    cost_centre=None,
    activity=None,
    document_file=None,
    grant_application=None,
    key=None,
) -> OtherIncome:
    """`expenses.record_other_income` (M09-8). Un ajut porta la resolució (`document_file`) i mai
    una activitat (RN-M09-08); els altres, si en porten, compten al seu marge (RN-M09-03). Dins un
    període tancat, la 04 respon `PeriodClosed` i no es desa res (RN-T30). `key` és la clau del
    formulari: enviat dues vegades (un doble clic), torna el mateix ingrés."""
    _require(by, OTHER_INCOME)
    payer = (payer or "").strip()
    if kind not in OtherIncome.Kind.values:
        raise ExpenseRejected(_("Tria el tipus d'ingrés."))
    if not payer or len(payer) > 140:
        raise ExpenseRejected(_("Cal el pagador, de 140 caràcters com a màxim."))
    if kind == OtherIncome.Kind.GRANT and document_file is None:
        raise ExpenseRejected(_("Un ajut porta la resolució o el contracte."))
    if kind == OtherIncome.Kind.GRANT and activity is not None:
        raise ExpenseRejected(_("Un ajut no es posa mai a una activitat: compta al departament."))
    if grant_application is not None and kind != OtherIncome.Kind.GRANT:
        raise ExpenseRejected(_("Només un ajut es lliga a una sol·licitud d'ajut."))
    data = {
        "kind": kind,
        "payer": payer,
        "amount_cents": amount_cents,
        "department": department,
        "cost_centre": cost_centre,
        "activity": activity,
        "document_file": document_file,
        "grant_application": grant_application,
    }
    if key is not None and (sent := _already_sent(key, data, account, value_date)):
        return sent
    label = OtherIncome.Kind(kind).label
    try:
        with transaction.atomic():
            movement = treasury.record_other_income(
                account,
                amount_cents,
                value_date=value_date,
                department=department,
                cost_centre=cost_centre,
                # Sense el pagador, que podria ser una persona (S-M09-03).
                concept=f"{label} ({department.name})"[:140],
                by=by,
            )
            income = OtherIncome.objects.create(
                **data, movement=movement, recorded_by=by, request_key=key
            )
    except IntegrityError:
        # Dues peticions alhora: la segona s'espera a l'índex únic i el seu moviment es desfà.
        sent = key and _already_sent(key, data, account, value_date)
        if not sent:
            raise
        return sent
    audit.record(
        OTHER_INCOME_RECORDED,
        actor=by,
        target=income,
        details={"kind": kind, "amount_cents": amount_cents, "movement": movement.pk}
        | ({"activity": activity.pk} if activity else {}),
    )
    return income
