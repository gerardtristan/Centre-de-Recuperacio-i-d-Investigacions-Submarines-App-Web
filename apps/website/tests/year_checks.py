"""Web del conjunt «any» (docs/guies/dades-demo-any-web.md, apartat 14). Les executa
`apps/core/tests/test_demo_year_full.py`, amb una sola càrrega per a totes les apps."""

import datetime
import json
import re
from collections import Counter
from fnmatch import fnmatch

from django.test import Client
from django.utils import timezone

from apps.core import (
    business_settings,
    demo_images,
    demo_year,
    notices,
    permission_matrix,
)
from apps.core.models import AuditEntry, Payment
from apps.website import clients, contact, demo_data, initial_pages, join_emails, media
from apps.website import demo_year as website_year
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
    moved = {row["Pàgina"]: row["Detall"] for row in events if row["Fet"] == "Adreça"}
    shown = [moved.get(code, row["Adreça"]) for code, row in _pages().items()
             if code not in expected]  # fmt: skip
    published = Page.objects.filter(status="published").values_list("slug", flat=True)
    assert sorted(published) == sorted([*slugs, *shown])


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
    retired = AuditEntry.objects.filter(action="website.news_retired")
    assert sorted(_day(entry.created_at) for entry in retired) == sorted(
        year.day(day[1]) for row in rows if (day := re.match(r"Retirada el (\S+),", row["Estat"]))
    )


def _subscribers(year):
    """Les subscripcions amb consentiment de 14.2: (qui, correu, fila, dia que es demana). Qui
    encara no era soci s'hi apunta l'endemà de l'alta."""
    members = {row["Núm."]: row for row in demo_year.table("4")}
    emails = {code: row["Correu"] for code, row in members.items()}
    emails |= {row["Ref."]: row["Correu"] for row in demo_year.table("7")}
    for row in demo_year.table("14.2"):
        for code in row["Qui"].split(", ") if row["Estat"] != "Avís tancat" else ():
            day = year.day(row["Data"])
            if code in members:
                day = max(day, year.day(members[code]["Alta"]) + datetime.timedelta(days=1))
            yield code, emails[code], row, day


def _erased(year) -> dict:
    """Qui ha demanat que s'esborrin les seves dades (6.6) i el dia que es fa."""
    return {
        row["Qui"].split()[0]: year.day(row["Dia"])
        for row in demo_year.table("6.6")
        if row["Gestió"] == "Esborrat fet"
    }


def _differ(found: Counter, expected: Counter) -> str:
    return f"de més {found - expected}, falten {expected - found}"


def check_els_subscriptors_son_els_del_document(year):
    """Amb consentiment, els de 14.2 i ningú més: correu, estat, preferència i dia de la baixa."""
    states = {"Confirmada": "confirmed", "Pendent": "pending"}
    erased = _erased(year)
    expected, gone = Counter(), Counter()
    for code, email, row, _day_asked in _subscribers(year):
        if left := re.match(r"Baixa el (\S+)", row["Nota"]):
            gone[year.day(left[1])] += 1
        elif code in erased:
            gone[erased[code]] += 1
        else:
            preference = row["Nota"].partition("Preferència: ")[2]
            expected[email, states[row["Estat"]], preference] += 1
    consent = NewsletterSubscription.objects.filter(basis="consent")
    left = consent.filter(status="unsubscribed")
    found = Counter(
        consent.exclude(status="unsubscribed").values_list("email", "status", "preference")
    )
    assert found == expected, _differ(found, expected)
    found = Counter(_day(row.unsubscribed_at) for row in left)
    assert found == gone, _differ(found, gone)


def check_els_clients_reben_el_butlleti(year):
    """Des que s'encén l'excepció (14), qui paga una quota, una activitat o una llicència, si no hi
    era i no ha dit que no."""
    day = re.search(r"l'excepció de client, l'(\S+)\.", demo_year.text("14"))[1]
    since = year.day(day.replace("1/", "01/", 1) if day.index("/") == 1 else day)
    paid = Payment.objects.filter(
        charge__kind__in=clients.KINDS, created_at__date__gte=since
    ).select_related("charge__person")
    emails = {email for payment in paid for email in clients._emails(payment.charge.person)[:1]}
    consent = NewsletterSubscription.objects.filter(basis="consent")
    emails -= set(consent.values_list("email", flat=True))
    expected = sorted(email for email in emails if not clients.objected(email))
    found = NewsletterSubscription.objects.filter(basis="client", status="confirmed")
    assert sorted(found.values_list("email", flat=True)) == expected


