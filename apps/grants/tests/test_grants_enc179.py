"""ENC-179 (c), decisió 137: un paquet que ja no és vàlid no es descarrega (MAN-77), l'import d'una
despesa no baixa del que ja té imputat (MAN-82) i la resolució d'un ajut denegat o sense cap ingrés
també es destrueix passat el termini (MAN-84). Només dades i fitxers inventats."""

from datetime import date, datetime

import pytest
from django.core.files.storage import storages
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.core.charges import euros
from apps.core.models import AuditEntry, Department, PrivateFile
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.expenses import retention as expenses_retention
from apps.expenses import services as expenses
from apps.expenses.models import Expense
from apps.grants import justification as j
from apps.grants import package as p
from apps.grants import retention, services, tasks
from apps.grants.models import GrantApplication, GrantExpenseLink
from apps.grants.tests.test_justification import expense
from apps.grants.tests.test_package_10a import granted, linked  # noqa: F401 (fixture)
from apps.grants.tests.test_requirements import record
from apps.grants.tests.test_resolution import RESOLVED, submitted  # noqa: F401 (fixture)
from apps.grants.tests.test_second_department_enc107 import receive
from apps.grants.tests.test_supplier_retention import finish
from apps.members.tests.test_roster import admin_client
from apps.treasury import services as treasury

pytestmark = pytest.mark.django_db
SENT = date(2027, 9, 1)
S = GrantApplication.Status


# --- MAN-77 ----------------------------------------------------------------------------------


def screen(client, application):
    url = reverse("administration:grant_justification", args=[application.pk])
    return main_of(client.get(url).content.decode())


def download(client, package):
    url = reverse("administration:private_file", args=[package.file_id])
    return client.get(url).status_code


@pytest.mark.parametrize("role", ["treasurer", "board"])
def test_man77_an_outdated_package_is_not_offered_nor_served(granted, treasurer, make_admin, role):  # noqa: F811
    item = linked(granted, treasurer, 50000, "F-1")
    old = p.build_package(granted, treasurer)
    client = admin_client(treasurer if role == "treasurer" else make_admin(role))
    html = screen(client, granted)
    assert "Descarrega el ZIP" in html and "ja no és vàlid" not in html
    assert download(client, old) == 200

    expenses.annul(item, reason="Duplicada", by=treasurer)
    opened = AuditEntry.objects.filter(action="files.opened").count()
    html = screen(client, granted)
    assert "Aquest paquet ja no és vàlid" in html
    assert f"Despesa núm. {item.pk} (Anul·lada)" in html
    assert "Descarrega el ZIP" not in html and "marca l'ajut com a justificat" not in html
    assert download(client, old) == 404
    assert AuditEntry.objects.filter(action="files.opened").count() == opened

    linked(granted, treasurer, 24000, "F-2")
    new = p.build_package(granted, treasurer)
    assert screen(client, granted).count("Descarrega el ZIP") == 1
    assert (download(client, new), download(client, old)) == (200, 404)


def test_man77_a_sent_package_always_opens(granted, treasurer):  # noqa: F811
    item = linked(granted, treasurer, 50000, "F-1")
    sent = p.build_package(granted, treasurer)
    p.submit_package_version(granted, sent, sent_on=SENT, by=treasurer)
    granted.refresh_from_db()
    requirement = record(granted, treasurer)
    unsent = p.build_package(granted, treasurer, requirement=requirement)
    expenses.annul(item, reason="Duplicada", by=treasurer)
    client = admin_client(treasurer)
    html = screen(client, granted)
    assert html.count("Descarrega el ZIP") == 1 and html.count("ja no és vàlid") == 1
    assert (download(client, sent), download(client, unsent)) == (200, 404)


# --- MAN-82 ----------------------------------------------------------------------------------


