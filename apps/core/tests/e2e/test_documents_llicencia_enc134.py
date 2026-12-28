"""ENC-134 (RN-M06-29) al navegador, de punta a punta: el club marca «Demana còpia del DNI», el soci
la puja des de «La meva llicència», la secretaria l'obre amb la marca d'aigua i, quan la llicència
queda vigent, el fitxer ja no hi és. Imatges i persones inventades."""

import datetime
import io

import pytest
from django.core.files.storage import storages
from django.urls import reverse
from PIL import Image, ImageDraw
from playwright.sync_api import expect

from apps.core.models import PrivateFile
from apps.licences.models import Licence, LicenceAttachment, LicenceType

from .conftest import PASSWORD, login_admin, make_admin

pytestmark = pytest.mark.e2e


@pytest.fixture
def private_files(transactional_db):
    """Si la prova falla a mig fer, cap document no queda per a les altres (com `test_rgpd`)."""
    yield
    left = LicenceAttachment.objects.all()
    left._raw_delete(left.db)
    for file in PrivateFile.objects.all():
        storages["private"].delete(file.storage_key)
    PrivateFile.objects.all().delete()


def photo():
    image = Image.new("RGB", (900, 560), "#d9e4ea")
    ImageDraw.Draw(image).rectangle((40, 40, 300, 380), fill="#8fa3ad")
    out = io.BytesIO()
    image.save(out, "JPEG")
    return {"name": "IMG_0001.jpg", "mimeType": "image/jpeg", "buffer": out.getvalue()}


