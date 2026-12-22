"""T-DX-100: l'entrada del menú i la pàgina de la confirmació en bloc del 01 (T-M01-36) es diuen
«Llicències per confirmar (fitxa)» (abans «Llicències de la fitxa per confirmar»; T-DX-327),
perquè no es confonguin amb «Llicències per confirmar» del 06 (licences_unconfirmed). Des de
l'ENC-028, la del 01 només és per a qui no té la del 06 (LC5), on surten totes. Només dades
inventades."""

from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.core.models import Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.members.tests.test_roster import remove_permission

NAME = "Llicències per confirmar (fitxa)"


def test_the_01_screen_has_its_own_name(login_as, make_admin):  # noqa: F811
    remove_permission(Role.Code.SECRETARY, "licences.file")
    client = login_as(make_admin(Role.Code.SECRETARY), AREA_ADMIN)
    home = client.get(reverse("administration:home")).content.decode()
    assert "Llicències pendents de confirmar" not in home
    page = client.get(reverse("administration:licence_bulk_confirm")).content.decode()
    # T-DX-331: al menú és la pestanya «Registres de la fitxa»; el nom llarg és el de la pàgina
    url = reverse("administration:licence_bulk_confirm")
    assert f'<a class="pestanya" href="{url}" aria-current="page">Registres de la fitxa</a>' in page
    assert f"<title>{NAME} · C.R.I.S.</title>" in page
    assert f"<h1>{NAME}</h1>" in main_of(page)
