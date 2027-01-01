"""Web del conjunt «any» (docs/guies/dades-demo-any-web.md, apartat 14). Les executa
`apps/core/tests/test_demo_year_full.py`, amb una sola càrrega per a totes les apps."""

import json
import re
from collections import Counter

from django.test import Client
from django.utils import timezone

from apps.core import business_settings, demo_year, permission_matrix
from apps.core.models import AuditEntry, Notice
from apps.website import clients, contact, initial_pages, join_emails, media
from apps.website import newsletter as letters
from apps.website.models import (
    ActivityPhoto,
    ContactMessage,
    FaqEntry,
    FeaturedActivity,
    MapLayout,
    MediaAsset,
    MenuItem,
    NewsItem,
    Newsletter,
    NewsletterDelivery,
    NewsletterEvent,
    NewsletterNoticeDismissal,
    NewsletterSubscription,
    Page,
    PageEditing,
    PageEditor,
    Pattern,
    Redirect,
    ScheduledAction,
    SharedBlock,
    SiteChrome,
    Tutorial,
)
from apps.website.render import IMAGES


def _day(moment):
    return timezone.localdate(moment)


def _pages():
    return {row["Codi"]: row for row in demo_year.table("14.6")}


def check_interruptors_encesos(year):
    for switch in (
        letters.ENABLED, contact.ENABLED, IMAGES, media.PDF_SWITCH, join_emails.ENABLED,
        clients.SWITCH,
    ):  # fmt: skip
        assert business_settings.get(switch), switch


def check_cada_pagina_te_les_versions_i_l_estat_del_document(year):
    """Les de 14.8: cada «Publica» i cada «Torna» són una versió, i la publicació programada."""
    events = demo_year.table("14.8")
    assert {row["Pàgina"] for row in events if row["Pàgina"].startswith("W")} == set(_pages())
    expected = {
        "W06": "draft", "W10": "retired", "W13": "draft", "W16": "retired", "W17": "draft",
    }  # fmt: skip
    for code, row in _pages().items():
        page = year.get("page", code)
        assert page.title == row["Títol"]
        assert page.status == expected.get(code, "published"), code
        made = [r for r in events if r["Pàgina"] == code and r["Fet"] in ("Publica", "Torna")]
        number = len(made) + (code == "W10")
        assert page.versions.count() == number, (code, page.versions.count(), number)
    initial = json.loads(initial_pages.DATA.read_text(encoding="utf-8"))["pages"]
    slugs = [page["slug"] for page in initial]
    assert Page.objects.filter(slug__in=slugs, status="published").count() == len(slugs)


def check_la_web_publica_es_veu(year):
    """Cada pàgina publicada, notícia i llista respon amb 200, i l'adreça antiga hi porta."""
    visitor = Client(SERVER_NAME="localhost")
    home = Page.objects.get(template=Page.Template.HOME)
    paths = ["/", "/noticies/", "/ajuda/", "/contacte/", "/butlleti/"]
    paths += [
        f"/{slug}/"
        for slug in Page.objects.filter(status="published")
        .exclude(pk=home.pk)
        .values_list("slug", flat=True)
    ]
    wrong = {path: code for path in paths if (code := visitor.get(path).status_code) != 200}
    assert not wrong, wrong
    for redirect in Redirect.objects.all():
        assert visitor.get(redirect.from_path).status_code == 301, redirect.from_path
    for page in Page.objects.filter(status__in=("draft", "retired")):
        assert visitor.get(f"/{page.slug}/").status_code in (404, 410), page.slug


def check_programades_fetes_anul_lades_fallides_i_pendents(year):
    found = Counter(ScheduledAction.objects.values_list("status", flat=True))
    assert found == {"done": 2, "pending": 2, "cancelled": 1, "failed": 1}, found


def check_blocs_de_tots_els_tipus(year):
    """Tots els tipus de bloc surten a la web, tret del vídeo (la pujada és apagada)."""
    from apps.website import blocks

    used = {
        block["kind"]
        for page in Page.objects.filter(status="published")
        for block in blocks.walk(page.versions.order_by("-number").first().blocks)
    }
    assert set(blocks.CATALOG) - used <= {"video", "newsletter", "spacer", "featured_trip"}, used


def check_hi_ha_una_foto_retallada(year):
    """ENC-161."""
    blocks = year.get("page", "W07").versions.latest("number").blocks
    assert [block["framing"] for block in blocks if "framing" in block]


def check_patrons_compartits_menu_i_capcalera(year):
    for model in (Pattern, SharedBlock):
        assert sorted(item.versions.count() for item in model.objects.all()) == [1, 2], model
    links, chrome, cards = demo_year.tables("14.9")
    labels = set(MenuItem.objects.values_list("label", flat=True))
    assert {row["Text"] for row in links} <= labels
    assert SiteChrome.objects.count() == len(chrome) + 1
    assert len(MapLayout.objects.get().positions) == len(cards)
    editor = PageEditor.objects.filter(account=year.get("admin", "historia-demo"))
    assert {row.page for row in editor} == {year.get("page", "W07"), year.get("page", "W10")}
    assert PageEditing.objects.count() == 1


def check_les_noticies_tenen_l_estat_la_imatge_i_la_data_del_document(year):
    rows = demo_year.table("14.1")
    items = {item.title: item for item in NewsItem.objects.select_related("image")}
    assert len(items) == len(rows)
    states = {"Publicada": "published", "Esborrany": "draft", "Retirada": "retired"}
    for row in rows:
        item = items[row["Títol"]]
        assert item.date == year.day(row["Data"])
        assert (item.image is not None) == bool(row["Imatge"])
        assert item.status == states[row["Estat"].split()[0]], row
        assert item.retired_reason in row["Estat"]
    published = AuditEntry.objects.filter(action="website.news_published").order_by("created_at")
    assert [_day(entry.created_at) for entry in published] == [
        year.day(row["Data"]) for row in rows if row["Estat"] != "Esborrany"
    ]