def test_the_identity_copy_from_the_catalogue_to_its_erasure(
    page, live_server, builder, member, review, private_files
):
    annual = LicenceType.objects.create(
        name="Aficionat anual (inventat)", category="amateur", validity_rule="calendar_year"
    )
    licence = Licence.objects.create(
        person=member.person, licence_type=annual, validity_rule=annual.validity_rule,
        status="paid", origin="club", price_kind="member", price_cents=9000,
        starts_on=datetime.date(2026, 3, 15), expires_on=datetime.date(2026, 12, 31),
    )  # fmt: skip
    # Marcar la casella és de l'LC8 (tresoreria); obrir la còpia, de l'LC12 i el C2 (secretaria).
    club = make_admin("club.prova", "secretary", "treasurer")
    login_admin(page, live_server.url, club.login)
    page.goto(f"{live_server.url}{reverse('administration:licences_prices')}")
    page.get_by_role("row", name=annual.name).get_by_role("button", name="Demana-la").click()
    expect(page.get_by_text("Desat: aquest tipus demana la còpia del DNI.")).to_be_visible()
    review("llicencies-cataleg-documents")
    page.goto(f"{live_server.url}{reverse('administration:licences')}")
    expect(page.get_by_role("row", name="Inventat")).to_contain_text("Falta la còpia del DNI")
    review("llicencies-llistat-falta-dni")
    session = page.context.cookies()

    page.context.clear_cookies()
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(builder.personal(member.person).login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    expect(page.get_by_role("button", name="Surt").first).to_be_visible()
    page.goto(f"{live_server.url}{reverse('licences:mine')}")
    expect(page.get_by_text("S'esborra sola quan la llicència és vigent")).to_be_visible()
    review("la-meva-llicencia-falta-dni")
    page.get_by_role("link", name="Puja la còpia del DNI").click()
    review("documents-soci-buit")
    page.get_by_role("button", name="Puja el document").click()
    expect(page.get_by_role("heading", name="Hi ha 1 error")).to_be_visible()
    expect(page.get_by_label("Quin document és?")).to_contain_text("Document d'identitat")
    page.get_by_label("Foto o PDF").set_input_files(photo())
    page.get_by_role("button", name="Puja el document").click()
    expect(page.get_by_text("Document desat, xifrat.")).to_be_visible()
    expect(page.get_by_text("Falta la còpia del DNI")).to_have_count(0)
    page.get_by_label("Quin document és?").select_option(label="Foto de la llicència")
    page.get_by_label("Foto o PDF").set_input_files(photo())
    page.get_by_role("button", name="Puja el document").click()
    expect(page.get_by_role("row")).to_have_count(3)
    page.locator("summary", has_text="Retira").first.click()
    dialog = page.get_by_role("dialog", name="Vols retirar aquest document?")
    expect(dialog).to_be_visible()
    review("documents-soci-retira")
    label = dialog.locator("label")  # «obligatori» no es llegeix com a part del nom del camp
    tag = label.locator(".etiqueta-obligatori")
    color = "element => getComputedStyle(element).color"
    assert tag.evaluate(color) != label.evaluate(color)
    dialog.get_by_label("Motiu de la retirada").fill("Borrosa (inventat)")
    dialog.get_by_role("button", name="Sí, retira'l").click()
    expect(page.get_by_text("Document retirat: el fitxer s'ha esborrat.")).to_be_visible()

    page.context.clear_cookies()
    page.context.add_cookies(session)
    detail = reverse("administration:member_detail", args=[member.pk])
    page.goto(f"{live_server.url}{detail}?obre=documents")
    section = page.locator("#documents")
    expect(section).to_contain_text("1 document")
    review("fitxa-soci-documents")
    section.get_by_role("link", name="Puja o retira documents").click()
    expect(page.get_by_text("Borrosa (inventat)")).to_be_visible()
    review("documents-administracio")
    identity = page.get_by_role("row", name="Document d'identitat")  # com el dibuix d2
    expect(identity.get_by_role("rowheader")).to_contain_text("la persona titular")
    boxes = [identity.locator(css).bounding_box() for css in ("a.boto", "summary")]
    assert abs(boxes[0]["y"] - boxes[1]["y"]) < 4  # «Obre» i «Retira», de costat
    copy = page.get_by_role("row", name="Document d'identitat").get_by_role("link", name="Obre")
    address = copy.get_attribute("href")
    copy.click()
    expect(page.locator("img")).to_be_visible()
    page.screenshot(path=".e2e-captures/enc134-marca-daigua.png")
    served = page.request.get(f"{live_server.url}{address}")
    marked = Image.open(io.BytesIO(served.body())).convert("L")
    assert marked.crop((400, 400, 900, 560)).getextrema()[0] < 180  # el fons era llis i clar

    page.goto(f"{live_server.url}{reverse('administration:licences_activate', args=[licence.pk])}")
    page.get_by_label("Número federatiu").fill("F-0001")
    page.get_by_role("button", name="Sí, deixa-la vigent").click()
    expect(page.get_by_text("Llicència vigent.")).to_be_visible()
    assert page.request.get(f"{live_server.url}{address}").status == 404
    page.goto(f"{live_server.url}{reverse('administration:licence_documents', args=[licence.pk])}")
    row = page.get_by_role("row", name="Document d'identitat")
    expect(row).to_contain_text("El tràmit ja no el necessita.")
    expect(row.get_by_role("link", name="Obre")).to_have_count(0)
    review("documents-administracio-esborrat")
    assert LicenceAttachment.objects.filter(file__isnull=False).count() == 0


def test_a_homologation_asks_for_the_copy(
    page, live_server, builder, member, secretary, review, private_files
):
    """Amb l'ajust `activities.filing_identity_copy` encès: l'avís a «Les meves titulacions» i a la
    fitxa de l'homologació; la secretaria obre la còpia."""
    from apps.activities import catalogue, filings
    from apps.activities.models import CertificationAgency
    from apps.activities.tests.test_filings import padi_cert, setting
    from apps.licences.documents import FILING_KEY

    setting(FILING_KEY, True, builder.admin)
    level = catalogue.create_level(
        by=make_admin("cursos.prova", "courses_manager"), name="Open Water (inventat)", rank=10,
        agency=CertificationAgency.objects.get(name="PADI"),
    )  # fmt: skip
    account = builder.personal(member.person)
    filing = filings.request_homologation(padi_cert(member.person, level), by=account)
    page.goto(f"{live_server.url}/entrar/")
    page.get_by_label("Correu electrònic").fill(account.login)
    page.get_by_label("Contrasenya").fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    expect(page.get_by_role("button", name="Surt").first).to_be_visible()
    page.goto(f"{live_server.url}{reverse('activities:my_certifications')}")
    review("titulacions-falta-dni")
    page.get_by_role("link", name="Puja la còpia del DNI").click()
    page.get_by_label("Foto").set_input_files(photo())
    page.get_by_role("button", name="Puja el document").click()
    expect(page.get_by_text("Document desat, xifrat.")).to_be_visible()
    review("homologacio-dni-soci")

    page.context.clear_cookies()
    login_admin(page, live_server.url, secretary.login)
    page.goto(f"{live_server.url}{reverse('administration:filing_detail', args=[filing.pk])}")
    review("homologacio-fitxa-dni")
    page.get_by_role("link", name="Còpia del DNI").click()
    page.get_by_role("link", name="Obre").click()
    expect(page.locator("img")).to_be_visible()
