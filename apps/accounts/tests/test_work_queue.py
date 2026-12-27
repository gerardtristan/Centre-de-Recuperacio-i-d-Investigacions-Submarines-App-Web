"""T-DX-334 (fase C del mapa de funcions; P-1121 A): la cua de feina de l'Inici d'administració.
Cada perfil veu xifres que porten a la llista on s'atenen, només amb el permís de la pantalla de
destí; una xifra a 0 no surt; els perfils amb la cua sencera ja no veuen el menú en targetes. Només
dades inventades."""

import datetime
import re

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.activities import filings
from apps.activities.tests.helpers import a_member
from apps.activities.tests.test_filings import levels, padi_cert  # noqa: F401 (fixture)
from apps.core.models import ErasureRequest, LegalText, Role
from apps.core.tests.conftest import main_of, make_admin  # noqa: F401 (fixture)
from apps.core.tests.test_guest_links import admin_client
from apps.licences import imports
from apps.licences.models import Licence, LicenceType
from apps.members.fee_rules import local_today
from apps.members.models import LicenceRecord, Member, MemberRequest
from apps.members.tests.test_admissions import a_person, a_request, a_type
from apps.members.tests.test_cards import make_member as a_fee_member
from apps.members.tests.test_instalments_049 import annual
from apps.members.tests.test_roster import make_member, remove_permission
from apps.payments.models import DirectDebitRemittance
from apps.treasury.tests.test_reconciliation import lines
from apps.website.models import ContactMessage, ContactReason, Page

pytestmark = pytest.mark.django_db
HOME = reverse("administration:home")
R = Role.Code
ITEM = re.compile(r'<li class="es-pendent"><a href="([^"]+)"><b>(\d+)</b> <span>([^<]+)</span>')


def home(account):
    response = admin_client(account).get(HOME)
    assert response.status_code == 200
    return main_of(response.content.decode())


def queue(account):
    """Les xifres de la cua: text -> (xifra, adreça)."""
    return {text: (int(number), url) for url, number, text in ITEM.findall(home(account))}


def a_change(first="Pere", last="Mudat"):
    person = a_person(first, last)
    member = Member.objects.create(
        person=person, member_number=900, type=a_type(), joined_on=datetime.date(2020, 1, 1)
    )
    return MemberRequest.objects.create(
        kind=MemberRequest.Kind.CHANGE_TYPE,
        person=person,
        member=member,
        requested_type=a_type("full"),
        channel=MemberRequest.Channel.WEB,
    )


def a_message(body="Quan es paga la quota?"):
    privacy, _ = LegalText.objects.get_or_create(
        kind="privacy", version=1, defaults={"content": "Política inventada"}
    )
    return ContactMessage.objects.create(
        reason=ContactReason.objects.get(name="Quotes"),
        name="Laia Inventada",
        email="visitant.inventat@example.org",
        body=body,
        privacy_text=privacy,
    )


def test_the_secretary_sees_her_counters_with_singular_and_plural(make_admin):  # noqa: F811
    a_request(a_person("Pendent", "Una"))
    a_request(a_person("Pendent", "Dues"))
    a_change()
    a_message()
    found = queue(make_admin(R.SECRETARY))
    assert found["altes pendents"] == (2, reverse("administration:join_requests"))
    assert found["sol·licitud de canvi o baixa"] == (1, reverse("administration:member_requests"))
    assert found["missatge de contacte nou"] == (1, reverse("administration:website_contact"))
    assert not any("per confirmar" in text for text in found)  # un comptador a 0 no surt


def test_each_counter_is_what_its_destination_lists(make_admin):  # noqa: F811
    a_request(a_person("Pendent", "Llistada"))
    a_request(
        a_person("Rebutjada", "Amagada"),
        status=MemberRequest.Status.REJECTED,
        resolution_reason="Prova",
    )
    a_change()  # no és una alta: no compta a «altes»
    secretary = make_admin(R.SECRETARY)
    found = queue(secretary)
    assert found["alta pendent"][0] == 1 and found["sol·licitud de canvi o baixa"][0] == 1
    joins = admin_client(secretary).get(found["alta pendent"][1]).content.decode()
    assert "Pendent Llistada" in joins and "Rebutjada Amagada" not in joins
    assert "Pere Mudat" not in joins  # un canvi de tipus no és una alta
    changes = admin_client(secretary).get(found["sol·licitud de canvi o baixa"][1])
    assert "Pere Mudat" in changes.content.decode()


