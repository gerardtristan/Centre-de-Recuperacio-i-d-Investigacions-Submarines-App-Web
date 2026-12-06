"""Crèdit de les fotos i avís de YouTube (decisió 110, provisional fins que ho confirmi la junta):
- T-M07-41 (P-574): el text per defecte de `website.youtube_notice` és el nou; `website/0034` el
  canvia només si encara és el de la `0018` i ningú no l'ha editat, i es pot desfer.
- T-M07-40 (P-41): l'autor desconegut és «C.R.I.S.» (`website.unknown_author`, un ajust) i les fotos
  dels blocs d'imatge i de galeria, també les d'activitat (`activitat-<n>`), porten el crèdit al
  `figcaption`. Només dades inventades."""

import importlib

import pytest
from django.apps import apps as django_apps
from django.template.loader import render_to_string

from apps.activities import public as activities
from apps.activities.tests.test_environment import manager  # noqa: F401 (fixture)
from apps.core import business_settings
from apps.core.models import Role, Setting, SettingVersion
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.website import media, pages, render
from apps.website.editor_forms import BlockForm
from apps.website.tests.test_blocks_106 import block
from apps.website.tests.test_media_07 import COMPLETE, _photo
from apps.website.tests.test_photo_picker_30 import photos, ref  # noqa: F401 (fixture)

pytestmark = pytest.mark.django_db
OLD = "En prémer, es carrega YouTube (Google)"
NEW = (
    "En prémer, es carrega el vídeo des de YouTube (Google), que pot desar galetes i saber que "
    "l'has vist."
)
migration = importlib.import_module("apps.website.migrations.0034_credits_youtube_notice")


@pytest.fixture
def admin(make_admin):  # noqa: F811
    return make_admin(Role.Code.ADMINISTRATOR)


@pytest.fixture
def images_on():
    Setting.objects.filter(key=render.IMAGES).update(initial_value=True)


def _notice():
    return Setting.objects.get(key="website.youtube_notice")


def _edit(admin):
    """Algú ha editat l'avís (el permís és del catàleg del nucli: la versió es crea directament)."""
    SettingVersion.objects.create(setting=_notice(), value="Text de la junta", changed_by=admin)


def test_t_m07_41_the_new_notice_is_the_default():
    assert business_settings.get("website.youtube_notice") == NEW


def test_t_m07_41_the_migration_only_changes_the_untouched_text_and_can_be_undone(admin):
    Setting.objects.filter(key="website.youtube_notice").update(initial_value=OLD)
    migration.forward(django_apps, None)
    assert _notice().initial_value == NEW
    migration.backward(django_apps, None)
    assert _notice().initial_value == OLD
    _edit(admin)
    migration.forward(django_apps, None)  # editat: no es toca
    assert _notice().initial_value == OLD
    assert business_settings.get("website.youtube_notice") == "Text de la junta"


def test_t_m07_41_backwards_leaves_an_edited_text_alone(admin):
    _edit(admin)
    migration.backward(django_apps, None)
    assert _notice().initial_value == NEW


def test_t_m07_40_the_unknown_author_is_a_setting():
    setting = Setting.objects.get(key=media.UNKNOWN_AUTHOR)
    assert (setting.module, setting.value_type, setting.initial_value) == (
        "website", "text", "C.R.I.S.",
    )  # fmt: skip
    assert setting.max_length == 120  # el mateix que l'autor del 02, que `upload` no talla
    assert media.unknown_author() == "C.R.I.S."


def test_t_m07_40_an_image_block_carries_the_credit_in_its_figcaption(admin, images_on):
    page = pages.save_page(None, actor=admin, slug="proves-credits-imatge", title="Crèdits")[0]
    known = _photo(admin, **COMPLETE)
    unknown = _photo(admin, author=media.unknown_author(), licence_note="Permís d'imatge (107)")
    own = _photo(admin, **{**COMPLETE, "credit": "Cedida per l'Ajuntament"})
    html = render.render_blocks([block("image", media=str(known.key), caption="Peu")], page)
    assert "<figcaption>Peu · Foto: Autora Inventada</figcaption>" in html
    html = render.render_blocks([block("image", media=str(unknown.key), caption="")], page)
    assert "<figcaption>Foto: C.R.I.S.</figcaption>" in html
    html = render.render_blocks([block("image", media=str(own.key), caption="")], page)
    assert "<figcaption>Cedida per l&#x27;Ajuntament</figcaption>" in html


