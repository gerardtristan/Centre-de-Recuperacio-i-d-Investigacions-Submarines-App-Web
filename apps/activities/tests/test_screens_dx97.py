"""T-DX-97 (revisió de DISSENY de la #513 i la #518): l'avaluació de la pràctica té el seu botó
principal (D19). La sol·licitud d'homologació porta l'avantítol en text amb «Tornar a les
homologacions» a sota; la fitxa (ENC-135), l'avantítol amb l'enllaç al seu llistat. Només dades
inventades."""

# ruff: noqa: F811 (fixtures importades com a paràmetres)
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities.models import CertificationFiling
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)

from .test_admin_filings import REQUEST, client_of, detail, requested  # noqa: F401 (fixture)
from .test_assessment_views import practice, sheet_url  # noqa: F401 (fixture)
from .test_attendance import manager  # noqa: F401 (fixture)
from .test_attendance_views import today_course  # noqa: F401 (fixture)
from .test_filings import levels, secretary  # noqa: F401 (fixture)


def test_the_assessment_has_its_primary_button(login_as, practice):
    client = login_as(practice.own, AREA_ADMIN)
    page = main_of(client.get(sheet_url(practice, practice.first)).content.decode())
    assert '<button class="boto boto-principal" type="submit">Desa l\'avaluació</button>' in page


def test_the_filing_pages_have_a_way_back(client_of, secretary, requested):
    client = client_of(secretary)
    filings_list = reverse("administration:filings")
    # ENC-135: a la fitxa, el camí de tornada és l'enllaç de l'avantítol, al llistat del seu tipus
    for kind, url, name in (
        (requested.kind, filings_list, "Homologacions"),
        ("course", reverse("administration:course_filings"), "Titulacions per tramitar"),
    ):
        CertificationFiling.objects.filter(pk=requested.pk).update(kind=kind)
        page = main_of(client.get(detail(requested)).content.decode())
        assert f'<p class="etiqueta-seccio"><a href="{url}">{name}</a></p>' in page, kind
    page = main_of(client.get(REQUEST).content.decode())
    assert '<p class="etiqueta-seccio">Activitats</p>' in page
    assert f'<a href="{filings_list}">Tornar a les homologacions</a>' in page
