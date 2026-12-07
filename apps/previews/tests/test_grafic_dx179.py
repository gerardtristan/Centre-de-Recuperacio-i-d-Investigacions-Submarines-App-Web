"""T-DX-179 (T-M08-11, CA-M08-11): el gràfic de barres porta la taula alternativa amb les mateixes
xifres, no depèn del color (cada fila diu l'etiqueta i la xifra), i una xifra amagada pel servidor
no té barra (la llargada en revelaria el valor). Només dades inventades."""

import re

from django.template.loader import render_to_string
from django.utils import translation


def _render(files, **extra):
    return render_to_string(
        "_grafic_barres.html", {"id": "g", "titol": "Altes", "files": files, **extra}
    )


def test_every_figure_is_written_and_repeated_in_the_table():
    html = _render([("Gener", "12", 100), ("Febrer", "6", 50)], total="18")
    rows = re.findall(r'<li class="grafic-fila">(.*?)</li>', html)
    assert len(rows) == 2 and "Gener" in rows[0] and ">12<" in rows[0]
    table = html.split('<table class="taula">')[1]
    assert ">Gener</th>" in table and ">12</td>" in table and ">18</td>" in table
    assert 'width="50%"' in html and " style=" not in html


def test_a_hidden_figure_has_no_bar():
    html = _render([("Ordinari", "140", 100), ("Honorari", "menys de 3", None)])
    honorari = re.findall(r'<li class="grafic-fila">(.*?)</li>', html)[1]
    assert "<rect" not in honorari and "es-amagada" in honorari and "menys de 3" in honorari


def test_the_width_is_not_localised():
    with translation.override("ca"):
        assert 'width="33.5%"' in _render([("A", "1", 33.5)])


def test_without_rows_it_says_so():
    html = _render([])
    assert "Sense dades en aquest període." in html and "<table" not in html


def test_the_title_can_be_only_for_screen_readers():
    """T-DX-201: si el títol repeteix l'encapçalament de sobre, `amaga_titol` el deixa per al
    lector de pantalla (la figura i la taula continuen tenint nom)."""
    html = _render([("A", "1", 100)], amaga_titol=True)
    assert '<figcaption id="g-titol" class="visualment-amagat">Altes</figcaption>' in html
    assert 'aria-labelledby="g-titol"' in html
    assert '<figcaption id="g-titol">' in _render([("A", "1", 100)])


def test_each_figure_has_its_label_in_the_stacked_table():
    html = _render([("Gener", "12", 100)], total="12")
    assert '<td class="xifra-viva cel-import" data-etiqueta="Xifra">12</td>' in html


def test_the_total_is_visible_under_the_bars():
    """T-DX-201: el total es veu sense obrir la taula (i hi continua sent, al `tfoot`)."""
    html = _render([("Gener", "12", 100)], total="12")
    assert '<p class="grafic-total">Total: <span class="xifra-viva">12</span></p>' in html
    assert "grafic-total" not in _render([("Gener", "12", 100)])
