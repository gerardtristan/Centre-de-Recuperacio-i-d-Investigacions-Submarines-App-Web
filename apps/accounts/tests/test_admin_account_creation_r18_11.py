"""Crear un compte d'administrador des de l'app (R18-11; P-1107; RN-M01-108; decisió 126).

Seguretat (autenticació i permisos): només M3, TOTP reconfirmat, nota, contrasenya temporal
generada pel sistema i mostrada una sola vegada, primer accés amb canvi de contrasenya i doble
factor obligatori, registre sense secrets, nom d'usuari únic, persona activa amb un sol compte
d'administrador, límit de creacions i que un compte pendent no compta com a operatiu.

Només dades inventades.
"""

import json
import logging
import re
from datetime import timedelta
from unittest import mock

import pyotp
import pytest
from django.conf import settings
from django.contrib.auth import password_validation
from django.contrib.sessions.models import Session
from django.core.exceptions import ValidationError
from django.db import connection
from django.http import Http404
from django.urls import reverse
from django.utils import timezone
from django.utils.html import escape

from apps.accounts import admin_creation_views as creation
from apps.accounts import totp, views
from apps.accounts.models import Account, FailedLogin, TotpDevice
from apps.accounts.security import AREA_ADMIN, GENERIC_ERROR, new_temporary_password
from apps.core import audit, roles
from apps.core.models import AccountRole, AuditEntry, OutgoingEmail, Person
from apps.core.models import Role as RoleModel
from apps.core.tests import conftest as core_conftest
from conftest import NEW_PASSWORD, PASSWORD, CommittedDataTestCase, run_together

pytestmark = pytest.mark.django_db

make_admin = core_conftest.make_admin  # la fixture de la 00 (administrador amb TOTP i rols)

R = RoleModel.Code
CREATE = "administration:account_create"
SEARCH = "administration:account_create_person_search"
LOGIN = "administration:login"
CODE = "administration:login_totp"
ENROL = "administration:totp_enrol"
CHANGE = "administration:change_temporary_credential"
NOTE = "Nova secretaria; alta acordada a la junta"
USERNAME = "marta.secretaria"
SHAPE = r"[A-Z2-9]{4}(-[A-Z2-9]{4}){3}"
# Roles que no tenen M3 (només l'administrador el té: és protegit i exclusiu).
WITHOUT_M3 = [R.PRESIDENT, R.TREASURER, R.SECRETARY, R.BOARD, R.INSTRUCTOR]


def code_for(account, steps_ahead=0):
    device = TotpDevice.objects.get(account=account)
    moment = timezone.now() + timedelta(seconds=30 * steps_ahead)
    return pyotp.TOTP(totp.secret_of(device)).at(moment)


@pytest.fixture
def admin(make_admin):
    return make_admin(R.ADMINISTRATOR, username="anna.admin")


@pytest.fixture
def person(make_person):
    return make_person("Marta", "Roca")


def data(person, username=USERNAME, email="", role_codes=(R.SECRETARY,), **extra):
    posted = {
        "person": person.pk,
        "username": username,
        "notification_email": email,
        "roles": list(role_codes),
    }
    return {**posted, **extra}


def seen(client, *people):
    """El selector ha ensenyat aquestes persones a la sessió: només així es poden triar (F2)."""
    session = client.session
    session[creation.SHOWN_PEOPLE] = [person.pk for person in people]
    session.save()


def review(client, person, **kwargs):
    seen(client, person)
    return client.post(reverse(CREATE), {"step": "details", **data(person, **kwargs)})


def confirm(client, person, actor, *, note=NOTE, code=None, reviewed="on", steps=0, **kwargs):
    code = code_for(actor, steps) if code is None else code
    seen(client, person)
    extra = {"step": "confirm", "note": note, "code": code, "reviewed": reviewed}
    if not reviewed:
        del extra["reviewed"]
    return client.post(reverse(CREATE), {**data(person, **kwargs), **extra})


def created(username=USERNAME):
    return Account.objects.filter(login=username).first()


def text(response):
    """La pàgina, amb els apòstrofs tal com els escriu la plantilla (`translate` no els escapa)."""
    return response.content.decode().replace("&#x27;", "'")


class TestAccess:
    @pytest.mark.parametrize("role", WITHOUT_M3)
    def test_without_m3_every_method_is_not_found(self, make_admin, login_as, person, role):
        client = login_as(make_admin(role), AREA_ADMIN)
        assert client.get(reverse(CREATE)).status_code == 404
        assert review(client, person).status_code == 404
        assert confirm(client, person, make_admin(R.ADMINISTRATOR)).status_code == 404
        assert client.post(reverse(SEARCH), {"q": "Marta"}).status_code == 404
        assert created() is None
        assert not AuditEntry.objects.filter(action=audit.Action.ADMIN_ACCOUNT_CREATED).exists()

    def test_without_m3_the_service_is_not_found_either(self, make_admin, person):
        with pytest.raises(Http404):
            roles.create_admin_account(
                person, USERNAME, role_codes=[R.SECRETARY], by=make_admin(R.PRESIDENT), note=NOTE
            )
        assert created() is None

    def test_a_personal_session_cannot_reach_the_screen(self, personal_account, login_as, person):
        client = login_as(personal_account, "personal")
        assert client.get(reverse(CREATE))["Location"].startswith(reverse(LOGIN))
        assert confirm(client, person, personal_account, code="123456").status_code == 302
        assert created() is None

    def test_without_a_session_the_screen_asks_to_sign_in(self, client):
        assert client.get(reverse(CREATE))["Location"].startswith(reverse(LOGIN))
        assert client.post(reverse(SEARCH), {"q": "Marta"}).status_code == 302

    def test_the_administrator_opens_it_and_searches_a_person(self, admin, login_as, person):
        client = login_as(admin, AREA_ADMIN)
        page = client.get(reverse(CREATE))
        assert page.status_code == 200
        assert "Crea un compte d'administrador" in text(page)
        found = client.post(reverse(SEARCH), {"q": "Marta"})
        assert found.status_code == 200
        assert "Marta Roca" in found.content.decode()
        assert client.get(reverse(SEARCH)).status_code == 405

    def test_the_menu_entry_only_shows_with_m3(self, admin, make_admin, login_as):
        home = reverse("administration:home")
        url = reverse(CREATE)
        assert url in login_as(admin, AREA_ADMIN).get(home).content.decode()
        other = login_as(make_admin(R.PRESIDENT), AREA_ADMIN)
        assert url not in other.get(home).content.decode()


