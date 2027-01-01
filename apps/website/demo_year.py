"""Web del conjunt «any» (docs/guies/dades-demo-any-web.md, apartat 14): notícies, butlletí,
missatges de contacte, biblioteca, ajuda i els avisos que l'app no crea sola. Les pàgines, el menú
i la capçalera són a `demo_year_pages`.

Encén les fotos de la web (P-1130 B: només les del repositori, `demo_data.PHOTOS`), el butlletí,
el formulari de contacte, els PDF i els correus per fer-se soci, i més endavant l'excepció de
client: apagats d'inici, sense això no es podrien provar. Aquesta ordre no corre mai a producció
(`seed_demo_data.check_can_run`)."""

import datetime
import re
from fnmatch import fnmatch

from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from apps.core import (
    audit,
    business_settings,
    consents,
    demo_documents,
    demo_images,
    demo_year,
    notices,
    permission_matrix,
)
from apps.core.models import Role
from apps.core.permission_catalog import SCOPE_ALL, SCOPE_OWN_PAGES

from . import (
    clients,
    contact,
    demo_data,
    demo_year_pages,
    featured,
    help,
    initial_pages,
    join_emails,
    media,
    news,
    newsletter,
    pages,
    photo_library,
    photo_placing,
)
from .admin_views import ACTION_REASON
from .models import ContactReason, MediaAsset, MediaFolder, NewsletterSubscription

EDITOR, ADMIN, HISTORY = "comunicacio-demo", "admin-demo", "historia-demo"
ORIGIN_IP = "192.0.2.1"  # reservada per a documentació (RFC 5737)
HISTORY_REASON = "Història i arxiu"
# On porta l'avís de cada compte (14.4).
NOTICE_URLS = {
    "secretaria-demo": "administration:join_requests",
    "tresorer-demo": "administration:home",
    "cursos-demo": "administration:activities",
    "material-demo": "administration:equipment_inventory",
    "instructor-demo": "administration:attendance_sessions",
    EDITOR: "administration:website_contact",
    HISTORY: "administration:website_contact",
}


def plan(year):
    year.at(demo_year.START, "08:45", open_site, year)
    year.at("01/10/2026", "08:00", turn_on, year, clients.SWITCH)
    for row in demo_year.table("14.1"):
        year.at(row["Data"], demo_year.DEFAULT_TIME, publish_news, year, row)
    subscriptions, newsletters = demo_year.tables("14.2")
    _plan_subscribers(year, subscriptions)
    for row in newsletters:
        year.at(row["Data"], demo_year.DEFAULT_TIME, write_newsletter, year, row)
    messages, _reasons, consultations = demo_year.tables("14.3")
    for row in messages:
        year.at(row["Data"], "11:00", receive_message, year, row)
    for row in consultations:
        year.at(row["Data"], "12:00", consult_blocked, year, row)
    _plan_library(year)
    year.at("04/09/2024", "10:00", write_questions, year)
    year.at("10/10/2024", "10:00", write_tutorials, year)
    for row in demo_year.table("14.11"):
        year.at(row["Data"], "13:00", show_activity, year, row)
    demo_year_pages.plan(year)
    year.at(year.today, "23:00", leave_notices, year)


def open_site(year):
    """Fotos, pàgines i menú (comunicació) i la publicació i els interruptors (administració)."""
    editor, admin = year.get("admin", EDITOR), year.get("admin", ADMIN)
    photos = demo_data.load_photos(editor)
    for name, asset in photos.items():
        year.put("photo", name, asset)
    initial_pages.load(editor, {name: str(asset.key) for name, asset in photos.items()})
    demo_data.publish_initial_pages(admin, allowed=True)
    for switch in (newsletter.ENABLED, contact.ENABLED, media.PDF_SWITCH, join_emails.ENABLED):
        turn_on(year, switch)
    _give_permissions(admin)


def turn_on(year, switch):
    business_settings.change(switch, True, year.get("admin", ADMIN), "Dades de demostració")