def test_an_empty_queue_says_so_without_links(make_admin):  # noqa: F811
    page = home(make_admin(R.SECRETARY))
    assert 'id="cua-de-feina"' in page and "Res pendent ara." in page
    tray = page.split('id="cua-de-feina"')[1].split("</section>")[0]
    assert "<ul" not in tray and "<b>0</b>" not in page


def test_the_queue_has_only_figures_never_names(make_admin):  # noqa: F811
    a_request(a_person("Núria", "Secreta"))
    page = home(make_admin(R.SECRETARY))
    assert "<b>1</b> <span>alta pendent</span>" in page
    assert "Núria" not in page and "Secreta" not in page


def test_a_profile_with_a_complete_queue_no_longer_gets_the_menu_in_cards(make_admin):  # noqa: F811
    for role in (R.SECRETARY, R.TREASURER):
        page = home(make_admin(role))
        assert 'id="cua-de-feina"' in page
        assert "graella-targetes" not in page and "inici-admin-botons" not in page


def test_a_role_without_a_queue_keeps_the_home_of_before(make_admin):  # noqa: F811
    page = home(make_admin(R.COURSES_MANAGER))
    assert 'id="cua-de-feina"' not in page
    assert 'class="graella-targetes inici-admin"' in page


def test_the_administrator_sees_the_gdpr_requests_and_the_contact_messages(make_admin):  # noqa: F811
    """T-DX-346 (MAN-33): la xifra és la de la llista de pendents; les resoltes no compten."""
    administrator = make_admin(R.ADMINISTRATOR)
    ErasureRequest.objects.create(
        person=a_person("Pendent", "Esborrat"), requested_by=administrator
    )
    ErasureRequest.objects.create(
        person=a_person("Resolta", "Esborrat"),
        requested_by=administrator,
        status=ErasureRequest.Status.REJECTED,
        rejection_reason="Motiu inventat",
        resolved_by=administrator,
        resolved_at=timezone.now(),
    )
    message = a_message()
    # Cada compte veu els motius del seu rol: sense, la xifra no hi és, com a la llista.
    assert "missatge de contacte nou" not in queue(administrator)
    message.reason.roles.add(Role.objects.get(code=R.ADMINISTRATOR))
    found = queue(administrator)
    gdpr = reverse("administration:gdpr_requests") + "#pendents-titol"
    assert found["sol·licitud RGPD pendent"] == (1, gdpr)
    assert found["missatge de contacte nou"] == (1, reverse("administration:website_contact"))
    listed = admin_client(administrator).get(reverse("administration:gdpr_requests"))
    assert len(listed.context["pending"]) == 1
    assert "sol·licitud RGPD pendent" not in queue(make_admin(R.SECRETARY))  # sense M11


def test_the_secretary_sees_the_pending_homologations(levels, make_admin):  # noqa: F811
    """T-DX-337 (ENC-014): el comptador de les homologacions és el de la llista (AC26)."""
    secretary = make_admin(R.SECRETARY)
    assert "homologació pendent" not in queue(secretary)  # a 0 no surt
    filings.request_homologation(padi_cert(a_member().person, levels[0]), by=secretary)
    filings.request_homologation(padi_cert(a_member().person, levels[0]), by=secretary)
    found = queue(secretary)
    assert found["homologacions pendents"] == (2, reverse("administration:filings"))
    assert found["homologacions pendents"][0] == filings.pending(by=secretary).count()
    # només amb el permís de la llista: el tresorer no té AC26, i la xifra no hi és
    assert "homologacions pendents" not in queue(make_admin(R.TREASURER))


