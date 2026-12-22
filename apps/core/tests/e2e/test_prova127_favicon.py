import pytest
from django.urls import reverse

pytestmark = pytest.mark.e2e


def test_quines_peticions_fa_el_navegador_tot_sol(page, live_server, transactional_db):
    page.goto(f"{live_server.url}{reverse('accounts:login')}")
    page.wait_for_timeout(4000)
