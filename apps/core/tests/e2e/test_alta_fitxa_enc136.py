"""ENC-136 (decisió 134): aprovar o rebutjar una alta des de la seva fitxa, al navegador.

L'avís de possible duplicat és a dalt, abans dels botons; en resoldre-la es torna a la fitxa, que
ja no té botons i diu de qui era, qui i quan; la pestanya diu «Alta» i el número, i
`sessionStorage` no desa cap nom (P-96). L'historial hi porta (P-1290). Cada pantalla es desa a
1280, 390 i 320 px (clar i fosc) i, a 320 px, no es desplaça de costat. Només dades inventades.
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


def pending_join(builder, first, last, email, document="12345678Z", **fields):
    person = Person.objects.create(
        first_name=first, last_name=last, origin=Person.Origin.WEB, contact_email=email,
        id_document_type="dni", id_document_number=document,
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


def the_resolved_detail(page, join, secretary):
    """Criteri 4 i P-1290: resolta, la fitxa diu el nom al títol i a l'encapçalament, i qui i
    quan. Es torna a carregar, sense el missatge de confirmació."""
    page.reload()
    expect(page.get_by_role("heading", level=1, name=str(join.person))).to_be_visible()
    assert page.title() == f"Alta: {join.person} · C.R.I.S."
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
    resolved = the_resolved_detail(page, join, secretary)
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
    resolved = the_resolved_detail(page, join, secretary)
    expect(resolved).to_contain_text(REASON)
    assert not Member.objects.filter(person=join.person).exists()
    the_tab_and_the_browser_have_no_name(page, join)
    review("alta-fitxa-rebutjada")


def test_the_history_says_whose_each_join_was(page, live_server, builder, secretary, review):
    """P-1290 (decisió 135): les resoltes, la més recent primer i amb el nom; es busca sense que
    el text surti a cap adreça, el nom porta al soci, «Veure l'alta» a la fitxa, i s'hi torna."""
    for day, (first, last, status, document) in enumerate(
        (
            ("Laia", "Dorada Rap", "approved", "87654321X"),
            ("Nil", "Sard Inventat", "rejected", "11111111H"),
        ),
        start=1,
    ):
        join = pending_join(builder, first, last, f"{first.lower()}@example.org", document)
        join.status, join.resolved_by = status, secretary
        join.resolved_at = timezone.now() - datetime.timedelta(days=10 - day)
        join.resolution_reason = REASON if status == "rejected" else ""
        join.save()
    laia = Person.objects.get(first_name="Laia")
    member = Member.objects.create(
        person=laia, member_number=41, type=builder.supporter, joined_on=datetime.date(2026, 1, 1)
    )
    pending_join(builder, "Ona", "Pendent", "ona@example.org")
    login_admin(page, live_server.url, secretary.login)
    page.goto(live_server.url + reverse("administration:join_requests"))
    tabs = page.get_by_role("navigation", name="Per respondre i historial").get_by_role("link")
    expect(tabs).to_have_text(["Per respondre (1)", "Historial"])
    review("altes-per-respondre")
    tabs.nth(1).click()
    expect(page.get_by_role("heading", level=1, name="Historial d'altes")).to_be_visible()
    names = page.locator("#llistat tbody th[scope=row]")
    expect(names).to_have_text(["Nil Sard Inventat", "Laia Dorada Rap"])
    review("altes-historial")
    page.get_by_label("Nom o número de soci").fill("dorada")
    page.get_by_role("button", name="Filtra").click()
    expect(names).to_have_text(["Laia Dorada Rap"])
    assert page.url.endswith("/socis/altes/historial/")
    names.get_by_role("link").click()  # el nom, a la fitxa del soci
    expect(page).to_have_url(re.compile(rf"/socis/{member.pk}/$"))
    page.go_back()
    row = page.locator("#llistat tbody tr", has_text="Laia Dorada Rap")
    row.get_by_role("link", name="Veure l'alta").click()
    expect(page.get_by_role("heading", level=1, name="Laia Dorada Rap")).to_be_visible()
    page.get_by_role("link", name="Torna a l'historial d'altes").click()
    expect(names).to_have_count(2)
