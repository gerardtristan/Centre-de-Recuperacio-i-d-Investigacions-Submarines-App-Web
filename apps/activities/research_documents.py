"""Documents de recerca del departament (P-545, decisió 115; RN-M02-60).

- **Qui puja:** AC14 amb edició (`activities.environment.manage`): el responsable de cursos i
  sortides, l'administrador i el president a la matriu inicial; el permís s'edita a l'app
  (regla general «qui pot…», 115). Amb «Cons.» (la junta), només veure'ls a la consulta.
- **Què:** un PDF (`core.validate_upload`), amb títol i departament (un dels actius).
- **Com es desa:** xifrat (`core.files`, tipus `research_document`, carpeta `recerca/`); s'obre
  per la vista de fitxers privats, que torna a comprovar AC14 i ho registra.
- **Res no es publica** (RN-M02-23) i la consulta no ensenya cap persona.
- **Adjunts d'una sortida** (R18-15; P-1111, RN-M02-68): el mateix mecanisme, amb `activity`: el
  departament és el de la sortida i, com els resultats, es pugen quan la sortida ja s'ha fet. Només
  documents (PDF): les fotos continuen sent les de `environment_photos`, darrere de
  l'interruptor `activities.environment_photos_enabled` (AJ02-26, drets d'imatge). No surten a la
  consulta del departament i només els obre qui té AC14 (`files.can_access`).
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.urls import reverse
from django.utils.translation import gettext as _

from apps.core import audit, files
from apps.core.models import Department, PrivateFile

from . import environment, permissions
from .models import ResearchDocument

UPLOADED = "activities.research_document.uploaded"
DOCUMENT_TYPES = frozenset({"application/pdf"})


@transaction.atomic
def upload(
    uploaded, *, title, by, department=None, activity=None, request=None
) -> ResearchDocument:
    permissions.require(by, permissions.ENVIRONMENT, activity, request=request)
    title = (title or "").strip()
    if not title:
        raise ValidationError(_("Cal el títol del document."))
    if activity is not None:
        if not environment.can_record(activity):
            raise ValidationError(
                _("Els adjunts es pugen d'una sortida de medi ambient quan ja s'ha fet.")
            )
        department = activity.department
    elif not department.active:
        raise ValidationError(_("Tria un departament actiu."))
    content_type = files.validate_upload(uploaded, allowed=DOCUMENT_TYPES)
    uploaded.seek(0)
    name = f"sortida-{activity.pk}-adjunt.pdf" if activity else "document-de-recerca.pdf"
    file = files.store(
        uploaded.read(), owner=by.person, kind=PrivateFile.Kind.RESEARCH_DOCUMENT,
        content_type=content_type, download_name=name,
    )  # fmt: skip
    document = ResearchDocument.objects.create(
        title=title[:200], department=department, file=file, uploaded_by=by, activity=activity
    )
    audit.record(
        UPLOADED, actor=by, target=document, request=request,
        details={"activity": activity.pk} if activity else None,
    )  # fmt: skip
    return document


def departments():
    return Department.objects.filter(active=True).order_by("name")


def for_activity(activity):
    """Els adjunts de la sortida (R18-15): el més recent primer; cap persona."""
    return ResearchDocument.objects.filter(
        activity=activity, file__deleted_at__isnull=True
    ).select_related("department")


def for_overview() -> list[dict]:
    """El context `documents` de la consulta (§6.33): títol, enllaç, data i departament. Només
    els del departament: els adjunts d'una sortida es veuen a la fitxa de la sortida."""
    return [
        {
            "titol": document.title,
            "url": reverse("administration:private_file", args=[document.file_id]),
            "data": document.uploaded_at,
            "departament": document.department.name,
        }
        for document in ResearchDocument.objects.select_related("department").filter(
            activity__isnull=True, file__deleted_at__isnull=True
        )
    ]
