"""Les il·lustracions i els documents del conjunt «any» (taules 17 i 18 de la guia): cap fila sense
fitxer ni cap fitxer sense fila, i tot passa pels validadors de pujada de l'app."""

import csv
import hashlib
import io

import openpyxl
import pytest
from PIL import Image

from apps.activities import research_documents
from apps.activities.environment_photos import PHOTO_TYPES
from apps.core import demo_documents, demo_images, files
from apps.expenses.documents import DOCUMENT_TYPES
from apps.website import pdf_clean

ON_DISK = sorted(demo_images.ROOT.rglob("*.*"))
DOCUMENTS = list(demo_documents.catalogue())


def test_cada_imatge_te_una_fila_i_cada_fila_una_imatge():
    images = demo_images.catalogue().values()
    assert sorted(image.path for image in images) == ON_DISK
    for image in images:
        assert image.alt_text and image.caption and image.folder and image.tags and image.serves
        assert len(image.alt_text) <= 300  # el màxim de la fototeca
    for texts in ([i.alt_text for i in images], [i.caption for i in images]):
        assert len(set(texts)) == len(texts)


def test_cap_imatge_repetida_i_pes_total_raonable():
    hashes = {hashlib.sha256(path.read_bytes()).hexdigest() for path in ON_DISK}
    assert len(hashes) == len(ON_DISK)
    assert sum(path.stat().st_size for path in ON_DISK) < 20 * 1024 * 1024
    for path in ON_DISK:
        with Image.open(path) as image:
            assert min(image.size) >= 600 and not image.getexif()


def test_les_imatges_es_troben_pel_que_serveixen():
    assert "mero" in demo_images.matching("Mero")
    assert len(demo_images.matching("ullastres")) >= 3
    assert demo_images.matching("no hi és") == []


def test_una_imatge_passa_pel_validador_mes_estricte():
    uploaded = demo_images.upload("mero")
    assert files.validate_upload(uploaded, allowed=PHOTO_TYPES) == "image/jpeg"
    assert demo_images.upload("mero").read() == uploaded.read()


def test_pocs_documents_i_cap_de_repetit():
    assert len(DOCUMENTS) <= 40
    assert len({demo_documents.content(name) for name in DOCUMENTS}) == len(DOCUMENTS)


@pytest.mark.parametrize("name", DOCUMENTS)
def test_cada_document_passa_pels_validadors(name):
    kind = demo_documents.catalogue()[name]["Format"]
    content_type = demo_documents.FORMATS[kind][1]
    activity_file = files.ACTIVITY_FILE_TYPES
    uploaded = demo_documents.upload(name)
    assert files.validate_upload(uploaded, allowed=activity_file) == content_type
    if kind == "PDF":  # factures, estudis, llicències i ajuts
        for allowed in (DOCUMENT_TYPES, research_documents.DOCUMENT_TYPES, files.UPLOAD_TYPES):
            files.validate_upload(demo_documents.upload(name), allowed=allowed)


def test_el_mateix_text_dona_els_mateixos_bytes():
    lines = ["Una línia (amb parèntesis) i 3,00 €", "Peça; 2,50; sí"]
    for make, _type in demo_documents.FORMATS.values():
        assert make("Títol & prova", lines) == make("Títol & prova", lines)


def test_l_avis_es_llegeix_a_cada_format():
    notice = demo_documents.NOTICE
    assert notice.encode() in pdf_clean.clean(demo_documents.content("estatuts"))
    assert notice.encode() in demo_documents.content("ordre-del-dia")  # paquet sense comprimir
    sheet = openpyxl.load_workbook(io.BytesIO(demo_documents.content("ajut-pressupost"))).active
    assert sheet["A1"].value == notice
    assert sheet["D5"].value == 1680
    text = demo_documents.content("dades-cens").decode("utf-8-sig")
    rows = list(csv.reader(text.splitlines(), delimiter=";"))
    assert rows[0] == [notice]
    assert rows[3] == ["Espècie", "Individus", "Fondària (m)"]
