"""Esdeveniments entre mòduls i `charge.paid` (decisió 049; T-M05b-21). La conciliació, que també
l'emet, és a `apps/treasury/tests/test_reconciliation_events.py`. Només dades inventades."""

from datetime import timedelta
from types import SimpleNamespace

import pytest
from django.db import transaction
from django.utils import timezone
from procrastinate.contrib.django import app
from procrastinate.contrib.django.models import ProcrastinateJob
from procrastinate.testing import InMemoryConnector

from apps.core import audit, charges, events, mail, tasks
from apps.core.models import AuditEntry, Event, EventDelivery, OutgoingEmail, Payment
from apps.core.tests.test_guest_links import admin_client

pytestmark = pytest.mark.django_db
SYSTEM = audit.system("proves-t-m05b-21")
PAYLOAD = {"charge": 1, "kind": "fee", "origin": "proves", "amount_cents": 9000}


@pytest.fixture
def subscribers(monkeypatch):
    """Una llista de subscriptors buida per a cada prova."""
    monkeypatch.setattr(events, "_subscribers", {})


def received_by(calls):
    def on_charge_paid(event):
        calls.append(event.payload)

    return on_charge_paid


def jobs():
    return ProcrastinateJob.objects.filter(task_name="core.deliver_event")


def logged(action):
    return AuditEntry.objects.filter(action=action)


class TestEmit:
    def test_the_event_and_its_job_in_the_same_transaction(self, subscribers):
        event = events.emit(events.CHARGE_PAID, PAYLOAD)
        assert (event.name, event.payload) == ("charge.paid", PAYLOAD)
        (job,) = jobs()
        assert job.args == {"event_id": event.pk} and job.queue_name == "events"
        assert logged(events.EMITTED).get().target_id == str(event.pk)

    def test_if_the_change_is_undone_there_is_no_event(self, subscribers):
        with pytest.raises(RuntimeError), transaction.atomic():
            events.emit(events.CHARGE_PAID, PAYLOAD)
            raise RuntimeError("es desfà el canvi")
        assert not Event.objects.exists() and not jobs().exists()

    def test_only_approved_events(self, subscribers):
        with pytest.raises(ValueError, match="no aprovat"):
            events.emit("charge.returned", PAYLOAD)
        with pytest.raises(ValueError, match="no aprovat"):
            events.subscribe("charge.returned", received_by([]))

    def test_a_charge_that_becomes_paid_emits_charge_paid(self, subscribers, make_person):
        charge = charges.create_charge(
            make_person(), kind="fee", amount_cents=9000, concept="Quota", origin="members",
            by=SYSTEM,
        )  # fmt: skip
        charges.record_payment(charge, method=Payment.Method.CARD, origin="provider", by=SYSTEM)
        (event,) = Event.objects.all()
        assert event.payload == {
            "charge": charge.pk,
            "kind": "fee",
            "origin": "members",
            "amount_cents": 9000,
        }

    def test_a_charge_that_does_not_become_paid_emits_nothing(self, subscribers, make_person):
        charge = charges.create_charge(
            make_person(), kind="fee", amount_cents=9000, concept="Quota", origin="members",
            by=SYSTEM,
        )  # fmt: skip
        charges.cancel(charge, "Prova", by=SYSTEM)
        assert not Event.objects.exists()


