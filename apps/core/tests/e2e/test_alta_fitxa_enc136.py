"""ENC-136 (decisió 134): aprovar o rebutjar una alta des de la seva fitxa, al navegador.

L'avís de possible duplicat és a dalt, abans dels botons; en resoldre-la es torna a la fitxa, que
ja no té botons ni el nom de la persona i diu qui i quan; la pestanya diu «Alta» i el número, i
`sessionStorage` no desa cap nom (P-96). Cada pantalla es desa a 1280, 390 i 320 px (clar i fosc)
i, a 320 px, no es desplaça de costat. Només dades inventades.
"""

import datetime
import re

import pytest
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.core.models import Person
from apps.members.models import Member, MemberRequest

from .conftest import login_admin

pytestmark = pytest.mark.e2e

STORED = "sessionStorage.getItem('cris-solapes')"
REASON = "Motiu inventat de proves"


def pending_join(builder, first, last, email, **fields):
    person = Person.objects.create(
        first_name=first, last_name=last, origin=Person.Origin.WEB, contact_email=email,
        id_document_type="dni", id_document_number="12345678Z",
    )  # fmt: skip
    return MemberRequest.objects.create(
        kind=MemberRequest.Kind.JOIN, person=person, requested_type=builder.supporter,
        channel=MemberRequest.Channel.WEB, birth_date=datetime.date(1990, 5, 20), **fields,
    )  # fmt: skip


def open_detail(page, live_server, join):
    page.goto(live_server.url + reverse("administration:join_request_detail", args=[join.pk]))
    expect(page.get_by_role("heading", level=1, name=str(join.person))).to_be_visible()


def reject_summary(page):
    return page.get_by_text("Rebutja", exact=True)  # el plegable; sense punts suspensius


def the_resolved_detail_has_no_name(page, join, secretary):
    """Criteri 4 i P-1290 (A): resolta, la fitxa diu «Alta» i el número al títol i a
    l'encapçalament, qui i quan, i el nom de la persona no hi és enlloc. Es torna a carregar:
    el missatge de confirmació d'aprovar, que només veu qui acaba de fer-ho, sí que el porta."""
    page.reload()
    expect(page.get_by_role("heading", level=1, name=f"Alta {join.pk}")).to_be_visible()
    assert page.title() == f"Alta {join.pk} · C.R.I.S."
    text = page.locator("body").inner_text()
    for part in (join.person.first_name, *join.person.last_name.split()):
        assert part not in text
    join.refresh_from_db()
    resolved = page.locator("section", has=page.get_by_role("heading", name="Alta resolta"))
    expect(resolved).to_contain_text(f"Resolta per{secretary.person}")
    when = timezone.localtime(join.resolved_at).strftime("%d/%m/%Y %H:%M")
    expect(resolved).to_contain_text(f"Resolta el{when}")
    expect(page.locator("#contingut form")).to_have_count(0)
    return resolved


def the_tab_and_the_browser_have_no_name(page, join):
    """Criteri 5: la pestanya diu «Alta» i el número, i el que es desa al navegador no porta
    cap tros del nom."""
    tabs = page.get_by_role("navigation", name="Fitxes obertes").locator(".solapes-llista a")
    expect(tabs).to_have_text([f"Alta {join.pk}"])
    stored = page.evaluate(STORED)
    assert f"Alta {join.pk}" in stored
    for part in (join.person.first_name, *join.person.last_name.split()):
        assert part not in stored


def test_approving_from_the_detail_with_the_duplicate_warning_above_the_buttons(
    page, live_server, builder, secretary, review
):
    join = pending_join(
        builder, "Laia", "Dorada Rap", "laia.dorada@example.org",
        duplicate_warning=[{"match": "email"}],
    )  # fmt: skip
    login_admin(page, live_server.url, secretary.login)
    open_detail(page, live_server, join)
    warning = page.get_by_text("Possible duplicat")
    approve = page.get_by_role("button", name="Aprova l'alta")
    data = page.get_by_role("heading", name="Dades de la persona")
    expect(warning).to_be_visible()
    expect(reject_summary(page)).to_be_visible()
    tops = [item.bounding_box()["y"] for item in (warning, approve, data)]
    assert tops == sorted(tops)  # l'avís, els botons i, a sota, les dades
    the_tab_and_the_browser_have_no_name(page, join)
    review("alta-fitxa-pendent")

    approve.click()
    expect(page.get_by_text("Alta aprovada: Laia Dorada Rap")).to_be_visible()
    expect(page).to_have_url(re.compile(rf"/socis/altes/{join.pk}/$"))  # es torna a la fitxa
    member = Member.objects.get(person=join.person)
    assert member.status == Member.Status.PENDING
    resolved = the_resolved_detail_has_no_name(page, join, secretary)
    expect(reject_summary(page)).to_have_count(0)
    expect(page.get_by_text("laia.dorada@example.org")).to_have_count(0)
    # La secretaria té P4: el número de soci, amb l'enllaç a la fitxa del soci.
    expect(resolved.get_by_role("link", name=f"Número {member.member_number}")).to_be_visible()
    the_tab_and_the_browser_have_no_name(page, join)
    review("alta-fitxa-aprovada")


def test_rejecting_from_the_detail_needs_the_reason(page, live_server, builder, secretary, review):
    join = pending_join(builder, "Nil", "Sard Inventat", "nil.sard@example.org")
    login_admin(page, live_server.url, secretary.login)
    open_detail(page, live_server, join)
    expect(page.get_by_text("Possible duplicat")).to_have_count(0)
    reject_summary(page).click()
    reason = page.get_by_label("Motiu del rebuig")
    reject = page.get_by_role("button", name="Rebutja la sol·licitud")
    expect(reason).to_be_visible()
    review("alta-fitxa-rebuig")
    reject.click()  # sense motiu, el navegador no l'envia (i el servidor el tornaria a demanar)
    assert reason.evaluate("el => el.validity.valueMissing")
    join.refresh_from_db()
    assert join.status == MemberRequest.Status.PENDING

    reason.fill(REASON)
    reject.click()
    expect(page.get_by_text("Sol·licitud rebutjada. No s'ha creat cap soci.")).to_be_visible()
    expect(page).to_have_url(re.compile(rf"/socis/altes/{join.pk}/$"))
    resolved = the_resolved_detail_has_no_name(page, join, secretary)
    expect(resolved).to_contain_text(REASON)
    assert not Member.objects.filter(person=join.person).exists()
    the_tab_and_the_browser_have_no_name(page, join)
    review("alta-fitxa-rebutjada")
