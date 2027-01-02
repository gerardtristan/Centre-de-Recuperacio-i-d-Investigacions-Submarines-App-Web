"""T-M09-13: avís de marge baix (RN-M09-14, CA-M09-12). Només dades inventades."""

from datetime import timedelta
from importlib import import_module

import pytest
from django.apps import apps as django_apps
from django.db import IntegrityError, transaction
from django.utils import timezone
from procrastinate.contrib.django.models import ProcrastinateJob

from apps.activities import states
from apps.activities import tasks as clock
from apps.activities.models import Activity, Enrolment
from apps.activities.tests.test_attendance import enrolled
from apps.core import business_settings, notices
from apps.core.models import AppendOnlyError, AuditEntry, OutgoingEmail, Setting
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.margins import alerts, planned, tasks
from apps.margins.models import LowMarginAlert, NoEnrolmentsAlert, PlannedCost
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


# --- P-1397 B (decisió 141): també en tancar les inscripcions -------------------------------------


@pytest.fixture
def opened(empty, treasurer, addresses):  # noqa: F811
    """Oberta, amb un cost previst que surt a compte si s'omple: en desar-lo, cap avís."""
    Activity.objects.filter(pk=empty.pk).update(
        status="open", registration_closes_at=timezone.now() + timedelta(days=1),
        starts_on=timezone.localdate() + timedelta(days=9),
        ends_on=timezone.localdate() + timedelta(days=9),
    )  # fmt: skip
    empty.refresh_from_db()
    Enrolment.objects.filter(activity=empty).delete()
    planned.set_planned_cost(empty, boat(), 10000, by=treasurer)
    assert not sent().exists()
    return empty


def closed_by_hand(activity, manager):
    states.close_registration(activity, by=manager)


def closed_by_the_clock(activity, manager):
    states.advance_by_clock(now=activity.registration_closes_at)
    states.advance_by_clock(now=activity.registration_closes_at)  # la cua hi torna a passar


@pytest.mark.parametrize("close", [closed_by_hand, closed_by_the_clock])
def test_en_tancar_les_inscripcions_compta_els_inscrits(opened, make_admin, close):  # noqa: F811
    enrolled(opened)
    price = Enrolment.objects.get(activity=opened).price_cents
    close(opened, make_admin("courses_manager"))
    opened.refresh_from_db()
    assert opened.status == "registration_closed"
    assert LowMarginAlert.objects.get().margin_cents == price - 10000 < 0
    assert sent().count() == 2 and "si s'omple" not in sent().first().body_text


def test_tancar_i_reobrir_no_repeteix_l_avis(opened, make_admin):  # noqa: F811
    manager = make_admin("courses_manager")
    enrolled(opened)
    for _ in range(2):
        states.close_registration(opened, by=manager)
        states.reopen_registration(opened, by=manager)
    assert sent().count() == 2 and LowMarginAlert.objects.count() == 1
    enrolled(opened, "Una altra")  # la previsió ha canviat i encara no surt a compte
    states.close_registration(opened, by=manager)
    assert sent().count() == 4 and LowMarginAlert.objects.count() == 2


def test_l_avis_de_desar_el_cost_no_es_repeteix_en_tancar(opened, treasurer, make_admin):  # noqa: F811
    enrolled(opened)
    planned.set_planned_cost(opened, boat(), 11000, by=treasurer)
    assert sent().count() == 2
    states.close_registration(opened, by=make_admin("courses_manager"))
    assert sent().count() == 2


# --- P-1354 B (decisió 142): tancada sense cap inscrit --------------------------------------------


def empty_sent():
    return OutgoingEmail.objects.filter(template=alerts.EMPTY_TEMPLATE)


@pytest.mark.parametrize("close", [closed_by_hand, closed_by_the_clock])
def test_tancada_sense_inscrits_i_amb_costos_un_avis_que_diu_aixo(
    opened, treasurer, make_admin, close  # noqa: F811
):  # fmt: skip
    """Surt a compte si s'omple: no és cap avís de marge baix. Diu què ha passat i quant costa."""
    manager, secretary = make_admin("courses_manager"), make_admin("secretary")
    close(opened, manager)
    said = "sense cap inscrit i l'activitat té 100,00\xa0€ de costos"
    assert sorted(empty_sent().values_list("to_address", flat=True)) == [
        "responsable@example.org", "tresoreria@example.org",
    ]  # fmt: skip
    assert "Sortida inventada" in empty_sent().first().subject
    assert all(said in email.body_text for email in empty_sent())
    assert not sent().exists() and not LowMarginAlert.objects.exists()
    text = (
        "«Sortida inventada»: les inscripcions s'han tancat sense cap inscrit i té "
        "100,00\xa0€ de costos."
    )
    url = f"/gestio/marges/{opened.pk}/"
    title = "Inscripcions tancades sense cap inscrit"
    assert tray(treasurer) == [(title, text, url)] and not tray(secretary)
    entry = AuditEntry.objects.get(action=alerts.EMPTY_ALERT_SENT)
    assert entry.details == {"cost": 10000, "emails": 2}


