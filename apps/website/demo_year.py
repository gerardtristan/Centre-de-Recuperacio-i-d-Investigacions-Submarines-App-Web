"""Web del conjunt «any» (docs/guies/dades-demo-any.md, apartat 14): pàgines, menú i fotos com el
conjunt de proves, notícies, butlletí, missatges de contacte i els avisos que l'app no crea sola.

Encén les fotos de la web (P-1130 B: només les del repositori, `demo_data.PHOTOS`), el butlletí i
el formulari de contacte (apagats d'inici: P-42 i P-486), que sense això no es podrien provar, i
dona els missatges al Responsable de comunicació (apartats 2.1 i 15). Aquesta ordre no corre mai a
producció (`seed_demo_data.check_can_run`)."""

import datetime
import re

from django.urls import reverse
from django.utils.text import slugify

from apps.core import audit, business_settings, consents, demo_year, notices, permission_matrix
from apps.core.models import Role
from apps.core.permission_catalog import SCOPE_ALL

from . import contact, demo_data, initial_pages, news, newsletter
from .admin_views import ACTION_REASON
from .models import ContactReason, NewsletterSubscription

EDITOR, ADMIN = "comunicacio-demo", "admin-demo"
ORIGIN_IP = "192.0.2.1"  # reservada per a documentació (RFC 5737)
SUBSCRIBED = "15/09/2025"  # els que ja eren socis; la resta, l'endemà de l'alta
# El document no diu el motiu de cada missatge ni la resposta: aquí, per qui l'envia. L'app no té
# l'estat «Llegit»: aquell missatge queda tancat, i els nous són els dos del document.
CONTACTS = {
    "Alícia Montes": ("Cursos", "Bon dia, Alícia. En fem durant l'any, a la piscina i al mar: els "
                      "trobaràs a «Activitats» quan s'obrin les inscripcions."),
    "Hèctor Lozano": ("Sortides", "Bon dia, Hèctor. Sí: et podem reconèixer el nivell. Per venir "
                      "a les sortides cal ser soci i tenir la llicència vigent."),
    "Pilar Escudé": ("Altres", "Moltes gràcies, Pilar. I tant que ens interessen: passa per la "
                     "seu quan vulguis i les mirem amb el Departament d'Història."),
    "Clara Noguera": ("Cursos", "Contestat per telèfon."),
    "Biel Castells": ("Altres", ""),
    "Joel Batalla": ("Cursos", ""),
}  # fmt: skip
# On porta l'avís de cada compte (14.4).
NOTICE_URLS = {
    "secretaria-demo": "administration:join_requests",
    "tresorer-demo": "administration:home",
    "cursos-demo": "administration:activities",
    "material-demo": "administration:equipment_inventory",
    "instructor-demo": "administration:attendance_sessions",
    EDITOR: "administration:website_contact",
}


def plan(year):
    year.at(demo_year.START, "08:45", open_site, year)
    for row in demo_year.table("14.1"):
        year.at(row["Data"], demo_year.DEFAULT_TIME, publish_news, year, row)
    _plan_subscribers(year)
    for row in demo_year.table("14.2"):
        year.at(row["Data"], demo_year.DEFAULT_TIME, write_newsletter, year, row)
    for row in demo_year.table("14.3"):
        year.at(row["Data"], "11:00", receive_message, year, row)
    year.at(year.today, "23:00", leave_notices, year)


def open_site(year):
    """Fotos, pàgines i menú (comunicació) i la publicació i els interruptors (administració)."""
    editor, admin = year.get("admin", EDITOR), year.get("admin", ADMIN)
    photos = demo_data.load_photos(editor)
    for name, asset in photos.items():
        year.put("photo", name, asset)
    initial_pages.load(editor, {name: str(asset.key) for name, asset in photos.items()})
    demo_data.publish_initial_pages(admin, allowed=True)
    for switch in (newsletter.ENABLED, contact.ENABLED):
        business_settings.change(switch, True, admin, "Dades de demostració")
    _give_messages_to_communications(admin)


def _give_messages_to_communications(admin):
    role = Role.objects.get(code=Role.Code.COMMUNICATIONS_MANAGER)
    cells = permission_matrix.current_cells() | {(role.code, contact.PERMISSION): SCOPE_ALL}
    permission_matrix.save(
        cells, by=admin, note="Comunicació respon els missatges de la web.",
        base_version=permission_matrix.latest_version(),
    )  # fmt: skip
    for reason in ContactReason.objects.all():
        reason.roles.add(role)
        audit.record(ACTION_REASON, actor=admin, target=reason, details={"role_added": role.code})