class TestTwoSteps:
    def test_the_first_step_only_shows_the_summary(self, admin, login_as, person):
        client = login_as(admin, AREA_ADMIN)
        page = review(client, person, email="avisos@example.org")
        assert page.status_code == 200
        html = text(page)
        assert "Què es crearà" in html and USERNAME in html and "avisos@example.org" in html
        assert "Marta Roca" in html and "Secretaria" in html
        assert page.context["review"] is True
        assert created() is None
        assert not AuditEntry.objects.filter(action=audit.Action.ADMIN_ACCOUNT_CREATED).exists()
        # Cap codi gastat: encara no s'ha demanat res.
        admin.refresh_from_db()
        assert admin.failed_login_count == 0

    def test_change_the_data_goes_back_without_validating_or_saving(self, admin, login_as, person):
        client = login_as(admin, AREA_ADMIN)
        seen(client, person)
        page = client.post(reverse(CREATE), {"step": "edit", **data(person)})
        assert page.context["review"] is False
        assert USERNAME in page.content.decode()
        assert created() is None

    def test_tampering_with_the_data_at_the_second_step_goes_back_to_the_first(
        self, admin, login_as, person
    ):
        client = login_as(admin, AREA_ADMIN)
        page = confirm(client, person, admin, username="no vàlid!")
        assert page.status_code == 200
        assert page.context["review"] is False
        assert page.context["form"].has_error("username")
        assert Account.objects.filter(kind=Account.Kind.ADMIN).count() == 1

    def test_a_non_numeric_person_id_is_just_an_error(self, admin, login_as, person):
        client = login_as(admin, AREA_ADMIN)
        posted = {"step": "details", **data(person), "person": "abc"}
        page = client.post(reverse(CREATE), posted)
        assert page.status_code == 200
        assert page.context["form"].has_error("person")


class TestReconfirmation:
    @pytest.mark.parametrize("code", ["", "000000", "abcdef"])
    def test_without_a_correct_totp_nothing_is_created(self, admin, login_as, person, code):
        client = login_as(admin, AREA_ADMIN)
        page = confirm(client, person, admin, code=code)
        assert page.status_code == 200
        assert page.context["form"].has_error("code")
        assert created() is None
        assert not AuditEntry.objects.filter(action=audit.Action.ADMIN_ACCOUNT_CREATED).exists()
        assert not AccountRole.objects.filter(role__code=R.SECRETARY).exists()
        admin.refresh_from_db()
        assert admin.failed_login_count == (1 if code else 0)  # compta per a V-01

    def test_a_code_already_accepted_is_not_new(self, admin, login_as, person):
        accepted = code_for(admin)
        assert totp.verify_code(TotpDevice.objects.get(account=admin), accepted)
        page = confirm(login_as(admin, AREA_ADMIN), person, admin, code=accepted)
        assert page.context["form"].has_error("code")
        assert created() is None

    def test_the_actor_is_locked_after_the_attempts_of_v01(self, admin, login_as, person):
        client = login_as(admin, AREA_ADMIN)
        for _attempt in range(5):
            confirm(client, person, admin, code="000000")
        admin.refresh_from_db()
        assert admin.is_locked(timezone.now())
        assert confirm(client, person, admin, steps=1).status_code != 200
        assert created() is None

    @pytest.mark.parametrize("field", ["note", "reviewed"])
    def test_the_note_and_the_review_box_are_required(self, admin, login_as, person, field):
        kwargs = {"note": ""} if field == "note" else {"reviewed": ""}
        page = confirm(login_as(admin, AREA_ADMIN), person, admin, **kwargs)
        assert page.context["form"].has_error(field)
        assert created() is None

    def test_a_blank_note_is_refused_by_the_service_too(self, admin, person):
        with pytest.raises(ValidationError):
            roles.create_admin_account(
                person, USERNAME, role_codes=[R.SECRETARY], by=admin, note="   "
            )
        assert created() is None


