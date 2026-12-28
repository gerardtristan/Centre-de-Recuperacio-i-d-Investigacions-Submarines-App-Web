"""ENC-165 (a) (design-system §6.43): les peces del calendari de l'administració. El servidor
calcula els xocs; les peces els diuen amb paraules i els estats buits s'entenen."""

from datetime import date

from django.template.loader import render_to_string
from django.utils.html import strip_tags

SESSION = {
    "titol": "Teoria",
    "url": "/s/1/",
    "tipus": "curs",
    "tipus_nom": "Curs",
    "hores": "19:00",
}


def text(template, **context):
    return " ".join(strip_tags(render_to_string(f"core/calendari/{template}", context)).split())


def test_the_week_says_the_clash_and_the_empty_days():
    days = [
        {"data": date(2027, 4, 14), "url": "/d/1/", "sessions": [SESSION | {"xoc": True}]},
        {"data": date(2027, 4, 15), "url": "/d/2/", "sessions": []},
    ]
    out = text("_setmana.html", setmana={"titol": "Setmana", "dies": days})
    assert "Xoc" in out
    assert "Cap sessió" in out


def test_without_clashes_nothing_is_shown():
    assert text("_xocs.html", xocs=[]) == ""


def test_each_clash_lists_its_sessions():
    clash = {"qui": "Laia", "mena": "Instructor", "quan": "dimecres", "sessions": [SESSION]}
    out = text("_xocs.html", xocs=[clash])
    assert "1 xoc " in out
    assert "Laia" in out and "Teoria" in out


def test_the_day_without_sessions_and_without_material():
    out = text("_dia.html", dia={"data": date(2027, 4, 14), "sessions": []})
    assert "Aquest dia no hi ha cap sessió." in out
    assert "Surt" not in out


def test_the_day_shows_counts_and_no_names_of_the_enrolled():
    day = {
        "data": date(2027, 4, 14),
        "sessions": [SESSION | {"inscrits": 1, "inscrits_url": "/i/"}],
    }
    out = text("_dia.html", dia=day)
    assert "1 inscrit" in out
    assert "1 inscrits" not in out