class TestDeliver:
    def test_each_subscriber_once(self, subscribers):
        calls = []
        events.subscribe(events.CHARGE_PAID, received_by(calls))
        event = events.emit(events.CHARGE_PAID, PAYLOAD)
        events.deliver(event.pk)
        assert calls == [PAYLOAD]
        (delivery,) = EventDelivery.objects.all()
        assert delivery.subscriber.endswith("received_by.<locals>.on_charge_paid")
        assert logged(events.DELIVERED).get().details == {"subscriber": delivery.subscriber}

    def test_a_repeated_event_does_not_run_the_subscriber_again(self, subscribers):
        calls = []
        events.subscribe(events.CHARGE_PAID, received_by(calls))
        event = events.emit(events.CHARGE_PAID, PAYLOAD)
        events.deliver(event.pk)
        events.deliver(event.pk)
        assert calls == [PAYLOAD]
        assert EventDelivery.objects.count() == 1
        assert logged(events.REPEATED).count() == 1

    def test_a_failing_subscriber_is_retried_alone_and_its_work_is_undone(self, subscribers):
        calls, attempts = [], []

        def failing(event):
            attempts.append(1)
            Event.objects.create(name="charge.paid", payload={"feina": "a mitges"})
            if len(attempts) == 1:
                raise RuntimeError("Núria Coll")  # el missatge no ha d'arribar al registre

        events.subscribe(events.CHARGE_PAID, received_by(calls))
        events.subscribe(events.CHARGE_PAID, failing)
        event = events.emit(events.CHARGE_PAID, PAYLOAD)
        with pytest.raises(events.DeliveryFailed):
            events.deliver(event.pk)
        assert calls == [PAYLOAD] and EventDelivery.objects.count() == 1
        assert Event.objects.count() == 1  # la feina del que ha fallat s'ha desfet
        failed = logged(events.FAILED).get()
        assert failed.details["error"] == "RuntimeError" and "Núria" not in str(failed.details)
        assert "Núria" not in failed.reason

        events.deliver(event.pk)  # el reintent de la cua
        assert calls == [PAYLOAD] and len(attempts) == 2
        assert EventDelivery.objects.count() == 2

    def test_without_subscribers_nothing_to_do(self, subscribers):
        event = events.emit(events.CHARGE_PAID, PAYLOAD)
        events.deliver(event.pk)
        assert not EventDelivery.objects.exists()

    def test_deliveries_are_unique_per_subscriber_in_the_database(self, subscribers):
        event = events.emit(events.CHARGE_PAID, PAYLOAD)
        EventDelivery.objects.create(event=event, subscriber="proves.un")
        with pytest.raises(Exception, match="event_delivery_once"), transaction.atomic():
            EventDelivery.objects.create(event=event, subscriber="proves.un")


def failing_a(event):
    raise RuntimeError("Núria Coll")  # el missatge no ha d'arribar al correu


def failing_b(event):
    raise ValueError