def test_t_m07_40_a_gallery_lists_each_credit_once(admin, images_on):
    page = pages.save_page(None, actor=admin, slug="proves-credits-galeria", title="Galeria")[0]
    a, b = _photo(admin, **COMPLETE), _photo(admin, **COMPLETE)
    c = _photo(admin, author="Autor <b>Inventat</b>", licence_note="Cedida al club")
    keys = [str(x.key) for x in (a, b, c)]
    html = render.render_blocks([block("gallery", media=keys, caption="Sortida")], page)
    # T-M07-40b (petició de DISSENY): un sol «Fotos:» i el darrer autor unit amb « i ».
    assert (
        "<figcaption>Sortida · Fotos: Autora Inventada i Autor &lt;b&gt;Inventat&lt;/b&gt;"
        "</figcaption>"
    ) in html


def test_t_m07_40b_a_gallery_with_three_authors_joins_the_last_with_i(admin, images_on):
    page = pages.save_page(None, actor=admin, slug="proves-credits-tres", title="Galeria")[0]
    shots = [_photo(admin, **{**COMPLETE, "author": name}) for name in ("Anna", "Bru", "Carla")]
    keys = [str(x.key) for x in shots]
    html = render.render_blocks([block("gallery", media=keys, caption="")], page)
    assert "<figcaption>Fotos: Anna, Bru i Carla</figcaption>" in html


def test_t_m07_40b_an_own_credit_follows_the_authors(admin, images_on):
    page = pages.save_page(None, actor=admin, slug="proves-credits-propi", title="Galeria")[0]
    own = _photo(admin, **{**COMPLETE, "credit": "Cedida per l'Ajuntament"})
    a = _photo(admin, **COMPLETE)
    b = _photo(admin, author="Bru", licence_note="Cedida al club")
    keys = [str(x.key) for x in (own, a, b)]
    html = render.render_blocks([block("gallery", media=keys, caption="")], page)
    assert (
        "<figcaption>Fotos: Autora Inventada i Bru · Cedida per l&#x27;Ajuntament</figcaption>"
    ) in html


def test_t_m07_40_a_gallery_credit_ignores_case_and_spaces(admin, images_on):
    page = pages.save_page(None, actor=admin, slug="proves-credits-forma", title="Galeria")[0]
    a = _photo(admin, **COMPLETE)
    b = _photo(admin, **{**COMPLETE, "author": "autora inventada "})
    keys = [str(x.key) for x in (a, b)]
    html = render.render_blocks([block("gallery", media=keys, caption="")], page)
    assert "<figcaption>Foto: Autora Inventada</figcaption>" in html


def test_t_m07_40_an_activity_photo_carries_its_author_and_the_credit(admin, photos, images_on):  # noqa: F811
    found = activities.publishable_photo(photos["ok"].pk)
    assert found.author == "Autora Inventada"
    page = pages.save_page(None, actor=admin, slug="proves-credits-activitat", title="Activitat")[0]
    html = render.render_blocks([block("image", media=ref(photos["ok"]), caption="")], page)
    assert "<figcaption>Foto: Autora Inventada</figcaption>" in html


def test_t_m07_40_the_photo_selector_explains_the_credit_and_the_permission():
    form = BlockForm("image")
    help_text = str(form.fields["media"].help_text)
    assert "permís" in help_text and "«Foto: C.R.I.S.»" in help_text
    # Dins de `.camp` (l'estil de `.ajuda`) i citada pel grup, no fora (petició de DISSENY).
    html = render_to_string("website/admin/_selector_fotos.html", {"field": form["media"]})
    camp = html.split('<div class="camp"', 1)[1].split('<label class="casella">', 1)[0]
    helptext = f"{form['media'].auto_id}_helptext"
    assert f'aria-describedby="{helptext}"' in camp
    assert f'<div class="ajuda" id="{helptext}">' in camp
    assert html.count('class="ajuda"') == 1