class TestCreation:
    def test_creates_a_pending_account_with_the_roles_and_a_generated_credential(
        self, admin, login_as, person
    ):
        client = login_as(admin, AREA_ADMIN)
        done = confirm(client, person, admin, email="avisos@example.org", role_codes=[R.SECRETARY])
        assert done.status_code == 200
        assert done.templates[0].name == "accounts/admin_account_created.html"
        credential = done.context["credential"]
        assert re.fullmatch(SHAPE, credential)
        account = created()
        assert (account.kind, account.status) == (Account.Kind.ADMIN, Account.Status.PENDING)
        assert account.person == person
        assert account.notification_email == "avisos@example.org"
        assert account.check_password(credential)
        assert not account.has_totp and not account.is_emergency and not account.is_superuser
        left = account.password_temporary_until - timezone.now()
        assert timedelta(hours=23, minutes=59) < left <= timedelta(hours=24)
        active = AccountRole.objects.filter(admin_account=account, removed_at__isnull=True)
        assert list(active.values_list("role__code", flat=True)) == [R.SECRETARY]
        assert active.get().assigned_by == admin
        html = text(done)
        assert credential in html
        assert "Aquesta contrasenya només es mostra ara." in html
        assert "mai per correu" in html
        assert "no-store" in done["Cache-Control"]

    def test_the_creator_does_not_choose_the_password(self, admin, login_as, person):
        client = login_as(admin, AREA_ADMIN)
        done = confirm(
            client, person, admin, password=PASSWORD, new_password1=PASSWORD, temporary=PASSWORD
        )
        account = created()
        assert account is not None
        assert not account.check_password(PASSWORD)
        assert account.check_password(done.context["credential"])

    def test_the_credential_is_shown_only_once(self, admin, login_as, person):
        client = login_as(admin, AREA_ADMIN)
        done = confirm(client, person, admin)
        credential = done.context["credential"]
        # Un refresc torna a enviar el mateix POST, amb el codi TOTP ja gastat: el servidor el
        # rebutja (res no es crea ni es regenera) i la resposta no porta la contrasenya ni el codi.
        spent = done.wsgi_request.POST["code"]
        again = client.post(reverse(CREATE), done.wsgi_request.POST.dict())
        assert again.status_code == 200
        assert again.templates[0].name != "accounts/admin_account_created.html"
        # Les dades ja no són vàlides (el nom i la persona ja tenen compte): es rebutgen abans
        # de mirar el codi, que per tant no es torna a gastar ni compta com a intent.
        assert again.context["form"].has_error("username")
        assert again.context["form"].has_error("person")
        assert not again.context["form"].has_error("code")
        admin.refresh_from_db()
        assert admin.failed_login_count == 0
        assert credential not in again.content.decode()
        assert f'value="{spent}"' not in again.content.decode()
        assert Account.objects.filter(login=USERNAME).count() == 1
        assert created().check_password(credential)
        assert AuditEntry.objects.filter(action=audit.Action.ADMIN_ACCOUNT_CREATED).count() == 1
        # Tornar a la pantalla (enrere) o a la llista tampoc.
        assert credential not in client.get(reverse(CREATE)).content.decode()
        assert credential not in client.get(reverse("administration:accounts")).content.decode()
        assert credential not in json.dumps(dict(client.session), default=str)

    def test_going_back_cannot_show_the_credential_again(self, admin, login_as, person):
        """F4: amb «Enrere» el navegador pot restaurar la pàgina de la memòria (bfcache) malgrat
        `no-store`; un JS propi, sense codi en línia, en treu la credencial en veure-ho."""
        html = confirm(login_as(admin, AREA_ADMIN), person, admin).content.decode()
        assert '<script src="/static/js/credencial.js" defer></script>' in html
        assert "<script>" not in html  # CSP: cap codi en línia
        assert html.count("data-credencial") == 2  # la contrasenya i el botó de copiar
        script = (settings.BASE_DIR / "static/js/credencial.js").read_text(encoding="utf-8")
        assert "pageshow" in script and "persisted" in script and "[data-credencial]" in script

    def test_the_credential_is_in_no_record_log_email_session_or_table(
        self, admin, login_as, person, caplog, django_capture_on_commit_callbacks
    ):
        caplog.set_level(logging.DEBUG)
        Account.objects.filter(pk=admin.pk).update(notification_email="anna@example.org")
        client = login_as(admin, AREA_ADMIN)
        with django_capture_on_commit_callbacks(execute=True):  # els avisos de rol, a la cua
            done = confirm(
                client, person, admin, email="avisos@example.org", role_codes=[R.TREASURER]
            )
        credential = done.context["credential"]
        client.get(reverse("administration:accounts"))
        assert not any(credential in record.getMessage() for record in caplog.records)
        assert not any(credential in str(record.__dict__) for record in caplog.records)
        assert OutgoingEmail.objects.exists()  # l'avís de rol sí que hi és, sense la contrasenya
        for email in OutgoingEmail.objects.all():
            assert credential not in str(email.__dict__)
        for session in Session.objects.all():
            assert credential not in str(session.get_decoded())
        # Cap fila de cap taula (cada fila com a text) la porta, ni amb ni sense els guions.
        patterns = [f"%{credential}%", f"%{credential.replace('-', '')}%"]
        with connection.cursor() as cursor:
            for table in connection.introspection.table_names(cursor):
                for pattern in patterns:
                    query = f'SELECT count(*) FROM "{table}" t WHERE t::text LIKE %s'  # noqa: S608
                    cursor.execute(query, [pattern])
                    assert cursor.fetchone()[0] == 0, table

    def test_the_activity_log_has_who_whom_roles_and_note_and_no_secret(
        self, admin, login_as, person
    ):
        client = login_as(admin, AREA_ADMIN)
        before = timezone.now()
        done = confirm(client, person, admin, role_codes=[R.SECRETARY, R.TREASURER])
        credential = done.context["credential"]
        account = created()
        entry = AuditEntry.objects.get(action=audit.Action.ADMIN_ACCOUNT_CREATED)
        assert entry.actor_account_id == admin.pk
        assert entry.actor_roles == [R.ADMINISTRATOR]
        assert entry.created_at >= before
        assert (entry.target_type, entry.target_id) == ("accounts.account", str(account.pk))
        assert entry.reason == NOTE
        assert entry.details["username"] == USERNAME
        assert entry.details["person_id"] == person.pk
        assert entry.details["roles"] == [R.SECRETARY, R.TREASURER]
        assert set(entry.details) == {"username", "person_id", "roles", "temporary_until"}
        assert credential not in str(entry.__dict__)
        assigned = AuditEntry.objects.filter(action=audit.Action.ROLE_ASSIGNED)
        assert sorted(assigned.values_list("new_value", flat=True)) == [R.SECRETARY, R.TREASURER]
        assert set(assigned.values_list("reason", flat=True)) == {NOTE}

    def test_the_generated_credential_meets_the_password_policy(self):
        probe = Account(login="marta.secretaria", notification_email="avisos@example.org")
        for _attempt in range(200):
            credential = new_temporary_password()
            assert re.fullmatch(SHAPE, credential)
            password_validation.validate_password(credential, probe)

    def test_the_service_keeps_asking_until_the_credential_passes_the_policy(self, admin, person):
        weak_then_good = ["ABCD-EFG", "ABCD-EFGH-JKLM-NPQR"]  # la primera és massa curta
        with mock.patch.object(roles, "new_temporary_password", side_effect=weak_then_good):
            _, credential = roles.create_admin_account(
                person, USERNAME, role_codes=[R.SECRETARY], by=admin, note=NOTE
            )
        assert credential == "ABCD-EFGH-JKLM-NPQR"

    def test_the_personal_account_of_the_same_person_is_left_alone(self, admin, make_person):
        person = make_person("Joan", "Vila")
        personal = Account.objects.create_personal(person, "joan@example.org", PASSWORD)
        account, _ = roles.create_admin_account(
            person, "joan.admin", role_codes=[R.BOARD], by=admin, note=NOTE
        )
        personal.refresh_from_db()
        assert personal.person == account.person == person
        assert personal.check_password(PASSWORD) and personal.password_temporary_until is None
        assert personal.status == Account.Status.PENDING  # el que ja era

    def test_the_notification_email_is_not_unique_and_is_not_a_login(self, admin, make_person):
        for number in range(2):
            roles.create_admin_account(
                make_person(f"Persona{number}", "Prova"),
                f"compte.{number}",
                role_codes=[R.BOARD],
                by=admin,
                note=NOTE,
                notification_email="avisos@example.org",
            )
        assert Account.objects.filter(notification_email="avisos@example.org").count() == 2
        assert not Account.objects.filter(login="avisos@example.org").exists()

    def test_it_is_all_or_nothing(self, admin, person):
        real = roles.assign_role
        calls = []

        def second_fails(*args, **kwargs):
            calls.append(args[1])
            if len(calls) == 2:
                raise ValidationError("Error de proves.")
            return real(*args, **kwargs)

        with mock.patch.object(roles, "assign_role", side_effect=second_fails):
            with pytest.raises(ValidationError):
                roles.create_admin_account(
                    person, USERNAME, role_codes=[R.SECRETARY, R.TREASURER], by=admin, note=NOTE
                )
        assert created() is None
        assert not AccountRole.objects.filter(role__code__in=[R.SECRETARY, R.TREASURER]).exists()
        assert not AuditEntry.objects.filter(action=audit.Action.ADMIN_ACCOUNT_CREATED).exists()