def test_tancar_reobrir_i_tornar_a_tancar_sense_ningu_no_repeteix_l_avis(opened, make_admin):  # noqa: F811
    manager = make_admin("courses_manager")
    for _ in range(3):
        states.close_registration(opened, by=manager)
        states.reopen_registration(opened, by=manager)
    assert empty_sent().count() == 2 and NoEnrolmentsAlert.objects.get().cost_cents == 10000


def test_mai_surten_alhora_el_de_sense_inscrits_i_el_de_marge_baix(opened, treasurer, make_admin):  # noqa: F811
    """Encara que tampoc no surti a compte si s'omple, en tancar buida només surt l'un."""
    planned.set_planned_cost(opened, boat(), 900000, by=treasurer)
    assert sent().count() == 2  # el de desar el cost
    manager = make_admin("courses_manager")
    PlannedCost.objects.filter(activity=opened).update(amount_cents=950000)
    states.close_registration(opened, by=manager)
    assert (sent().count(), empty_sent().count()) == (2, 2)
    states.reopen_registration(opened, by=manager)
    enrolled(opened)  # amb algú, val el marge, com sempre
    states.close_registration(opened, by=manager)
    assert (sent().count(), empty_sent().count()) == (4, 2)


def test_qui_espera_placa_o_l_ha_deixat_passar_no_es_cap_inscrit(opened, make_admin):  # noqa: F811
    for status in ("waitlisted", "expired"):  # els mateixos que no compten al marge (P-1364)
        enrolled(opened, status, status)
    states.close_registration(opened, by=make_admin("courses_manager"))
    assert empty_sent().count() == 2


def test_sense_cap_cost_no_hi_ha_cap_avis(opened, make_admin, monkeypatch):  # noqa: F811
    """Tampoc el de marge baix, encara que el llindar sigui més alt que el marge si s'omple."""
    PlannedCost.objects.filter(activity=opened).delete()
    monkeypatch.setattr(alerts.business_settings, "get", lambda key, at=None: 10**9)
    states.close_registration(opened, by=make_admin("courses_manager"))
    assert not OutgoingEmail.objects.exists()
    assert not NoEnrolmentsAlert.objects.exists() and not LowMarginAlert.objects.exists()


# --- MAN-89: un avís que no es pot posar a la cua no atura el tancament ---------------------------


@pytest.fixture
def broken_queue(monkeypatch):
    """La cua refusa el segon correu de l'activitat (el del tresorer): el primer ja hi era."""
    real = alerts.mail.queue_email

    def queue(template, *, to, context, **kwargs):
        if to == "tresoreria@example.org" and context["activity"] == "Sortida inventada":
            raise RuntimeError("La cua no respon (prova)")
        return real(template, to=to, context=context, **kwargs)

    monkeypatch.setattr(alerts.mail, "queue_email", queue)
    return lambda: monkeypatch.setattr(alerts.mail, "queue_email", real)  # torna a anar


def retries():
    return ProcrastinateJob.objects.filter(task_name="margins.retry_closing_alert")


def retry():
    """La passada següent de la cua, amb els arguments que s'hi han desat."""
    tasks.retry_closing_alert(**retries().get().args)


@pytest.mark.parametrize("people", [True, False])
@pytest.mark.parametrize("close", [closed_by_hand, closed_by_the_clock])
def test_si_l_avis_falla_es_tanca_igualment_i_surt_un_sol_cop_despres(
    opened, make_admin, broken_queue, caplog, close, people  # noqa: F811
):  # fmt: skip
    if people:
        enrolled(opened)
    close(opened, make_admin("courses_manager"))
    opened.refresh_from_db()
    assert opened.status == "registration_closed"
    # Res a mitges: ni el correu que ja era a la cua ni la marca que diria que ja s'ha avisat.
    assert not OutgoingEmail.objects.exists() and not notices.Notice.objects.exists()
    assert not LowMarginAlert.objects.exists() and not NoEnrolmentsAlert.objects.exists()
    assert "La cua no respon (prova)" in caplog.text
    with pytest.raises(alerts.AlertNotQueued):  # encara no va: la cua ho tornarà a provar
        retry()
    broken_queue()
    for _ in range(2):  # una feina es pot executar dues vegades
        retry()
    assert (sent() if people else empty_sent()).count() == OutgoingEmail.objects.count() == 2


def test_l_avis_que_falla_no_atura_el_tancament_de_les_altres(opened, treasurer, broken_queue):  # noqa: F811
    other = Activity.objects.get(pk=opened.pk)
    other.pk, other.title = None, "Una altra sortida"
    other.save()
    planned.set_planned_cost(other, boat(), 5000, by=treasurer)
    states.advance_by_clock(now=opened.registration_closes_at)
    assert set(Activity.objects.values_list("status", flat=True)) == {"registration_closed"}
    assert empty_sent().count() == 2 and NoEnrolmentsAlert.objects.get().activity == other
    assert retries().get().args == {"activity_id": opened.pk}