def _give_permissions(admin):
    """Comunicació i Història reben missatges (14.3), i Història porta les pàgines que se li
    assignen (14.8)."""
    roles = {
        str(role): role
        for role in Role.objects.filter(
            code__in=(Role.Code.COMMUNICATIONS_MANAGER, Role.Code.HISTORY_DEPARTMENT)
        )
    }
    communications = next(r for r in roles.values() if r.code == Role.Code.COMMUNICATIONS_MANAGER)
    cells = {(role.code, contact.PERMISSION): SCOPE_ALL for role in roles.values()} | {
        (Role.Code.HISTORY_DEPARTMENT.value, code): SCOPE_OWN_PAGES
        for code in (pages.PERMISSION, pages.PUBLISH_PERMISSION)
    }
    permission_matrix.save(
        permission_matrix.current_cells() | cells, by=admin,
        note="Comunicació respon els missatges de la web i Història porta les seves pàgines.",
        base_version=permission_matrix.latest_version(),
    )  # fmt: skip
    for order, row in enumerate(demo_year.tables("14.3")[1], start=10):
        reason = ContactReason.objects.create(
            name=row["Motiu"], active=row["Actiu"] == "Sí", order=order
        )
        reason.roles.add(roles[row["Rols"]])
    for reason in ContactReason.objects.all():
        reason.roles.add(communications)
        names = sorted(str(role) for role in reason.roles.all())
        audit.record(ACTION_REASON, actor=admin, target=reason, details={"roles": names})


# --- Notícies (14.1) --------------------------------------------------------------------------


def publish_news(year, row):
    editor = year.get("admin", EDITOR)
    item = news.save_news(
        None, actor=editor, title=row["Títol"], slug=slugify(row["Títol"])[:80],
        date=year.day(row["Data"]), body=row["Text"].replace("<br>", "\n\n"),
        image=year.get("photo", row["Imatge"]) if row["Imatge"] else None,
    )  # fmt: skip
    if row["Estat"] == "Esborrany":
        return
    news.publish(item, actor=editor)
    if retired := re.match(r"Retirada el (\S+), «(.+)»", row["Estat"]):
        day, reason = retired.groups()
        year.at(day, demo_year.DEFAULT_TIME, news.retire, item, actor=editor, reason=reason)


# --- Butlletí (14.2) --------------------------------------------------------------------------


def _plan_subscribers(year, rows):
    members = {row["Núm."]: row for row in demo_year.table("4")}
    emails = {code: row["Correu"] for code, row in members.items()}
    emails |= {row["Ref."]: row["Correu"] for row in demo_year.table("7")}
    followups = {year.today}
    for row in rows:
        for code in row["Qui"].split(", "):
            day = year.day(row["Data"])
            if code in members:  # qui encara no era soci, l'endemà de l'alta
                day = max(day, year.day(members[code]["Alta"]) + datetime.timedelta(days=1))
            if row["Estat"] == "Avís tancat":
                year.at(day, "20:00", dismiss_notice, year, code)
                continue
            confirmed = row["Estat"] != "Pendent"
            year.at(day, "20:00", subscribe, emails[code], confirmed=confirmed)
            followup = day + datetime.timedelta(days=8)
            if code.startswith("G") and confirmed and followup < year.today:
                followups.add(followup)
            if preference := re.match("Preferència: (.+)", row["Nota"]):
                year.at(day, "20:30", prefer, emails[code], preference[1])
            if left := re.match(r"Baixa el (\S+)", row["Nota"]):
                year.at(left[1], "20:00", unsubscribe, emails[code])
    # La tasca diària de l'app, només quan hi pot haver un seguiment per enviar.
    for day in sorted(followups):
        year.at(day, "21:00", join_emails.send_followups)


def subscribe(email, *, confirmed):
    text = consents.current_text(newsletter.TEXT_KIND)
    subscription, needs_confirmation = newsletter.subscribe(email, legal_text=text)
    if needs_confirmation:
        newsletter.send_confirmation(subscription)
        if confirmed:
            newsletter.confirm(subscription.token)


def _token(email):
    return NewsletterSubscription.objects.get(email=email).token


def prefer(email, choice):
    newsletter.set_preference(_token(email), choice)


def unsubscribe(email):
    newsletter.unsubscribe(_token(email))


def dismiss_notice(year, code):
    newsletter.dismiss_member_notice(year.get("account", code))