def test_man82_the_amount_does_not_go_below_what_is_imputed(granted, treasurer, call, general):  # noqa: F811
    other = GrantApplication.objects.create(
        call=call, responsible=treasurer.person, department=general, created_by=treasurer,
        status="granted", submitted_on=date(2027, 2, 1), submission_ref="RE-2",
        amount_requested_cents=1,
    )  # fmt: skip
    item = expense(treasurer, amount=10000)
    j.link_expense(granted, item, 5000, by=treasurer)
    second = j.link_expense(other, item, 3000, by=treasurer)
    with pytest.raises(j.OverImputed) as error:
        expenses.update_expense(item, by=treasurer, amount_cents=7999)
    text = error.value.messages[0]
    assert euros(8000) in text
    for application, cents in ((granted, 5000), (other, 3000)):
        assert (
            f"«{call.name}» ({call.body}), sol·licitud núm. {application.pk}: {euros(cents)}"
            in text
        )
    item.refresh_from_db()
    assert item.amount_cents == 10000
    assert not AuditEntry.objects.filter(action=expenses.EXPENSE_CHANGED).exists()

    expenses.update_expense(item, by=treasurer, amount_cents=8000)  # just el que té imputat
    j.unlink_expense(second, by=treasurer)  # la baixa ja no compta
    expenses.update_expense(item, by=treasurer, amount_cents=5000)
    with pytest.raises(j.OverImputed):
        expenses.update_expense(item, by=treasurer, amount_cents=4999)


def test_man82_one_that_was_already_below_can_be_raised_or_corrected(granted, treasurer):  # noqa: F811
    """Una d'abans d'aquesta comprovació no queda encallada: només no pot baixar més."""
    item = expense(treasurer, amount=10000)
    j.link_expense(granted, item, 10000, by=treasurer)
    Expense.objects.filter(pk=item.pk).update(amount_cents=6000)
    expenses.update_expense(item, by=treasurer, description="Mostreig corregit", amount_cents=6000)
    expenses.update_expense(item, by=treasurer, amount_cents=7000)
    with pytest.raises(j.OverImputed):
        expenses.update_expense(item, by=treasurer, amount_cents=6500)


def test_man82_the_links_are_read_with_the_expense_locked(granted, treasurer):  # noqa: F811
    """`link_expense` agafa el mateix pany: cap enllaç nou entre la comprovació i el canvi."""
    item = expense(treasurer, amount=10000)
    j.link_expense(granted, item, 5000, by=treasurer)
    with CaptureQueriesContext(connection) as queries:
        expenses.update_expense(item, by=treasurer, amount_cents=6000)
    sql = [q["sql"] for q in queries]
    lock = next(i for i, q in enumerate(sql) if "expenses_expense" in q and "FOR UPDATE" in q)
    table = GrantExpenseLink._meta.db_table
    read = next(i for i, q in enumerate(sql) if f'FROM "{table}"' in q)
    save = next(i for i, q in enumerate(sql) if q.startswith('UPDATE "expenses_expense"'))
    assert lock < read < save


def test_man82_who_cannot_see_the_grants_is_not_told_which(granted, treasurer, make_admin):  # noqa: F811
    """El president corregeix despeses (MG1) però no veu els ajuts (AJ3)."""
    president = make_admin("president")
    client = admin_client(president)
    assert client.get(reverse("administration:grants")).status_code == 404
    item = expense(treasurer, amount=10000, invoice_date=date(2026, 5, 10))
    j.link_expense(granted, item, 5000, by=treasurer)
    with pytest.raises(j.OverImputed) as error:
        expenses.update_expense(item, by=president, amount_cents=4999)
    text = error.value.messages[0]
    assert euros(5000) in text and "Demana-ho al tresorer" in text
    for hidden in (granted.call.name, granted.call.body, "sol·licitud", "núm."):
        assert hidden not in text


def test_man82_the_screen_says_which_grant(granted, treasurer):  # noqa: F811
    item = expense(treasurer, amount=10000, invoice_date=date(2026, 5, 10))
    j.link_expense(granted, item, 5000, by=treasurer)
    client = admin_client(treasurer)
    url = reverse("administration:expense_edit", args=[item.pk])
    form = client.get(url).context["form"]
    data = {name: "" if form[name].value() is None else form[name].value() for name in form.fields}
    response = client.post(url, {**data, "amount": "49,99"})
    assert response.status_code == 200
    assert f"sol·licitud núm. {granted.pk}" in main_of(response.content.decode())
    item.refresh_from_db()
    assert item.amount_cents == 10000


# --- MAN-84 ----------------------------------------------------------------------------------