# --- Notícies (14.1) --------------------------------------------------------------------------


def publish_news(year, row):
    editor = year.get("admin", EDITOR)
    item = news.save_news(
        None, actor=editor, title=row["Títol"], slug=slugify(row["Títol"])[:80],
        date=year.day(row["Data"]), body=row["Text"],
        image=year.get("photo", row["Imatge"]) if row["Imatge"] else None,
    )  # fmt: skip
    if row["Estat"] == "Esborrany":
        return
    news.publish(item, actor=editor)
    if retired := re.match(r"Retirada el (\S+), «(.+)»", row["Estat"]):
        day, reason = retired.groups()
        year.at(day, demo_year.DEFAULT_TIME, news.retire, item, actor=editor, reason=reason)


# --- Butlletí (14.2) --------------------------------------------------------------------------


def _plan_subscribers(year):
    lists = re.search(
        r"confirmats: (.+?)\. Pendents de confirmar: (.+?)\. De baixa: (.+?), el (\S+)\.",
        demo_year.text("14.2"),
    )
    confirmed, pending, gone = (re.findall(r"G?\d+", codes) for codes in lists.groups()[:3])
    members = {row["Núm."]: row for row in demo_year.table("4")}
    emails = {code: row["Correu"] for code, row in members.items()}
    emails |= {row["Ref."]: row["Correu"] for row in demo_year.table("7")}
    for code in confirmed + gone:
        day = year.day(SUBSCRIBED)
        if code in members:
            day = max(day, year.day(members[code]["Alta"]) + datetime.timedelta(days=1))
        year.at(day, "20:00", subscribe, emails[code], confirmed=True)
    for code in pending:
        year.at("D−1", "20:00", subscribe, emails[code], confirmed=False)
    for code in gone:
        year.at(lists[4], "20:00", unsubscribe, emails[code])


def subscribe(email, *, confirmed):
    text = consents.current_text(newsletter.TEXT_KIND)
    subscription, needs_confirmation = newsletter.subscribe(email, legal_text=text)
    if needs_confirmation:
        newsletter.send_confirmation(subscription)
        if confirmed:
            newsletter.confirm(subscription.token)


def unsubscribe(email):
    newsletter.unsubscribe(NewsletterSubscription.objects.get(email=email).token)


def write_newsletter(year, row):
    editor = year.get("admin", EDITOR)
    draft = newsletter.save_draft(
        actor=editor, subject=row["Assumpte"], body=_with_titles(row["Contingut"])
    )
    if row["Estat"] == "Enviat":
        newsletter.send(draft, actor=editor)


def _with_titles(text):
    """«F01» és un codi del document: a l'app hi va el títol de l'activitat."""
    rows = demo_year.table("9") + demo_year.table("10.1") + demo_year.table("11")
    titles = {row["Codi"]: f"«{row['Títol']}»" for row in rows}
    return re.sub(r"\b[A-Z]\d\d\b", lambda code: titles.get(code[0], code[0]), text)


# --- Contacte (14.3) i avisos (14.4) ----------------------------------------------------------


def receive_message(year, row):
    reason, answer = CONTACTS[row["De"]]
    person = next(r for r in demo_year.table("7") if r["Nom i cognoms"].startswith(row["De"]))
    message = contact.submit(
        {
            "reason": ContactReason.objects.get(name=reason),
            "name": row["De"], "email": person["Correu"], "body": row["Missatge"],
        },
        ip=ORIGIN_IP, privacy_text=consents.current_text("privacy"),
    )  # fmt: skip
    next_day = year.day(row["Data"]) + datetime.timedelta(days=1)
    editor = year.get("admin", EDITOR)
    if row["Estat"] == "Respost":
        year.at(next_day, "10:00", contact.reply, message, actor=editor, answer=answer)
    elif row["Estat"] == "Llegit":
        year.at(next_day, "10:00", contact.close, message, actor=editor, reason=answer)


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
                if notices.unread(account).filter(title=sent).exists():
                    continue
                notices.create(account, title, url=reverse(url))
