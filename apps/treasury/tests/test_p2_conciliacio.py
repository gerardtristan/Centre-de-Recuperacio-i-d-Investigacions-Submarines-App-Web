"""P2 del carril B de l'auditoria de disseny (T-DX-220): a la conciliació, les fitxes dels
comptadors filtren, la liquidació surt amb el nom del proveïdor i no amb el codi, i sense permís
per confirmar una línia diu qui confirma; als moviments, el concepte sense codis
i «Anul·la el moviment»
a la columna «Acció». Només dades inventades."""

import pytest
from django.urls import reverse

from apps.core.models import Role
from apps.core.tests.conftest import main_of
from apps.treasury import settlements
from apps.treasury.models import Movement, ProviderSettlement
from apps.treasury.tests import test_settlement_reconciliation as sr
from apps.treasury.tests.test_reconciliation import lines
from apps.treasury.tests.test_reconciliation_views import proposed, quota  # noqa: F401
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
make_admin, person, transit, treasurer, two = (
    sr.make_admin,
    sr.person,
    sr.transit,
    sr.treasurer,
    sr.two,
)
PAGE = reverse("administration:treasury_reconciliation")
MOVEMENTS = reverse("administration:treasury_movements")
PERMISSION_LINE = "Amb el teu rol pots consultar les conciliacions"


@pytest.fixture
def two_states(treasurer, quota):  # noqa: F811
    proposed(treasurer, quota)  # «M INVENTADA», proposada
    lines(treasurer, (4200, "INGRES DESCONEGUT"))  # pendent


class TestCounterFilters:
    def test_each_tile_filters_and_the_counts_stay_whole(self, treasurer, two_states):
        client = client_for(treasurer)
        html = main_of(client.get(PAGE).content.decode())
        assert 'href="?estat=pending"' in html and 'href="?estat=proposed"' in html
        assert "M INVENTADA" in html and "INGRES DESCONEGUT" in html

        html = main_of(client.get(PAGE, {"estat": "pending"}).content.decode())
        assert "INGRES DESCONEGUT" in html and "M INVENTADA" not in html
        assert 'href="?estat=pending" aria-current="true"' in html
        assert "Mostra totes les línies" in html
        assert "<b>1</b> <span>proposada</span>" in html  # el comptador no es filtra

        html = main_of(client.get(PAGE, {"estat": "proposed"}).content.decode())
        assert "M INVENTADA" in html and "INGRES DESCONEGUT" not in html

    def test_an_unknown_status_lists_everything(self, treasurer, two_states):
        html = main_of(client_for(treasurer).get(PAGE, {"estat": "x' or 1=1"}).content.decode())
        assert "M INVENTADA" in html and "INGRES DESCONEGUT" in html
        assert "aria-current" not in html.split("deposito-comptadors")[1].split("</ul>")[0]

    def test_an_empty_filter_says_so(self, treasurer, two_states):
        html = main_of(client_for(treasurer).get(PAGE, {"estat": "excluded"}).content.decode())
        assert "Cap línia en aquest estat." in html


class TestPermissionLine:
    def test_only_without_the_confirm_permission(self, make_admin, treasurer, two_states):
        html = main_of(client_for(treasurer).get(PAGE).content.decode())
        assert PERMISSION_LINE not in html
        admin = make_admin(Role.Code.ADMINISTRATOR, without=["treasury.reconcile"])  # T1 sí, T4 no
        html = main_of(client_for(admin).get(PAGE).content.decode())
        assert PERMISSION_LINE in html and ">Confirma</button>" not in html


class TestProviderNames:
    def test_the_settlement_shows_the_provider_name_not_the_code(self, two, treasurer):
        sr.received()
        sr.bank_line(treasurer)
        html = main_of(client_for(treasurer).get(PAGE).content.decode())
        assert "Liquidació Proveïdor de proves · " in html and "LIQ-001" in html
        assert "fake ·" not in html

    def test_the_settlements_list_shows_the_name_and_keeps_the_id_as_code(self, two, treasurer):
        sr.received()
        html = main_of(
            client_for(treasurer)
            .get(reverse("administration:treasury_settlements"))
            .content.decode()
        )
        assert 'Proveïdor de proves · <span class="codi">LIQ-001</span>' in html
        assert "fake" not in html

    def test_the_sepa_remittance_code_has_a_name(self):
        assert ProviderSettlement(provider_code="sepa_remittance").provider_name == "Remeses SEPA"
        assert ProviderSettlement(provider_code="nou").provider_name == "nou"  # sense nom, el codi

    def test_the_transfer_concept_and_the_movements_screen_have_no_code(self, two, treasurer):
        settlement = sr.received()
        settlements.confirm_line(sr.bank_line(treasurer), settlement.pk, by=treasurer)
        concepts = set(Movement.objects.filter(kind=Movement.Kind.TRANSFER).values_list("concept"))
        assert concepts == {("Liquidació Proveïdor de proves LIQ-001",)}
        html = main_of(client_for(treasurer).get(MOVEMENTS).content.decode())
        # el nom del compte de trànsit és una dada (Estructura): no és d'aquesta prova
        assert "Liquidació Proveïdor de proves LIQ-001" in html and "Liquidació fake" not in html


class TestMovementsActionColumn:
    def test_reverse_goes_in_its_own_column(self, two, treasurer):
        settlement = sr.received()
        settlements.confirm_line(sr.bank_line(treasurer), settlement.pk, by=treasurer)
        html = main_of(client_for(treasurer).get(MOVEMENTS).content.decode())
        assert '<th scope="col">Acció</th>' in html
        assert '<td data-etiqueta="Acció"><a class="boto boto-text boto-petit"' in html
        assert "Vigent</span> <a" not in html  # ja no va dins de la cel·la «Estat»
