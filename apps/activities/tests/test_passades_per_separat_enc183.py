# ruff: noqa: F811 (fixtures importades com a paràmetres)
"""MAN-92 (ENC-183): a les passades automàtiques del 02, l'error d'un element no atura els altres:
queda al registre del servidor i la feina queda fallida. Només dades inventades."""

import datetime

import pytest

from apps.activities import cancellation, card_photos, deadlines
from apps.activities.models import CertificationCardPhoto, Enrolment
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)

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
        row, _attempt = bizum_waiting(an_open_outing(manager))
        cancellation.cancel_enrolment(row, by=manager, reason="No puc venir.", now=NOW)
    seen = []
    broken = breaks_the_first(cancellation, "settle_charges", lambda r: seen.append(r.pk) or r.pk)
    with pytest.raises(RuntimeError, match="Error inventat"):
        cancellation.retry_pending_voids()
    assert len(set(seen)) == 2 and f"inscripció {broken[0]}" in caplog.text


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