class TestRules:
    def test_a_taken_username_is_refused_and_says_only_that(self, admin, login_as, person):
        client = login_as(admin, AREA_ADMIN)
        for username in ("anna.admin", "Anna.Admin"):
            page = review(client, person, username=username)
            assert page.context["form"].errors["username"] == ["Aquest nom d'usuari ja està en ús."]
            assert page.context["review"] is False
        assert Account.objects.filter(kind=Account.Kind.ADMIN).count() == 1
        admin.refresh_from_db()
        assert admin.failed_login_count == 0  # ni un codi gastat

    def test_the_service_refuses_a_taken_username_too(self, admin, person):
        with pytest.raises(ValidationError) as error:
            roles.create_admin_account(
                person, "ANNA.admin", role_codes=[R.BOARD], by=admin, note=NOTE
            )
        assert error.value.messages == ["Aquest nom d'usuari ja està en ús."]

    @pytest.mark.parametrize("username", ["ab", "amb espai", "amb@arrova", "a" * 51, "àccent.x"])
    def test_the_username_policy_is_the_usual_one(self, admin, login_as, person, username):
        page = review(login_as(admin, AREA_ADMIN), person, username=username)
        assert page.context["form"].has_error("username")
        assert created(username) is None

    def test_a_person_who_already_has_an_admin_account_gets_no_second_one(
        self, admin, login_as, make_admin
    ):
        client = login_as(admin, AREA_ADMIN)
        page = review(client, admin.person)
        assert page.context["form"].errors["person"] == [
            "Aquesta persona ja té un compte d'administrador."
        ]
        with pytest.raises(ValidationError):
            roles.create_admin_account(
                admin.person, "altre.compte", role_codes=[R.BOARD], by=admin, note=NOTE
            )
        assert Account.objects.filter(person=admin.person, kind=Account.Kind.ADMIN).count() == 1

    @pytest.mark.parametrize("kind", ["anonymised", "technical", "missing"])
    def test_only_an_active_non_technical_person_can_have_an_account(
        self, admin, login_as, make_person, kind
    ):
        person = make_person("Anònim", "Prova")
        if kind == "anonymised":
            Person.objects.filter(pk=person.pk).update(
                status=Person.Status.ANONYMISED, anonymous_ref="A-9001"
            )
        elif kind == "technical":
            Person.objects.filter(pk=person.pk).update(origin=Person.Origin.TECHNICAL)
        else:
            Person.objects.filter(pk=person.pk).delete()
        page = review(login_as(admin, AREA_ADMIN), person)
        assert page.context["form"].has_error("person")
        with pytest.raises(ValidationError):
            roles.create_admin_account(person, USERNAME, role_codes=[R.BOARD], by=admin, note=NOTE)
        assert created() is None

    @pytest.mark.parametrize("bad", [[], ["member"], ["visitor"], ["guest"], ["inexistent"]])
    def test_only_the_roles_that_can_be_assigned_are_accepted(self, admin, login_as, person, bad):
        page = review(login_as(admin, AREA_ADMIN), person, role_codes=bad)
        assert page.context["form"].has_error("roles")
        with pytest.raises(ValidationError):
            roles.create_admin_account(person, USERNAME, role_codes=bad, by=admin, note=NOTE)
        assert created() is None

    def test_the_roles_offered_are_the_ones_the_role_editor_assigns(self, admin, login_as):
        page = login_as(admin, AREA_ADMIN).get(reverse(CREATE))
        offered = {role.code for role in page.context["form"].role_choices}
        assert offered == set(
            RoleModel.objects.filter(is_management=True).values_list("code", flat=True)
        )

    def test_the_number_of_creations_per_hour_is_limited(self, admin, make_person):
        for number in range(roles.ADMIN_CREATION_LIMIT):
            roles.create_admin_account(
                make_person(f"Persona{number}", "Prova"),
                f"compte.{number}",
                role_codes=[R.BOARD],
                by=admin,
                note=NOTE,
            )
        extra = make_person("Una", "Mes")
        with pytest.raises(ValidationError) as error:
            roles.create_admin_account(
                extra, "compte.sis", role_codes=[R.BOARD], by=admin, note=NOTE
            )
        assert error.value.messages == [str(roles.CREATION_LIMITED)]
        assert created("compte.sis") is None
        # Passada l'hora, torna a poder (el registre no es pot esborrar: s'avança el rellotge).
        later = timezone.now() + roles.ADMIN_CREATION_WINDOW + timedelta(minutes=1)
        with mock.patch("django.utils.timezone.now", return_value=later):
            assert not roles.creation_limited(admin)

    def test_the_limit_is_checked_before_a_totp_code_is_spent(
        self, admin, login_as, person, make_person
    ):
        for number in range(roles.ADMIN_CREATION_LIMIT):
            roles.create_admin_account(
                make_person(f"Persona{number}", "Prova"),
                f"compte.{number}",
                role_codes=[R.BOARD],
                by=admin,
                note=NOTE,
            )
        client = login_as(admin, AREA_ADMIN)
        assert client.get(reverse(CREATE)).context["limited"] is True
        page = confirm(client, person, admin)
        assert escape(str(roles.CREATION_LIMITED)) in page.content.decode()
        assert created() is None
        assert TotpDevice.objects.get(account=admin).last_used_step is None