@pytest.fixture
def on(settings):
    settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED = True


def resolve(application, by, status):
    data = (
        {"amount_granted_cents": 240000}
        if status == S.GRANTED
        else {"reason": "Fora de termini", "improvements": "Presentar-la abans"}
    )
    uploaded = SimpleUploadedFile("resolucio.pdf", b"%PDF-1.7\n%inventada\n")
    application = services.resolve(
        application, status, uploaded=uploaded, by=by, resolved_on=RESOLVED, **data
    )
    return application, application.resolution_file


def is_stored(file):
    file.refresh_from_db()
    return file.deleted_at is None and storages["private"].exists(file.storage_key)


def test_man84_switched_off_nothing_is_destroyed(submitted, treasurer, settings):  # noqa: F811
    application, file = resolve(submitted, treasurer, S.DENIED)
    finish(application, treasurer, "closed")
    assert settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED is False  # el valor de sempre
    assert retention.destroy_expired_resolutions(today=date(2099, 1, 1)) == 0
    assert is_stored(file)


@pytest.mark.parametrize("status", [S.DENIED, S.GRANTED])
def test_man84_the_term_counts_from_the_last_change_of_state(submitted, treasurer, on, status):  # noqa: F811
    application, file = resolve(submitted, treasurer, status)
    if status == S.GRANTED:  # viu, amb la justificació pendent: mai
        assert retention.destroy_expired_resolutions(today=date(2099, 1, 1)) == 0
    finish(application, treasurer, "closed", year=2028)
    before = GrantApplication.objects.filter(pk=application.pk).values().get()
    assert retention.destroy_expired_resolutions(today=date(2034, 12, 31)) == 0
    assert is_stored(file)
    assert retention.destroy_expired_resolutions(today=date(2035, 1, 1)) == 1
    assert not is_stored(file)
    assert GrantApplication.objects.filter(pk=application.pk).values().get() == before
    assert retention.destroy_expired_resolutions(today=date(2035, 1, 1)) == 0  # idempotent
    url = reverse("administration:grant_application", args=[application.pk])
    page = main_of(admin_client(treasurer).get(url).content.decode())
    assert "Document destruït" in page and "Descarrega la resolució" not in page


def test_man84_a_denied_one_nobody_has_closed_also_goes(submitted, treasurer, on):  # noqa: F811
    application, file = resolve(submitted, treasurer, S.DENIED)
    finish(application, treasurer, "denied", year=2027)
    assert retention.destroy_expired_resolutions(today=date(2033, 12, 31)) == 0
    assert retention.destroy_expired_resolutions(today=date(2034, 1, 1)) == 1
    assert not is_stored(file)


def test_man84_with_an_income_the_other_service_decides(submitted, treasurer, on):  # noqa: F811
    application, file = resolve(submitted, treasurer, S.GRANTED)
    receive(application, treasurer, Department.objects.get(name="General"))
    finish(application, treasurer, year=2020)
    assert retention.destroy_expired_resolutions(today=date(2099, 1, 1)) == 0
    assert is_stored(file)
    assert expenses_retention.destroy_income_documents(today=date(2099, 1, 1)) == 1


@pytest.mark.parametrize("final", [S.DENIED, S.GRANTED])
def test_man84_a_replaced_resolution_goes_too(submitted, treasurer, make_admin, on, final):  # noqa: F811
    """L'administrador desfà la denegació i es torna a resoldre: la primera ja no surt enlloc."""
    application, first = resolve(submitted, treasurer, S.DENIED)
    services.undo_last_transition(application, reason="Error", by=make_admin("administrator"))
    application, second = resolve(application, treasurer, final)
    finish(application, treasurer)
    assert retention.destroy_expired_resolutions(today=date(2033, 12, 31)) == 0
    assert retention.destroy_expired_resolutions(today=date(2034, 1, 1)) == 2
    assert not is_stored(first) and not is_stored(second)


# --- P-1297 B (decisió 140): la resolució substituïda d'un ajut amb algun ingrés ------------------


def recorded_in(patch, year):
    moment = timezone.make_aware(datetime(year, 12, 10, 12))
    patch.setattr(timezone, "now", lambda: moment)