def write_newsletter(year, row):
    editor = year.get("admin", EDITOR)
    draft = newsletter.save_draft(
        actor=editor,
        subject=row["Assumpte"],
        body=_with_titles(row["Contingut"]).replace("<br>", "\n"),
    )
    if row["Estat"].startswith("Enviat"):
        without = re.findall("sense «(.+?)»", row["Estat"])
        chosen = [p for p in newsletter.preference_counts(editor) if p not in without]
        newsletter.send(draft, actor=editor, preferences=chosen)


def _with_titles(text):
    """«F01» és un codi del document: a l'app hi va el títol de l'activitat."""
    rows = demo_year.table("9") + demo_year.table("10.1") + demo_year.table("11")
    titles = {row["Codi"]: f"«{row['Títol']}»" for row in rows}
    return re.sub(r"\b[A-Z]\d\d\b", lambda code: titles.get(code[0], code[0]), text)


# --- Contacte (14.3) --------------------------------------------------------------------------


def receive_message(year, row):
    message = contact.submit(
        {
            "reason": ContactReason.objects.get(name=row["Motiu"]),
            "name": row["De"], "email": row["Correu"], "body": row["Missatge"],
        },
        ip=ORIGIN_IP, privacy_text=consents.current_text("privacy"),
    )  # fmt: skip
    next_day = year.day(row["Data"]) + datetime.timedelta(days=1)
    actor = year.get("admin", HISTORY if row["Motiu"] == HISTORY_REASON else EDITOR)
    if row["Estat"] == "Respost":
        year.at(next_day, "10:00", contact.reply, message, actor=actor, answer=row["Resposta"])
    elif row["Estat"] == "Tancat":
        year.at(next_day, "10:00", contact.close, message, actor=actor, reason=row["Resposta"])


def consult_blocked(year, row):
    message = contact.blocked().get(name=row["De"])
    contact.consult_blocked(
        message, by=year.get("admin", ADMIN), reason=row["Motiu de la consulta"]
    )


# --- Biblioteca (14.5) -------------------------------------------------------------------------


def _plan_library(year):
    folders, photos, drawings, files = demo_year.tables("14.5")
    year.at("02/09/2024", "10:00", sort_photos, year, folders)
    for row in photos:
        fact = retire_photo if row["Què li passa"].startswith("Retirada") else upload_unchecked
        year.at(row["Data"], "10:00", fact, year, row)
    for row in drawings:
        year.at(row["Data"], "10:00", upload_drawings, year, row)
    for row in files:
        year.at(row["Data"], "10:00", upload_file, year, row)


def sort_photos(year, rows):
    editor = year.get("admin", EDITOR)
    photos = {name: pk for (kind, name), (_model, pk) in year._refs.items() if kind == "photo"}
    for row in rows:
        folder = photo_library.save_folder(None, row["Carpeta"], actor=editor)
        patterns = row["Fotos"].split(", ")
        keys = [pk for name, pk in photos.items() if any(fnmatch(name, p) for p in patterns)]
        found = MediaAsset.objects.filter(pk__in=keys)
        photo_library.move(found, folder, actor=editor)
        for asset in found:
            photo_library.save(asset, actor=editor, tags=row["Etiquetes"].split(", "))


def retire_photo(year, row):
    reason = re.match("Retirada, «(.+)»", row["Què li passa"])[1]
    photo_library.retire(
        year.get("photo", row["Foto"]), actor=year.get("admin", EDITOR), reason=reason,
        confirmed=True,
    )  # fmt: skip


def _upload_drawing(year, name, folders, **details):
    drawing, editor = demo_images.get(name), year.get("admin", EDITOR)
    if drawing.folder not in folders:
        folders[drawing.folder] = photo_library.save_folder(None, drawing.folder, actor=editor)
    asset = photo_library.add(
        demo_images.upload(name), actor=editor, alt_text=drawing.alt_text, shows_people=False,
        folder=folders[drawing.folder], tags=drawing.tags, **details,
    )  # fmt: skip
    year.put("photo", name, asset)


def _folders():
    return {folder.name: folder for folder in MediaFolder.objects.all()}


