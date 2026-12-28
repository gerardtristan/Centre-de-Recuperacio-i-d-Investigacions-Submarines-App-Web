"""«Les meves titulacions» a l'àrea personal (T-M02-44c; RN-M02-50): la persona veu les seves
titulacions i, d'una titulació d'una agència que no és la de destinació, demana l'homologació.

- Àrea personal: només un compte personal, i la persona és sempre la del compte; cap
  identificador de persona a la URL. La titulació es busca entre les seves: una d'una altra
  persona dona «no trobat». El servei (`filings.request_homologation`) ho torna a comprovar.
- Es mostra l'estat de l'última homologació de cada titulació; mai el número d'una altra persona
  ni cap foto. Amb VC-56 encès, enllaça a la pujada de la foto del carnet (T-M02-42b).
- P-1117 C (RN-M02-66, decisió 131): en pot retirar una declaració que encara no s'ha verificat ni
  rebutjat, i veu el motiu d'una de rebutjada. Amb VC-74 apagat, el formulari no hi surt.
- R18-09 (RN-M02-66, P-1105): la persona pot declarar una titulació (agència, nivell i any, sense
  foto). Es desa a nom del compte (la persona no es tria mai) i queda «pendent de verificar».
"""

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.accounts.models import Account
from apps.core import business_settings
from apps.licences import documents

from .. import catalogue, certification_records, certifications, filings
from ..models import (
    CertificationAgency,
    CertificationFiling,
    CertificationLevel,
    DiverCertification,
)
from . import see_other

F = CertificationFiling


class _LevelChoice(forms.ModelChoiceField):
    def label_from_instance(self, level):
        return f"{level.name} ({level.agency})" if level.agency_id else level.name


class DeclareForm(forms.Form):
    """Agència, nivell i any (RN-M02-66). Cap persona, cap número, cap foto."""

    agency = forms.ModelChoiceField(
        label=gettext_lazy("Agència o federació"), empty_label=gettext_lazy("Tria…"),
        queryset=CertificationAgency.objects.filter(active=True).order_by("name"),
    )  # fmt: skip
    level = _LevelChoice(
        label=gettext_lazy("Nivell"), empty_label=gettext_lazy("Tria…"),
        queryset=CertificationLevel.objects.filter(active=True)
        .select_related("agency").order_by("rank"),
    )  # fmt: skip

    def __init__(self, data=None):
        super().__init__(data)
        self.fields["year"] = forms.IntegerField(
            label=gettext_lazy("Any en què te la vas treure"),
            min_value=certification_records.MIN_YEAR, max_value=timezone.localdate().year,
            widget=forms.NumberInput(attrs={"inputmode": "numeric"}),
        )  # fmt: skip


def _person(request):
    account = request.user
    if getattr(account, "kind", None) != Account.Kind.PERSONAL or account.person_id is None:
        raise Http404
    return account.person


def _rows(person):
    target, photos = catalogue.target_agency(), business_settings.get(filings.PHOTOS_KEY)
    latest = {}
    homologations = F.objects.filter(person=person, kind=F.Kind.HOMOLOGATION)
    for filing in homologations.select_related("person").order_by("requested_at", "pk"):
        latest[filing.source_certification_id] = filing  # l'última de cada titulació
    missing = documents.missing_identity(latest.values())  # ENC-134
    rows = []
    for cert in (
        certifications.of(person, with_rejected=True).select_related("agency").order_by("pk")
    ):
        filing = latest.get(cert.pk)
        foreign = (  # d'una agència que no és la de destinació, i no rebutjada
            target is not None and cert.agency_id not in (None, target.pk) and not cert.is_rejected
        )
        rows.append({
            "certification": cert,
            "origin": certifications.ORIGIN_LABELS[certifications.origin(cert)],
            "pending": certifications.origin(cert) == certifications.UNVERIFIED,
            "filing": filing,
            "identity": filing is not None and documents.identity_requested(filing),
            "identity_missing": filing is not None and filing.pk in missing,
            "can_request": foreign and (filing is None or filing.status not in F.OPEN),
            "can_photo": photos and foreign,
            "can_withdraw": cert.is_undecided and filing is None,
        })  # fmt: skip
    return rows, target


@never_cache
@require_http_methods(["GET", "POST"])
def my_certifications_view(request):
    person = _person(request)
    declare = DeclareForm(request.POST if request.POST.get("accio") == "declara" else None)
    if request.method == "POST" and request.POST.get("accio") == "declara":
        if declare.is_valid():
            try:
                certification_records.declare(
                    person, by=request.user, request=request, **declare.cleaned_data
                )
            except ValidationError as error:
                declare.add_error(None, error)
            else:
                messages.success(
                    request, _("Titulació declarada: queda pendent de verificar per la secretaria.")
                )
                return see_other("activities:my_certifications")
    elif request.method == "POST":
        pk = request.POST.get("titulacio", "")
        if not pk.isdigit():
            raise Http404
        cert = get_object_or_404(DiverCertification, pk=pk, person=person)
        try:
            if request.POST.get("accio") == "retira":
                certification_records.withdraw(cert, by=request.user, request=request)
                done = _("Titulació retirada.")
            else:
                filings.request_homologation(cert, by=request.user, request=request)
                done = _("Homologació demanada. La secretaria la tramitarà a la federació.")
        except ValidationError as error:
            messages.error(request, " ".join(error.messages))
        else:
            messages.success(request, done)
        return see_other("activities:my_certifications")
    rows, target = _rows(person)
    enabled = business_settings.get(certification_records.ENABLED_KEY) or declare.is_bound
    context = {
        "rows": rows,
        "target": target,
        "form": declare if enabled else None,
        "identity_days": business_settings.get(documents.IDENTITY_DAYS_KEY),
    }
    return render(request, "activities/my_certifications.html", context)
