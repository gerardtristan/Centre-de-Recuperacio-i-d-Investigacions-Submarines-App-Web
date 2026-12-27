"""Pantalla d'assignar i retirar rols (T-RP-02; 059 i 060; RN-RP-07, 08, 09, 11, 13 i 14;
CA-RP-03, 06, 11 i 14). Només dades inventades."""

from datetime import timedelta

import pyotp
import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone
from django.utils.html import escape

from apps.accounts import totp
from apps.accounts.models import TotpDevice
from apps.accounts.security import AREA_ADMIN
from apps.core import audit, roles
from apps.core.models import AccountRole, AuditEntry, OutgoingEmail, Role
from apps.core.roles import NO_OPERATIONAL_ADMIN, SECOND_TREASURER
from apps.treasury.tests.test_views import client_for

pytestmark = pytest.mark.django_db
R = Role.Code
URL = "administration:account_roles"
NOTE = "Canvi de càrrec acordat a la junta"
ALREADY_DONE = "No s&#x27;ha desat res: el canvi ja estava fet."


def active_roles(account):
    return set(
        AccountRole.objects.filter(admin_account=account, removed_at__isnull=True).values_list(
            "role__code", flat=True
        )
    )


def code_for(account, steps_ahead=1):
    device = TotpDevice.objects.get(account=account)
    moment = timezone.now() + timedelta(seconds=30 * steps_ahead)
    return pyotp.TOTP(totp.secret_of(device)).at(moment)


def post(session, target, action, role, *, actor, code=None, note=NOTE, reviewed="on"):
    data = {"action": action, "role": role, "note": note, "reviewed": reviewed}
    data["code"] = code if code is not None else code_for(actor)
    return session.post(reverse(URL, args=[target.pk]), data)


@pytest.fixture
def pair(make_admin):
    admin = make_admin(R.ADMINISTRATOR, username="anna.admin")
    target = make_admin(R.INSTRUCTOR, username="bernat.instr")
    target.notification_email = "bernat@example.org"
    target.save()
    return admin, target


class TestWhoCanOpenIt:
    @pytest.mark.parametrize("role", [code for code in R.values if code != R.ADMINISTRATOR])
    def test_every_other_role_gets_not_found(self, make_admin, login_as, pair, role):
        # CA-RP-03: només el rol administrador (M3, protegit). El President tampoc.
        _, target = pair
        session = login_as(make_admin(role), AREA_ADMIN)
        assert session.get(reverse(URL, args=[target.pk])).status_code == 404
        assert session.post(reverse(URL, args=[target.pk]), {}).status_code == 404

    def test_the_administrator_opens_it(self, pair, login_as):
        admin, target = pair
        response = login_as(admin, AREA_ADMIN).get(reverse(URL, args=[target.pk]))
        assert response.status_code == 200
        assert "no-cache" in response["Cache-Control"]

    def test_the_president_cannot_assign_by_post(self, make_admin, login_as, pair):
        _, target = pair
        president = make_admin(R.PRESIDENT)
        response = post(
            login_as(president, AREA_ADMIN), target, "assign", R.TREASURER, actor=president
        )
        assert response.status_code == 404
        assert active_roles(target) == {R.INSTRUCTOR}

    def test_personal_account_is_not_an_admin_target(self, pair, login_as, personal_account):
        admin, _ = pair
        response = login_as(admin, AREA_ADMIN).get(reverse(URL, args=[personal_account.pk]))
        assert response.status_code == 404

    def test_the_accounts_list_links_to_roles(self, pair, login_as):
        admin, target = pair
        html = login_as(admin, AREA_ADMIN).get(reverse("administration:accounts")).content.decode()
        assert reverse(URL, args=[target.pk]) in html
        assert "Instructor" in html


