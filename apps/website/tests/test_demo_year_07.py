"""Web del conjunt «any» (docs/guies/dades-demo-any.md, apartat 14), amb una sola càrrega per a tot
el fitxer."""

import datetime
import json

import pytest
from django.db import transaction
from django.utils import timezone

from apps.accounts import demo_year as accounts_year
from apps.core import business_settings, demo_year
from apps.core.models import AuditEntry, Notice, Person
from apps.members import demo_year as members_year
from apps.treasury import demo_year as treasury_year
from apps.website import contact, demo_data, initial_pages, newsletter
from apps.website import demo_year as website_year
from apps.website.models import (
    ContactMessage,
    MediaAsset,
    NewsItem,
    Newsletter,
    NewsletterDelivery,
    NewsletterSubscription,
    Page,
)
from apps.website.render import IMAGES

pytestmark = pytest.mark.django_db
TODAY = datetime.date(2026, 12, 22)
PASSWORD = "contrasenya-de-proves-1954"  # noqa: S105 (dada inventada de proves)
SECRET = "PROVESCRISNOESSECRETPROVESCRIS22"  # noqa: S105 gitleaks:allow (TOTP de prova)


@pytest.fixture(scope="module")
def year(django_db_setup, django_db_blocker):
    with django_db_blocker.unblock(), transaction.atomic():
        year = demo_year.Year(password=PASSWORD, totp_secret=SECRET, today=TODAY)
        for app in (accounts_year, treasury_year, members_year, website_year):
            app.plan(year)
        year.at(TODAY, "22:00", member_150, year)
        year.run()
        yield year
        transaction.set_rollback(True)


def member_150(year):
    """El 150 es fa soci durant l'any: mentre cap `plan` d'aquesta prova no el doni d'alta."""
    if ("account", "150") in year._refs:
        return
    row = next(row for row in demo_year.table("4") if row["Núm."] == "150")
    members_year.create_person(year, "150", Person.Origin.WEB, **members_year.person_fields(row))
    accounts_year.open_personal(year, "150")


def day(moment):
    return timezone.localdate(moment)


def test_la_web_surt_publicada_amb_butlleti_i_contacte(year):
    initial = json.loads(initial_pages.DATA.read_text(encoding="utf-8"))["pages"]
    published = Page.objects.filter(status="published").values_list("slug", flat=True)
    assert set(published) == {page["slug"] for page in initial}
    assert business_settings.get(newsletter.ENABLED)
    assert business_settings.get(contact.ENABLED)
    assert business_settings.get(IMAGES)  # P-1130 B: només les del repositori
    index = (demo_data.PHOTOS / "fotos.yml").read_text(encoding="utf-8")
    photos = {entry["alt"][:300] for entry in demo_data._entries(index)}
    assert set(MediaAsset.objects.values_list("alt_text", flat=True)) == photos


def test_les_noticies_tenen_l_estat_la_imatge_i_la_data_del_document(year):
    rows = demo_year.table("14.1")
    items = {item.title: item for item in NewsItem.objects.select_related("image")}
    assert len(items) == len(rows) == 9
    for row in rows:
        item = items[row["Títol"]]
        assert item.date == year.day(row["Data"])
        assert (item.image is not None) == bool(row["Imatge"])
    assert NewsItem.objects.filter(status="published").count() == 7
    published = AuditEntry.objects.filter(action="website.news_published").order_by("created_at")
    assert [day(entry.created_at) for entry in published] == [
        year.day(row["Data"]) for row in rows if row["Estat"] != "Esborrany"
    ]
    retired = NewsItem.objects.get(status="retired")
    assert retired.retired_reason == "Curs començat"
    entry = AuditEntry.objects.get(action="website.news_retired")
    assert day(entry.created_at) == datetime.date(2026, 1, 14)


def test_el_butlleti_te_31_subscriptors_i_quatre_enviaments(year):
    subscriptions = NewsletterSubscription.objects
    assert subscriptions.filter(status="confirmed").count() == 31
    assert subscriptions.filter(status="pending").count() == 1
    gone = subscriptions.filter(status="unsubscribed")
    assert {day(s.unsubscribed_at) for s in gone} == {datetime.date(2026, 10, 3)}
    assert gone.count() == 2
    sent = Newsletter.objects.filter(status="sent").order_by("number")
    assert [day(n.sent_at) for n in sent] == [
        year.day(row["Data"]) for row in demo_year.table("14.2") if row["Estat"] == "Enviat"
    ]
    for newsletter_sent in sent:  # ningú no el rep abans de subscriure-s'hi ni després de la baixa
        assert NewsletterDelivery.objects.filter(newsletter=newsletter_sent).count() == (
            subscriptions.filter(confirmed_at__lt=newsletter_sent.sent_at)
            .exclude(unsubscribed_at__lt=newsletter_sent.sent_at)
            .count()
        )
    draft = Newsletter.objects.get(status="draft")
    assert "F01" not in draft.body


def test_els_missatges_de_contacte_porten_la_data_i_la_resposta(year):
    messages = ContactMessage.objects.order_by("created_at")
    assert [m.status for m in messages] == ["answered"] * 3 + ["closed"] + ["new"] * 2
    assert [day(m.created_at) for m in messages] == [
        year.day(row["Data"]) for row in demo_year.table("14.3")
    ]
    editor = year.get("admin", "comunicacio-demo")
    assert set(contact.visible_to(editor)) == set(messages)


def test_els_avisos_que_l_app_no_crea_sola(year):
    unread = Notice.objects.filter(read_at=None, title__isnull=False)
    by_login = {
        login: list(unread.filter(account=year.get("admin", login)).values_list("title", flat=True))
        for login in ("cursos-demo", "material-demo", "instructor-demo", "tresorer-demo")
    }
    assert len(by_login["cursos-demo"]) == 3
    assert by_login["material-demo"] == ["2 peces sense tornar"]
    assert by_login["instructor-demo"] == [
        "Properes sessions de «Curs de bussejador 3 estrelles + oxigen · 2026-2027»"
    ]
    for number in ("115", "130", "132", "150"):
        reminders = unread.filter(
            account=year.get("account", number), title__startswith="Recordatori"
        )
        assert reminders.count() == 1
    assert unread.filter(title="Llicència del 2027 per pagar").count() == 2
