"""Documents de recerca del departament (P-545, decisió 115; RN-M02-60).

- **Qui puja:** AC14 amb edició (`activities.environment.manage`): el responsable de cursos i
  sortides, l'administrador i el president a la matriu inicial; el permís s'edita a l'app
  (regla general «qui pot…», 115). Amb «Cons.» (la junta), només veure'ls a la consulta.
- **Què:** un PDF (`core.validate_upload`), amb títol i departament (un dels actius) i, si es vol,
  un projecte (ENC-180; P-1332 B): surt també a la seva fitxa. Com a les activitats, un d'acabat no
  es pot triar, però els documents que ja té s'hi queden.
- **Canviar-ne el projecte** (`set_project`; P-1373 B, decisió 141): qui en pot pujar també pot
  posar, canviar o treure el d'un que ja hi és, i queda al registre. El d'un adjunt, no: és el de
  la seva sortida.
- **Com es desa:** xifrat (`core.files`, tipus `research_document`, carpeta `recerca/`); s'obre
  per la vista de fitxers privats, que torna a comprovar AC14 i ho registra.
- **Res no es publica** (RN-M02-23) i la consulta no ensenya cap persona.
- **Adjunts d'una sortida** (R18-15; P-1111, RN-M02-68): el mateix mecanisme, amb `activity`: el
  departament és el de la sortida. Des de l'ENC-146 la pantalla ja no en puja cap (un fitxer va
  amb un comentari, `comments`); els que hi ha es queden aquí i surten al mateix fil. No surten a
  la consulta del departament i només els obre qui té AC14 (`files.can_access`).
- **Retirar un adjunt** (`withdraw`; P-1133 C): AC14 amb edició i amb motiu, que queda al registre.
  Ja no surt a la llista i ningú no l'obre (`can_open`); el fitxer no s'esborra.
"""

from django import forms
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from apps.core import audit, files
from apps.core.models import Department, PrivateFile

from . import catalogue, environment, permissions
from .models import Activity, OutingType, ResearchDocument

UPLOADED = "activities.research_document.uploaded"
WITHDRAWN = "activities.research_document.withdrawn"
PROJECT_CHANGED = "activities.research_document.project_changed"
DOCUMENT_TYPES = frozenset({"application/pdf"})
# El motiu de retirar un document o un comentari (`comments`).
_REASON_NEEDED = gettext_lazy("Cal el motiu de la retirada, de 300 caràcters com a màxim.")
REASON = forms.CharField(
    max_length=300, error_messages={"required": _REASON_NEEDED, "max_length": _REASON_NEEDED}
)


def can_attach(activity) -> bool:
    return environment.is_environmental(activity) and activity.status != Activity.Status.CANCELLED


@transaction.atomic
def upload(
    uploaded, *, title, by, department=None, activity=None, project=None, request=None
) -> ResearchDocument:
    permissions.require(by, permissions.ENVIRONMENT, activity, request=request)
    title = (title or "").strip()
    if not title:
        raise ValidationError(_("Cal el títol del document."))
    if activity is not None:
        if not can_attach(activity):
            raise ValidationError(
                _("Només les sortides de medi ambient que no són cancel·lades tenen adjunts.")
            )
        department, project = activity.department, None  # el projecte, el de la sortida
    elif not department.active:
        raise ValidationError(_("Tria un departament actiu."))
    catalogue.check_new_project(project)
    content_type = files.validate_upload(uploaded, allowed=DOCUMENT_TYPES)
    uploaded.seek(0)
    name = f"sortida-{activity.pk}-adjunt.pdf" if activity else "document-de-recerca.pdf"
    file = files.store(
        uploaded.read(), owner=by.person, kind=PrivateFile.Kind.RESEARCH_DOCUMENT,
        content_type=content_type, download_name=name,
    )  # fmt: skip
    document = ResearchDocument.objects.create(
        title=title[:200], department=department, file=file, uploaded_by=by, activity=activity,
        project=project,
    )  # fmt: skip
    linked = {"activity": activity, "project": project}
    audit.record(
        UPLOADED, actor=by, target=document, request=request,
        details={name: item.pk for name, item in linked.items() if item} or None,
    )  # fmt: skip
    return document


@transaction.atomic
def set_project(document, project, *, by, request=None) -> bool:
    """Posa, canvia o treu (`None`) el projecte d'un document del departament. Torna si ha canviat:
    desar el mateix no deixa cap entrada al registre."""
    permissions.require(by, permissions.ENVIRONMENT, request=request)
    locked = of_departments().select_for_update(of=("self",)).filter(pk=document.pk).first()
    if locked is None:
        raise ValidationError(_("Només es canvia el projecte d'un document del departament."))
    old = locked.project
    if project == old:
        return False
    catalogue.check_new_project(project)
    locked.project = project
    locked.save(update_fields=["project"])
    audit.record(
        PROJECT_CHANGED, actor=by, target=locked, field="project", old=old and old.pk,
        new=project and project.pk, request=request,
    )  # fmt: skip
    return True


def withdraw(document, *, by, reason: str, now=None, request=None) -> None:
    """Retira l'adjunt d'una sortida (P-1133 C). No s'esborra res."""
    permissions.require(by, permissions.ENVIRONMENT, document.activity, request=request)
    reason = REASON.clean(reason)
    with transaction.atomic():
        live = ResearchDocument.objects.filter(
            pk=document.pk, activity__isnull=False, withdrawn_at__isnull=True
        )
        if not live.update(withdrawn_at=now or timezone.now()):
            raise ValidationError(_("Aquest adjunt ja s'ha retirat."), code="withdrawn")
        audit.record(
            WITHDRAWN, actor=by, target=document, reason=reason,
            details={"activity": document.activity_id}, request=request,
        )  # fmt: skip


def can_open(file) -> bool:
    """La condició del tipus de fitxer (`files.register_access_guard`): un de retirat, ningú."""
    return not ResearchDocument.objects.filter(file=file, withdrawn_at__isnull=False).exists()


def departments():
    return Department.objects.filter(active=True).order_by("name")


def default_department():
    """El departament ja triat al formulari: el del tipus d'activitat de medi ambient."""
    kind = OutingType.objects.filter(is_environmental=True, active=True).order_by("pk").first()
    return kind and kind.default_department_id


def _attachments():
    return ResearchDocument.objects.filter(file__deleted_at__isnull=True, withdrawn_at__isnull=True)


def for_activity(activity):
    """Els adjunts de la sortida (R18-15), sense els retirats: el més recent primer; cap persona."""
    return _attachments().filter(activity=activity).select_related("department", "file")


def for_project(project):
    """ENC-147: els adjunts de les activitats del projecte, que AC14 ja veu a cada una; i els
    documents del departament que s'hi han lligat (ENC-180)."""
    linked = Q(activity__project=project) | Q(project=project)
    return _attachments().filter(linked).select_related("activity")


def of_departments():
    """Els del departament (RN-M02-60). Els adjunts d'una activitat es veuen a la seva fitxa i a la
    del seu projecte."""
    return ResearchDocument.objects.filter(
        activity__isnull=True, file__deleted_at__isnull=True
    ).select_related("department", "project")