class TestPersonSelector:
    """F2: una persona només es pot triar si el selector (amb el seu mínim de lletres, límit i
    registre) l'ha ensenyada a aquesta sessió: cap altre id no es resol ni dona nom."""

    def post(self, client, step, person, admin, steps=0):
        extra = {"note": NOTE, "code": code_for(admin, steps), "reviewed": "on"}
        return client.post(reverse(CREATE), {"step": step, **data(person), **extra})

    @pytest.mark.parametrize("step", ["edit", "details", "confirm"])
    def test_an_id_the_selector_never_showed_gives_no_name_and_creates_nothing(
        self, admin, login_as, make_person, step
    ):
        stranger = make_person("Nuria", "Pujolras")
        client = login_as(admin, AREA_ADMIN)
        page = self.post(client, step, stranger, admin)
        html = page.content.decode()
        assert "Nuria" not in html and "Pujolras" not in html
        assert page.context["review"] is False
        if step != "edit":
            assert page.context["form"].errors["person"] == ["Tria la persona del compte."]
        assert created() is None
        admin.refresh_from_db()
        assert admin.failed_login_count == 0  # ni un codi gastat

    def test_an_unseen_id_looks_the_same_whoever_it_is(self, admin, login_as, make_person):
        """Cap diferència entre una persona que existeix, una amb compte i una que no hi és."""
        client = login_as(admin, AREA_ADMIN)
        other = make_person("Nuria", "Pujolras")
        gone = make_person("Esborrada", "Prova")
        Person.objects.filter(pk=gone.pk).delete()
        errors = [
            self.post(client, "details", who, admin).context["form"].errors["person"]
            for who in (other, gone, admin.person)
        ]
        assert errors[0] == errors[1] == errors[2] == ["Tria la persona del compte."]

    def test_a_search_opens_exactly_the_people_it_returned(self, admin, login_as, make_person):
        shown = make_person("Nuria", "Pujolras")
        hidden = make_person("Pere", "Altre")
        client = login_as(admin, AREA_ADMIN)
        assert "Nuria" in client.post(reverse(SEARCH), {"q": "Nuria"}).content.decode()
        assert client.session[creation.SHOWN_PEOPLE] == [shown.pk]
        assert "Nuria" in self.post(client, "edit", shown, admin).content.decode()
        assert "Pere" not in self.post(client, "edit", hidden, admin).content.decode()
        assert self.post(client, "details", shown, admin).context["review"] is True

    def test_a_search_too_short_or_refused_shows_nobody(self, admin, login_as, make_person):
        make_person("Nuria", "Pujolras")
        client = login_as(admin, AREA_ADMIN)
        client.post(reverse(SEARCH), {"q": "Nu"})
        assert not client.session.get(creation.SHOWN_PEOPLE)

    def test_the_selector_is_still_logged(self, admin, login_as, make_person):
        make_person("Nuria", "Pujolras")
        client = login_as(admin, AREA_ADMIN)
        client.post(reverse(SEARCH), {"q": "Nuria"})
        assert AuditEntry.objects.filter(action="members.people_search").count() == 1


