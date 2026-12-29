"""ENC-150 (decisió 134): la pestanya «Material» d'una activitat. Només dades inventades."""

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.core.models import Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)

from .test_assignments import keeper, manager, outing  # noqa: F401 (fixtures)

pytestmark = pytest.mark.django_db
R = Role.Code


def page(activity):
    return reverse("administration:equipment_activity_assignments", args=[activity.pk])


def test_the_tab_only_shows_to_who_can_open_it(login_as, make_admin, manager, keeper):  # noqa: F811
    activity = outing(manager)
    detail = reverse("administration:activity_detail", args=[activity.pk])
    link = f'href="{page(activity)}"'
    html = main_of(login_as(manager, AREA_ADMIN).get(detail).content.decode())  # AC7 i MT7
    assert f"{link}>Material</a>" in html and 'aria-current="page">Resum</a>' in html
    html = main_of(login_as(manager, AREA_ADMIN).get(page(activity)).content.decode())
    assert f'{link} aria-current="page">Material</a>' in html and f'href="{detail}">Resum' in html
    without = make_admin(R.COURSES_MANAGER, without=("equipment.participants.view",))
    assert link not in main_of(login_as(without, AREA_ADMIN).get(detail).content.decode())
