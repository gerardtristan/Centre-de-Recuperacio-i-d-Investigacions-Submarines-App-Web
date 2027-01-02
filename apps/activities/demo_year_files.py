"""Fotos, adjunts i documents de les activitats del conjunt «any»
(docs/guies/dades-demo-any-activitats.md, 10.13 a 10.16)."""

from apps.core import business_settings, demo_documents, demo_images, demo_year

from . import card_photos, environment_photos, filings, research_documents
from .models import DiverCertification

MANAGER = "cursos-demo"
CARDS_ON = "15/12/2026"  # després de les homologacions de 8.1, que es van demanar sense foto


def plan(year):
    year.at(demo_year.START, "08:55", switch_on, year, environment_photos.SWITCH)
    year.at(CARDS_ON, "12:00", switch_on, year, card_photos.PHOTOS_KEY)
    # La taxa és de 0 €: amb un import, l'app encara no deixa demanar cap homologació.
    year.at(CARDS_ON, "12:00", switch_on, year, filings.FEES_KEY)
    for ref, row in enumerate(demo_year.table("10.14")):
        year.at(row["Dia"], "19:00", upload_document, year, row, ref)
        if row["Retirat"]:
            year.at(row["Retirat"], "19:00", withdraw_document, year, row, ref)
    days = {row["Codi"]: year.day(row["Dia"]) for row in demo_year.table("10.1")}
    for ref, row in enumerate(demo_year.table("10.15")):
        year.at(days[row["Codi"]], "22:30", upload_photo, year, row, ref)
        if row["Retirada"]:
            year.at(row["Retirada"], "19:00", retire_photo, year, row, ref)
    for row in demo_year.table("10.16"):
        year.at(row["Dia"], "20:00", upload_card, year, row)


def switch_on(year, key):
    business_settings.change(key, True, year.get("admin", "admin-demo"))


def upload(name):
    """El fitxer d'aquest nom, sigui un document (18) o una imatge (17)."""
    if name in demo_documents.catalogue():
        return demo_documents.upload(name)
    return demo_images.upload(name)


def upload_document(year, row, ref):
    activity, project = row["Activitat"], row["Projecte"]
    document = research_documents.upload(
        upload(row["Document"]), title=row["Títol"], by=year.get("admin", MANAGER),
        department=year.get("department", "Biologia i Medi Ambient"),
        activity=year.get("activity", activity) if activity else None,
        project=year.get("project", project) if project else None,
    )  # fmt: skip
    year.put("research_document", ref, document)


def withdraw_document(year, row, ref):
    research_documents.withdraw(
        year.get("research_document", ref), by=year.get("admin", MANAGER),
        reason=row["Retirat"].split(": ", 1)[1],
    )  # fmt: skip


def upload_photo(year, row, ref):
    by, people = year.get("admin", MANAGER), row["Hi surt gent"]
    photo = environment_photos.upload(
        year.get("activity", row["Codi"]), upload(row["Imatge"]), by=by, author="",
        author_person=year.get("person", row["Autor"]), usage_permission=True,
        shows_people=people != "No", people_consent=people == "Amb consentiment",
    )  # fmt: skip
    year.put("environment_photo", ref, photo)
    if row["Web"] == "Sí":
        environment_photos.mark_publishable(photo, by=by)


def retire_photo(year, row, ref):
    environment_photos.retire(
        year.get("environment_photo", ref), by=year.get("admin", MANAGER),
        reason=row["Retirada"].split(": ", 1)[1],
    )  # fmt: skip


def upload_card(year, row):
    """La de l'agència d'origen: les de la federació no en porten."""
    certification = DiverCertification.objects.get(
        person=year.get("person", row["Núm."]), agency__name="PADI"
    )
    for side, name in (("front", row["Anvers"]), ("back", row["Revers"])):
        if name:
            card_photos.upload(
                certification, side, upload(name), by=year.get("account", row["Núm."])
            )