class TestReservedAndEmergency:
    @pytest.mark.parametrize("username", ["a-1.admin", "A-9001.Admin", "a-123456.admin"])
    def test_the_name_the_gdpr_erasure_gives_is_reserved(self, admin, login_as, person, username):
        """F3: l'anonimització posa `a-NNNN.admin` al compte esborrat; si algú el tingués ja, la
        bloquejaria (el nom d'usuari és únic)."""
        page = review(login_as(admin, AREA_ADMIN), person, username=username)
        assert page.context["form"].has_error("username")
        with pytest.raises(ValidationError):
            roles.create_admin_account(person, username, role_codes=[R.BOARD], by=admin, note=NOTE)
        assert created(username.lower()) is None

    @pytest.mark.parametrize("username", ["a-x.admin", "a-1.admins", "ba-1.admin", "a1.admin"])
    def test_similar_names_are_fine(self, admin, person, username):
        account, _ = roles.create_admin_account(
            person, username, role_codes=[R.BOARD], by=admin, note=NOTE
        )
        assert account.login == username

    def test_an_emergency_account_cannot_create_accounts(self, make_admin, login_as, person):
        emergency = make_admin(R.ADMINISTRATOR, emergency=True)
        with pytest.raises(Http404):
            roles.create_admin_account(
                person, USERNAME, role_codes=[R.BOARD], by=emergency, note=NOTE
            )
        client = login_as(emergency, AREA_ADMIN)
        assert client.get(reverse(CREATE)).status_code == 404
        assert review(client, person).status_code == 404
        assert confirm(client, person, emergency).status_code == 404
        assert client.post(reverse(SEARCH), {"q": "Marta"}).status_code == 404
        assert created() is None
        emergency.refresh_from_db()
        assert emergency.failed_login_count == 0  # ni un codi gastat

    def test_the_new_pending_account_gets_no_role_notice_but_the_administrators_do(
        self, admin, make_admin, person, django_capture_on_commit_callbacks
    ):
        """F7: el correu de notificació del compte nou encara no està verificat."""
        Account.objects.filter(pk=admin.pk).update(notification_email="anna@example.org")
        with django_capture_on_commit_callbacks(execute=True):
            roles.create_admin_account(
                person,
                USERNAME,
                role_codes=[R.SECRETARY],
                by=admin,
                note=NOTE,
                notification_email="avisos@example.org",
            )
        sent = OutgoingEmail.objects.filter(template=roles.ROLE_NOTICE_TEMPLATE)
        assert list(sent.values_list("to_address", flat=True)) == ["anna@example.org"]


