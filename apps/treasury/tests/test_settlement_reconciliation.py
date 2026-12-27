"""La línia del banc pel net d'una liquidació del proveïdor: proposta, confirmació des de la
conciliació i desfer-la (T-M04-13b; P-M04-F, passos 2 a 4; CA-T11.1; RN-T16, RN-T17, RN-T25;
P-364 i P-365). Només dades inventades."""

from dataclasses import replace
from datetime import date

import pytest
from django.conf import settings
from django.http import Http404
from django.urls import reverse

from apps.core.models import AuditEntry, Role
from apps.core.tests.conftest import main_of
from apps.core.tests.conftest import make_admin as _make_admin
from apps.treasury import reconciliation, services, settlements
from apps.treasury.models import (
    Movement,
    ProviderSettlement,
    Reconciliation,
    ReconciliationUndo,
    StatementLineState,
)
from apps.treasury.settlements import SettlementLine
from apps.treasury.tests import test_settlements as base
from apps.treasury.tests.test_reconciliation import lines
from apps.treasury.tests.test_reconciliation_undo import bank_balance
from apps.treasury.tests.test_record_income import SYSTEM
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
# Fixtures compartides (assignades, no importades, perquè els paràmetres no les tapin).
make_admin, person, transit = _make_admin, base.person, base.transit
treasurer, two = base.treasurer, base.two
collected, data, record_it = base.collected, base.data, base.record_it
K = Movement.Kind
State = StatementLineState.Status
Status = ProviderSettlement.Status
NET = 12380  # brut 12.500 − comissions 120 (M04-7)
REASON = "Casada amb una altra liquidació (prova)"


def received(*items, external_id="LIQ-001", settled_on=date(2026, 11, 1)):
    """Liquidació rebuda; les línies de `lines` són del 2 de novembre en endavant."""
    return record_it(replace(data(*items, external_id=external_id), settled_on=settled_on))


def another_with_the_same_net(person):
    collected(person, 12500, "REF-C")
    return received(SettlementLine("REF-C", 12500), external_id="LIQ-002")


def proposal(line):
    found = StatementLineState.objects.get(statement_line=line)
    return found.status, found.review_reason, found.proposed_settlement


def bank_line(by, concept="ABONAMENT PROVEIDOR", amount=NET):
    (line,) = lines(by, (amount, concept))
    reconciliation.refresh()
    return line


