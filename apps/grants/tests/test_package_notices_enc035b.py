"""ENC-035 (b) (MAN-47; RN-M09A-11 i 18, «correu i app»): els tres avisos del paquet de justificació
surten també a la safata «Avisos», als mateixos comptes. Només dades i fitxers inventats."""

import pytest
from django.urls import reverse

from apps.core import notices
from apps.core.models import RolePermission
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.expenses import documents
from apps.expenses import services as expenses
from apps.grants import package as p
from apps.grants.tests.test_package_10a import PROOF, granted, linked  # noqa: F401 (fixture)
from apps.grants.tests.test_package_10b import SENT
from apps.grants.tests.test_resolution import submitted  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db


@pytest.fixture
def board(granted, make_admin):  # noqa: F811
    """La responsable de la sol·licitud, de la junta i sense correu d'avisos."""
    account = make_admin("board")
    granted.responsible = account.person
    granted.save()
    return account


def tray(account):
    return [(n.title, n.text, n.url) for n in notices.for_account(account)]


def url(application):
    return reverse("administration:grant_justification", args=[application.pk])


def test_excluded_expenses_reach_the_tray_once(granted, treasurer, board, make_admin):  # noqa: F811
    other = make_admin("board")  # no n'és responsable
    linked(granted, treasurer, 50000, "F-1")
    linked(granted, treasurer, 6500, "F-3", docs=(PROOF,))
    for _ in range(2):  # generar-lo dues vegades no omple la safata
        p.build_package(granted, treasurer)
    text = (
        f"«Medi marí» (Diputació Inventada), sol·licitud {granted.pk}. Despeses que n'han quedat "
        "fora: 1. Els motius són a la pantalla de la justificació."
    )
    notice = ("Hi ha despeses fora d'un paquet de justificació", text, url(granted))
    assert tray(board) == tray(treasurer) == [notice]
    assert not tray(other)
    notices.mark_read(treasurer, notices.for_account(treasurer).get().pk)
    p.build_package(granted, treasurer)  # llegit l'anterior, un paquet nou torna a avisar
    assert (len(tray(treasurer)), len(tray(board))) == (2, 1)


def test_an_annulled_or_illegible_expense_of_a_sent_package_reaches_the_tray(
    granted, treasurer, board  # noqa: F811
):  # fmt: skip
    first = linked(granted, treasurer, 50000, "F-1")
    second = linked(granted, treasurer, 24000, "F-2")
    package = p.build_package(granted, treasurer)
    p.submit_package_version(granted, package, sent_on=SENT, by=treasurer)
    assert not tray(board)
    expenses.annul(second, reason="Duplicada", by=treasurer)
    documents.mark_illegible(first, PROOF, reason="No es llegeix", by=treasurer)
    start = f"«Medi marí» (Diputació Inventada), sol·licitud {granted.pk}. Versió 1: "
    assert tray(board) == tray(treasurer) == [
        (
            "Un document d'un paquet enviat és il·legible",
            f"{start}«Comprovant del banc» de la despesa {first.pk}. El paquet enviat no canvia.",
            url(granted),
        ),
        (
            "S'ha anul·lat una despesa d'un paquet enviat",
            f"{start}despesa {second.pk}, de 240,00\xa0€. El paquet enviat no canvia.",
            url(granted),
        ),
    ]  # fmt: skip


def test_the_link_only_if_the_account_can_open_the_page(granted, treasurer, board):  # noqa: F811
    # La junta, sense AJ7 a la matriu. Qui ja no té el rol no en rep cap (L-M09A-05, ENC-085).
    RolePermission.objects.filter(role__code="board", permission_code=p.JUSTIFY).delete()
    linked(granted, treasurer, 50000, "F-1")
    linked(granted, treasurer, 6500, "F-3", docs=(PROOF,))
    p.build_package(granted, treasurer)
    assert [link for _title, _text, link in tray(board)] == [""]
    assert [link for _title, _text, link in tray(treasurer)] == [url(granted)]
