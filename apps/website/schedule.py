"""Versions comparables i publicació o retirada programades (T-M07-22, decisió 106; RN-M07-16 i 17;
CA-M07-26).

- `compare(old, new)`: dues llistes de blocs, bloc per bloc (igual, canviat, afegit o tret).
- `schedule` i `cancel`: WP1 (fa de WP1b fins a la T-M07-26), amb registre.
- `run_due(now)`: la crida la cua cada minut. Cada acció es fa una sola vegada (fila bloquejada i
  estat «programada»), a nom de qui la va programar: si ja no té permís o l'esborrany no es pot
  publicar, queda «no s'ha pogut fer» amb el motiu, no es publica res i qui la va programar en rep
  un avís a la safata (ENC-030 d).
"""

import difflib
import logging

from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import audit, notices

from . import blocks as catalog
from . import editor, library, pages
from .editor_forms import summary
from .models import ScheduledAction

logger = logging.getLogger(__name__)
ACTION_SCHEDULED = "website.page_scheduled"
ACTION_CANCELLED = "website.schedule_cancelled"
S = ScheduledAction.Status


def compare(old: list, new: list) -> list[tuple[str, str, str]]:
    """(estat, bloc d'abans, bloc de després) amb l'estat `same`, `changed`, `added` o `removed`."""
    old, new = catalog.upgrade_all(old), catalog.upgrade_all(new)
    keys = difflib.SequenceMatcher(
        a=[editor.fingerprint(b) for b in old], b=[editor.fingerprint(b) for b in new],
        autojunk=False,
    )  # fmt: skip
    rows = []
    for tag, i1, i2, j1, j2 in keys.get_opcodes():
        left, right = old[i1:i2], new[j1:j2]
        if tag == "equal":
            rows += [("same", summary(a), summary(b)) for a, b in zip(left, right, strict=True)]
            continue
        for k in range(max(len(left), len(right))):
            a = summary(left[k]) if k < len(left) else ""
            b = summary(right[k]) if k < len(right) else ""
            rows.append(("changed" if a and b else "removed" if a else "added", a, b))
    return rows


@transaction.atomic
def schedule(page, action: str, run_at, actor) -> ScheduledAction:
    pages.require_publish(actor, page)  # WP1b (T-M07-26)
    if action not in ScheduledAction.Action.values:
        raise ValidationError(_("Aquesta acció no es pot programar."))
    if run_at <= timezone.now():
        raise ValidationError(_("Tria un moment que encara no hagi passat."))
    # Es publica l'esborrany que ha vist qui ho programa, no el que hi hagi en executar-se.
    revision = None
    if action == ScheduledAction.Action.PUBLISH:
        blocks, revision = pages.draft_state(page)
        # Es torna a comprovar en publicar-la: el consentiment pot canviar mentrestant (RN-M07-29).
        pages.check_media(library.resolve(blocks, latest=True))
    item = ScheduledAction.objects.create(page=page, action=action, run_at=run_at,
                                          created_by=actor, revision=revision)  # fmt: skip
    audit.record(ACTION_SCHEDULED, actor=actor, target=page, field=action, new=run_at.isoformat())
    return item


@transaction.atomic
def cancel(item: ScheduledAction, actor) -> ScheduledAction:
    """Fins que s'executa; una de feta o ja anul·lada no canvia."""
    pages.require_publish(actor, item.page)  # WP1b (T-M07-26)
    item = ScheduledAction.objects.select_for_update().get(pk=item.pk)
    if item.status != S.PENDING:
        raise ValidationError(_("Aquesta acció ja no es pot anul·lar."))
    item.status = S.CANCELLED
    item.save(update_fields=["status"])
    audit.record(ACTION_CANCELLED, actor=actor, target=item.page, field=item.action,
                 old=S.PENDING, new=S.CANCELLED)  # fmt: skip
    return item


def _run(item: ScheduledAction) -> None:
    actor = item.created_by
    if item.action == ScheduledAction.Action.PUBLISH:
        note = _("Publicació programada")
        try:
            pages.publish_draft(item.page, actor, note, revision=item.revision)
        except pages.DraftConflict:
            raise ValidationError(
                _("L'esborrany ha canviat després de programar-ho: cal tornar-ho a programar.")
            ) from None
    else:
        pages.retire_page(item.page, actor)


def _notify_failed(item: ScheduledAction) -> None:
    """L'avís a qui la va programar, amb el motiu. Si ja no pot editar la pàgina, sense enllaç."""
    titles = {
        ScheduledAction.Action.PUBLISH: _("No s'ha pogut publicar «%(page)s»"),
        ScheduledAction.Action.RETIRE: _("No s'ha pogut retirar «%(page)s»"),
    }
    can_open = pages.allowed(item.created_by, pages.PERMISSION, item.page)
    url = reverse("administration:website_page_versions", args=[item.page_id]) if can_open else ""
    text = _("Estava programada per al %(when)s. %(why)s") % {
        "when": f"{timezone.localtime(item.run_at):%d/%m/%Y %H:%M}", "why": item.error,
    }  # fmt: skip
    try:
        with transaction.atomic():
            notices.create(item.created_by, titles[item.action] % {"page": item.page.title},
                           text, url)  # fmt: skip
    except Exception:  # l'estat i el motiu ja són desats: un avís que falla no els perd
        logger.exception("Acció programada %s: avís no creat", item.pk)


def run_due(now=None) -> int:
    """CA-M07-26: les accions vençudes, una sola vegada. Torna quantes s'han fet."""
    done = 0
    due = ScheduledAction.objects.filter(status=S.PENDING, run_at__lte=now or timezone.now())
    for pk in due.values_list("pk", flat=True):
        with transaction.atomic():
            item = ScheduledAction.objects.select_for_update(skip_locked=True).filter(
                pk=pk, status=S.PENDING
            ).select_related("page", "created_by").first()  # fmt: skip
            if item is None:
                continue  # una altra execució l'ha agafada
            try:
                with transaction.atomic():
                    _run(item)
            except (ValidationError, Http404) as error:
                item.status = S.FAILED
                messages = getattr(error, "messages", None) or [_("Ja no té permís.")]
                item.error = " ".join(messages)[:300]
            except Exception:  # una acció que peta no atura les altres ni la cua
                logger.exception("Acció programada %s: error inesperat", item.pk)
                item.status = S.FAILED
                item.error = _("Error inesperat. Avisa l'administrador.")
            else:
                item.status, done = S.DONE, done + 1
            item.save(update_fields=["status", "error"])
            if item.status == S.FAILED:
                _notify_failed(item)
    return done
