"""Preguntes freqüents amb cercador (T-M07-09; RN-M07-12; CA-M07-16). WP4 és del catàleg del
nucli (T-M07-02): aquí es declara només per a la prova. Només dades inventades."""

import pytest
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.http import Http404

from apps.core import permissions
from apps.core.models import Role, RolePermission
from apps.core.permission_catalog import CATALOG, Permission
from apps.core.tests.conftest import make_admin  # noqa: F401 (fixture)
from apps.website import help as faq
from apps.website.models import FaqEntry, FaqTopic

pytestmark = pytest.mark.django_db
R = Role.Code


@pytest.fixture
def editor(monkeypatch, make_admin):  # noqa: F811
    extra = Permission(code=faq.PERMISSION, ref="WP4", description="Ajuda")
    monkeypatch.setattr(permissions, "CATALOG", {**CATALOG, faq.PERMISSION: extra})
    for role in (R.ADMINISTRATOR, R.BOARD):  # M07-4: també la Junta (F §8.6)
        RolePermission.objects.create(
            role=Role.objects.get(code=role), permission_code=faq.PERMISSION, scope="all"
        )
    return make_admin(R.ADMINISTRATOR)


@pytest.fixture
def topic(editor):
    return faq.save_topic(None, actor=editor, name="Quotes")


def _entry(editor, topic, question, answer="Resposta inventada.", published=True):
    return faq.save_entry(None, actor=editor, topic=topic, question=question, answer=answer,
                          published=published)  # fmt: skip


def test_ca_m07_16_the_search_finds_only_published_entries(editor, topic):
    first = _entry(editor, topic, "Quan es paga la quota?")
    second = _entry(editor, topic, "Com canvio el compte?", "La Quota es domicilia al banc.")
    _entry(editor, topic, "Quota d'una persona de fora?", published=False)
    _entry(editor, topic, "On és el local?")
    assert faq.search("quota") == [first, second]
    assert faq.search("QUÒTA") == [first, second]  # sense majúscules ni accents


def test_ca_m07_16_without_results_the_list_is_empty(editor, topic):
    _entry(editor, topic, "Quan es paga la quota?")
    assert faq.search("immersió nocturna") == []
    assert faq.search("   ") == []


def test_published_entries_follow_the_order_and_unpublishing_hides_them(editor, topic):
    other = faq.save_topic(None, actor=editor, name="Cursos", order=1)
    late = _entry(editor, other, "Com m'inscric a un curs?")
    early = faq.save_entry(None, actor=editor, topic=topic, question="Quant val la quota?",
                           answer="Inventat.", order=0, published=True)  # fmt: skip
    assert list(faq.published_entries()) == [early, late]
    assert list(faq.published_entries(other)) == [late]
    faq.save_entry(late, actor=editor, published=False)
    assert list(faq.published_entries()) == [early]


def test_a_new_entry_is_not_published_by_default(editor, topic):
    entry = faq.save_entry(None, actor=editor, topic=topic, question="P?", answer="R.")
    assert not entry.published and faq.search("P") == []


def test_a_rejected_change_is_not_kept(editor, topic):
    entry = _entry(editor, topic, "Quan es paga la quota?")
    with pytest.raises(ValidationError):
        faq.save_entry(entry, actor=editor, question="")
    entry = faq.save_entry(entry, actor=editor, answer="Una altra.")
    assert entry.question == "Quan es paga la quota?"
    with pytest.raises(ValidationError):
        faq.save_topic(None, actor=editor, name="Quotes")  # el nom és únic


def test_the_board_can_edit_the_help_and_a_role_without_wp4_cannot(editor, topic, make_admin):  # noqa: F811
    _entry(make_admin(R.BOARD), topic, "Pregunta de la junta?")
    secretary = make_admin(R.SECRETARY)
    with pytest.raises(Http404):
        faq.save_topic(None, actor=secretary, name="Llicències")
    with pytest.raises(Http404):
        _entry(secretary, topic, "No hauria de quedar?")
    assert FaqEntry.objects.count() == 1 and FaqTopic.objects.count() == 1


def test_until_t_m07_02_nobody_can_edit_the_help(make_admin):  # noqa: F811
    with pytest.raises(ImproperlyConfigured):
        faq.save_topic(None, actor=make_admin(R.ADMINISTRATOR), name="Quotes")
