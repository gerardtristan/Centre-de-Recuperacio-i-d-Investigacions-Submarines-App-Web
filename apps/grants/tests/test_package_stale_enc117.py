"""ENC-117: un paquet ja generat no s'envia si una de les seves despeses ja no hi pot anar (MAN-68;
RN-M09A-10 i 11), i un ingrés d'ajut anul·lat es veu com a anul·lat (MAN-71). Decisió 133. Només
dades i fitxers inventats."""

from datetime import date

import pytest
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.core.models import Department
from apps.core.tests.conftest import main_of
from apps.expenses import documents
from apps.expenses import services as expenses
from apps.grants import justification as j
from apps.grants import package as p
from apps.grants.models import GrantExpenseLink, PackageSubmission
from apps.grants.tests.test_package_10a import PROOF, granted, linked  # noqa: F401 (fixture)
from apps.grants.tests.test_requirements import record
from apps.grants.tests.test_resolution import submitted  # noqa: F401 (fixture)
from apps.grants.tests.test_second_department_enc107 import diving, receive  # noqa: F401 (fixture)
from apps.treasury import services as treasury

pytestmark = pytest.mark.django_db
SENT = date(2027, 9, 1)


def unlink(expense, by, requirement=None):
    link = GrantExpenseLink.objects.get(expense=expense, removed_at__isnull=True)
    j.unlink_expense(link, by=by, requirement=requirement)


def relink(application, expense, by):
    unlink(expense, by)
    j.link_expense(application, expense, 20000, by=by)


CHANGES = {
    "annulled": (
        lambda app, item, by: expenses.annul(item, reason="Duplicada", by=by),
        "Anul·lada",
    ),
    "illegible": (
        lambda app, item, by: documents.mark_illegible(item, PROOF, reason="Borrós", by=by),
        "il·legible",
    ),
    "unlinked": (lambda app, item, by: unlink(item, by), "ja no és lligada a l'ajut"),
    "amount": (relink, "l'import imputat ha canviat"),
}


@pytest.mark.parametrize("change", CHANGES)
def test_a_package_with_an_expense_that_no_longer_fits_is_not_sent(granted, treasurer, change):  # noqa: F811
    first = linked(granted, treasurer, 50000, "F-1")
    second = linked(granted, treasurer, 24000, "F-2")
    package = p.build_package(granted, treasurer)
    act, why = CHANGES[change]
    act(granted, second, treasurer)
    with pytest.raises(p.PackageOutdated) as error:
        p.submit_package_version(granted, package, sent_on=SENT, by=treasurer)
    text = error.value.messages[0]
    assert "Genera'n un de nou" in text and why in text
    assert f"núm. {second.pk}" in text and f"núm. {first.pk}" not in text
    granted.refresh_from_db()
    assert granted.status == "granted" and not PackageSubmission.objects.exists()

    again = p.build_package(granted, treasurer)
    p.submit_package_version(granted, again, sent_on=SENT, by=treasurer)
    granted.refresh_from_db()
    assert granted.submitted_package == again


def test_the_annulled_income_of_the_department_stops_it(granted, treasurer, diving):  # noqa: F811
    received = receive(granted, treasurer, diving)
    item = linked(granted, treasurer, 24000, "F-2", department=diving)
    package = p.build_package(granted, treasurer)
    treasury.reverse(received.movement, reason="Import equivocat (inventat).", by=treasurer)
    with pytest.raises(p.PackageOutdated, match=f"núm. {item.pk} .*cap ingrés d'aquest ajut"):
        p.submit_package_version(granted, package, sent_on=SENT, by=treasurer)
    receive(granted, treasurer, diving)  # registrat bé, el mateix paquet torna a valer
    p.submit_package_version(granted, package, sent_on=SENT, by=treasurer)


def test_a_new_expense_does_not_stop_it(granted, treasurer):  # noqa: F811
    linked(granted, treasurer, 50000, "F-1")
    package = p.build_package(granted, treasurer)
    linked(granted, treasurer, 24000, "F-2")
    p.submit_package_version(granted, package, sent_on=SENT, by=treasurer)
    granted.refresh_from_db()
    assert granted.submitted_package == package


def test_a_new_version_is_checked_and_the_sent_one_never_changes(granted, treasurer):  # noqa: F811
    linked(granted, treasurer, 50000, "F-1")
    second = linked(granted, treasurer, 24000, "F-2")
    sent = p.build_package(granted, treasurer)
    p.submit_package_version(granted, sent, sent_on=SENT, by=treasurer)
    granted.refresh_from_db()
    requirement = record(granted, treasurer)
    new = p.build_package(granted, treasurer, requirement=requirement)
    unlink(second, treasurer, requirement)
    with pytest.raises(p.PackageOutdated):
        p.submit_package_version(
            granted, new, sent_on=date(2027, 10, 10), by=treasurer, requirement=requirement
        )
    requirement.refresh_from_db()
    sent.refresh_from_db()
    assert requirement.answered_on is None and sent.totals["included"] == 2
    assert granted.submissions.get().package == sent


def test_the_screen_says_what_has_changed(granted, treasurer, login_as):  # noqa: F811
    item = linked(granted, treasurer, 50000, "F-1")
    package = p.build_package(granted, treasurer)
    expenses.annul(item, reason="Duplicada", by=treasurer)
    client = login_as(treasurer, AREA_ADMIN)
    url = reverse("administration:grant_justification", args=[granted.pk])
    data = {"action": "send", "paquet": package.pk, "enviat": "2027-09-01"}
    html = main_of(client.post(url, data, follow=True).content.decode())
    assert f"Despesa núm. {item.pk} (Anul·lada)" in html
    assert not PackageSubmission.objects.exists()


def test_an_annulled_income_is_marked_and_the_others_are_not(
    granted,  # noqa: F811
    treasurer,
    login_as,
):
    general = Department.objects.get(name="General")
    wrong = receive(granted, treasurer, general)
    client = login_as(treasurer, AREA_ADMIN)
    url = reverse("administration:grant_application", args=[granted.pk])
    assert "Anul·lat" not in main_of(client.get(url).content.decode())
    treasury.reverse(wrong.movement, reason="Import equivocat (inventat).", by=treasurer)
    receive(granted, treasurer, general)
    assert main_of(client.get(url).content.decode()).count("Anul·lat") == 1
