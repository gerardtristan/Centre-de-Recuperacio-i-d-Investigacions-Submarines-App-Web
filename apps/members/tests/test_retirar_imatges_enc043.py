"""ENC-043 (MAN-52; decisió 128, P-1050 B; protocol de menors, §5 i §8): la secretaria retira des
de la fitxa el consentiment d'imatges de qui li ho demana (un menor de 14 anys no té compte), i el
consentiment que va venir de Cluber es retira amb el de la plataforma. Només dades inventades.
"""

import datetime

import pytest
from django.core.exceptions import ValidationError
from django.db import connection
from django.http import Http404
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.accounts.security import AREA_PERSONAL
from apps.activities.tests.test_environment import manager  # noqa: F401 (fixture)
from apps.activities.tests.test_photos_minors_enc024 import (
    add,
    images,  # noqa: F401 (fixture)
    photo,  # noqa: F401 (fixture)
)
from apps.activities.tests.test_public_past import done, switch_on  # noqa: F401 (fixture)
from apps.core import consents, privacy
from apps.core.models import AuditEntry, Consent, Role
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.members import member_edit, services
from apps.members.services import OwnMemberChange
from apps.members.tests.test_personal_area_074 import CONSENT, PROFILE, make_account, messages_of
from apps.members.tests.test_roster import DETAIL, admin_client, make_member, remove_permission

pytestmark = pytest.mark.django_db

WITHDRAW = "administration:member_images_withdraw"
BUTTON = "Retira el consentiment d'imatges…"
REASON = "Ho demana la mare per correu (motiu inventat)"
CLUBER = consents.IMPORTED_IMAGES_KIND
C2 = "members.field.identity"


@pytest.fixture
def secretary(make_admin):  # noqa: F811
    return make_admin(Role.Code.SECRETARY)


def years_ago(years):
    return datetime.date(timezone.localdate().year - years, 1, 1)


def from_cluber(person, by):
    text = consents.imported_text(CLUBER, "Text de Cluber inventat.", language="es", by=by)
    return consents.grant_imported(person, text, by=by)


def last(person, kind="images"):
    return person.consents.filter(legal_text__kind=kind).order_by("created_at", "id").last()


def post(account, member, reason=REASON):
    url = reverse(WITHDRAW, args=[member.pk])
    return admin_client(account).post(url, {"motiu": reason}, follow=True)


@pytest.fixture
def child(images):  # noqa: F811
    """Un soci de 10 anys, sense compte, amb el consentiment que va donar el representant."""
    member = make_member(901, "Pol", birth_date=years_ago(10))
    consents.grant_accepted(member.person, images, channel="web", given_by=Consent.GivenBy.GUARDIAN)
    return member


# --- Des de la fitxa -------------------------------------------------------------------------


def test_the_office_withdraws_a_childs_consent_and_the_photo_goes(
    child, secretary, photo, manager  # noqa: F811
):  # fmt: skip
    add(photo, child.person, manager)
    page = admin_client(secretary).get(reverse(DETAIL, args=[child.pk])).content.decode()
    assert BUTTON.replace("'", "&#x27;") in page or BUTTON in page
    response = post(secretary, child, f"  {REASON}  ")
    assert messages_of(response) == [
        "Consentiment d'imatges retirat. Queda al registre d'activitat."
    ]
    row = last(child.person)
    assert (row.action, row.channel, row.recorded_by, row.given_by) == (
        "withdrawn", "in_person", secretary, "guardian",
    )  # fmt: skip
    entry = AuditEntry.objects.get(action=consents.WITHDRAWN)
    assert (entry.actor_account, entry.reason) == (secretary, REASON)
    photo.refresh_from_db()
    assert (photo.status, photo.publishable) == ("retired", False)
    assert reverse(WITHDRAW, args=[child.pk]) not in response.content.decode()


def test_anyone_can_ask_for_it_also_an_adult_without_an_account(secretary, images):  # noqa: F811
    member = make_member(902, "Adult", birth_date=years_ago(40))
    consents.grant(member.person, "images", channel="web")
    post(secretary, member)
    assert (last(member.person).action, last(member.person).given_by) == ("withdrawn", "person")


@pytest.mark.parametrize("reason", ["", "   ", "x" * 501])
def test_without_a_valid_reason_nothing_changes(child, secretary, reason):
    post(secretary, child, reason)
    with pytest.raises(ValidationError):
        member_edit.withdraw_image_consent(child, by=secretary, reason=reason)
    assert last(child.person).action == "granted"


def test_twice_leaves_one_row_and_the_person_is_locked_first(child, secretary):
    with CaptureQueriesContext(connection) as queries:
        assert member_edit.withdraw_image_consent(child, by=secretary, reason=REASON)
    sql = [q["sql"] for q in queries]
    lock = next(i for i, s in enumerate(sql) if '"core_person"' in s and "FOR UPDATE" in s)
    assert lock < next(i for i, s in enumerate(sql) if 'FROM "core_consent"' in s)
    assert messages_of(post(secretary, child)) == [
        "No hi constava cap consentiment d'imatges per retirar."
    ]
    assert child.person.consents.filter(action="withdrawn").count() == 1


