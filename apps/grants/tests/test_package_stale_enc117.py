"""ENC-117: un paquet ja generat no s'envia si una de les seves despeses ja no hi pot anar, o si hi
aniria amb uns altres documents o dades (MAN-68; RN-M09A-10 i 11), i un ingrés d'ajut anul·lat es
veu com a anul·lat (MAN-71). Decisió 133. Només dades i fitxers inventats."""

from datetime import date

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.accounts.security import AREA_ADMIN
from apps.core.models import Department
from apps.core.tests.conftest import main_of
from apps.expenses import documents
from apps.expenses import services as expenses
from apps.expenses.models import Supplier
from apps.grants import justification as j
from apps.grants import package as p
from apps.grants.models import GrantCall, GrantExpenseLink, PackageSubmission
from apps.grants.tests.test_package_10a import (  # noqa: F401 (fixture)
    INVOICE,
    PROOF,
    granted,
    linked,
    pdf,
    unzip,
)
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


def refused(application, package, by, why):
    with pytest.raises(p.PackageOutdated, match=why):
        p.submit_package_version(application, package, sent_on=SENT, by=by)
    assert not PackageSubmission.objects.exists()


def accepts_masked(application, item, by, value):
    GrantCall.objects.filter(pk=application.call_id).update(accepts_masked_proofs=value)


def replace_illegible(application, item, by):
    documents.mark_illegible(item, PROOF, reason="Borrós", by=by)
    documents.attach(item, PROOF, pdf("comprovant bo"), by=by)
    documents.attach_masked_copy(item, PROOF, pdf("tapada bona"), by=by)


OTHER_DOCUMENTS = {  # abans de generar el paquet, després, i el que ha de portar el nou
    "now_masked": (
        lambda *args: accepts_masked(*args, "no"),
        lambda *args: accepts_masked(*args, "yes"),
        b"tapada payment_proof",
    ),
    "now_originals": (
        lambda *args: None,
        lambda *args: accepts_masked(*args, "no"),
        b"%payment_proof",
    ),
    "replaced": (lambda *args: None, replace_illegible, b"tapada bona"),
}


@pytest.mark.parametrize("case", OTHER_DOCUMENTS)
def test_a_package_with_other_documents_than_the_current_ones_is_not_sent(granted, treasurer, case):  # noqa: F811
    before, after, expected = OTHER_DOCUMENTS[case]
    item = linked(granted, treasurer, 50000, "F-1")
    before(granted, item, treasurer)
    package = p.build_package(granted, treasurer)
    after(granted, item, treasurer)
    refused(granted, package, treasurer, f"núm. {item.pk} .un document ha canviat")
    again = p.build_package(granted, treasurer)
    assert expected in unzip(again, treasurer)[f"despesa-{item.pk}/comprovant.pdf"]
    p.submit_package_version(granted, again, sent_on=SENT, by=treasurer)


def test_the_original_is_not_sent_once_the_masked_copy_is_there(granted, treasurer):  # noqa: F811
    """El cas greu: el paquet porta l'original, amb l'IBAN, i ara n'hi ha la còpia tapada."""
    item = linked(granted, treasurer, 50000, "F-1", masked=False)
    for document in (INVOICE, PROOF):
        documents.set_masking_not_needed(item, document, by=treasurer)
    package = p.build_package(granted, treasurer)
    documents.set_masking_not_needed(item, PROOF, value=False, by=treasurer)
    documents.attach_masked_copy(item, PROOF, pdf("tapada"), by=treasurer)
    refused(granted, package, treasurer, "un document ha canviat")
    again = unzip(p.build_package(granted, treasurer), treasurer)
    assert b"tapada" in again[f"despesa-{item.pk}/comprovant.pdf"]


@pytest.mark.parametrize("change", ["number", "supplier"])
def test_a_package_with_an_old_listing_is_not_sent(granted, treasurer, change):  # noqa: F811
    item = linked(granted, treasurer, 50000, "F-1")
    package = p.build_package(granted, treasurer)
    if change == "number":
        expenses.update_expense(item, by=treasurer, invoice_number="F-999")
    else:
        Supplier.objects.filter(pk=item.supplier_id).update(name="Nàutica Corregida SL")
    refused(granted, package, treasurer, "les dades de la factura han canviat")
    assert "Inventada" not in str(package.items)  # cap nom fora del ZIP (RN-M09-31)


def test_a_package_from_before_this_check_asks_for_a_new_one(granted, treasurer):  # noqa: F811
    linked(granted, treasurer, 50000, "F-1")
    package = p.build_package(granted, treasurer)
    package.items = [
        {key: item[key] for key in ("expense", "amount_cents", "sha256")} for item in package.items
    ]
    refused(granted, package, treasurer, "Genera'n un de nou")


def test_the_expenses_are_locked_in_order_while_it_is_sent(granted, treasurer):  # noqa: F811
    """Una anul·lació alhora s'espera: la despesa no canvia entre la comprovació i l'enviament."""
    linked(granted, treasurer, 50000, "F-1")
    linked(granted, treasurer, 24000, "F-2")
    package = p.build_package(granted, treasurer)
    with CaptureQueriesContext(connection) as queries:
        p.submit_package_version(granted, package, sent_on=SENT, by=treasurer)
    locks = [q["sql"] for q in queries if "FOR UPDATE" in q["sql"]]
    assert ['FROM "grants_' in sql for sql in locks[:2]] == [True, False]
    assert 'FROM "expenses_expense"' in locks[1] and 'ORDER BY "expenses_expense"."id"' in locks[1]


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
