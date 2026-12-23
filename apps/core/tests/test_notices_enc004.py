"""Safata d'avisos dins la plataforma (ENC-004; P-1200 A; design-system §6.36): un avís és d'un
sol compte, llegit o no. Obrir-lo no el marca com a llegit; «Marca com a llegit» és un POST i
només sobre un avís del propi compte. Sense avisos sense llegir, el comptador no existeix."""

import re

import pytest
from django.urls import reverse

from apps.accounts.models import Account
from apps.accounts.security import AREA_ADMIN, AREA_PERSONAL
from apps.core import notices, privacy
from apps.core.models import Notice
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db

COUNTER = 'class="baliza-pindola safata-comptador"'


def personal(make_person, login, person=None):
    account = Account.objects.create_personal(
        person or make_person(), login, "contrasenya-de-proves-1954"
    )
    account.status = Account.Status.ACTIVE
    account.save()
    return account


def tray(client, area=AREA_PERSONAL):
    name = "administration:notices" if area == AREA_ADMIN else "core:notices"
    return client.get(reverse(name)).content.decode()


def test_each_notice_reaches_only_its_account(make_person, login_as, client):
    anna = personal(make_person, "anna@example.org")
    biel = personal(make_person, "biel@example.org")
    notices.create(anna, "La teva quota es renova aviat", "Text inventat.")
    assert "La teva quota es renova aviat" in tray(login_as(anna, AREA_PERSONAL))
    client.logout()
    assert "La teva quota es renova aviat" not in tray(login_as(biel, AREA_PERSONAL))


def test_personal_and_admin_notices_never_mix(make_person, make_admin, login_as, client):  # noqa: F811
    person = make_person()
    own = personal(make_person, "anna@example.org", person=person)
    admin = make_admin("administrator", person=person)
    notices.create(own, "Avís del compte personal")
    notices.create(admin, "Avís del compte de gestió")
    html = tray(login_as(admin, AREA_ADMIN), AREA_ADMIN)
    assert "Avís del compte de gestió" in html and "Avís del compte personal" not in html
    client.logout()
    html = tray(login_as(own, AREA_PERSONAL))
    assert "Avís del compte personal" in html and "Avís del compte de gestió" not in html


def test_opening_the_tray_does_not_mark_it_read(personal_account, login_as):
    notice = notices.create(personal_account, "Canvi de lloc en una sortida")
    html = tray(login_as(personal_account, AREA_PERSONAL))
    notice.refresh_from_db()
    assert notice.read_at is None and "Nou" in html and "Marca com a llegit" in html


def test_marking_it_read_does_not_delete_it(personal_account, login_as):
    notice = notices.create(personal_account, "Canvi de lloc en una sortida")
    client = login_as(personal_account, AREA_PERSONAL)
    response = client.post(reverse("core:notice_read", args=[notice.pk]))
    assert response.status_code == 302
    notice.refresh_from_db()
    assert notice.read_at is not None
    html = tray(client)
    assert "Canvi de lloc en una sortida" in html and "Llegit" in html
    assert "Marca com a llegit" not in html and COUNTER not in html


def test_marking_read_needs_a_post(personal_account, login_as):
    notice = notices.create(personal_account, "Avís")
    client = login_as(personal_account, AREA_PERSONAL)
    assert client.get(reverse("core:notice_read", args=[notice.pk])).status_code == 405
    notice.refresh_from_db()
    assert notice.read_at is None