def check_el_butlleti_te_cada_estat_i_els_enviaments_del_document(year):
    rows, newsletters = demo_year.tables("14.2")
    consent = NewsletterSubscription.objects.filter(basis="consent")
    wanted = Counter()
    for row in rows:
        wanted[row["Estat"]] += len(row["Qui"].split(", "))
    assert consent.filter(status="pending").count() == wanted["Pendent"]
    # A més de les demanades aquí, qui es fa soci hi pot consentir a la sol·licitud.
    assert consent.filter(status="confirmed").count() >= wanted["Confirmada"] - 3
    left = [_day(s.unsubscribed_at) for s in consent.filter(status="unsubscribed")]
    for row in rows:
        if day := re.match(r"Baixa el (\S+)", row["Nota"]):
            assert left.count(year.day(day[1])) >= len(row["Qui"].split(", ")), row
    assert NewsletterNoticeDismissal.objects.filter(
        account__in=[year.get("account", "102"), year.get("account", "127")]
    ).count() == 2  # fmt: skip
    assert consent.exclude(preference="").values("preference").distinct().count() == 2
    sent = Newsletter.objects.filter(status="sent").order_by("number")
    assert [_day(n.sent_at) for n in sent] == [
        year.day(row["Data"]) for row in newsletters if row["Estat"].startswith("Enviat")
    ]
    for letter in sent:  # ningú no el rep abans de subscriure-s'hi ni després de la baixa
        deliveries = NewsletterDelivery.objects.filter(newsletter=letter)
        assert deliveries.exists()
        late = deliveries.filter(subscription__confirmed_at__gt=letter.sent_at)
        gone = deliveries.filter(subscription__unsubscribed_at__lt=letter.sent_at)
        assert not late.exists() and not gone.exists(), letter.subject
    assert sent.exclude(excluded_preferences=[]).count() == 1
    assert Newsletter.objects.filter(status="draft").count() == 2
    code = re.compile(r"\b[A-Z]\d\d\b")
    bodies = Newsletter.objects.values_list("subject", "body")
    wrong = [subject for subject, body in bodies if code.search(body)]
    assert not wrong, wrong


def check_seguiment_de_qui_encara_no_es_soci(year):
    assert NewsletterEvent.objects.filter(kind=NewsletterEvent.Kind.FOLLOWUP).exists()


def check_els_missatges_de_contacte_tenen_la_data_l_estat_i_la_resposta(year):
    rows = demo_year.table("14.3")
    messages = list(ContactMessage.objects.order_by("created_at", "pk"))
    assert [_day(m.created_at) for m in messages] == [year.day(row["Data"]) for row in rows]
    states = {"Respost": "answered", "Tancat": "closed", "Nou": "new"}
    for row, message in zip(rows, messages, strict=True):
        assert message.status == states[row["Estat"]], row
    editor, history = year.get("admin", "comunicacio-demo"), year.get("admin", "historia-demo")
    assert contact.visible_to(editor).filter(status="new").count() == 3
    assert {m.reason.name for m in contact.visible_to(history)} == {"Història i arxiu"}
    assert contact.blocked().exists()
    assert AuditEntry.objects.filter(action=contact.ACTION_BLOCKED_VIEWED).count() == 1


def check_la_biblioteca_te_carpetes_etiquetes_i_una_foto_retirada(year):
    folders, photos, _drawings, files = demo_year.tables("14.5")
    for row in folders:
        found = MediaAsset.objects.filter(folder__name=row["Carpeta"])
        assert found.exists(), row
        assert found.filter(tags__name=row["Etiquetes"].split(", ")[0]).exists(), row
    retired = [row for row in photos if row["Què li passa"].startswith("Retirada")]
    assert MediaAsset.objects.filter(status="retired").count() == len(retired)
    assert MediaAsset.objects.filter(author="", author_person=None).count() == 1
    assert MediaAsset.objects.filter(content_type=media.PDF).count() == len(files)


def check_l_ajuda_te_preguntes_i_tutorials(year):
    questions, tutorials = demo_year.tables("14.10")
    shown = [row for row in questions if row["Estat"] == "Publicada"]
    assert FaqEntry.objects.count() == len(questions)
    assert FaqEntry.objects.filter(published=True).count() == len(shown)
    assert Tutorial.objects.count() == len(tutorials)
    assert Tutorial.objects.filter(published=False).count() == 1


def check_els_permisos_de_la_web(year):
    cells = permission_matrix.current_cells()
    assert cells["communications_manager", contact.PERMISSION] == "all"
    assert cells["history_department", "website.publish"] == "own_pages"


def check_els_avisos_que_l_app_no_crea_sola(year):
    unread = Notice.objects.filter(read_at=None)
    for row in demo_year.table("14.4"):
        if row["Per a"].endswith("-demo"):
            account = year.get("admin", row["Per a"])
            assert unread.filter(account=account).exists(), row["Per a"]
    assert unread.filter(title="Llicència del 2027 per pagar").count() == 2


def check_les_activitats_destacades_i_les_seves_fotos(year):
    rows = demo_year.table("14.11")
    featured = {year.get("activity", r["Activitat"]).pk for r in rows if r["Destacada fins al"]}
    assert set(FeaturedActivity.objects.values_list("activity_ref", flat=True)) == featured
    shown = {row.activity_ref: row.photo for row in ActivityPhoto.objects.select_related("photo")}
    assert shown == {
        year.get("activity", r["Activitat"]).pk: year.get("photo", r["Foto"])
        for r in rows if r["Foto"]
    }  # fmt: skip
