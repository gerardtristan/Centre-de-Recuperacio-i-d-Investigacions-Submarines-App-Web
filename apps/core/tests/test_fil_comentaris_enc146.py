"""ENC-146 (§6.46): el fil de comentaris. Qui només consulta no hi veu res per escriure."""

from datetime import date

from django.template.loader import render_to_string

COMMENT = {
    "id": 1,
    "autor": "Biologia",
    "data": date(2026, 12, 22),
    "text": "<b>Plànol</b>",
    "fitxers": [{"nom": "plànol.pdf", "url": "/f/1/", "imatge": False}],
}


def fil(comment=COMMENT, **extra):
    context = {"fil": {"comentaris": [comment]} | extra}
    return render_to_string("core/_fil_comentaris.html", context)


def test_reading_only_shows_no_form():
    out = fil()
    assert "<form" not in out
    assert 'href="/f/1/"' in out and "#paperclip" in out


def test_the_text_of_a_comment_is_never_markup():
    assert "&lt;b&gt;" in fil()


def test_publishing_asks_what_the_files_are():
    out = fil(pot_publicar=True, publicar_url="/p/")
    assert 'name="text" rows="2" required' in out
    assert 'enctype="multipart/form-data"' in out and "disabled" not in out


def test_withdrawing_asks_the_reason():
    out = fil(COMMENT | {"pot_retirar": True, "retira_url": "/r/1/"})
    assert 'action="/r/1/"' in out and 'name="motiu" rows="2" required' in out


def test_without_comments_it_says_so():
    assert "Encara no hi ha cap comentari." in render_to_string(
        "core/_fil_comentaris.html", {"fil": {"comentaris": []}}
    )