@pytest.mark.parametrize("area", [AREA_PERSONAL, AREA_ADMIN])
def test_marking_all_read_only_reaches_what_the_page_showed(
    make_person,
    make_admin,  # noqa: F811
    login_as,
    area,  # noqa: F811
):
    """ENC-059: un sol POST, només els avisos del compte i només els que hi havia en pintar la
    pàgina; el comptador baixa a zero, el botó se'n va i cap avís no s'esborra."""
    person = make_person()
    own = personal(make_person, "anna@example.org", person=person)
    admin = make_admin("administrator", person=person)
    account, other = (admin, own) if area == AREA_ADMIN else (own, admin)
    zone = "administration" if area == AREA_ADMIN else "core"
    notices.create(account, "Primer")
    notices.create(account, "Segon")
    before = notices.mark_read(account, notices.create(account, "Ja llegit").pk).read_at
    foreign = notices.create(other, "De l'altre compte")
    client = login_as(account, area)
    html = tray(client, area)
    shown = re.search(r'name="avisos" value="([\d,]+)"', html)[1]
    assert "Marca-ho tot com a llegit" in html and len(shown.split(",")) == 2
    late = notices.create(account, "Arriba després")
    url = reverse(f"{zone}:notices_read_all")
    assert client.get(url).status_code == 405
    data = {"avisos": f"{shown},{foreign.pk},x,-1,{10**30}"}
    html = client.post(url, data, follow=True).content.decode()
    assert "tots els avisos que hi havia a la pàgina són llegits" in html
    assert list(notices.unread(account)) == [late]
    assert notices.unread_count(other) == 1
    assert Notice.objects.get(title="Ja llegit").read_at == before
    html = client.post(url, {"avisos": str(late.pk)}, follow=True).content.decode()
    assert COUNTER not in html and "Marca-ho tot com a llegit" not in html
    assert notices.for_account(account).count() == 4


def test_without_unread_notices_there_is_no_mark_all_button(personal_account, login_as):
    client = login_as(personal_account, AREA_PERSONAL)
    assert "Marca-ho tot com a llegit" not in tray(client)


def test_another_accounts_notice_is_not_found(make_person, login_as):
    anna = personal(make_person, "anna@example.org")
    biel = personal(make_person, "biel@example.org")
    notice = notices.create(anna, "Avís per a Anna")
    client = login_as(biel, AREA_PERSONAL)
    assert client.post(reverse("core:notice_read", args=[notice.pk])).status_code == 404
    notice.refresh_from_db()
    assert notice.read_at is None


def test_admin_cannot_mark_its_personal_accounts_notice(make_person, make_admin, login_as):  # noqa: F811
    person = make_person()
    own = personal(make_person, "anna@example.org", person=person)
    notice = notices.create(own, "Avís del compte personal")
    client = login_as(make_admin("administrator", person=person), AREA_ADMIN)
    assert client.post(reverse("administration:notice_read", args=[notice.pk])).status_code == 404


def test_a_disabled_or_anonymised_account_receives_none(make_person, make_admin):  # noqa: F811
    disabled = personal(make_person, "anna@example.org")
    disabled.status = Account.Status.DISABLED
    disabled.save()
    assert notices.create(disabled, "Avís") is None
    person = make_person("Biel", "Mero")
    gone = personal(make_person, "biel@example.org", person=person)
    privacy.anonymise_person(person, by=make_admin("administrator"))
    gone.refresh_from_db()
    assert notices.create(gone, "Avís") is None
    assert not Notice.objects.exists()


def test_anonymising_the_person_removes_their_notices(make_person, make_admin):  # noqa: F811
    person = make_person()
    own = personal(make_person, "anna@example.org", person=person)
    other = personal(make_person, "biel@example.org")
    notices.create(own, "Avís per a Anna")
    notices.create(other, "Avís del Biel")
    privacy.anonymise_person(person, by=make_admin("administrator"))
    assert list(Notice.objects.values_list("title", flat=True)) == ["Avís del Biel"]


def test_the_export_carries_the_persons_notices(personal_account):
    notices.create(personal_account, "Avís per a Anna", "Text inventat.")
    data = privacy.export_person(personal_account.person)
    assert [n["titol"] for n in data["avisos"]] == ["Avís per a Anna"]


def test_the_text_is_clean_and_the_link_stays_on_the_platform(personal_account, login_as):
    notices.create(personal_account, "<b>Títol</b>", "<script>x</script>", url="/quotes/")
    html = tray(login_as(personal_account, AREA_PERSONAL))
    assert "<b>Títol</b>" not in html and "&lt;b&gt;Títol&lt;/b&gt;" in html
    assert "<script>x</script>" not in html
    for url in ("https://example.org/", "//example.org/", "javascript:alert(1)"):
        with pytest.raises(ValueError):
            notices.create(personal_account, "Avís", url=url)


