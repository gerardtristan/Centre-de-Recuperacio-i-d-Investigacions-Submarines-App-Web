"""Motor del conjunt «any» de `seed_demo_data`: el document, el rellotge, l'ordre dels fets i la
cua (docs/guies/dades-demo-any.md, apartat 1)."""

import datetime

import pytest
from django.core.management import CommandError, call_command
from django.test import override_settings
from django.utils import timezone

from apps.core import audit, demo_year, mail
from apps.core.management.commands import seed_demo_data
from apps.core.models import AuditEntry, OutgoingEmail, Person

TODAY = datetime.date(2026, 12, 22)


@pytest.fixture
def year():
    return demo_year.Year(password="x", totp_secret="", today=TODAY)  # noqa: S106


def test_les_taules_surten_del_document():
    members = demo_year.table("4")
    assert len(members) == 113
    teresa = next(row for row in members if row["Nom i cognoms"] == "Teresa Roca Vidal")
    assert teresa["Nota"] == ""  # «—» i les cel·les buides
    assert len(demo_year.tables("3.2")) == 3
    assert demo_year.table("C02")[0]["Alumne"] == "115 Oriol Planas Rovira"
    assert "Aula FECDAS" in demo_year.text("C01")


@pytest.mark.parametrize(
    ("written", "cents"), [("1.250,00 €", 125000), ("400 €", 40000), ("4,50 €", 450)]
)
def test_els_imports_son_centims(written, cents):
    assert demo_year.cents(written) == cents


def test_un_import_que_no_ho_es_atura_la_carrega():
    with pytest.raises(ValueError, match="import"):
        demo_year.cents("gratuïta")


@pytest.mark.parametrize(
    ("written", "expected"),
    [
        ("dg 21/09/2025", datetime.date(2025, 9, 21)),
        ("12/05/1994 (aprox.)", datetime.date(1994, 5, 12)),
        ("D", TODAY),
        ("D−2", datetime.date(2026, 12, 20)),
        ("D+25", datetime.date(2027, 1, 16)),
        ("dg +1", datetime.date(2026, 12, 27)),
        ("dt +1", datetime.date(2026, 12, 29)),  # D és dimarts: el següent, no avui
        ("ds +3, 10:30", datetime.date(2027, 1, 9)),
    ],
)
def test_les_dates_del_document(year, written, expected):
    assert year.day(written) == expected


@pytest.mark.django_db
def test_els_fets_van_per_ordre_i_cada_un_amb_la_seva_data(year):
    seen = []

    def fact(name):
        # `created_at` té `default=timezone.now`: el model en guarda la funció.
        entry = audit.record("demo.fact", actor=audit.system("demo"), target=person)
        seen.append((name, timezone.localtime(entry.created_at).strftime("%d/%m/%Y %H:%M")))

    person = Person.objects.create(first_name="Anna", last_name="Mero")
    year.at("14/10/2025", "18:00", fact, "segon")
    year.at("01/09/2025", "09:30", fact, "primer")
    year.at("14/10/2025", "18:00", fact, "tercer")
    before = timezone.now()
    assert year.run() == 3
    assert seen == [
        ("primer", "01/09/2025 09:30"),
        ("segon", "14/10/2025 18:00"),
        ("tercer", "14/10/2025 18:00"),
    ]
    dates = list(AuditEntry.objects.filter(action="demo.fact").order_by("pk"))
    assert dates[1].created_at < dates[2].created_at
    assert timezone.now() >= before  # en acabar, el rellotge torna a ser el de debò


@pytest.mark.django_db
def test_si_un_fet_falla_no_queda_cap_fila(year):
    def broken():
        raise RuntimeError("tallada")

    year.at("01/10/2024", "18:00", Person.objects.create, first_name="Anna", last_name="Mero")
    year.at("02/10/2024", "18:00", mail.queue_email, "prova", to="a@example.org")
    year.at("03/03/2025", "18:00", broken)
    with pytest.raises(RuntimeError, match="tallada"):
        year.run()
    assert not Person.objects.exists()
    assert not OutgoingEmail.objects.exists()