def check_cada_butlleti_arriba_a_qui_toca(year):
    """Ningú no el rep abans de subscriure-s'hi, ni després de la baixa, ni si la seva preferència
    en queda fora; tothom qui queda, sí."""
    erased, people = _erased(year), list(_subscribers(year))
    written = [r for r in demo_year.tables("14.2")[1] if r["Estat"].startswith("Enviat")]
    sent = Newsletter.objects.filter(status="sent").order_by("number")
    for letter, sheet in zip(sent, written, strict=True):
        day, count = year.day(sheet["Data"]), 0
        without = re.findall("sense «(.+?)»", sheet["Estat"])
        assert (letter.subject, letter.excluded_preferences) == (sheet["Assumpte"], without)
        for code, _email, row, asked in people:
            left = re.match(r"Baixa el (\S+)", row["Nota"])
            until = year.day(left[1]) if left else erased.get(code)
            preference = row["Nota"].partition("Preferència: ")[2]
            count += (
                row["Estat"] != "Pendent" and asked < day and not (until and until < day)
                and preference not in without
            )  # fmt: skip
        clients_then = NewsletterSubscription.objects.filter(
            basis="client", confirmed_at__lt=letter.sent_at
        )
        deliveries = NewsletterDelivery.objects.filter(newsletter=letter)
        late = deliveries.filter(subscription__confirmed_at__gt=letter.sent_at)
        gone = deliveries.filter(subscription__unsubscribed_at__lt=letter.sent_at)
        assert not late.exists() and not gone.exists(), letter.subject
        found = Counter(deliveries.values_list("subscription__basis", flat=True))
        expected = Counter(consent=count, client=clients_then.count())
        assert found == +expected, (letter.subject, found, expected)


def check_el_butlleti_te_cada_estat_i_els_enviaments_del_document(year):
    rows, newsletters = demo_year.tables("14.2")
    # Tanca l'avís qui ho fa a l'inici i també qui es dona de baixa (14.2 i 6.6).
    closed = [year.get("account", code).pk for row in rows
              if row["Estat"] in ("Avís tancat", "De baixa")
              for code in row["Qui"].split(", ")]  # fmt: skip
    closed += [year.get("account", row["Qui"].split()[0]).pk for row in demo_year.table("6.6")
               if row["Gestió"] == "Deixa de rebre el butlletí"]  # fmt: skip
    dismissed = NewsletterNoticeDismissal.objects.values_list("account", flat=True)
    assert sorted(dismissed) == sorted(closed)
    sent = Newsletter.objects.filter(status="sent").order_by("number")
    assert [_day(n.sent_at) for n in sent] == [
        year.day(row["Data"]) for row in newsletters if row["Estat"].startswith("Enviat")
    ]
    drafts = [row["Assumpte"] for row in newsletters if row["Estat"] == "Esborrany"]
    found = Newsletter.objects.filter(status="draft").values_list("subject", flat=True)
    assert sorted(found) == sorted(drafts)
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
    folders, photos, drawings, files = demo_year.tables("14.5")
    index = (demo_data.PHOTOS / "fotos.yml").read_text(encoding="utf-8")
    texts = [entry["alt"] for entry in demo_data._entries(index)]  # les de cris1954.cat
    patterns = [name for row in drawings for name in row["Il·lustracions"].split(", ")]
    patterns += [row["Foto"] for row in photos if row["Què li passa"].startswith("Pujada")]
    texts += [demo_images.get(name).alt_text for name in demo_images.catalogue()
              if any(fnmatch(name, pattern) for pattern in patterns)]  # fmt: skip
    texts += [row["Text"] for row in files]
    found = Counter(MediaAsset.objects.values_list("alt_text", flat=True))
    expected = Counter(text[:300] for text in texts)
    assert found == expected, _differ(found, expected)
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
    """14.4: cada avís, una sola vegada. Les revisions de material, totes en un, que fa l'app."""
    wrong = []
    for row in demo_year.table("14.4"):
        who = row["Per a"]
        accounts = [year.get("admin", who)] if who.endswith("-demo") else [
            year.get("account", number) for number in re.findall(r"\d+", who)
        ]  # fmt: skip
        titles = {}  # de cada avís, els títols que pot tenir
        for text in website_year._with_titles(row["Avís"]).split("; "):
            if re.search("revisió vençuda|vencen", text):
                text = "Hi ha material per revisar"
            title = text[0].upper() + text[1:]
            reminder = re.match("Recordatori de «(.+)»", title)  # el de l'app s'escriu així
            titles[title] = [title, f"Recordatori: {reminder[1]}"] if reminder else [title]
        for account in accounts:
            for title, forms in titles.items():
                if (found := notices.unread(account).filter(title__in=forms).count()) != 1:
                    wrong.append(f"{account.login}: {found} avisos «{title}»")
    assert not wrong, "; ".join(wrong)


def check_les_activitats_destacades_i_les_seves_fotos(year):
    rows = demo_year.table("14.11")
    featured = {year.get("activity", r["Activitat"]).pk for r in rows if r["Destacada fins al"]}
    assert set(FeaturedActivity.objects.values_list("activity_ref", flat=True)) == featured
    shown = {row.activity_ref: row.photo for row in ActivityPhoto.objects.select_related("photo")}
    assert shown == {
        year.get("activity", r["Activitat"]).pk: year.get("photo", r["Foto"])
        for r in rows if r["Foto"]
    }  # fmt: skip