def test_the_licences_to_confirm_are_one_figure_with_the_rows_of_both_sections(make_admin):  # noqa: F811
    """ENC-028: amb LC5, una sola xifra: les llicències del 06 i els registres de la fitxa que
    encara no hi han passat. Sense LC5, la de la fitxa es queda com era."""
    single = reverse("administration:licences_unconfirmed")
    annual = LicenceType.objects.create(
        name="Anual (inventada)", category="amateur", validity_rule="calendar_year"
    )
    for number in (1, 2, 3):
        member = make_member(number, "Soci")
        LicenceRecord.objects.create(
            member=member, licence_type=annual.name, issued_on=datetime.date(2026, 1, 10),
            source="cluber",
        )  # fmt: skip
    Licence.objects.create(
        person=make_member(4, "Eva").person, licence_type=annual, status="active",
        validity_rule="calendar_year", origin="imported_m01", expiry_confirmed=False,
        starts_on=datetime.date(2026, 1, 10),
    )  # fmt: skip
    # El soci ja n'ha dit la data i ningú no l'ha confirmada: també hi és.
    LicenceRecord.objects.create(
        member=make_member(5, "Rita"), licence_type=annual.name, source="cluber",
        issued_on=datetime.date(2026, 1, 10), expires_on=datetime.date(2026, 12, 31),
        expiry_declared=True,
    )  # fmt: skip
    secretary = make_admin(R.SECRETARY)
    found = queue(secretary)
    assert found["llicències per confirmar"] == (5, single)
    assert not any("de la fitxa" in text for text in found)
    context = admin_client(secretary).get(single).context
    rows = [len(context[name]) for name in ("licences", "records", "declared_records")]
    assert rows == [1, 3, 1]
    # Qui no té P19 (el president) no veu els registres de la fitxa ni els compta.
    president = make_admin(R.PRESIDENT)
    assert imports.to_confirm_count(president) == 1
    context = admin_client(president).get(single).context
    assert not context["records"] and not context["declared_records"]
    remove_permission(R.SECRETARY, "licences.file")
    found = queue(make_admin(R.SECRETARY))
    assert found["llicències de la fitxa per confirmar"] == (
        3, reverse("administration:licence_bulk_confirm"),
    )  # fmt: skip
    assert "llicències per confirmar" not in found and imports.to_confirm_count(secretary) == 0


def test_the_treasurer_sees_the_unpaid_the_bank_lines_and_the_remittances(make_admin):  # noqa: F811
    """T-DX-338 (ENC-014): els tres comptadors de la tresoreria són els de la seva llista."""
    treasurer = make_admin(R.TREASURER)
    found = queue(treasurer)
    assert not any("impagat" in t or "conciliar" in t or "remesa" in t for t in found)  # a 0, no
    make_member(1, "Anna", status=Member.Status.UNPAID)
    make_member(2, "Pere", status=Member.Status.UNPAID)
    make_member(3, "Joana", status=Member.Status.ACTIVE)
    lines(treasurer, (1234, "INGRES INVENTAT A"), (5678, "INGRES INVENTAT B"))
    DirectDebitRemittance.objects.create(
        period="2026-12", collection_date=datetime.date(2026, 12, 20), item_count=1,
        status=DirectDebitRemittance.Status.DRAFT, total_cents=3500, created_by=treasurer,
    )  # fmt: skip
    found = queue(treasurer)
    unpaid = reverse("administration:members_list") + "?estat=unpaid"
    assert found["socis impagats"] == (2, unpaid)
    assert found["línies bancàries sense conciliar"] == (
        2,
        reverse("administration:treasury_reconciliation"),
    )
    assert found["remesa per enviar"] == (1, reverse("administration:payments_remittances"))
    # la xifra és el que la llista de destí ensenya
    listed = admin_client(treasurer).get(unpaid).context["listing"].page.paginator.count
    assert listed == found["socis impagats"][0]