class TestProposal:
    def test_ca_t11_1_the_net_within_the_window_is_proposed_and_nothing_is_booked(
        self, two, treasurer
    ):
        settlement = received()
        line = bank_line(treasurer)
        assert proposal(line) == (State.PROPOSED, "", settlement)
        assert not Movement.objects.filter(kind__in=[K.FEE, K.TRANSFER]).exists()
        assert ProviderSettlement.objects.get().status == Status.RECEIVED

    @pytest.mark.parametrize(
        ("amount", "settled_on"),
        [
            (NET + 1, date(2026, 11, 1)),  # un cèntim de més
            (NET, date(2026, 11, 3)),  # la línia és d'abans de la liquidació
            (NET, date(2026, 10, 27)),  # més de 5 dies després (P-364)
        ],
    )
    def test_another_amount_or_out_of_the_window_is_not_proposed(
        self, two, treasurer, amount, settled_on
    ):
        received(settled_on=settled_on)
        line = bank_line(treasurer, amount=amount)
        assert proposal(line) == (State.PENDING, "", None)

    @pytest.mark.parametrize("first_id", ["LIQ-001", "12"])  # revisió 5: «12» no nomena
    def test_two_settlements_with_the_same_net_go_to_review(self, two, person, treasurer, first_id):
        received(external_id=first_id)
        another_with_the_same_net(person)
        line = bank_line(treasurer, concept="ABONAMENT 12 EUR")
        assert proposal(line) == (State.PENDING, reconciliation.AMBIGUOUS, None)
        assert line.pk in [s.statement_line_id for s in reconciliation.to_review()]

    def test_t_m04_14d_excluding_drops_the_settlement_and_undoing_proposes_it_again(
        self, two, treasurer
    ):
        settlement = received()
        line = bank_line(treasurer)
        reconciliation.exclude(line, reason="Prova", by=treasurer)
        assert proposal(line) == (State.EXCLUDED, "", None)
        assert ProviderSettlement.objects.get().status == Status.RECEIVED  # res confirmat
        undone = reconciliation.undo_exclusion(line, reason="Era bona", by=treasurer)
        assert (undone.status, undone.proposed_settlement) == (State.PROPOSED, settlement)

    def test_the_identifier_in_the_concept_picks_one(self, two, person, treasurer):
        received()
        other = another_with_the_same_net(person)
        line = bank_line(treasurer, concept="ABONAMENT liq-002 PROVEIDOR")
        assert proposal(line) == (State.PROPOSED, "", other)

    def test_one_settlement_for_two_lines_goes_to_review(self, two, treasurer):
        received()
        first, second = lines(treasurer, (NET, "ABONAMENT"), (NET, "ABONAMENT"))
        reconciliation.refresh()
        assert proposal(first)[1] == proposal(second)[1] == reconciliation.AMBIGUOUS

    def test_review_1_a_closed_line_does_not_make_it_ambiguous(self, two, person, treasurer):
        first = received()
        one, two_ = lines(treasurer, (NET, "ABONAMENT LIQ-001"), (NET, "ABONAMENT"))
        reconciliation.refresh()
        settlements.confirm_line(one, first.pk, by=treasurer)
        other = another_with_the_same_net(person)  # la conciliada també hi encaixaria
        reconciliation.refresh()
        assert proposal(two_) == (State.PROPOSED, "", other)

    def test_review_4_the_named_settlement_wins_over_an_unnamed_line(self, two, treasurer):
        settlement = received()
        named, plain = lines(treasurer, (NET, "ABONAMENT LIQ-001"), (NET, "ABONAMENT"))
        reconciliation.refresh()
        assert proposal(named) == (State.PROPOSED, "", settlement)
        assert proposal(plain) == (State.PENDING, "", None)

    def test_a_confirmed_settlement_is_no_longer_proposed(self, two, treasurer):
        base.confirm(received(), by=treasurer)
        assert proposal(bank_line(treasurer)) == (State.PENDING, "", None)


class TestConfirmLine:
    def test_fees_transfer_and_the_line_reconciled(self, two, transit, treasurer):
        settlement = received()
        line = bank_line(treasurer)
        settlements.confirm_line(line, settlement.pk, by=treasurer)
        settlement.refresh_from_db()
        assert settlement.status == Status.RECONCILED
        fees = sorted(m.amount_cents for m in Movement.objects.filter(kind=K.FEE))
        assert fees == [33, 87]
        out, entry = Movement.objects.filter(kind=K.TRANSFER).order_by("pk")
        assert (out.account, out.amount_cents, entry.account.kind) == (transit, NET, "bank")
        assert bank_balance() == NET
        found = Reconciliation.objects.get()
        assert (found.statement_line, found.settlement, found.confirmed_by) == (
            line,
            settlement,
            treasurer,
        )
        assert set(found.matched_charges.all()) == {two[0].charge, two[1].charge}
        assert proposal(line) == (State.RECONCILED, "", settlement)
        entry = AuditEntry.objects.get(action=settlements.CONFIRMED)
        assert (entry.actor_account, entry.details["line"]) == (treasurer, line.pk)

    def test_another_settlement_than_the_proposed_one_is_rejected(self, two, treasurer):
        settlement = received()
        line = bank_line(treasurer)
        with pytest.raises(settlements.SettlementRejected):
            settlements.confirm_line(line, settlement.pk + 1, by=treasurer)
        with pytest.raises(reconciliation.ReconciliationRejected):  # la de transferències
            reconciliation.confirm(line, by=treasurer)
        assert not Movement.objects.filter(kind__in=[K.FEE, K.TRANSFER]).exists()
        assert not Reconciliation.objects.exists()

    def test_p_366_without_its_line_it_waits_and_the_screen_says_where(self, two, treasurer):
        """Sense la línia del banc no es confirma enlloc: el net es queda al trànsit, i
        «Liquidacions» diu què s'espera i on es confirma, sense cap botó ni formulari."""
        settlement = received()
        with pytest.raises(TypeError):
            settlements.confirm(settlement, by=treasurer)
        client = client_for(treasurer)
        page = reverse("administration:treasury_settlements")
        html = main_of(client.get(page).content.decode())
        assert "Espera la línia del banc" in html and "compte de trànsit" in html
        assert reverse("administration:treasury_reconciliation") in html
        assert "<form" not in html and "Revisa i confirma" not in html
        assert client.post(f"{page}{settlement.pk}/confirma/").status_code == 404
        assert not Movement.objects.filter(kind__in=[K.FEE, K.TRANSFER]).exists()
        # Una línia tardana, fora de la finestra, no es proposa però es casa a mà (P-395).
        settlement.settled_on = date(2026, 10, 1)
        settlement.save(update_fields=["settled_on"])
        line = bank_line(treasurer)
        assert proposal(line) == (State.PENDING, "", None)
        settlements.confirm_line(line, settlement.pk, by=treasurer)
        assert "Espera la línia del banc" not in main_of(client.get(page).content.decode())

    def test_only_with_t4(self, two, treasurer, make_admin):
        settlement = received()
        line = bank_line(treasurer)
        for role in ("board", "secretary"):  # l'administrador té T4 (RN-RP-23)
            with pytest.raises(Http404):
                settlements.confirm_line(line, settlement.pk, by=make_admin(role))
        assert proposal(line)[0] == State.PROPOSED