@pytest.fixture
def replaced(submitted, treasurer, make_admin, monkeypatch):  # noqa: F811
    """(sol·licitud concedida amb un ingrés del 2026, la resolució substituïda, la vigent, ell)."""
    application, first = resolve(submitted, treasurer, S.DENIED)
    services.undo_last_transition(application, reason="Error", by=make_admin("administrator"))
    application, second = resolve(application, treasurer, S.GRANTED)
    with monkeypatch.context() as patch:
        recorded_in(patch, 2026)
        received = receive(application, treasurer, Department.objects.get(name="General"))
    return application, first, second, received


def test_p1297_switched_off_nothing_is_destroyed(replaced, treasurer, settings):
    application, first, second, _received = replaced
    finish(application, treasurer)
    assert settings.EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED is False  # el valor de sempre
    assert retention.destroy_expired_resolutions(today=date(2099, 1, 1)) == 0
    assert is_stored(first) and is_stored(second)


def test_p1297_an_open_grant_waits_for_ever(replaced, on):
    assert retention.destroy_expired_resolutions(today=date(2099, 1, 1)) == 0
    assert is_stored(replaced[1])


@pytest.mark.parametrize(
    "closed, annulled, last", [(2027, None, 2027), (2020, None, 2026), (2027, 2029, 2029)]
)
def test_p1297_the_term_counts_from_the_later_of_the_state_and_the_income(
    replaced, treasurer, on, monkeypatch, closed, annulled, last
):
    """Anul·lar l'ingrés també compta, com al document d'un «Altre ingrés»."""
    application, first, second, received = replaced
    if annulled:
        with monkeypatch.context() as patch:
            recorded_in(patch, annulled)
            treasury.reverse(received.movement, reason="Error", by=treasurer)
    finish(application, treasurer, year=closed)
    before = GrantApplication.objects.filter(pk=application.pk).values().get()
    assert retention.destroy_expired_resolutions(today=date(last + 6, 12, 31)) == 0
    assert is_stored(first)
    assert retention.destroy_expired_resolutions(today=date(last + 7, 1, 1)) == 1
    assert not is_stored(first) and is_stored(second)  # la vigent, mai
    assert GrantApplication.objects.filter(pk=application.pk).values().get() == before
    assert retention.destroy_expired_resolutions(today=date(2099, 1, 1)) == 0  # idempotent


def test_p1297_the_document_of_an_income_is_of_the_other_service(replaced, treasurer, on):
    """Si l'ingrés porta la resolució que després se substitueix, la decideix el seu servei."""
    application, first, _second, received = replaced
    type(received).objects.filter(pk=received.pk).update(document_file=first)
    finish(application, treasurer)
    assert retention.destroy_expired_resolutions(today=date(2099, 1, 1)) == 0
    assert is_stored(first)


def test_man84_a_failure_leaves_it_whole(submitted, treasurer, on, monkeypatch, caplog):  # noqa: F811
    application, file = resolve(submitted, treasurer, S.DENIED)

    def broken(name):
        raise OSError("Prova")

    with monkeypatch.context() as patch:
        patch.setattr(storages["private"], "delete", broken)
        assert retention.destroy_expired_resolutions(today=date(2099, 1, 1)) == 0
    assert is_stored(file) and f"resolució {file.pk}" in caplog.text
    assert retention.destroy_expired_resolutions(today=date(2099, 1, 1)) == 1


def test_man84_the_daily_task_runs_it(monkeypatch):
    called = []
    monkeypatch.setattr(retention, "destroy_expired_packages", lambda: called.append("p"))
    monkeypatch.setattr(retention, "destroy_expired_resolutions", lambda: called.append("r"))
    tasks.destroy_expired_packages(0)
    assert called == ["p", "r"]


def test_man84_only_resolutions_are_looked_for(submitted, treasurer, on):  # noqa: F811
    """Cap altre fitxer de la sol·licitud (el paquet, un document) no entra en aquest servei."""
    application, file = resolve(submitted, treasurer, S.DENIED)
    PrivateFile.objects.filter(pk=file.pk).update(kind=PrivateFile.Kind.GRANT_PACKAGE)
    assert retention.destroy_expired_resolutions(today=date(2099, 1, 1)) == 0
