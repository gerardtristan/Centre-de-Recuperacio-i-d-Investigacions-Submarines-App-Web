"""Documents de recerca del departament (P-545, decisió 115; RN-M02-60).

- **Qui puja:** AC14 amb edició (`activities.environment.manage`): el responsable de cursos i
  sortides, l'administrador i el president a la matriu inicial; el permís s'edita a l'app
  (regla general «qui pot…», 115). Amb «Cons.» (la junta), només veure'ls a la consulta.
- **Què:** un PDF (`core.validate_upload`), amb títol i departament (un dels actius).
- **Com es desa:** xifrat (`core.files`, tipus `research_document`, carpeta `recerca/`); s'obre
  per la vista de fitxers privats, que torna a comprovar AC14 i ho registra.
- **Res no es publica** (RN-M02-23) i la consulta no ensenya cap persona.
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.urls import reverse
from django.utils.translation import gettext as _

from apps.core import audit, files
from apps.core.models import Department, PrivateFile

from . import permissions
from .models import ResearchDocument

UPLOADED = "activities.research_document.uploaded"
DOCUMENT_TYPES = frozenset({"application/pdf"})


@transaction.atomic
def upload(uploaded, *, title, department, by, request=None) -> ResearchDocument:
    permissions.require(by, permissions.ENVIRONMENT)
    title = (title or "").strip()
    if not title:
        raise ValidationError(_("Cal el títol del document."))
    if not department.active:
        raise ValidationError(_("Tria un departament actiu."))
    content_type = files.validate_upload(uploaded, allowed=DOCUMENT_TYPES)
    uploaded.seek(0)
    file = files.store(
        uploaded.read(), owner=by.person, kind=PrivateFile.Kind.RESEARCH_DOCUMENT,
        content_type=content_type, download_name="document-de-recerca.pdf",
    )  # fmt: skip
    document = ResearchDocument.objects.create(
        title=title[:200], department=department, file=file, uploaded_by=by
    )
    audit.record(UPLOADED, actor=by, target=document, request=request)
    return document


def departments():
    return Department.objects.filter(active=True).order_by("name")


def for_overview() -> list[dict]:
    """El context `documents` de la consulta (§6.33): títol, enllaç, data i departament."""
    return [
        {
            "titol": document.title,
            "url": reverse("administration:private_file", args=[document.file_id]),
            "data": document.uploaded_at,
            "departament": document.department.name,
        }
        for document in ResearchDocument.objects.select_related("department").filter(
            file__deleted_at__isnull=True
        )
    ]