class TestChoose:
    """T-M04-13c: en una línia ambigua, el tresorer tria entre les candidates."""

    def test_an_ambiguous_line_takes_one_of_its_candidates(self, two, person, treasurer):
        received()
        other = another_with_the_same_net(person)
        line = bank_line(treasurer)
        late = received(external_id="LIQ-003", settled_on=date(2026, 10, 1))  # fora de la finestra
        with pytest.raises(settlements.SettlementRejected):
            settlements.confirm_line(line, late.pk, by=treasurer)
        settlements.confirm_line(line, other.pk, by=treasurer)
        assert Reconciliation.objects.get().settlement == other
        assert ProviderSettlement.objects.get(external_id="LIQ-001").status == Status.RECEIVED

    def test_the_screen_lists_them_reviews_one_and_confirms_it(self, two, person, treasurer):
        received()
        other = another_with_the_same_net(person)
        line = bank_line(treasurer)
        client = client_for(treasurer)
        page = reverse("administration:treasury_reconciliation")
        assert "Revisa i tria" in main_of(client.get(page).content.decode())
        url = reverse("administration:treasury_confirm_settlement_line", args=[line.pk])
        html = main_of(client.get(url).content.decode())
        assert 'type="radio"' in html and "LIQ-001" in html and "LIQ-002" in html
        html = main_of(client.get(url, {"liquidacio": other.pk}).content.decode())
        assert f'name="liquidacio" value="{other.pk}"' in html and "REF-C" in html
        response = client.post(url, {"liquidacio": other.pk}, follow=True)
        assert "Liquidació conciliada" in response.content.decode()
        assert Reconciliation.objects.get().settlement == other


class TestUndo:
    def test_the_transfer_is_reversed_the_fees_stay_and_the_pair_is_not_proposed_again(
        self, two, transit, treasurer
    ):
        settlement = received()
        line = bank_line(treasurer)
        settlements.confirm_line(line, settlement.pk, by=treasurer)
        done = reconciliation.undo(Reconciliation.objects.get(), reason=REASON, by=treasurer)
        assert (done.reason, done.undone_by) == (REASON, treasurer)
        legs = Movement.objects.filter(kind=K.TRANSFER)
        assert all(leg.is_reversed for leg in legs)
        assert {r.reason for r in Movement.objects.filter(kind=K.REVERSAL)} == {REASON}
        assert bank_balance() == 0
        assert Movement.objects.filter(kind=K.FEE).count() == 2  # P-365
        settlement.refresh_from_db()
        assert settlement.status == Status.RECEIVED
        # P-113 (131): «a revisar», sense proposta; i, si se n'exclou i es desfà l'exclusió, la
        # mateixa parella (línia, liquidació) tampoc no es torna a proposar (revisió 8).
        assert proposal(line) == (State.PENDING, reconciliation.Reason.UNDONE, None)
        reconciliation.exclude(line, reason=REASON, by=treasurer)
        reconciliation.undo_exclusion(line, reason=REASON, by=treasurer)
        assert proposal(line) == (State.PENDING, "", None)
        assert AuditEntry.objects.get(action=reconciliation.UNDONE).reason == REASON
        # Una altra línia sí, i es confirma sense repetir les comissions.
        (other,) = lines(treasurer, (NET, "ABONAMENT BO"))
        settlements.confirm_line(other, settlement.pk, by=treasurer)
        assert Movement.objects.filter(kind=K.FEE).count() == 2
        assert bank_balance() == NET
        with pytest.raises(reconciliation.ReconciliationRejected):  # la primera, ja desfeta
            reconciliation.undo(done.reconciliation, reason=REASON, by=treasurer)
        assert ReconciliationUndo.objects.count() == 1