class TestAlert:
    """P-245 B (decisió 131): amb els reintents exhaurits, un correu a l'administrador."""

    @pytest.fixture(autouse=True)
    def recipient(self, settings, subscribers):
        settings.EMAIL_ALERT_TO = ["avisos@example.org"]
        events.subscribe(events.CHARGE_PAID, failing_a)

    def run(self, attempts=events.MAX_ATTEMPTS):
        """Una execució de la feina per a un esdeveniment nou, amb els intents que ja porta."""
        event = events.emit(events.CHARGE_PAID, {"secret": "Núria Coll"})
        with pytest.raises(events.DeliveryFailed):
            tasks.deliver_event(SimpleNamespace(job=SimpleNamespace(attempts=attempts)), event.pk)
        return event

    def test_one_email_says_what_failed_and_where_to_look_without_any_data(self, settings):
        event = self.run()
        email = OutgoingEmail.objects.get()
        assert email.to_address == "avisos@example.org" and email.person is None
        assert "- apps.core.tests.test_events.failing_a\n" in email.body_text
        link = f"{settings.PUBLIC_SITE_URL}/gestio/registre/?action=events.delivery_failed"
        assert link in email.body_text and "abans d'un dia" in email.body_text
        for private in ("Núria", "secret", "RuntimeError"):
            assert private not in email.subject + email.body_text
        entry = logged(events.ALERTED).get()
        assert entry.target_id == str(event.pk)
        assert entry.details == {
            "subscriber": "apps.core.tests.test_events.failing_a",
            "recipients": 1,
        }

    def test_the_link_shows_the_attempts_with_the_kind_of_error(self, settings, make_admin):
        self.run()
        link = OutgoingEmail.objects.get().body_text.split(settings.PUBLIC_SITE_URL)[1].split()[0]
        html = admin_client(make_admin("administrator")).get(link).content.decode()
        assert "apps.core.tests.test_events.failing_a: RuntimeError" in html
        assert "Núria" not in html

    def test_while_the_queue_will_try_again_there_is_no_email(self):
        self.run(attempts=events.MAX_ATTEMPTS - 1)
        assert not OutgoingEmail.objects.exists() and not logged(events.ALERTED).exists()

    def test_a_repeated_failure_waits_for_the_setting(self, monkeypatch):
        self.run()
        self.run()
        assert OutgoingEmail.objects.count() == 1
        later = timezone.now() + timedelta(days=1, minutes=1)
        monkeypatch.setattr(events, "timezone", SimpleNamespace(now=lambda: later))
        self.run()
        assert OutgoingEmail.objects.count() == 2
        monkeypatch.setattr(events.business_settings, "get", lambda key: 7)
        self.run()
        assert OutgoingEmail.objects.count() == 2

    def test_another_subscriber_that_fails_is_told_once_too(self):
        self.run()
        events.subscribe(events.CHARGE_PAID, failing_b)
        self.run()
        first, second = OutgoingEmail.objects.order_by("pk")
        assert "failing_b" not in first.body_text
        assert "failing_b" in second.body_text and "failing_a" not in second.body_text

    def test_without_an_address_it_only_stays_in_the_log(self, settings):
        settings.EMAIL_ALERT_TO = []
        self.run()
        assert not OutgoingEmail.objects.exists()
        assert logged(events.ALERTED).get().details["recipients"] == 0

    def test_an_email_that_cannot_be_sent_does_not_raise_another_alert(self, settings):
        settings.EMAIL_BACKEND = "apps.core.tests.test_mail.FailingBackend"
        self.run()
        email = OutgoingEmail.objects.get()
        for _attempt in range(settings.EMAIL_MAX_ATTEMPTS - 1):
            with pytest.raises(mail.EmailDeliveryError):
                mail.deliver(email.pk)
        mail.deliver(email.pk)  # l'últim intent: es dona per fallit
        assert OutgoingEmail.objects.get().status == OutgoingEmail.Status.FAILED
        assert logged(events.ALERTED).count() == 1
        assert Event.objects.count() == 1 and jobs().count() == 1

    def test_if_the_alert_itself_breaks_nothing_is_half_done_nor_tried_again(self, monkeypatch):
        def broken(*args, **kwargs):
            raise OSError("la cua no respon")

        monkeypatch.setattr(mail, "queue_email", broken)
        event = events.emit(events.CHARGE_PAID, PAYLOAD)
        job = SimpleNamespace(attempts=events.MAX_ATTEMPTS)
        with pytest.raises(OSError, match="la cua no respon") as error:
            tasks.deliver_event(SimpleNamespace(job=job), event.pk)
        assert tasks.EVENT_RETRY.get_retry_decision(exception=error.value, job=job) is None
        assert logged(events.FAILED).count() == 1 and not logged(events.ALERTED).exists()

    @pytest.mark.parametrize(("attempts", "alerts"), [(7, 0), (8, 1)])
    def test_the_real_worker_alerts_only_in_the_last_attempt(self, monkeypatch, attempts, alerts):
        """La cua de debò, en memòria: la feina rep el context i el nombre d'intents."""

        def deliver(event_id):
            raise events.DeliveryFailed("proves.un", "proves.dos")

        calls = []
        monkeypatch.setattr(events, "deliver", deliver)
        monkeypatch.setattr(events, "alert_failed", lambda *args: calls.append(args))
        queue = InMemoryConnector()
        with app.replace_connector(queue) as worker_app:
            tasks.deliver_event.configure().defer(event_id=1)
            queue.jobs[1]["attempts"] = attempts
            worker_app.run_worker(wait=False, queues=["events"], install_signal_handlers=False)
        assert calls == [(1, ("proves.un", "proves.dos"))] * alerts
        assert queue.jobs[1]["status"] == ("failed" if alerts else "todo")
