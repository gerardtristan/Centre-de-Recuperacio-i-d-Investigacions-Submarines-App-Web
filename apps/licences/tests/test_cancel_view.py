"""ENC-007: «Cancel·la la llicència» amb motiu, des del llistat (T-M06-12; RN-M06-09; LC6). Una de
vigent no es cancel·la; el càrrec pendent queda anul·lat; si ja s'havia pagat, queda la proposta
de devolució per al tresorer. Sense LC6, «no trobat». Només dades inventades."""

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.core.models import AuditEntry, Charge, Role, RolePermission
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.licences import services
from apps.licences.models import Licence, LicenceRefundProposal
from apps.licences.tests.test_cancel import paid, requested  # noqa: F401 (fixtures)
from apps.licences.tests.test_request import options, priced, soci  # noqa: F401 (fixtures)

R = Role.Code
LIST = reverse("administration:licences")
REASON = {"motiu": "Ha demanat la baixa (motiu inventat)"}


def url(licence):
    return reverse("administration:licences_cancel", args=[licence.pk])


@pytest.fixture
def as_role(login_as, make_admin):  # noqa: F811
    return lambda role: login_as(make_admin(role), AREA_ADMIN)


def test_the_list_offers_cancel_only_for_requested_paid_or_filed(as_role, make_licence):
    requested_one = make_licence(status="requested")
    html = main_of(as_role(R.SECRETARY).get(LIST).content.decode())
    assert url(requested_one) in html
    requested_one.status = "active"
    requested_one.federation_number = "INV-1"
    requested_one.save()
    html = main_of(as_role(R.SECRETARY).get(LIST).content.decode())
    assert url(requested_one) not in html


def test_a_pending_charge_is_voided_and_the_reason_is_logged(as_role, requested):  # noqa: F811
    client = as_role(R.SECRETARY)
    page = main_of(client.get(url(requested)).content.decode())
    assert "Sí, cancel·la la llicència" in page and "anul·la" in page
    response = client.post(url(requested), REASON)
    assert response.status_code == 302 and response.url == LIST
    requested.refresh_from_db()
    assert requested.status == Licence.Status.CANCELLED
    assert requested.cancellation_reason == REASON["motiu"]
    assert requested.charge.status == Charge.Status.CANCELLED
    entry = AuditEntry.objects.get(action=services.ACTION_CANCELLED)
    assert (entry.old_value, entry.reason) == ("requested", REASON["motiu"])


def test_a_paid_one_leaves_a_refund_proposal(as_role, paid):  # noqa: F811
    client = as_role(R.SECRETARY)
    assert "proposta de devolució" in main_of(client.get(url(paid)).content.decode())
    client.post(url(paid), REASON)
    proposal = LicenceRefundProposal.objects.get(licence=paid)
    assert (proposal.amount_cents, proposal.status) == (paid.charge.amount_cents, "proposed")


def test_without_a_reason_nothing_changes(as_role, requested):  # noqa: F811
    response = as_role(R.SECRETARY).post(url(requested), {"motiu": "   "})
    assert response.status_code == 200 and "Aquest camp és obligatori" in response.content.decode()
    requested.refresh_from_db()
    assert requested.status == Licence.Status.REQUESTED


def test_rn_m06_09_an_active_one_is_not_cancelled(as_role, make_licence):
    active = make_licence(status="active", federation_number="INV-2")
    client = as_role(R.SECRETARY)
    assert "Sí, cancel·la la llicència" not in main_of(client.get(url(active)).content.decode())
    response = client.post(url(active), REASON)
    assert "no es pot cancel·lar" in response.content.decode()
    active.refresh_from_db()
    assert active.status == Licence.Status.ACTIVE


def test_without_lc6_not_found(as_role, requested):  # noqa: F811
    RolePermission.objects.filter(role__code=R.SECRETARY,
                                  permission_code=services.CANCEL_PERMISSION).delete()  # fmt: skip
    client = as_role(R.SECRETARY)
    assert client.get(url(requested)).status_code == 404
    assert client.post(url(requested), REASON).status_code == 404
    assert url(requested) not in main_of(client.get(LIST).content.decode())
    requested.refresh_from_db()
    assert requested.status == Licence.Status.REQUESTED


@pytest.mark.parametrize("role", [R.INSTRUCTOR, R.TREASURER])
def test_other_roles_not_found(as_role, role, requested):  # noqa: F811
    assert as_role(role).post(url(requested), REASON).status_code == 404
