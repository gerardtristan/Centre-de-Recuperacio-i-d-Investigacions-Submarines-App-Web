"""ENC-172, primera part: «Com va» de l'alta de soci i d'una llicència, a les pantalles de debò:
l'inici, després d'enviar la sol·licitud i la fitxa de l'administració. La peça sola és a
`test_recorregut_enc172.py`. Només dades inventades."""

import datetime

import pytest
from django.conf import settings
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect

from apps.core import audit, charges
from apps.core.models import Charge, Department, Person
from apps.licences.models import Licence, LicenceType, ValidityRule
from apps.members import admissions
from apps.members.models import MemberRequest

from .conftest import login_admin, login_visitor
from .test_carnet_079 import login_personal

pytestmark = pytest.mark.e2e
ADMIN = settings.ADMIN_URL_PATH


def someone(first):
    return Person.objects.create(
        first_name=first, last_name="Inventada", origin=Person.Origin.WEB,
        contact_email=f"{first.lower()}@example.org",
    )  # fmt: skip


def a_join(builder, person):
    return MemberRequest.objects.create(
        kind=MemberRequest.Kind.JOIN, person=person, requested_type=builder.full,
        channel=MemberRequest.Channel.WEB, birth_date=datetime.date(1990, 5, 20),
    )  # fmt: skip


def a_licence(person):
    today = timezone.localdate()
    general = Department.objects.get(name=Department.GENERAL)
    charge = charges.create_charge(
        person, kind=Charge.Kind.LICENCE, amount_cents=9000, origin="licences",
        concept=f"Llicència anual inventada ({today.year})", department=general,
        cost_centre=general.cost_centres.get(name="Llicències"), by=audit.system("proves"),
    )  # fmt: skip
    kind = LicenceType.objects.create(
        name="anual inventada", category=LicenceType.Category.AMATEUR,
        validity_rule=ValidityRule.DAYS_365,
    )  # fmt: skip
    return Licence.objects.create(
        person=person, licence_type=kind, validity_rule=kind.validity_rule, starts_on=today,
        expires_on=today + datetime.timedelta(days=365), status=Licence.Status.REQUESTED,
        origin=Licence.Origin.CLUB, price_kind="member", price_cents=9000, charge=charge,
    )  # fmt: skip


def now(page):
    return page.locator(".recorregut [aria-current=step]")


def test_the_join_from_the_request_to_the_payment(page, live_server, builder, secretary, review):
    base = live_server.url
    person = someone("Laia")
    join = a_join(builder, person)
    login_personal(page, base, builder.personal(person))
    page.goto(f"{base}/")
    expect(now(page)).to_contain_text("Etapa 2 de 4, ara: Revisada")
    expect(page.locator(".recorregut-accio")).to_have_count(0)
    review("inici-alta-pendent")

    admissions.approve_join(join, by=secretary)
    page.goto(f"{base}/")
    expect(now(page)).to_contain_text("Etapa 3 de 4, ara: Quota pagada")
    action = page.get_by_role("region", name="Esperem una cosa teva")
    expect(page.locator("main .boto-principal")).to_have_count(1)  # D19
    review("inici-alta-pendent-de-pagar")
    action.get_by_role("link", name="Paga la quota").click()
    expect(page).to_have_url(base + reverse("payments:charge", args=[person.charges.get().pk]))


def test_a_rejected_join(page, live_server, builder, secretary, review):
    person = someone("Berta")
    admissions.reject_join(a_join(builder, person), by=secretary, reason="Nota interna inventada")
    login_personal(page, live_server.url, builder.personal(person))
    page.goto(f"{live_server.url}/")
    expect(page.locator(".recorregut")).to_contain_text("Etapa 2 de 2, rebutjada: Revisada")
    expect(page.get_by_text("Nota interna inventada")).to_have_count(0)
    expect(page.locator("main").get_by_role("link", name="Fes-te soci")).to_be_visible()
    review("inici-alta-rebutjada")


def test_a_requested_licence_and_the_administration(
    page, live_server, builder, secretary, member, review
):
    base = live_server.url
    a_licence(member.person)
    login_personal(page, base, builder.personal(member.person))
    page.goto(f"{base}/")
    expect(now(page)).to_contain_text("Etapa 2 de 4, ara: Pagada")
    expect(page.get_by_role("link", name="Paga la llicència")).to_be_visible()
    review("inici-llicencia-demanada")

    page.context.clear_cookies()
    waiting = someone("Clara")
    a_join(builder, waiting)
    to_pay = builder.approve(a_join(builder, someone("Dora")))
    login_admin(page, base, secretary.login)
    for path, stage, shot in (
        (f"socis/{member.pk}/", "Etapa 2 de 4, ara: Pagada", "fitxa-llicencia"),
        (f"socis/{to_pay.pk}/", "Etapa 3 de 4, ara: Quota pagada", "fitxa-alta-per-pagar"),
        (f"no-socis/{waiting.pk}/", "Etapa 2 de 4, ara: Revisada", "fitxa-no-soci"),
    ):
        page.goto(f"{base}/{ADMIN}/{path}")
        expect(now(page)).to_contain_text(stage)
        expect(page.locator(".recorregut-accio")).to_have_count(0)
        # Sense res que s'esperi, la targeta no deixa la columna dreta buida
        widths = page.locator(".recorregut").first.evaluate(
            "card => [card.offsetWidth, card.parentElement.clientWidth]"
        )
        assert widths[0] == widths[1], (path, widths)
        review(shot)

    key = "texts-members.recorregut-alta-revisada"
    page.goto(base + reverse("administration:setting_detail", args=["texts-members", key]))
    page.get_by_role("textbox").first.fill("Ho mirem cada dilluns.")
    page.get_by_role("button", name="Vista prèvia").click()
    expect(page.locator(".recorregut-etapes")).to_contain_text("Ho mirem cada dilluns.")
    review("ajustos-vista-previa-etapa")


def test_after_sending_my_request(page, live_server, texts, review):
    login_visitor(page, live_server.url)
    page.locator('[name="last_name"]').fill("Dorada Rap")
    with page.expect_response(lambda r: r.request.method == "POST"):
        page.locator('[name="birth_date"]').fill("1990-05-20")
        page.locator('[name="birth_date"]').dispatch_event("change")
    page.locator('[name="id_document"]').fill("12345678Z")
    page.locator('[name="phone"]').fill("600 000 001")
    page.locator("label", has=page.locator('[name="membership_type"]')).first.click()
    page.locator('[name="accept_privacy"]').check()
    page.locator('[name="accept_membership_terms"]').check()
    page.get_by_role("button", name="Envia la sol·licitud").click()
    expect(page.get_by_role("status")).to_contain_text("Sol·licitud enviada")
    expect(now(page)).to_contain_text("Etapa 2 de 4, ara: Revisada")
    review("sollicitud-enviada")
