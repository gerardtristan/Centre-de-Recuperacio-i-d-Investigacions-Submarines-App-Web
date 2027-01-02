# ruff: noqa: F811 (fixtures importades com a paràmetres)
"""MAN-92 (ENC-183): a les passades automàtiques del 02, l'error d'un element no atura els altres:
queda al registre del servidor i la feina queda fallida. Només dades inventades."""

import datetime

import pytest

from apps.activities import cancellation, card_photos, deadlines, notifications
from apps.activities.models import Activity, CertificationCardPhoto, Enrolment, ReminderSent
from apps.core.models import OutgoingEmail, Person
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.payments.tests.test_processing import notify, run_queue

from .helpers import an_outing
from .test_attendance import DAY, enrolled, opened
from .test_cancellation import bizum_waiting, provider  # noqa: F401 (fixture)
from .test_card_photos import cert, holder, photos_on, upload  # noqa: F401 (fixtures)
from .test_card_photos_47 import three_months  # noqa: F401 (fixture)
from .test_deadlines import LATER, NOW, an_open_outing, enrol, manager  # noqa: F401 (fixture)
from .test_filings import levels, padi_cert, secretary  # noqa: F401 (fixtures)

pytestmark = pytest.mark.django_db


@pytest.fixture
def breaks_the_first(monkeypatch):
    """`target.name` falla sempre per al primer element que rep; torna quins han fallat."""

    def install(target, name, key):
        real, broken = getattr(target, name), []

        def call(item, *args, **kwargs):
            broken[:] = broken or [key(item)]
            if key(item) in broken:
                raise RuntimeError("Error inventat (prova)")
            return real(item, *args, **kwargs)

        monkeypatch.setattr(target, name, call)
        return broken

    return install


def test_els_terminis_d_una_activitat_no_aturen_els_de_les_altres(
    manager, breaks_the_first, caplog
):
    for _ in range(2):
        enrol(an_open_outing(manager))
    broken = breaks_the_first(deadlines, "offer_free_places", lambda activity: activity.pk)
    with pytest.raises(RuntimeError, match="Error inventat"):
        deadlines.run_deadlines(now=LATER)
    status = dict(Enrolment.objects.values_list("activity_id", "status"))
    # La que falla no queda a mitges: la inscripció encara no ha caducat.
    assert status.pop(broken[0]) == "pending_payment" and [*status.values()] == ["expired"]
    assert f"activitat {broken[0]}" in caplog.text


def test_el_carrec_d_una_inscripcio_cancellada_no_atura_els_altres(
    manager, breaks_the_first, caplog
):
    for _ in range(2):
        row, attempt = bizum_waiting(an_open_outing(manager))
        cancellation.cancel_enrolment(row, by=manager, reason="No puc venir.", now=NOW)
        notify(attempt, status="expired", event_id=f"ev-{attempt.pk}")
    run_queue()
    broken = breaks_the_first(cancellation, "settle_charges", lambda r: r.pk)
    with pytest.raises(RuntimeError, match="Error inventat"):
        cancellation.retry_pending_voids()
    rows = {row.pk: row for row in Enrolment.objects.select_related("charge")}
    left, (other,) = rows.pop(broken[0]), rows.values()
    assert (left.charge.status, left.void_pending_since) == ("pending", NOW)  # es torna a provar
    assert (other.charge.status, other.void_pending_since) == ("cancelled", None)
    assert f"inscripció {broken[0]}" in caplog.text


def test_el_recordatori_d_un_inscrit_no_atura_els_dels_altres(manager, breaks_the_first, caplog):
    """Un recordatori només es mira un dia: els que s'aturaven no el rebien mai."""
    outing = opened(an_outing(manager, starts_on=DAY, ends_on=DAY), Activity.Status.OPEN)
    rows = {row.person_id: row.pk for row in (enrolled(outing, n) for n in ("Una", "Dues", "Tres"))}
    for person in rows:
        Person.objects.filter(pk=person).update(contact_email=f"p{person}@example.org")
    broken = breaks_the_first(notifications.recipients, "email_for", lambda person: person.pk)
    with pytest.raises(RuntimeError, match="Error inventat"):
        notifications.send_reminders(DAY - datetime.timedelta(days=2))
    failed = rows.pop(broken[0])
    sent = ReminderSent.objects.values_list("enrolment_id", flat=True)
    assert sorted(sent) == sorted(rows.values())
    assert (
        OutgoingEmail.objects.count() == 2
        and f"(inscripció, sessió) ({failed}, None)" in caplog.text
    )


def test_la_foto_d_un_carnet_no_atura_l_esborrat_de_les_altres(
    photos_on, three_months, cert, holder, breaks_the_first, caplog
):
    for side in ("front", "back"):
        upload(cert, holder, side=side)
    broken = breaks_the_first(card_photos.files, "delete_now", lambda file: file.pk)
    with pytest.raises(RuntimeError, match="Error inventat"):
        card_photos.purge_expired(datetime.date(2100, 1, 1))
    left = CertificationCardPhoto.objects.get()  # la fila torna amb el fitxer: res a mitges
    assert [left.file_id] == broken and f"carnet {left.pk}" in caplog.text