class TestSummary:
    def test_summary_before_saving(self, pair, login_as):
        # RN-RP-07: què canvia i quins comptes queden afectats, abans de desar res.
        admin, target = pair
        url = reverse(URL, args=[target.pk])
        response = login_as(admin, AREA_ADMIN).get(url, {"action": "assign", "role": R.SECRETARY})
        html = response.content.decode()
        assert "Secretaria" in html and "bernat.instr" in html
        assert 'name="code"' in html and 'name="note"' in html
        assert active_roles(target) == {R.INSTRUCTOR}

    def test_second_treasurer_warning_and_it_saves(self, pair, make_admin, login_as):
        # CA-RP-14
        admin, target = pair
        make_admin(R.TREASURER)
        session = login_as(admin, AREA_ADMIN)
        url = reverse(URL, args=[target.pk])
        summary = session.get(url, {"action": "assign", "role": R.TREASURER})
        assert escape(str(SECOND_TREASURER)) in summary.content.decode()
        post(session, target, "assign", R.TREASURER, actor=admin)
        assert R.TREASURER in active_roles(target)

    def test_last_role_warns_about_sessions(self, pair, login_as):
        admin, target = pair
        url = reverse(URL, args=[target.pk])
        html = login_as(admin, AREA_ADMIN).get(url, {"action": "remove", "role": R.INSTRUCTOR})
        assert "se&#x27;n tancaran les sessions" in html.content.decode()

    def test_the_remove_link_opens_a_window_only_without_an_open_summary(self, pair, login_as):
        # ENC-169: amb un resum obert, els identificadors del formulari es repetirien.
        admin, target = pair
        url = reverse(URL, args=[target.pk])
        session = login_as(admin, AREA_ADMIN)
        link = f'href="?action=remove&amp;role={R.INSTRUCTOR}"'
        assert f"{link} data-dialeg" in session.get(url).content.decode()
        summary = session.get(url, {"action": "assign", "role": R.SECRETARY}).content.decode()
        assert link in summary and f"{link} data-dialeg" not in summary

    def test_unknown_role_shows_no_summary(self, pair, login_as):
        admin, target = pair
        url = reverse(URL, args=[target.pk])
        html = login_as(admin, AREA_ADMIN).get(url, {"action": "assign", "role": "member"})
        assert 'name="code"' not in html.content.decode()


