"""ENC-037 (MAN-49): un paquet de justificació sense cap despesa. El pla no ho prohibeix: la
pantalla avisa abans de generar-lo i abans d'enviar-lo, el servidor demana confirmar-ho a posta i
queda al registre. Només dades i fitxers inventats."""

import pytest
from django.urls import reverse

from apps.core.models import AuditEntry
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.grants import package as p
from apps.grants.models import GrantExpenseLink
from apps.grants.services import GrantError
from apps.grants.tests.test_package_10a import PROOF, granted, linked  # noqa: F401 (fixture)
from apps.grants.tests.test_requirements import record
from apps.grants.tests.test_resolution import submitted  # noqa: F401 (fixture)
from apps.members.tests.test_roster import admin_client

pytestmark = pytest.mark.django_db
CONFIRMED = "Sense cap despesa, confirmat"


@pytest.fixture
def client(treasurer):
    return admin_client(treasurer)


def page(client, application, **data):
    url = reverse("administration:grant_justification", args=[application.pk])
    response = client.post(url, data, follow=True) if data else client.get(url)
    return main_of(response.content.decode())


def reasons(action):
    return list(AuditEntry.objects.filter(action=action).values_list("reason", flat=True))


def test_generating_an_empty_package_needs_the_confirmation(granted, client):  # noqa: F811
    assert "no tindria cap despesa" in page(client, granted)
    html = page(client, granted, action="build")
    assert "no porta cap despesa: confirma" in html and not granted.packages.exists()
    page(client, granted, action="build", sense_despeses="1")
    assert granted.packages.get().totals["included"] == 0
    assert reasons(p.PACKAGE_BUILT) == [CONFIRMED]


def test_expenses_that_would_all_stay_out_are_an_empty_package_too(granted, treasurer, client):  # noqa: F811
    linked(granted, treasurer, 6500, "F-3", docs=(PROOF,))  # sense factura
    assert "no tindria cap despesa" in page(client, granted)
    page(client, granted, action="build")
    assert not granted.packages.exists()


def test_sending_an_empty_package_needs_its_own_confirmation(granted, client):  # noqa: F811
    page(client, granted, action="build", sense_despeses="1")
    package = granted.packages.get()
    send = {"action": "send", "paquet": package.pk, "enviat": "2027-09-01"}
    html = page(client, granted, **send)
    granted.refresh_from_db()
    assert granted.status == "granted" and not granted.submissions.exists()
    assert "no porta cap despesa: confirma" in html
    page(client, granted, **send, sense_despeses="1")
    granted.refresh_from_db()
    assert granted.status == "justified"
    assert reasons(p.PACKAGE_SENT) == [CONFIRMED]


def test_the_service_refuses_it_too(granted, treasurer):  # noqa: F811
    with pytest.raises(GrantError):
        p.build_package(granted, treasurer)


def test_a_new_version_left_without_expenses_needs_it_as_well(granted, treasurer, client):  # noqa: F811
    linked(granted, treasurer, 50000, "F-1")
    page(client, granted, action="build")
    page(client, granted, action="send", paquet=granted.packages.get().pk, enviat="2027-09-01")
    requirement = record(granted, treasurer)
    GrantExpenseLink.objects.update(removed_at="2027-09-02T10:00Z", removed_by=treasurer)
    page(client, granted, action="build", requeriment=requirement.pk)
    assert granted.packages.count() == 1


def test_with_an_expense_nothing_changes(granted, treasurer, client):  # noqa: F811
    linked(granted, treasurer, 50000, "F-1")
    assert "sense_despeses" not in page(client, granted)
    html = page(client, granted, action="build")
    assert "Paquet generat." in html and "sense_despeses" not in html
    assert reasons(p.PACKAGE_BUILT) == [""]
