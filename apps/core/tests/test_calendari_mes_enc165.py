"""ENC-165 (c) (§6.45): la vista de mes i el pas abans de moure. Només es mou el que el servidor
diu que es pot moure, i no es desa res sense haver vist què passarà."""

from datetime import date

from django.template.loader import render_to_string

ACTIVITY = {"titol": "Sortida", "url": "/a/1/", "tipus": "activitat", "estat": "feta"}


def month(activity):
    day = {"data": date(2027, 4, 14), "activitats": [activity]}
    return render_to_string("core/calendari/_mes.html", {"mes": {"total": 1, "setmanes": [[day]]}})


def move(**extra):
    moure = {"titol": "Sortida", "data": date(2027, 4, 22), "accio_url": "/m/"} | extra
    return render_to_string("core/calendari/_moure.html", {"moure": moure})


def test_what_cannot_move_has_no_way_to_move():
    out = month(ACTIVITY)
    assert 'draggable="true"' not in out and "cartelera-moure" not in out


def test_what_can_move_has_the_drag_and_the_button():
    out = month(ACTIVITY | {"estat": "oberta", "moure_url": "/m/1/"})
    assert 'draggable="true"' in out
    assert 'href="/m/1/" data-dialeg' in out


def test_nothing_is_confirmed_before_seeing_what_happens():
    out = move()
    assert 'method="post"' not in out and "Mira què passarà" in out


def test_with_enrolled_people_the_reason_is_required():
    out = move(mirat=True, cal_motiu=True, avisats="8 inscrits")
    assert 'name="motiu" rows="2" required' in out
    assert "8 inscrits" in out and "Cap xoc." in out
    assert 'name="motiu"' not in move(mirat=True)
