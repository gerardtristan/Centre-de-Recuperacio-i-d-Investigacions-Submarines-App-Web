"""Les dades de demostració es poden carregar passant per la mitjanit."""

import datetime
from types import SimpleNamespace

import pytest
from django.utils import timezone

from apps.core import consents, demo_year
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members import demo_data
from apps.members.join import OPTIONAL_TEXT_CONTENT
from apps.members.models import Member
from conftest import PASSWORD

pytestmark = pytest.mark.django_db


@pytest.fixture(params=["avui", "cap d'any"])
def rellotge(request):
    if request.param == "avui":
        yield
        return
    with demo_year.simulated_clock(timezone.make_aware(datetime.datetime(2027, 1, 1, 0, 5))):
        yield


@pytest.mark.usefixtures("rellotge")
def test_the_day_can_change_while_the_demo_data_is_created(make_admin, monkeypatch):  # noqa: F811
    admin = make_admin("administrator")
    for kind in ("privacy", "membership_terms", "guardian_authorization", *OPTIONAL_TEXT_CONTENT):
        consents.publish_text(kind, "Text de prova.", by=admin)
    today = timezone.localdate()
    clock = iter([today - datetime.timedelta(days=1)])  # el primer cop, encara és ahir
    monkeypatch.setattr(
        demo_data, "timezone", SimpleNamespace(localdate=lambda: next(clock, today))
    )
    demo_data.create(
        secretary=make_admin("secretary"),
        treasurer=make_admin("treasurer"),
        admin=admin,
        password=PASSWORD,
    )
    left = Member.objects.get(person__contact_email="de.baixa@example.org")
    assert (left.status, left.joined_on) == (Member.Status.LEFT, today)
