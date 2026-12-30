"""La web a la cerca global (ENC-153, c; RN-M01-110), pel títol: les pàgines (WP1; amb l'abast
«per pàgina», només les assignades) i l'ajuda, que són les preguntes i els tutorials (WP4)."""

from django.urls import reverse
from django.utils.translation import gettext as _now
from django.utils.translation import gettext_lazy as _

from apps.core import page_titles, search
from apps.core.listing import matches
from apps.members.permissions import WRITE

from . import help, pages
from .models import FaqEntry, Tutorial

EDITOR, PAGES = "administration:website_page_editor", "administration:website_pages"
ENTRY, TUTORIAL = "administration:website_help_edit", "administration:website_tutorial_edit"


def find_pages(account, permissions, words, limit):
    return [
        search.Result(page.title, reverse(EDITOR, args=[page.pk]), page.get_status_display())
        for page in pages.editable(account).filter(matches(words.text, "title"))[:limit]
    ]


def find_help(account, permissions, words, limit):
    def result(row, kind, page):
        detail = kind if row.published else f"{kind} · {_now('Sense publicar')}"
        return search.Result(str(row), reverse(page, args=[row.pk]), detail)

    entries = FaqEntry.objects.filter(matches(words.text, "question"))[:limit]
    tutorials = Tutorial.objects.filter(matches(words.text, "title"))[:limit]
    found = [result(row, _now("Pregunta"), ENTRY) for row in entries]
    found += [result(row, _now("Tutorial"), TUTORIAL) for row in tutorials]
    return found[:limit]


def _page_title(account, permissions, pk):
    return pages.editable(account).filter(pk=pk).values_list("title", flat=True).first()


def _entry_title(account, permissions, pk):
    return FaqEntry.objects.filter(pk=pk).values_list("question", flat=True).first()


def _tutorial_title(account, permissions, pk):
    return Tutorial.objects.filter(pk=pk).values_list("title", flat=True).first()


def register() -> None:
    edits, helps = (((pages.PERMISSION, WRITE),),), (((help.PERMISSION, WRITE),),)
    for source in (
        ("website_pages", _("Pàgines de la web"), "globe", 45, edits, find_pages, PAGES),
        ("website_help", _("Ajuda de la web"), "circle-help", 46, helps, find_help),
    ):
        search.register(search.Source(*source))
    page_titles.register(EDITOR, edits, _page_title, "globe")
    page_titles.register(ENTRY, helps, _entry_title, "circle-help")
    page_titles.register(TUTORIAL, helps, _tutorial_title, "circle-help")
