"""T-M07-39 (decisió 109, P-751 B i P-720 A) a les bases que ja tenen les pàgines inicials de la
T-M07-37 (`initial_pages.load`): «Activitats» del menú principal porta a la llista del 02
(`/activitats/`), la galeria de cartells hi entra com a «Galeria d'activitats» (al final: va a
«Més») i els títols de «Qui som», «Serveis» i «On som» de l'esborrany d'«Inici» porten l'àncora.
Només canvia el que encara és igual que l'inicial (cap enllaç ni títol que un editor hagi canviat,
cap àncora ja feta servir) i es pot desfer. Les versions publicades no es toquen mai."""

from django.db import migrations
from django.db.models import Max

MENU, LABEL, GALLERY, URL = "principal", "Activitats", "galeria-d-activitats", "/activitats/"
GALLERY_LABEL = "Galeria d'activitats"
# (tipus, camp, text inicial, àncora) dels blocs d'«Inici» a `initial_pages.json`.
ANCHORS = [
    ("image_text", "title", "Qui som", "qui-som"),
    ("heading", "text", "Serveis - Què fem", "serveis"),
    ("heading", "text", "On som", "on-som"),
]


def _initial(block, kind, field, text):
    return isinstance(block, dict) and block.get("kind") == kind and block.get(field) == text


def _set_anchors(apps, add: bool):
    draft = apps.get_model("website", "PageDraft").objects.filter(page__slug="inici").first()
    if draft is None:
        return
    blocks, changed = draft.blocks, False
    for kind, field, text, anchor in ANCHORS:
        used = any(isinstance(b, dict) and b.get("anchor") == anchor for b in blocks)
        for block in blocks:
            if not _initial(block, kind, field, text):
                continue
            if add and not used and not block.get("anchor"):
                block["anchor"], changed = anchor, True
                break
            if not add and block.get("anchor") == anchor:
                del block["anchor"]
                changed = True
    if changed:
        # La revisió puja: una pantalla de l'editor oberta ho haurà de tornar a carregar.
        draft.blocks, draft.revision = blocks, draft.revision + 1
        draft.save(update_fields=["blocks", "revision", "updated_at"])


def forward(apps, schema_editor):
    MenuItem = apps.get_model("website", "MenuItem")
    item = MenuItem.objects.filter(
        menu__code=MENU, parent=None, label=LABEL, page__slug=GALLERY, url=""
    ).first()
    if item is not None:
        gallery = item.page
        item.page, item.url = None, URL
        item.save(update_fields=["page", "url"])
        if not MenuItem.objects.filter(menu=item.menu, page=gallery).exists():
            last = MenuItem.objects.filter(menu=item.menu, parent=None).aggregate(n=Max("order"))
            MenuItem.objects.create(
                menu=item.menu, label=GALLERY_LABEL, page=gallery, order=(last["n"] or 0) + 1
            )
    _set_anchors(apps, add=True)


def backward(apps, schema_editor):
    MenuItem = apps.get_model("website", "MenuItem")
    item = MenuItem.objects.filter(menu__code=MENU, parent=None, label=LABEL, url=URL).first()
    added = MenuItem.objects.filter(
        menu__code=MENU, parent=None, label=GALLERY_LABEL, page__slug=GALLERY
    ).first()
    if item is not None and added is not None:
        item.page, item.url = added.page, ""
        item.save(update_fields=["page", "url"])
        added.delete()
    _set_anchors(apps, add=False)


class Migration(migrations.Migration):
    dependencies = [("website", "0032_scheduled_revision")]

    operations = [migrations.RunPython(forward, backward)]