@pytest.mark.parametrize("role", ["treasurer", "president", "board", "courses_manager"])
def test_without_p5_it_is_not_found(child, make_admin, role):  # noqa: F811
    account = make_admin(role)
    assert post(account, child).status_code == 404
    with pytest.raises(Http404):
        member_edit.withdraw_image_consent(child, by=account, reason=REASON)
    assert last(child.person).action == "granted"


def test_without_c2_it_is_not_found(child, secretary):
    remove_permission("secretary", C2)
    page = admin_client(secretary).get(reverse(DETAIL, args=[child.pk]))
    assert reverse(WITHDRAW, args=[child.pk]) not in page.content.decode()
    assert post(secretary, child).status_code == 404
    assert last(child.person).action == "granted"


def test_nobody_does_it_on_their_own_record(make_admin, images):  # noqa: F811
    member = make_member(903, "Pròpia")
    consents.grant(member.person, "images", channel="web")
    own = make_admin(Role.Code.SECRETARY, person=member.person)
    page = admin_client(own).get(reverse(DETAIL, args=[member.pk])).content.decode()
    assert reverse(WITHDRAW, args=[member.pk]) not in page
    post(own, member)
    with pytest.raises(OwnMemberChange):
        member_edit.withdraw_image_consent(member, by=own, reason=REASON)
    assert last(member.person).action == "granted"
    assert AuditEntry.objects.filter(action=services.OWN_MEMBER_REJECTED).count() == 2


def test_get_is_not_allowed(child, secretary):
    assert admin_client(secretary).get(reverse(WITHDRAW, args=[child.pk])).status_code == 405


def test_the_reason_goes_when_the_person_is_erased(child, secretary):
    member_edit.withdraw_image_consent(child, by=secretary, reason=REASON)
    person = privacy.anonymise_person(child.person, by=secretary)
    entry = AuditEntry.objects.get(action=consents.WITHDRAWN)
    assert entry.reason == person.anonymous_ref
    child.refresh_from_db()
    with pytest.raises(ValidationError):
        member_edit.withdraw_image_consent(child, by=secretary, reason=REASON)


# --- El consentiment que ve de Cluber --------------------------------------------------------


def test_the_office_withdraws_both_consents(child, secretary, make_admin):  # noqa: F811
    from_cluber(child.person, make_admin("administrator"))
    post(secretary, child)
    assert [last(child.person, kind).action for kind in ("images", CLUBER)] == ["withdrawn"] * 2


def test_the_office_sees_and_withdraws_the_cluber_one_alone(secretary, make_admin):  # noqa: F811
    member = make_member(904, "Cluber")
    from_cluber(member.person, make_admin("administrator"))
    page = admin_client(secretary).get(reverse(DETAIL, args=[member.pk])).content.decode()
    assert reverse(WITHDRAW, args=[member.pk]) in page and "cluber_images" not in page
    post(secretary, member)
    assert last(member.person, CLUBER).action == "withdrawn"
    assert last(member.person) is None  # mai no compta com a consentiment de la plataforma


def test_withdrawing_only_the_cluber_one_also_retires_the_photo(
    secretary, make_admin, photo, manager  # noqa: F811
):  # fmt: skip
    member = make_member(905, "Cluber")
    from_cluber(member.person, make_admin("administrator"))
    add(photo, member.person, manager)
    post(secretary, member)
    photo.refresh_from_db()
    assert photo.status == "retired"


def test_the_person_withdraws_the_cluber_one_from_the_profile(login_as, make_admin):  # noqa: F811
    account = make_account("cluber@example.org")
    from_cluber(account.person, make_admin("administrator"))
    client = login_as(account, AREA_PERSONAL)
    page = client.get(reverse(PROFILE)).content.decode()
    assert f'name="kind" value="{CLUBER}"' in page and ">cluber_images<" not in page
    client.post(reverse(CONSENT), {"kind": CLUBER, "action": "withdraw"})
    row = last(account.person, CLUBER)
    assert (row.action, row.channel, row.given_by) == ("withdrawn", "web", "person")
    assert f'name="kind" value="{CLUBER}"' not in client.get(reverse(PROFILE)).content.decode()
    # Donar-lo, no: només es retira.
    assert client.post(reverse(CONSENT), {"kind": CLUBER, "action": "grant"}).status_code == 404


def test_the_profile_withdraws_both_at_once(login_as, make_admin, images):  # noqa: F811
    account = make_account("dos@example.org")
    from_cluber(account.person, make_admin("administrator"))
    consents.grant(account.person, "images", channel="web")
    client = login_as(account, AREA_PERSONAL)
    client.post(reverse(CONSENT), {"kind": "images", "action": "withdraw"})
    assert [last(account.person, kind).action for kind in ("images", CLUBER)] == ["withdrawn"] * 2


def test_the_cluber_consent_still_does_not_count_for_a_photo(child, make_admin):  # noqa: F811
    consents.withdraw(child.person, "images", channel="web")
    from_cluber(child.person, make_admin("administrator"))
    assert not consents.has_consent(child.person, "images")