def test_si_la_cua_no_accepta_ni_el_reintent_tambe_es_tanca(
    opened, make_admin, broken_queue, monkeypatch, caplog  # noqa: F811
):  # fmt: skip
    def refuse(**kwargs):
        raise RuntimeError("Cap feina nova (prova)")

    monkeypatch.setattr(tasks.retry_closing_alert, "defer", refuse)
    closed_by_hand(opened, make_admin("courses_manager"))
    opened.refresh_from_db()
    assert opened.status == "registration_closed" and "Cap feina nova (prova)" in caplog.text


@pytest.mark.parametrize("status", ["open", "cancelled", "closed"])
def test_el_reintent_no_avisa_si_ja_no_toca(opened, make_admin, broken_queue, status):  # noqa: F811
    """Reoberta, es tornarà a mirar en tancar; cancel·lada o amb el marge tancat, ja no hi ha què
    decidir."""
    closed_by_hand(opened, make_admin("courses_manager"))
    Activity.objects.filter(pk=opened.pk).update(status=status, cancellation_reason="Prova")
    broken_queue()
    retry()
    assert not OutgoingEmail.objects.exists()


def test_un_error_de_dades_en_calcular_el_marge_no_es_tapa(opened, make_admin, monkeypatch):  # noqa: F811
    """Només es perdona la cua: si el càlcul falla, el tancament es desfà, com abans."""

    def broken(activity):
        raise ValueError("Dades incoherents (prova)")

    monkeypatch.setattr(alerts.services, "cost_with_nobody", broken)
    with pytest.raises(ValueError, match="Dades incoherents"):
        closed_by_hand(opened, make_admin("courses_manager"))
    opened.refresh_from_db()
    assert opened.status == "open" and not retries().exists()


def test_man_92_el_marge_d_una_no_atura_el_tancament_de_les_altres(
    opened, treasurer, monkeypatch, caplog  # noqa: F811
):  # fmt: skip
    """La primera de la passada no es pot calcular: es queda oberta i sencera, les altres es
    tanquen i la feina queda fallida. Quan es pot calcular, la passada següent la tanca."""
    for title in ("Una altra sortida", "La tercera"):
        other = Activity.objects.get(pk=opened.pk)
        other.pk, other.title = None, title
        other.save()
        planned.set_planned_cost(other, boat(), 5000, by=treasurer)
    real, broken = alerts.services.cost_with_nobody, []

    def cost(activity):
        broken[:] = broken or [activity.pk]
        if activity.pk in broken:
            raise ValueError("Dades incoherents (prova)")
        return real(activity)

    monkeypatch.setattr(alerts.services, "cost_with_nobody", cost)
    Activity.objects.update(registration_closes_at=timezone.now())
    with pytest.raises(ValueError, match="Dades incoherents"):  # la cua la veu fallida
        clock.advance_by_clock(timestamp=0)
    still_open = Activity.objects.get(status="open")
    assert [still_open.pk] == broken and f"activitat {still_open.pk}" in caplog.text
    assert still_open.title not in caplog.text
    assert Activity.objects.filter(status="registration_closed").count() == 2
    assert empty_sent().count() == 4 and NoEnrolmentsAlert.objects.count() == 2
    closed = AuditEntry.objects.filter(action=states.STATUS_CHANGED)
    assert closed.count() == 2 and not closed.filter(target_id=still_open.pk).exists()

    monkeypatch.setattr(alerts.services, "cost_with_nobody", real)
    clock.advance_by_clock(timestamp=0)
    assert not Activity.objects.filter(status="open").exists()
    assert empty_sent().count() == 6 and closed.count() == 3  # cap avís repetit


def test_l_enllac_del_de_sense_inscrits_nomes_si_pot_obrir_el_marge(opened, make_admin):  # noqa: F811
    secretary = make_admin("secretary")  # responsable, però sense MG6
    Activity.objects.filter(pk=opened.pk).update(responsible=secretary.person)
    opened.refresh_from_db()
    states.close_registration(opened, by=make_admin("courses_manager"))
    assert [url for _title, _text, url in tray(secretary)] == [""]


def test_la_migracio_de_l_avis_es_desfa_i_es_torna_a_fer():
    migration = import_module("apps.margins.migrations.0007_no_enrolments_alert")
    texts = Setting.objects.filter(key=migration.KEY)
    assert texts.get().initial_value == ""  # val el text del codi
    migration.unload(django_apps, None)
    assert not texts.exists()
    migration.load(django_apps, None)
    migration.load(django_apps, None)
    assert texts.count() == 1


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