class TestFirstAccess:
    @pytest.fixture
    def new_account(self, admin, person):
        account, credential = roles.create_admin_account(
            person, USERNAME, role_codes=[R.ADMINISTRATOR], by=admin, note=NOTE
        )
        return account, credential

    def log_in(self, client, credential, username=USERNAME):
        return client.post(reverse(LOGIN), {"login": username, "password": credential})

    def test_a_pending_account_is_not_an_operational_administrator(self, admin, new_account):
        account, _ = new_account
        assert account.status == Account.Status.PENDING
        assert not roles.operational_admins().filter(pk=account.pk).exists()
        # L'únic operatiu continua sent «anna.admin»: el compte nou no hi compta.
        assert roles.leaves_no_operational_admin(admin)
        assert roles.admin_shortage_warning()

    def test_it_cannot_get_a_session_without_the_new_password_and_the_second_factor(
        self, client, new_account
    ):
        account, credential = new_account
        assert self.log_in(client, credential)["Location"] == reverse(ENROL)
        assert "_auth_user_id" not in client.session
        assert client.get(reverse("administration:home")).status_code == 302
        # Sense donar d'alta el doble factor, la pantalla del canvi de contrasenya no s'hi pot
        # arribar a pèl: res no canvia i el compte continua pendent.
        posted = {"new_password1": NEW_PASSWORD, "new_password2": NEW_PASSWORD}
        assert client.post(reverse(CHANGE), posted)["Location"] == reverse(LOGIN)
        account.refresh_from_db()
        assert account.status == Account.Status.PENDING
        assert account.check_password(credential)
        assert "_auth_user_id" not in client.session

    def test_first_access_changes_the_password_enrols_the_second_factor_and_activates(
        self, client, new_account
    ):
        account, credential = new_account
        assert self.log_in(client, credential)["Location"] == reverse(ENROL)
        client.get(reverse(ENROL))
        device = TotpDevice.objects.get(account=account)
        enrolled = client.post(reverse(ENROL), {"code": pyotp.TOTP(totp.secret_of(device)).now()})
        assert enrolled.context["continue_url"] == reverse(CHANGE)  # després dels codis
        assert "_auth_user_id" not in client.session  # encara cap sessió
        same = client.post(
            reverse(CHANGE), {"new_password1": credential, "new_password2": credential}
        )
        assert same.context["form"].has_error("new_password1")
        done = client.post(
            reverse(CHANGE), {"new_password1": NEW_PASSWORD, "new_password2": NEW_PASSWORD}
        )
        assert done["Location"] == reverse("administration:home")
        assert "_auth_user_id" in client.session
        account.refresh_from_db()
        assert account.status == Account.Status.ACTIVE
        assert account.password_temporary_until is None
        assert account.check_password(NEW_PASSWORD) and not account.check_password(credential)
        assert account.has_totp
        # Ara sí que és un administrador operatiu, i el registre ho diu.
        assert roles.operational_admins().filter(pk=account.pk).exists()
        entry = AuditEntry.objects.get(action=audit.Action.ADMIN_ACCOUNT_ACTIVATED)
        assert (entry.old_value, entry.new_value) == ("pending", "active")
        assert entry.actor_account_id == account.pk
        # La credencial temporal ja no serveix.
        client.post(reverse("administration:logout"))
        assert self.log_in(client, credential).status_code == 200
        assert "_auth_user_id" not in client.session

    def test_an_expired_temporary_password_does_not_get_in_and_a_reset_fixes_it(
        self, client, admin, new_account
    ):
        account, credential = new_account
        Account.objects.filter(pk=account.pk).update(
            password_temporary_until=timezone.now() - timedelta(seconds=1)
        )
        refused = self.log_in(client, credential)
        assert refused.status_code == 200
        assert escape(str(GENERIC_ERROR)) in refused.content.decode()
        assert FailedLogin.objects.filter(account=account).count() == 1
        # Un altre administrador restableix el compte pendent i ja pot fer el primer accés.
        new = roles.reset_password(account, by=admin, note=NOTE)[0]
        assert self.log_in(client, new)["Location"] == reverse(ENROL)

    def test_a_wrong_password_gets_the_generic_error_and_nothing_else(self, client, new_account):
        refused = self.log_in(client, "AAAA-BBBB-CCCC-DDDD")
        assert refused.status_code == 200
        assert escape(str(GENERIC_ERROR)) in refused.content.decode()
        assert "confirmar el correu" not in refused.content.decode()

    def test_it_never_enters_by_the_personal_entry(self, client, new_account):
        _, credential = new_account
        response = client.post(
            reverse("accounts:login"), {"login": USERNAME, "password": credential}
        )
        assert response.status_code == 200
        assert "_auth_user_id" not in client.session

    def test_a_pending_account_without_the_temporary_password_cannot_enter(
        self, client, new_account
    ):
        account, credential = new_account
        Account.objects.filter(pk=account.pk).update(password_temporary_until=None)
        refused = self.log_in(client, credential)
        assert refused.status_code == 200
        assert "_auth_user_id" not in client.session

    def test_a_disabled_pending_account_cannot_enter(self, client, admin, new_account):
        account, credential = new_account
        roles.deactivate_admin_account(account, by=admin, note=NOTE)
        assert self.log_in(client, credential).status_code == 200
        assert "_auth_user_id" not in client.session

    def test_the_accounts_list_shows_it_as_pending(self, admin, login_as, new_account):
        page = login_as(admin, AREA_ADMIN).get(reverse("administration:accounts"))
        html = text(page)
        assert USERNAME in html
        assert "Pendent del primer accés" in html
        assert reverse(CREATE) in html

    def reach_the_password_change(self, client, account, credential):
        """Entra amb la credencial temporal i dona d'alta el doble factor: només falta el canvi."""
        assert self.log_in(client, credential)["Location"] == reverse(ENROL)
        client.get(reverse(ENROL))
        device = TotpDevice.objects.get(account=account)
        enrolled = client.post(reverse(ENROL), {"code": pyotp.TOTP(totp.secret_of(device)).now()})
        assert enrolled.context["continue_url"] == reverse(CHANGE)
        return enrolled

    def change(self, client, password=NEW_PASSWORD):
        return client.post(reverse(CHANGE), {"new_password1": password, "new_password2": password})

    def test_the_second_factor_flag_without_a_device_does_not_open_the_password_change(
        self, client, new_account
    ):
        """T1: ni amb `second_factor` posat a la sessió es pot canviar la contrasenya (i activar
        el compte) sense un dispositiu TOTP donat d'alta."""
        account, credential = new_account
        assert self.log_in(client, credential)["Location"] == reverse(ENROL)
        session = client.session
        session["pending_auth"]["second_factor"] = True
        session.save()
        assert not TotpDevice.objects.filter(account=account, confirmed_at__isnull=False).exists()
        assert client.get(reverse(CHANGE))["Location"] == reverse(LOGIN)
        assert self.change(client)["Location"] == reverse(LOGIN)
        account.refresh_from_db()
        assert account.status == Account.Status.PENDING
        assert account.check_password(credential)
        assert "_auth_user_id" not in client.session
        assert not AuditEntry.objects.filter(action=audit.Action.ADMIN_ACCOUNT_ACTIVATED).exists()

    def test_it_comes_back_through_the_totp_step_when_the_enrolment_was_left_half_done(
        self, client, new_account
    ):
        """T3: si el primer accés es deixa a mig fer, el següent demana el codi del doble
        factor (`login_totp_view`, `_finish`) i després el canvi forçat de contrasenya."""
        account, credential = new_account
        self.reach_the_password_change(client, account, credential)
        client.cookies.clear()  # es tanca el navegador sense canviar la contrasenya
        account.refresh_from_db()
        assert account.status == Account.Status.PENDING and account.has_totp
        assert self.log_in(client, credential)["Location"] == reverse(CODE)
        wrong = client.post(reverse(CODE), {"code": "000000"})
        assert wrong.status_code == 200 and "_auth_user_id" not in client.session
        step = client.post(reverse(CODE), {"code": code_for(account, 1)})
        assert step["Location"] == reverse(CHANGE)
        assert "_auth_user_id" not in client.session
        assert self.change(client)["Location"] == reverse("administration:home")
        account.refresh_from_db()
        assert account.status == Account.Status.ACTIVE and account.check_password(NEW_PASSWORD)

    def test_a_recovery_code_on_a_pending_account_still_ends_in_the_forced_change(
        self, client, new_account
    ):
        account, credential = new_account
        codes = self.reach_the_password_change(client, account, credential).context["codes"]
        client.cookies.clear()
        assert self.log_in(client, credential)["Location"] == reverse(CODE)
        used = client.post(reverse(CODE), {"code": codes[0]})
        assert used["Location"] == reverse(ENROL)  # el factor s'esborra: es torna a donar d'alta
        assert "_auth_user_id" not in client.session
        account.refresh_from_db()
        assert account.status == Account.Status.PENDING and not account.has_totp
        client.get(reverse(ENROL))
        device = TotpDevice.objects.get(account=account)
        again = client.post(reverse(ENROL), {"code": pyotp.TOTP(totp.secret_of(device)).now()})
        assert again.context["continue_url"] == reverse(CHANGE)
        assert self.change(client)["Location"] == reverse("administration:home")
        account.refresh_from_db()
        assert account.status == Account.Status.ACTIVE
        # El codi gastat no torna a servir.
        client.post(reverse("administration:logout"))
        assert self.log_in(client, NEW_PASSWORD)["Location"] == reverse(CODE)
        assert client.post(reverse(CODE), {"code": codes[0]}).status_code == 200

    @pytest.mark.parametrize("change", ["disabled", "expired", "reset"])
    def test_a_change_that_lands_during_the_first_access_is_not_overwritten(
        self, client, admin, new_account, change
    ):
        """F1: l'activació bloqueja el compte i torna a comprovar l'estat: una desactivació, la
        caducitat de la temporal o un restabliment que arribin entremig guanyen."""
        account, credential = new_account
        self.reach_the_password_change(client, account, credential)
        real = views.pending_account

        def read_then_change(request, area):
            found = real(request, area)  # el compte ja s'ha llegit...
            updates = {
                "disabled": {"status": Account.Status.DISABLED},
                "expired": {"password_temporary_until": timezone.now() - timedelta(seconds=1)},
                "reset": {"password": "pbkdf2_sha256$1$x$y"},
            }[change]
            Account.objects.filter(pk=account.pk).update(**updates)  # ...i ara canvia
            return found

        with mock.patch.object(views, "pending_account", read_then_change):
            response = self.change(client)
        assert response["Location"] == reverse(LOGIN)
        assert "_auth_user_id" not in client.session
        account.refresh_from_db()
        assert account.status == (
            Account.Status.DISABLED if change == "disabled" else Account.Status.PENDING
        )
        assert not account.check_password(NEW_PASSWORD)
        assert not AuditEntry.objects.filter(action=audit.Action.ADMIN_ACCOUNT_ACTIVATED).exists()
        assert not AuditEntry.objects.filter(action=audit.Action.PASSWORD_CHANGED).exists()

    def test_activating_the_account_warns_the_other_active_administrators(
        self, client, admin, new_account, django_capture_on_commit_callbacks
    ):
        """F5: el primer accés d'un compte nou és un fet de seguretat: s'avisa els altres
        administradors, amb hora i IP i sense cap secret."""
        account, credential = new_account
        Account.objects.filter(pk=admin.pk).update(notification_email="anna@example.org")
        Account.objects.filter(pk=account.pk).update(notification_email="nou@example.org")
        self.reach_the_password_change(client, account, credential)
        with django_capture_on_commit_callbacks(execute=True):
            done = client.post(
                reverse(CHANGE),
                {"new_password1": NEW_PASSWORD, "new_password2": NEW_PASSWORD},
                REMOTE_ADDR="203.0.113.7",
            )
        assert done["Location"] == reverse("administration:home")
        mails = OutgoingEmail.objects.filter(template=roles.ACTIVATION_NOTICE_TEMPLATE)
        assert [mail.to_address for mail in mails] == ["anna@example.org"]  # no al compte nou
        body = mails.get().body_text
        assert USERNAME in body and "203.0.113.7" in body
        for secret in (credential, NEW_PASSWORD):
            assert secret not in body and secret not in mails.get().subject


