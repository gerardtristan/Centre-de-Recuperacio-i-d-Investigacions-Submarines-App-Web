"""La part de la tresoreria de l'esborrat RGPD (T-M04-14c). Es registra a `apps.core.privacy` des
de `apps.py`. La 04 no guarda dades personals pròpies: l'únic text lliure que pot citar una persona
és la nota d'un tancament de liquidació «a revisar», que és al registre d'activitat. Els motius dels
moviments i de les conciliacions es queden fins que venç el termini legal (`economic_reasons`)."""

from django.db.models import Q

from apps.core.models import Payment, Person

from .models import Movement, Reconciliation, ReconciliationUndo, SettlementReviewClosure


def export(person) -> dict:
    return {}  # cap dada personal pròpia: els moviments no porten noms (RNF-T4)


def anonymise(person, *, by, request=None) -> None:
    """Res a anonimitzar a la 04: la nota del tancament la substitueix el registre."""


def audit_targets(person) -> dict:
    """Els tancaments de liquidacions «a revisar» que citen un cobrament de la persona: el
    registre en substitueix la nota. Límit conegut: una referència que no és de cap cobrament no
    porta a ningú, i per això l'ajuda demana no posar-hi dades personals."""
    payments = Payment.objects.filter(charge__person=person).exclude(provider_reference="")
    references = [r for r in payments.values_list("provider_reference", flat=True) if r]
    if not references:
        return {}
    cited = Q()
    for reference in references:
        cited |= Q(settlement__review_notes__contains=[{"reference": reference}])
    closures = SettlementReviewClosure.objects.filter(cited).values_list("pk", flat=True)
    return {SettlementReviewClosure._meta.label_lower: list(closures)}


def _reconciliations(people):
    return Reconciliation.objects.filter(
        Q(matched_charges__person__in=people)
        | Q(matched_movements__payment__charge__person__in=people)
    )


def records(person_id) -> list[tuple]:
    """Els que allarguen el termini legal: un moviment, el seu contramoviment, una conciliació o la
    seva desfeta poden ser d'anys després del cobrament."""
    movements = Movement.objects.filter(payment__charge__person=person_id)
    by_charge = Reconciliation.objects.filter(matched_charges__person=person_id)
    by_movement = Reconciliation.objects.filter(matched_movements__in=movements)
    return [
        (movements, "recorded_at", "reversal__recorded_at"),
        (by_charge, "confirmed_at", "undo__undone_at"),
        (by_movement, "confirmed_at", "undo__undone_at"),
    ]


def economic_reasons(person) -> list[tuple]:
    """Els motius dels moviments dels seus pagaments (devolucions i contramoviments) i de les seves
    conciliacions (P-1234 C). Si hi surt algú altre amb el termini per vèncer, s'espera."""
    of_person = Q(payment__charge__person=person) | Q(reverses__payment__charge__person=person)
    destroyed = Person.objects.filter(status=Person.Status.ANONYMISED, locked_identity__isnull=True)
    waiting = _reconciliations(Person.objects.exclude(pk__in=destroyed.values("pk")))
    mine = _reconciliations([person]).exclude(pk__in=waiting.values("pk")).distinct()
    return [
        (Movement.objects.filter(of_person), "reason"),
        (mine, ""),
        (ReconciliationUndo.objects.filter(reconciliation__in=mine), "reason"),
    ]