class TestAssignAndRemove:
    def test_assign_with_code_and_note(self, pair, login_as):
        admin, target = pair
        response = post(login_as(admin, AREA_ADMIN), target, "assign", R.SECRETARY, actor=admin)
        assert response.status_code == 302
        assert active_roles(target) == {R.INSTRUCTOR, R.SECRETARY}
        # RN-RP-08: qui, compte, rol, valor nou i la nota.
        entry = AuditEntry.objects.get(action=audit.Action.ROLE_ASSIGNED, new_value=R.SECRETARY)
        assert entry.reason == NOTE
        assert entry.actor_account_id == admin.pk

    def test_remove_keeps_the_old_value_and_the_note(self, pair, make_admin, login_as):
        admin, target = pair
        AccountRole.objects.create(admin_account=target, role=Role.objects.get(code=R.SECRETARY))
        post(login_as(admin, AREA_ADMIN), target, "remove", R.INSTRUCTOR, actor=admin)
        assert active_roles(target) == {R.SECRETARY}
        entry = AuditEntry.objects.get(action=audit.Action.ROLE_REMOVED)
        assert (entry.old_value, entry.reason) == (R.INSTRUCTOR, NOTE)

    @pytest.mark.parametrize("code", ["", "000000"])
    def test_wrong_code_changes_nothing(self, pair, login_as, code):
        admin, target = pair
        response = post(
            login_as(admin, AREA_ADMIN), target, "assign", R.SECRETARY, actor=admin, code=code
        )
        assert response.status_code == 200
        assert response.context["form"].has_error("code")
        assert active_roles(target) == {R.INSTRUCTOR}
        assert not AuditEntry.objects.filter(action=audit.Action.ROLE_ASSIGNED).exists()

    def test_a_role_already_active_saves_nothing_and_says_so(self, pair, login_as):
        # Revisió de #202, punt 1: ni «Canvi desat», ni registre, ni correu.
        admin, target = pair
        response = post(login_as(admin, AREA_ADMIN), target, "assign", R.INSTRUCTOR, actor=admin)
        html = response.content.decode()
        assert ALREADY_DONE in html and "Canvi desat" not in html
        assert not AuditEntry.objects.filter(action=audit.Action.ROLE_ASSIGNED).exists()
        assert not OutgoingEmail.objects.filter(template="avis-canvi-rol").exists()

    @pytest.mark.parametrize("action", ["assign", "remove"])
    def test_done_by_someone_else_in_between(self, pair, login_as, monkeypatch, action):
        # La comprovació de la vista passa, però el servei troba el canvi ja fet (cursa).
        admin, target = pair
        role = R.SECRETARY if action == "assign" else R.INSTRUCTOR
        if action == "assign":
            monkeypatch.setattr(roles, "assign_role", lambda *a, **k: None)
        else:

            def already(*a, **k):
                raise roles.AlreadyDone(roles.ALREADY_DONE)

            monkeypatch.setattr(roles, "remove_role", already)
        html = post(login_as(admin, AREA_ADMIN), target, action, role, actor=admin)
        html = html.content.decode()
        assert ALREADY_DONE in html and "Canvi desat" not in html

    def test_a_change_no_longer_valid_does_not_use_up_the_code(self, pair, login_as):
        # Punt 3: les condicions es miren abans de gastar el codi.
        admin, target = pair
        session = login_as(admin, AREA_ADMIN)
        code = code_for(admin)
        post(session, target, "assign", R.INSTRUCTOR, actor=admin, code=code)
        post(session, admin, "remove", R.ADMINISTRATOR, actor=admin, code=code)
        admin.refresh_from_db()
        assert admin.failed_login_count == 0
        assert (
            post(session, target, "assign", R.SECRETARY, actor=admin, code=code).status_code == 302
        )
        assert R.SECRETARY in active_roles(target)

    def test_a_service_failure_after_the_code_says_so(self, pair, login_as, monkeypatch):
        admin, target = pair

        def refuse(*a, **k):
            raise ValidationError("Refusat a la prova.")

        monkeypatch.setattr(roles, "assign_role", refuse)
        response = post(login_as(admin, AREA_ADMIN), target, "assign", R.SECRETARY, actor=admin)
        html = response.content.decode()
        assert "No s'ha desat res." in html and "Refusat a la prova." in html
        assert "El codi TOTP ja s&#x27;ha fet servir" in html

    def test_note_and_review_are_required(self, pair, login_as):
        admin, target = pair
        session = login_as(admin, AREA_ADMIN)
        response = post(session, target, "assign", R.SECRETARY, actor=admin, note="", reviewed="")
        form = response.context["form"]
        assert form.has_error("note") and form.has_error("reviewed")
        assert active_roles(target) == {R.INSTRUCTOR}

    def test_last_operational_admin_cannot_lose_the_role(self, pair, login_as):
        # CA-RP-06: el resum ho diu i el servidor ho rebutja igualment.
        admin, _ = pair
        session = login_as(admin, AREA_ADMIN)
        url = reverse(URL, args=[admin.pk])
        summary = session.get(url, {"action": "remove", "role": R.ADMINISTRATOR}).content.decode()
        assert "administrador operatiu" in summary
        assert 'name="code"' not in summary
        response = post(session, admin, "remove", R.ADMINISTRATOR, actor=admin)
        assert escape(str(NO_OPERATIONAL_ADMIN)) in response.content.decode()
        assert R.ADMINISTRATOR in active_roles(admin)

    def test_losing_the_only_role_ends_its_sessions(self, pair, login_as):
        # CA-RP-11 (sense la part de «sense responsable», que és del 02).
        admin, target = pair
        theirs = client_for(target)
        assert theirs.get(reverse("administration:home")).status_code == 200
        post(login_as(admin, AREA_ADMIN), target, "remove", R.INSTRUCTOR, actor=admin)
        target.refresh_from_db()
        assert target.status == target.Status.ACTIVE
        assert theirs.get(reverse("administration:home")).status_code in (302, 401)

    def test_notifies_admins_the_affected_account_and_the_president(
        self, pair, make_admin, login_as, django_capture_on_commit_callbacks
    ):
        # RN-RP-09: què ha canviat i qui ho ha fet, sense dades de terceres persones.
        admin, target = pair
        admin.notification_email = "anna@example.org"
        admin.save()
        president = make_admin(R.PRESIDENT)
        president.notification_email = "presidencia@example.org"
        president.save()
        treasurer = make_admin(R.TREASURER)
        treasurer.notification_email = "tresoreria@example.org"
        treasurer.save()
        with django_capture_on_commit_callbacks(execute=True):
            post(login_as(admin, AREA_ADMIN), target, "assign", R.SECRETARY, actor=admin)
        sent = OutgoingEmail.objects.filter(template="avis-canvi-rol")
        assert set(sent.values_list("to_address", flat=True)) == {
            "anna@example.org",
            "bernat@example.org",
            "presidencia@example.org",
        }
        body = sent.first().body_text
        assert "bernat.instr" in body and "anna.admin" in body and "Secretaria" in body
        assert NOTE in body  # punt 2: la nota també va al correu

    @pytest.mark.parametrize("status", ["pending", "disabled"])
    def test_the_affected_account_is_notified_whatever_its_status(
        self, pair, login_as, django_capture_on_commit_callbacks, status
    ):
        # Punt 5: RN-RP-09, «als comptes afectats». Un compte desactivat no rep rols nous
        # (revisió de #216, punt 7): se li retira el que té.
        admin, target = pair
        target.status = status
        target.save()
        with django_capture_on_commit_callbacks(execute=True):
            post(login_as(admin, AREA_ADMIN), target, "remove", R.INSTRUCTOR, actor=admin)
        assert OutgoingEmail.objects.filter(
            template="avis-canvi-rol", to_address="bernat@example.org"
        ).exists()

    def test_the_email_waits_for_the_commit(self, pair, django_capture_on_commit_callbacks):
        # Punt 7: res a la cua fins que la transacció es confirma.
        admin, target = pair
        with django_capture_on_commit_callbacks(execute=False) as callbacks:
            roles.assign_role(target, R.SECRETARY, by=admin, note=NOTE)
            assert not OutgoingEmail.objects.filter(template="avis-canvi-rol").exists()
        assert len(callbacks) == 1

    def test_assigning_a_role_to_oneself_goes_to_the_login_with_the_message(self, pair, login_as):
        # T-RP-02c (revisió del lot): la sessió pròpia també es tanca; «Canvi desat» no es perd.
        admin, _target = pair
        session = login_as(admin, AREA_ADMIN)
        response = post(session, admin, "assign", R.SECRETARY, actor=admin)
        assert response.status_code == 302
        assert response["Location"] == reverse("administration:login")
        assert R.SECRETARY in active_roles(admin)
        page = session.get(response["Location"]).content.decode()
        assert "Canvi desat. Torna a entrar amb el codi." in page
        assert "_auth_user_id" not in session.session


class TestQueryString:
    def test_get_takes_only_action_and_role(self, pair, login_as):
        # Punt 4: la nota i el codi mai no surten de l'adreça.
        admin, target = pair
        url = reverse(URL, args=[target.pk])
        query = {"action": "assign", "role": R.SECRETARY, "note": "nota-a-l-url", "code": "123456"}
        html = login_as(admin, AREA_ADMIN).get(url, query).content.decode()
        assert 'name="code"' in html
        assert "nota-a-l-url" not in html and "123456" not in html


class TestServiceNoChange:
    def test_assigning_an_active_role_changes_nothing(self, pair):
        admin, target = pair
        assert roles.assign_role(target, R.INSTRUCTOR, by=admin, note=NOTE) is None
        assert not AuditEntry.objects.filter(action=audit.Action.ROLE_ASSIGNED).exists()

    def test_removing_a_role_it_does_not_have_is_already_done(self, pair):
        admin, target = pair
        with pytest.raises(roles.AlreadyDone):
            roles.remove_role(target, R.SECRETARY, by=admin, note=NOTE)
