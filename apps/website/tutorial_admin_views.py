"""Tutorials a l'administració (T-M07-10b; WP4, `website.help`; RN-M07-05, 11 i 14): la llista,
un tutorial nou (es desa sense publicar), editar-lo i publicar-lo o retirar-lo de l'ajuda. No
s'esborra res. Els serveis (`help.py`) tornen a comprovar WP4, la foto i la pantalla al servidor,
amb la fila bloquejada i el registre (`website.tutorial_*`)."""

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.files.storage import storages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from apps.core import business_settings
from apps.core.permissions import has_perm, require_perm

from . import help, media
from .models import MediaAsset, Tutorial

LIST = "administration:website_tutorials"


class TutorialForm(forms.ModelForm):
    class Meta:
        model = Tutorial
        fields = ["title", "slug", "steps", "image", "video", "screen_code", "order"]
        widgets = {"steps": forms.Textarea(attrs={"rows": 8})}
        help_texts = {
            "slug": gettext_lazy("La part final de l'adreça: minúscules, xifres i guions."),
            "steps": gettext_lazy("Text pla: un pas per línia."),
            "image": gettext_lazy(
                "Opcional. Només les fotos amb autor, permís d'ús i consentiment."
            ),
            "video": gettext_lazy(
                "Opcional. Un vídeo MP4 de la biblioteca, servit pel nostre servidor, amb autor, "
                "permís d'ús i consentiment."
            ),
            "screen_code": gettext_lazy(
                "Opcional. El nom de la pantalla on surt «Mira com es fa» (p. ex. payments:charge)."
            ),
        }

    def __init__(self, *args, can_upload=False, **kwargs):
        super().__init__(*args, **kwargs)
        active = MediaAsset.objects.filter(status=MediaAsset.Status.ACTIVE)
        ok = [a.pk for a in active if a.publishable]
        self.fields["image"].queryset = active.filter(pk__in=ok, content_type__startswith="image/")
        self.fields["video"].queryset = active.filter(pk__in=ok, content_type=media.MP4)
        if not can_upload:
            for name in UPLOAD_FIELDS:
                del self.fields[name]

    # T-M07-10c (RN-M07-26): pujar un vídeo nou aquí mateix, amb `media.upload_video`; només amb
    # `website.video_upload_enabled` encès (P-687) i WP3, com a la biblioteca.
    video_file = forms.FileField(
        label=gettext_lazy("O puja un vídeo nou (MP4)"), required=False,
        widget=forms.ClearableFileInput(attrs={"accept": "video/mp4"}),
    )  # fmt: skip
    video_author = forms.CharField(label=gettext_lazy("Autor del vídeo"), max_length=200,
                                   required=False)  # fmt: skip
    video_licence = forms.CharField(
        label=gettext_lazy("Permís d'ús del vídeo"), max_length=300, required=False
    )
    video_shows_people = forms.BooleanField(
        label=gettext_lazy("Hi surten persones"), required=False
    )
    video_shows_minors = forms.BooleanField(  # ENC-024 (P-1050 B, decisió 128)
        label=gettext_lazy("Hi surten menors d'edat"), required=False,
        help_text=gettext_lazy("Un vídeo on surten menors d'edat es desa, però no es publica."),
    )  # fmt: skip
    video_people_consent = forms.BooleanField(
        label=gettext_lazy("Tinc el permís d'imatge de les persones que hi surten"), required=False
    )

    def clean(self):
        data = super().clean()
        if data.get("video_file") and not (data.get("video_author") and data.get("video_licence")):
            raise ValidationError(_("Per pujar un vídeo, cal l'autor i el permís d'ús."))
        return data


UPLOAD_FIELDS = ("video_file", "video_author", "video_licence", "video_shows_people",
                 "video_shows_minors", "video_people_consent")  # fmt: skip


def _upload(form, actor, stored: list):
    """El vídeo pujat passa a ser el del tutorial; els camps de la pujada no són del tutorial.
    `stored` rep el vídeo desat, per esborrar-ne el fitxer si el tutorial no es desa."""
    data = {k: v for k, v in form.cleaned_data.items() if k not in UPLOAD_FIELDS}
    uploaded = form.cleaned_data.get("video_file")
    if uploaded:
        data["video"] = media.upload_video(
            uploaded, actor=actor,
            alt_text=_("Vídeo del tutorial «%(title)s»") % {"title": data["title"]},
            shows_people=form.cleaned_data["video_shows_people"],
            shows_minors=form.cleaned_data["video_shows_minors"],
            people_consent=form.cleaned_data["video_people_consent"],
            author=form.cleaned_data["video_author"],
            licence_note=form.cleaned_data["video_licence"],
        )  # fmt: skip
        stored.append(data["video"])
    return data


@never_cache
@require_GET
def admin_list_view(request):
    require_perm(request, help.PERMISSION)
    context = {
        "tutorials": Tutorial.objects.all(),
        "can_write": has_perm(request.user, help.PERMISSION, write=True),
    }
    return render(request, "website/admin/tutorial_list.html", context)


@never_cache
@require_http_methods(["GET", "POST"])
def admin_edit_view(request, pk=None):
    require_perm(request, help.PERMISSION, write=True)
    tutorial = get_object_or_404(Tutorial, pk=pk) if pk else None
    can_upload = business_settings.get(media.VIDEO_UPLOADS) and has_perm(
        request.user, media.PERMISSION, write=True
    )
    form = TutorialForm(
        request.POST or None, request.FILES or None, instance=tutorial, can_upload=can_upload
    )
    if request.method == "POST" and form.is_valid():
        stored = []
        try:
            # Si el tutorial no es desa, el vídeo pujat no queda a la biblioteca ni el seu fitxer
            # (pot portar persones i el lloc, P-687; revisió del lot 3).
            with transaction.atomic():
                data = _upload(form, request.user, stored)
                tutorial = help.save_tutorial(tutorial, actor=request.user, **data)
        except ValidationError as error:
            for asset in stored:
                storages["private"].delete(asset.storage_key)
            form.add_error(None, error)
        else:
            messages.success(request, _("Tutorial desat."))
            return redirect("administration:website_tutorial_edit", tutorial.pk)
    return render(request, "website/admin/tutorial_form.html", {"tutorial": tutorial, "form": form})


@never_cache
@require_POST
def admin_publish_view(request, pk):
    """Publica o retira de l'ajuda (`publish` = «1» o «0»)."""
    require_perm(request, help.PERMISSION, write=True)
    tutorial = get_object_or_404(Tutorial, pk=pk)
    published = request.POST.get("publish") == "1"
    try:
        help.save_tutorial(tutorial, actor=request.user, published=published)
    except ValidationError as error:  # una foto que ja no es pot publicar: es corregeix a la fitxa
        messages.error(request, " ".join(error.messages))
        return redirect("administration:website_tutorial_edit", tutorial.pk)
    messages.success(request, _("Tutorial publicat.") if published else _("Tutorial retirat."))
    return redirect(LIST)