@pytest.mark.django_db
def test_l_avanc_diu_el_mes_i_els_fets_fets(year, monkeypatch):
    for day in ("01/10/2024", "02/10/2024", "03/10/2024", "03/03/2025"):
        year.at(day, "18:00", lambda: None)
    lines = []
    year.run(progress=lines.append)
    assert lines == [
        "Octubre 2024 · 0 de 4 fets (0 %) · 0 min",
        "Març 2025 · 3 de 4 fets (75 %) · 0 min",
    ]
    # Un mes llarg no deixa la pantalla muda: també hi ha una línia cada `SILENCE` segons.
    monkeypatch.setattr(demo_year, "SILENCE", 0)
    for day in ("01/10/2024", "02/10/2024"):
        year.at(day, "18:00", lambda: None)
    lines.clear()
    year.run(progress=lines.append)
    assert len(lines) == 2


@pytest.mark.django_db
def test_els_correus_queden_enviats_amb_la_data_del_fet(year, mailoutbox):
    year.at("02/02/2026", "10:00", mail.queue_email, "prova", to="a@example.org")
    year.run()
    email = OutgoingEmail.objects.get()
    assert email.status == OutgoingEmail.Status.SENT
    assert timezone.localdate(email.sent_at) == datetime.date(2026, 2, 2)
    assert email.body_text == ""
    assert mailoutbox == []


@pytest.mark.django_db
def test_les_tasques_diaries_passen_un_cop_per_setmana_i_al_final(year):
    days = []
    year.every_week(lambda _timestamp: days.append(timezone.localdate()))
    year.run()
    assert days[:2] == [demo_year.START, demo_year.START + datetime.timedelta(days=7)]
    assert days[-1] == TODAY
    assert len(days) == (TODAY - demo_year.START).days // 7 + 2


def test_cap_fet_no_passa_despres_de_la_carrega(year):
    with pytest.raises(ValueError, match="després de la càrrega"):
        year.at("D+1", "18:00", print)


def test_un_dia_que_encara_ha_de_venir_conserva_l_hora_dels_fets():
    coming = timezone.localdate() + datetime.timedelta(days=9)
    year = demo_year.Year(password="x", totp_secret="", today=coming)  # noqa: S106
    assert timezone.localtime(year.end).date() == coming
    assert demo_year.Year(password="x", totp_secret="").end <= timezone.now()  # noqa: S106


@pytest.mark.django_db
def test_una_referencia_es_llegeix_sempre_de_nou(year):
    person = year.put("person", "115", Person.objects.create(first_name="Anna", last_name="Mero"))
    Person.objects.filter(pk=person.pk).update(first_name="Aina")
    assert year.get("person", "115").first_name == "Aina"


@pytest.mark.django_db
@override_settings(SETTINGS_MODULE="config.settings.dev", DEBUG=True)
def test_l_opcio_carrega_nomes_el_conjunt_nou(capsys, monkeypatch):
    # Un sol fet: el conjunt sencer es carrega un sol cop, a `test_demo_year_full.py`.
    def plan(year):
        year.at(
            demo_year.START, "18:00", Person.objects.create, first_name="Anna", last_name="Mero"
        )

    monkeypatch.setattr(seed_demo_data, "YEAR_PLANS", [plan])
    call_command("seed_demo_data", conjunt="any")
    out = capsys.readouterr().out
    assert "Setembre 2024 · 0 de 1 fets (0 %) · 0 min" in out
    assert "Conjunt «any»: 1 fets" in out
    assert Person.objects.get().first_name == "Anna"  # res del conjunt de proves
    # Amb dades es nega, amb un codi propi: l'arrencada no ho pot confondre amb una fallada.
    with pytest.raises(CommandError, match="no és buida") as refused:
        call_command("seed_demo_data", conjunt="any")
    assert refused.value.returncode == seed_demo_data.HAS_DATA


def test_la_contrasenya_curta_nomes_surt_de_la_variable():
    assert seed_demo_data.demo_password() == seed_demo_data.PASSWORD
    with override_settings(DEMO_PASSWORD="curta"):  # noqa: S106
        assert seed_demo_data.demo_password() == "curta"
