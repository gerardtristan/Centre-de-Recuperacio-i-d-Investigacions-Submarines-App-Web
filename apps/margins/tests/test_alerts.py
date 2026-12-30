"""T-M09-13: avís de marge baix (RN-M09-14, CA-M09-12). Només dades inventades."""

import pytest
from django.db import IntegrityError, transaction

from apps.activities.models import Enrolment
from apps.activities.tests.test_attendance import enrolled
from apps.core import business_settings, notices
from apps.core.models import AppendOnlyError, AuditEntry, OutgoingEmail
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.margins import alerts, planned
from apps.margins.models import LowMarginAlert
from apps.margins.tests.test_planned import activity as empty  # noqa: F401 (fixture)
from apps.margins.tests.test_planned import boat, treasurer  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db


@pytest.fixture
def activity(empty):  # noqa: F811
    """Amb una inscripció gratuïta: el previst són els costos. Sense cap, seria el marge si s'omple
    (P-1364), que es prova a `test_cost_previst_enc180`."""
    Enrolment.objects.filter(pk=enrolled(empty).pk).update(price_cents=0)
    return empty


@pytest.fixture
def addresses(activity, treasurer, make_admin):  # noqa: F811
    activity.responsible.contact_email = "responsable@example.org"
    activity.responsible.save()
    treasurer.notification_email = "tresoreria@example.org"
    treasurer.save()
    secretary = make_admin("secretary")  # sense MG2: no rep l'avís
    secretary.notification_email = "secretaria@example.org"
    secretary.save()


def sent():
    return OutgoingEmail.objects.filter(template=alerts.TEMPLATE)


def test_ca_m09_12_un_sol_avis_al_responsable_i_al_tresorer(activity, treasurer, addresses):  # noqa: F811
    planned.set_planned_cost(activity, boat(), 1000, by=treasurer)  # marge previst −1000
    assert sorted(sent().values_list("to_address", flat=True)) == [
        "responsable@example.org",
        "tresoreria@example.org",
    ]
    email = sent().first()
    assert "Sortida inventada" in email.subject and "-10,00\xa0€" in email.body_text
    assert LowMarginAlert.objects.get().margin_cents == -1000
    assert AuditEntry.objects.get(action=alerts.ALERT_SENT).details["threshold"] == 0

    planned.set_planned_cost(activity, boat(), 1000, by=treasurer, note="La mateixa previsió")
    assert sent().count() == 2  # la previsió no ha canviat: cap avís repetit


def test_una_previsio_nova_per_sota_torna_a_avisar(activity, treasurer, addresses):  # noqa: F811
    planned.set_planned_cost(activity, boat(), 1000, by=treasurer)
    planned.set_planned_cost(activity, boat(), 1500, by=treasurer)
    assert sent().count() == 4
    assert list(LowMarginAlert.objects.values_list("margin_cents", flat=True)) == [-1000, -1500]


def test_al_llindar_o_per_sobre_no_avisa(activity, treasurer, addresses):  # noqa: F811
    planned.set_planned_cost(activity, boat(), 0, by=treasurer)  # marge previst 0 = llindar
    assert not sent().exists()


def test_el_llindar_es_un_ajust(activity, treasurer, addresses, monkeypatch):  # noqa: F811
    assert business_settings.get(alerts.THRESHOLD) == 0  # VC-31: 0 € d'inici
    monkeypatch.setattr(alerts.business_settings, "get", lambda key, at=None: -5000)
    planned.set_planned_cost(activity, boat(), 1000, by=treasurer)
    assert not sent().exists()  # −1000 no és per sota de −5000


def test_treure_un_cost_previst_tambe_comprova_el_marge(activity, treasurer, addresses):  # noqa: F811
    cost = planned.set_planned_cost(activity, boat(), 1000, by=treasurer)
    planned.remove_planned_cost(cost, by=treasurer)  # marge previst 0: cap avís nou
    assert sent().count() == 2


def tray(account):
    return [(n.title, n.text, n.url) for n in notices.for_account(account)]


def test_enc_035_l_avis_tambe_a_la_safata_un_cop_per_previsio(activity, treasurer, make_admin):  # noqa: F811
    """RN-M09-14 (MAN-47): correu i app. Cap dels comptes no té correu: la safata no en depèn."""
    responsible, secretary = make_admin("courses_manager"), make_admin("secretary")
    activity.responsible = responsible.person
    activity.save()
    for _ in range(2):  # la segona vegada, la previsió no canvia
        planned.set_planned_cost(activity, boat(), 1000, by=treasurer)
    title = "Marge previst per sota del llindar"
    text = "«Sortida inventada»: el marge previst és de -10,00\xa0€ i el llindar, de 0,00\xa0€."
    url = f"/gestio/marges/{activity.pk}/"
    assert tray(responsible) == tray(treasurer) == [(title, text, url)]
    assert not tray(secretary)  # sense MG2 ni l'activitat
    planned.set_planned_cost(activity, boat(), 1500, by=treasurer)
    assert len(tray(responsible)) == len(tray(treasurer)) == 2


def test_enc_035_l_enllac_nomes_si_el_compte_pot_obrir_el_marge(activity, treasurer, make_admin):  # noqa: F811
    secretary = make_admin("secretary")  # responsable, però sense MG6
    activity.responsible = secretary.person
    activity.save()
    planned.set_planned_cost(activity, boat(), 1000, by=treasurer)
    assert [url for _title, _text, url in tray(secretary)] == [""]


def test_enc_035_el_tresorer_responsable_en_rep_un_de_sol(activity, treasurer):  # noqa: F811
    activity.responsible = treasurer.person
    activity.save()
    planned.set_planned_cost(activity, boat(), 1000, by=treasurer)
    assert len(tray(treasurer)) == 1


def test_un_avis_sempre_per_sota_del_llindar_i_nomes_insert(activity):  # noqa: F811
    with pytest.raises(IntegrityError), transaction.atomic():
        LowMarginAlert.objects.create(activity=activity, margin_cents=0, threshold_cents=0)
    alert = LowMarginAlert.objects.create(activity=activity, margin_cents=-1, threshold_cents=0)
    with pytest.raises(AppendOnlyError):
        alert.delete()
