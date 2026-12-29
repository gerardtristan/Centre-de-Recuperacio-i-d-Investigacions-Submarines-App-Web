"""ENC-165 (b) (design-system §6.44): la peça de reassignar. No desa res per si sola: envia la
tria i la versió de cada sessió, i diu quan no hi ha ningú."""

from django.template.loader import render_to_string


def render(**reassigna):
    return render_to_string("core/calendari/_reassigna.html", {"reassigna": reassigna})


SESSION = {"id": 7, "hora": "10:00", "titol": "Teoria", "versio": 3}


def test_each_session_sends_its_version_and_the_proposal_is_selected():
    html = render(sessions=[SESSION | {"propostes": [{"id": 5, "nom": "Laia"}], "proposat": 5}])
    assert 'name="versio-7" value="3"' in html
    assert 'name="instructor-7"' in html
    assert '<option value="5" selected>Laia</option>' in html
    assert 'value=""' in html  # sense canvis


def test_without_anyone_free_it_says_so_and_offers_no_choice():
    html = render(sessions=[SESSION | {"propostes": [], "motiu": "Ningú amb llicència"}])
    assert "Ningú lliure" in html and "Ningú amb llicència" in html
    assert "<select" not in html


def test_a_change_made_meanwhile_is_announced():
    html = render(error="La sessió ha canviat.", sessions=[])
    assert 'role="alert"' in html and "La sessió ha canviat." in html
    assert "No hi ha cap sessió per repartir." in html