def test_the_treasurer_sees_the_candidates_to_unpaid(make_admin):  # noqa: F811
    """T-DX-344 (ENC-015): la xifra és la dels socis que el filtre de destí ensenya."""
    treasurer = make_admin(R.TREASURER)
    assert not any("candidat" in text for text in queue(treasurer))  # a 0 no surt
    overdue = local_today() - datetime.timedelta(days=40)
    annual(a_fee_member("Anna", 1301, document="00000001R"), overdue)
    fees_url = reverse("administration:fees") + "?quota=candidat"
    assert queue(treasurer)["candidat a impagat"] == (1, fees_url)
    assert admin_client(treasurer).get(fees_url).context["page"].paginator.count == 1
    annual(a_fee_member("Berta", 1302, document="00000002W"), overdue)
    assert queue(treasurer)["candidats a impagat"] == (2, fees_url)
    # la secretaria té el permís de la pantalla, però la xifra és de la feina del tresorer
    assert not any("candidat" in text for text in queue(make_admin(R.SECRETARY)))


def test_the_secretary_does_not_see_the_treasurer_queue_and_vice_versa(make_admin):  # noqa: F811
    a_request(a_person("Pendent", "Una"))
    assert "alta pendent" not in queue(make_admin(R.TREASURER))
    assert not any(
        "revisar" in text or "factura" in text for text in queue(make_admin(R.SECRETARY))
    )


def test_the_shortcuts_are_the_entries_the_profile_starts_and_it_can_open(make_admin):  # noqa: F811
    secretary = home(make_admin(R.SECRETARY))
    block = secretary.split('id="accions-habituals"')[1].split("</section>")[0]
    assert reverse("administration:members_list") in block
    assert reverse("administration:join_in_person") in block
    assert reverse("administration:payments_list") not in block  # no és de la secretaria
    treasurer = home(make_admin(R.TREASURER))
    block = treasurer.split('id="accions-habituals"')[1].split("</section>")[0]
    assert reverse("administration:payments_list") in block
    assert reverse("administration:join_in_person") not in block
    assert 'id="accions-habituals"' not in home(make_admin(R.COURSES_MANAGER))


def test_a_role_without_a_queue_keeps_the_cards_even_with_a_complete_one(make_admin):  # noqa: F811
    # Secretaria + responsable de cursos: el segon rol no té cua i necessita les targetes.
    page = home(make_admin(R.SECRETARY, R.COURSES_MANAGER))
    assert 'id="cua-de-feina"' in page
    assert 'class="graella-targetes inici-admin"' in page
    # Secretaria + administrador: l'administrador conserva les targetes.
    page = home(make_admin(R.SECRETARY, R.ADMINISTRATOR))
    assert 'class="graella-targetes inici-admin"' in page


def test_an_account_with_two_roles_sees_both_queues(make_admin):  # noqa: F811
    a_request(a_person("Pendent", "Una"))
    account = make_admin(R.SECRETARY, R.TREASURER)
    page = home(account)
    assert "<b>1</b> <span>alta pendent</span>" in page
    assert "graella-targetes" not in page


def test_the_president_sees_the_joins_and_changes_and_keeps_the_cards(make_admin):  # noqa: F811
    a_request(a_person("Pendent", "Una"))
    a_change()
    account = make_admin(R.PRESIDENT)
    found = queue(account)
    assert found["alta pendent"] == (1, reverse("administration:join_requests"))
    assert found["sol·licitud de canvi o baixa"][0] == 1
    assert 'class="graella-targetes inici-admin"' in home(account)  # encara no té la cua sencera


def test_the_web_manager_has_no_queue_yet_and_keeps_the_cards(make_admin):  # noqa: F811
    """Els missatges de contacte són de la secretaria (WP5) i una pàgina sense publicar és un
    inventari, no feina: sense xifres reals, una cua que diu «Res pendent ara» enganyaria."""
    a_message()
    Page.objects.create(slug="prova-esborrany", title="Prova en esborrany")
    account = make_admin(R.COMMUNICATIONS_MANAGER)
    assert 'id="cua-de-feina"' not in home(account)
    assert 'class="graella-targetes inici-admin"' in home(account)