class TestSimultaneous(CommittedDataTestCase):
    """Amb PostgreSQL real i un fil per connexió (vegeu `CommittedDataTestCase`)."""

    def test_two_creations_at_once_cannot_pass_the_hourly_limit(self):
        """El servei bloqueja el compte de qui crea abans de comptar: de dues creacions alhora
        quan només en queda una, la segona espera, ho torna a comptar i és refusada."""
        by = Account.objects.create_admin(
            Person.objects.create(first_name="Anna", origin="in_person"), "anna.simultania"
        )
        AccountRole.objects.create(
            admin_account=by, role=RoleModel.objects.get(code=R.ADMINISTRATOR)
        )

        def person(number):
            return Person.objects.create(first_name=f"Persona{number}", origin="in_person")

        for number in range(roles.ADMIN_CREATION_LIMIT - 1):
            roles.create_admin_account(
                person(number), f"compte.{number}", role_codes=[R.BOARD], by=by, note=NOTE
            )
        newcomers = [person(10), person(11)]

        def create(number):
            def run():
                try:
                    roles.create_admin_account(
                        newcomers[number],
                        f"simultani.{number}",
                        role_codes=[R.BOARD],
                        by=by,
                        note=NOTE,
                    )
                except ValidationError as error:
                    return error.messages
                return "created"

            return run

        results = run_together([create(0), create(1)])

        assert results.count("created") == 1
        assert [r for r in results if r != "created"] == [[str(roles.CREATION_LIMITED)]]
        assert Account.objects.filter(login__startswith="simultani.").count() == 1
        done = AuditEntry.objects.filter(
            action=audit.Action.ADMIN_ACCOUNT_CREATED, actor_account=by
        )
        assert done.count() == roles.ADMIN_CREATION_LIMIT
