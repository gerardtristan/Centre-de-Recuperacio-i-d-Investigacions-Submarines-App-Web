"""Els documents d'una llicència, a l'administració i a l'àrea del soci (ENC-134; RN-M06-29).

- **`documents_view`**: els documents d'una llicència o, d'una homologació, la còpia del DNI, amb
  pujar, obrir i retirar amb motiu. La mateixa vista per a les dues àrees: l'entrada i el doble
  factor els posa la ruta, i què pot fer el compte, el servei. Sense permís, «no trobat».
- **`document_view`**: obre un fitxer.
"""

from django import forms
from django.apps import apps
from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import content_disposition_header
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from apps.core import business_settings
from apps.core.permissions import has_perm

from . import documents
from .listing import DETAILS_FIELD, TO_RENEW_DAYS
from .models import Licence, LicenceAttachment, LicenceDocumentType

# Sense HEIC: l'iPhone, si el camp no l'accepta, acostuma a passar la foto a JPG tot sol.
PHOTOS = "image/jpeg,image/png,image/webp"


class UploadForm(forms.Form):
    tipus = forms.ModelChoiceField(
        label=gettext_lazy("Quin document és?"), queryset=LicenceDocumentType.objects.none(),
        empty_label=None,
    )  # fmt: skip
    fitxer = forms.FileField(label=gettext_lazy("Foto o PDF"))

    def __init__(self, *args, types, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["tipus"].queryset = types
        kinds = {row.is_identity for row in types}
        file, size = self.fields["fitxer"], {"mb": settings.UPLOAD_MAX_BYTES // (1024 * 1024)}
        if kinds == {True}:
            file.label, file.widget.attrs["accept"] = _("Foto"), PHOTOS
            file.help_text = _("JPG, PNG o WebP, de %(mb)s MB com a màxim.") % size
            return
        file.widget.attrs["accept"] = f"{PHOTOS},application/pdf"
        file.help_text = _("JPG, PNG, WebP o PDF, de %(mb)s MB com a màxim.") % size
        if True in kinds:
            file.help_text += " " + _("El document d'identitat, només en foto.")


def row_or_404(rows, pk):
    """Una fila pel codi que envia un formulari: si no és cap número, tampoc no hi és."""
    try:
        return get_object_or_404(rows, pk=pk)
    except ValueError:
        raise Http404 from None


@never_cache
@require_http_methods(["GET", "POST"])
def documents_view(request, licence_id=None, filing_id=None):
    if licence_id:
        found, name = Licence.objects.select_related("person", "licence_type"), "licence"
    else:  # el 02 importa el 06
        filings = apps.get_model("activities", "CertificationFiling")
        found = filings.objects.filter(kind=filings.Kind.HOMOLOGATION).select_related("person")
        name = "filing"
    target = get_object_or_404(found, pk=licence_id or filing_id)
    person = target.person
    if not documents.may(request.user, person, identity=name == "filing"):
        raise Http404
    types = documents.uploadable_types(request.user, target)
    rows = documents.shown(request.user, person, **{name: target})
    if name == "filing" and not rows and not documents.identity_requested(target):
        raise Http404
    # Que falta el DNI només ho sap qui el podria obrir (LC12 i C2).
    missing = documents.may(request.user, person, identity=True) and documents.identity_missing(
        target
    )
    # El DNI surt triat només si falta.
    form = UploadForm(types=types, initial={"tipus": types.filter(is_identity=missing).first()})
    if "retira" in request.POST:
        # També els que ja no tenen fitxer: si algú l'acaba de retirar, `withdraw` ho diu.
        attachment = row_or_404(
            LicenceAttachment.objects.filter(**{name: target}), request.POST["retira"]
        )
        try:
            documents.withdraw(
                attachment, reason=request.POST.get("motiu", ""), by=request.user, request=request
            )
        except ValidationError as error:
            messages.error(request, " ".join(error.messages))
        else:
            messages.success(request, _("Document retirat: el fitxer s'ha esborrat."))
        return redirect(request.path)
    if request.method == "POST":
        form = UploadForm(request.POST, request.FILES, types=types)
        if form.is_valid():
            data = form.cleaned_data
            try:
                documents.upload(
                    target, data["tipus"], data["fitxer"], by=request.user, request=request
                )
            except ValidationError as error:
                form.add_error("fitxer", error)
            else:
                messages.success(request, _("Document desat, xifrat."))
                return redirect(request.path)
    status = None
    if name == "licence":
        days = business_settings.get(TO_RENEW_DAYS)
        status = Licence.Display(target.display_status(timezone.localdate(), days)).label
    admin = request.resolver_match.namespace == "administration"
    # El venciment demana C6, com al llistat; a l'àrea del soci, el veu qui en pot obrir la pàgina.
    dated = name == "licence" and (not admin or has_perm(request.user, DETAILS_FIELD))
    context = {
        "expires_on": target.expires_on if dated else None,
        "base": "base_admin.html" if admin else "base.html",
        "admin": admin,
        "target": target,
        "licence": target if name == "licence" else None,
        "status": status,
        "rows": rows,
        "form": form if types else None,
        "identity_missing": missing,
        "identity_kept": any(
            row["attachment"].file_id and row["attachment"].document_type.is_identity
            for row in rows
        ),
        "identity_days": business_settings.get(documents.IDENTITY_DAYS_KEY),
        "months": business_settings.get(documents.RETENTION_KEY),
    }
    return render(request, "licences/documents.html", context)


@require_GET
def document_view(request, attachment_id):
    attachment = get_object_or_404(documents.live(), pk=attachment_id)
    content, file = documents.open_document(request.user, attachment, request=request)
    response = HttpResponse(content, content_type=file.content_type)
    # Les mateixes capçaleres que `core.views.private_file`.
    response["Content-Disposition"] = content_disposition_header(
        not file.content_type.startswith("image/"), file.download_name
    )
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "no-store"
    response["Referrer-Policy"] = "no-referrer"
    return response
