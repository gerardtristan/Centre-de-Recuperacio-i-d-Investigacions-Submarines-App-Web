"""P2 del carril B de l'auditoria de disseny (T-DX-220): a la fitxa del projecte, l'estat és una
insígnia com a la resta de pantalles d'activitats, i no text pla. Només dades inventades."""

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.activities.models import EnvironmentalProject
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

from .test_admin_environment import text
from .test_environment import manager, project  # noqa: F401 (fixtures)

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    ("status", "badge"),
    [
        ("active", '<span class="estat estat-ok"><span aria-hidden="true">✓</span> Actiu</span>'),
        (
            "finished",
            '<span class="estat estat-neutre"><span aria-hidden="true">■</span> Acabat</span>',
        ),
    ],
)
def test_the_status_is_a_badge(login_as, manager, project, status, badge):  # noqa: F811
    EnvironmentalProject.objects.filter(pk=project.pk).update(status=status)
    client = login_as(manager, AREA_ADMIN)
    page = text(client.get(reverse("administration:environmental_project", args=[project.pk])))
    assert f"<dd>{badge}</dd>" in page