def upload_drawings(year, row):
    folders, patterns = _folders(), row["Il·lustracions"].split(", ")
    for name in demo_images.catalogue():
        if any(fnmatch(name, pattern) for pattern in patterns):
            _upload_drawing(
                year, name, folders, author="C.R.I.S.", licence_note="Il·lustració pròpia"
            )


def upload_unchecked(year, row):
    """Sense autor ni permís, la foto és a la biblioteca però no es pot publicar."""
    _upload_drawing(year, row["Foto"], _folders())


def upload_file(year, row):
    asset = media.upload(
        demo_documents.upload(row["Fitxer"]), actor=year.get("admin", EDITOR), alt_text=row["Text"],
        shows_people=False, author="C.R.I.S.", licence_note="Document propi del club",
    )  # fmt: skip
    year.put("photo", row["Fitxer"], asset)


# --- Destacades (14.11) -----------------------------------------------------------------------


def show_activity(year, row):
    """Destacada a la web, amb la foto de la biblioteca, o només una de les dues coses."""
    activity, until = year.get("activity", row["Activitat"]), row["Destacada fins al"]
    if until:
        featured.add(
            activity.pk, actor=year.get("admin", EDITOR), visible_from=timezone.localdate(),
            visible_until=None if until == "Sense límit" else year.day(until),
        )  # fmt: skip
    if row["Foto"]:
        photo = year.get("photo", row["Foto"])
        photo_placing.in_activity(year.get("admin", "cursos-demo"), str(photo.key), activity.pk)


# --- Ajuda (14.10) -----------------------------------------------------------------------------


def write_questions(year):
    editor, topics = year.get("admin", EDITOR), {}
    for order, row in enumerate(demo_year.tables("14.10")[0], start=1):
        name = row["Tema"]
        if name not in topics:
            topics[name] = help.save_topic(None, actor=editor, name=name, order=len(topics) + 1)
            year.put("faq_topic", name, topics[name])
        entry = help.save_entry(
            None, actor=editor, topic=topics[name], question=row["Pregunta"],
            answer=row["Resposta"], order=order, published=row["Estat"] != "Esborrany",
        )  # fmt: skip
        if retired := re.match(r"Retirada el (\S+)", row["Estat"]):
            year.at(retired[1], "10:00", help.save_entry, entry, actor=editor, published=False)


def write_tutorials(year):
    editor = year.get("admin", EDITOR)
    for order, row in enumerate(demo_year.tables("14.10")[1], start=1):
        help.save_tutorial(
            None, actor=editor, title=row["Títol"], slug=slugify(row["Títol"])[:80],
            steps=row["Passos"].replace("<br>", "\n"), screen_code=row["Pantalla"], order=order,
            image=year.get("photo", row["Imatge"]) if row["Imatge"] else None,
            published=row["Estat"] == "Publicat",
        )  # fmt: skip


# --- Avisos (14.4) ------------------------------------------------------------------------------


def leave_notices(year):
    """Els avisos de 14.4 que cap servei no crea. Les revisions de material hi surten soles
    (`equipment.reviews.send_due_notices`), i també el recordatori d'una activitat si ja toca."""
    for row in demo_year.table("14.4"):
        who = row["Per a"]
        accounts = [("admin", who)] if who in NOTICE_URLS else [
            ("account", number) for number in re.findall(r"\d+", who)
        ]  # fmt: skip
        for text in _with_titles(row["Avís"]).split("; "):
            if re.search(r"revisió vençuda|vencen", text):
                continue
            title = text[0].upper() + text[1:]
            url = NOTICE_URLS.get(who) or (
                "licences:mine" if "Llicència" in title else "activities:mine"
            )
            activity = re.search(r"Recordatori de «(.+)»", title)
            for kind, code in accounts:
                account = year.get(kind, code)
                sent = f"Recordatori: {activity[1]}" if activity else title
                # Un avís antic amb el mateix títol no compta: és d'una altra activitat.
                recent = timezone.now() - demo_year.NOTICES_READ_AFTER
                if notices.unread(account).filter(title=sent, created_at__gte=recent).exists():
                    continue
                notices.create(account, title, url=reverse(url))