def test_the_counter_does_not_exist_without_unread_notices(personal_account, login_as):
    """El número el calcula el servidor; sense avisos sense llegir no hi ha cap «0», cap punt ni
    cap text per al lector de pantalla (§6.36, punt 3)."""
    client = login_as(personal_account, AREA_PERSONAL)
    html = client.get(reverse("core:home")).content.decode()
    assert COUNTER not in html and "sense llegir" not in html and "safata-punt" not in html
    notices.create(personal_account, "Primer")
    notices.create(personal_account, "Segon")
    html = client.get(reverse("core:home")).content.decode()
    assert re.search(
        r"safata-comptador\"><span class=\"baliza-punt\"[^>]*></span>2 sense llegir", html
    )


def test_the_member_menu_gets_the_count_from_the_server(personal_account, rf):
    """El menú (DISSENY, T-DX-343) pinta el número i els punts amb `Entry.count`, `Group.unread` i
    `MemberNav.unread`; amb tot llegit, res. «Avisos» no és a la barra, només a «El meu compte»."""
    from apps.members import navigation

    def build():
        request = rf.get("/")
        request.user = personal_account
        return navigation.build(request)

    assert not build().unread
    notice = notices.create(personal_account, "Primer")
    notices.create(personal_account, "Segon")
    nav = build()
    (group,) = [g for g in nav.groups if g.entries[0].key == "notices"]
    assert nav.unread and group.unread and group.entries[0].count == 2
    assert all(e.key != "notices" for e in nav.main)
    notices.mark_read(personal_account, notice.pk)
    assert build().groups[0].entries[0].count == 1


def test_the_menu_counts_the_unread_notices_once_per_request(personal_account, login_as):
    """La pàgina construeix el menú per a Ramillete i per a la navegació sense JavaScript: un sol
    COUNT d'avisos per petició."""
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    notices.create(personal_account, "Primer")
    client = login_as(personal_account, AREA_PERSONAL)
    with CaptureQueriesContext(connection) as queries:
        html = client.get(reverse("members:profile")).content.decode()
    assert 'class="ramillete"' in html and 'class="navegacio-compte"' in html
    assert len([q for q in queries if "core_notice" in q["sql"]]) == 1


def test_the_count_is_zero_for_an_anonymous_user():
    from django.contrib.auth.models import AnonymousUser

    assert notices.unread_count(AnonymousUser()) == 0


def test_avisos_is_the_first_entry_of_my_account(personal_account, login_as):
    html = login_as(personal_account, AREA_PERSONAL).get(reverse("core:home")).content.decode()
    panel = html[html.index('class="ramillete-lateral"') :]
    group = panel[panel.index("El meu compte") :]
    assert group.index(reverse("core:notices")) < group.index(reverse("members:profile"))


@pytest.mark.parametrize(
    ("made", "read", "expected"),
    [(0, 0, "No tens cap avís."), (4, 0, "Veure tots els avisos"), (1, 1, "Cap avís nou.")],
)
def test_the_home_card_shows_up_to_three_unread(personal_account, login_as, made, read, expected):
    for n in range(made):
        notice = notices.create(personal_account, f"Avís {n}")
    if read:
        notices.mark_read(personal_account, notice.pk)
    html = login_as(personal_account, AREA_PERSONAL).get(reverse("core:home")).content.decode()
    assert expected in html
    assert html.count('class="safata-fila"') == min(made - read, 3)


def test_the_admin_home_card_has_only_the_admin_notices(make_person, make_admin, login_as):  # noqa: F811
    person = make_person()
    notices.create(personal(make_person, "anna@example.org", person=person), "Del personal")
    admin = make_admin("administrator", person=person)
    notices.create(admin, "Del compte de gestió")
    html = login_as(admin, AREA_ADMIN).get(reverse("administration:home")).content.decode()
    assert "Del compte de gestió" in html and "Del personal" not in html
    assert notices.unread_count(admin) == 1