@pytest.fixture
def remittance_done(two, treasurer):
    """Una liquidació d'origen «remesa» conciliada amb la seva línia, com fa el 05b."""
    payload = replace(data(), settled_on=date(2026, 11, 1))
    settlement = settlements.record_settlement(
        settings.PAYMENTS_PROVIDER, payload, by=SYSTEM, source="remittance"
    )
    line = bank_line(treasurer)
    settlements.confirm(settlement, by=treasurer, statement_line=line)
    return Reconciliation.objects.get()


class TestRemittance:
    def test_review_6_7_it_is_not_reversed_nor_undone(self, remittance_done, treasurer):
        for leg in Movement.objects.filter(kind=K.TRANSFER):
            with pytest.raises(services.NotReversible):
                services.reverse(leg, reason=REASON, by=treasurer, origin=services.RECONCILIATION)
        assert not Movement.objects.filter(kind=K.REVERSAL).exists()
        # Revisió 7: no es desfà i no té «Desfés».
        with pytest.raises(reconciliation.ReconciliationRejected, match="remesa"):
            reconciliation.undo(remittance_done, reason=REASON, by=treasurer)
        page = reverse("administration:treasury_reconciliation")
        html = main_of(client_for(treasurer).get(page).content.decode())
        assert "Conciliada" in html and "Desfés" not in html


class TestScreens:
    def url(self, line):
        return reverse("administration:treasury_confirm_settlement_line", args=[line.pk])

    def test_review_then_confirm_then_undo(self, two, treasurer):
        settlement = received()
        line = bank_line(treasurer, concept="ABONAMENT M INVENTADA")
        client = client_for(treasurer)
        page = reverse("administration:treasury_reconciliation")
        html = main_of(client.get(page).content.decode())
        assert "LIQ-001" in html and "Revisa i confirma" in html
        html = main_of(client.get(self.url(line)).content.decode())
        # P-M04-F, pas 3: brut, comissions amb el repartiment i net; dels cobraments, cap nom.
        assert "125,00" in html and "0,87" in html and "0,33" in html and "123,80" in html
        assert "REF-A" in html and "Coll" not in html
        response = client.post(self.url(line), {"liquidacio": settlement.pk}, follow=True)
        assert "Liquidació conciliada" in response.content.decode()
        assert proposal(line)[0] == State.RECONCILED
        response = client.get(self.url(line), follow=True)  # ja no té cap liquidació proposada
        assert "no té cap liquidació proposada" in response.content.decode()
        done = Reconciliation.objects.get()
        undo = reverse("administration:treasury_undo_reconciliation", args=[done.pk])
        response = client.post(undo, {"motiu": REASON}, follow=True)
        assert "la liquidació torna a «rebuda»" in response.content.decode()

    def test_without_t4_not_found_and_csrf(self, two, treasurer, make_admin):
        settlement = received()
        line = bank_line(treasurer)
        for role in (Role.Code.BOARD, Role.Code.SECRETARY):  # l'administrador té T4 (RN-RP-23)
            client = client_for(make_admin(role))
            assert client.get(self.url(line)).status_code == 404
            assert client.post(self.url(line), {"liquidacio": settlement.pk}).status_code == 404
        client = client_for(treasurer)
        client.handler.enforce_csrf_checks = True
        assert client.post(self.url(line), {"liquidacio": settlement.pk}).status_code == 403
        assert not Reconciliation.objects.exists()
