"""Models del 07 (M07-6). Cap camp guarda HTML: el text es desa tal qual i s'escapa en mostrar-lo
(RN-M07-10). Les llistes de plantilles, d'accents i de tipus de bloc són codi (M07-6, «Es queden
al codi»)."""

import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, URLValidator
from django.db import models
from django.db.models.functions import Lower
from django.urls import Resolver404, resolve
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.core.models import AppendOnlyModel

from .routes import route_exists, route_taken


class Page(models.Model):
    """Pàgina de la web. El que veu el públic és la seva última `PageVersion` (RN-M07-03)."""

    class Template(models.TextChoices):
        # Decisió 106 (addenda M07): llista tancada; el contingut d'exemple és a `page_templates`.
        HOME = "portada", _("Portada")
        SECTION = "seccio", _("Secció")
        ARTICLE = "article", _("Article")
        PROJECT = "projecte", _("Projecte")
        GALLERY = "galeria", _("Galeria")
        JOIN = "captacio", _("Captació")

    class Accent(models.TextChoices):
        # Només tokens de `tokens.css` (els de l'editor, T-DX-36).
        ACCENT = "accent", _("Daurat")
        MARI = "mari", _("Marí")
        INFO = "info", _("Blau")

    class FontPair(models.TextChoices):  # ENC-177: les lletres, amb fitxers del repositori
        CLUB = "club", _("Club")
        SOBER = "sobria", _("Sòbria")
        LOGBOOK = "bitacola", _("Bitàcola")

    class Corners(models.TextChoices):
        ROUND = "round", _("Rodones")
        SOFT = "soft", _("Suaus")
        SQUARE = "square", _("Rectes")

    class Status(models.TextChoices):
        DRAFT = "draft", _("Esborrany")
        PUBLISHED = "published", _("Publicada")
        RETIRED = "retired", _("Retirada")

    slug = models.SlugField(_("adreça"), max_length=60, unique=True)
    title = models.CharField(_("títol"), max_length=120)
    template = models.CharField(
        _("plantilla"), max_length=20, choices=Template.choices, default=Template.SECTION
    )
    accent = models.CharField(
        _("color d'accent"), max_length=20, choices=Accent.choices, default=Accent.ACCENT
    )
    font_pair = models.CharField(
        _("parella de lletres"), max_length=20, choices=FontPair.choices, default=FontPair.CLUB
    )
    corners = models.CharField(
        _("cantonades"), max_length=20, choices=Corners.choices, default=Corners.ROUND
    )
    menu_order = models.PositiveSmallIntegerField(_("ordre al menú"), default=0)
    in_menu = models.BooleanField(_("al menú"), default=False)
    # Els màxims recomanats (60 i 150) són un avís, no un error (RN-M07-13).
    share_title = models.CharField(_("títol per compartir"), max_length=200, blank=True)
    share_description = models.CharField(_("descripció per compartir"), max_length=500, blank=True)
    status = models.CharField(
        _("estat"), max_length=20, choices=Status.choices, default=Status.DRAFT
    )

    class Meta:
        verbose_name = _("pàgina")
        verbose_name_plural = _("pàgines")
        ordering = ["menu_order", "title"]

    def __str__(self):
        return self.title

    def clean(self):
        if self.slug and route_taken(self.slug):
            raise ValidationError({"slug": _("Aquesta adreça ja és d'una altra pantalla.")})


class PageVersion(AppendOnlyModel):
    """Versió publicada d'una pàgina (RN-M07-03). Només s'hi afegeixen files: l'ORM ho impedeix
    i, a la base de dades, els activadors de la migració 0002."""

    page = models.ForeignKey(
        Page, on_delete=models.PROTECT, related_name="versions", verbose_name=_("pàgina")
    )
    number = models.PositiveIntegerField(_("número"))
    blocks = models.JSONField(_("blocs"), default=list)
    # {accent, font_pair, corners} (ENC-177); buit, una versió d'abans que l'aspecte s'hi desés.
    look = models.JSONField(_("aspecte"), default=dict)
    published_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("publicada per"),
    )
    published_at = models.DateTimeField(_("publicada el"), auto_now_add=True)
    note = models.CharField(_("nota"), max_length=300, blank=True)

    class Meta:
        verbose_name = _("versió de pàgina")
        verbose_name_plural = _("versions de pàgina")
        ordering = ["page", "number"]
        constraints = [
            models.UniqueConstraint(fields=["page", "number"], name="website_version_unique")
        ]

    def __str__(self):
        return f"{self.page} v{self.number}"


class PageDraft(models.Model):
    """L'únic esborrany d'una pàgina (RN-M07-16, decisió 106). Es reescriu a cada desat; el que
    no es pot canviar són les versions publicades (`PageVersion`)."""

    page = models.OneToOneField(
        Page, on_delete=models.PROTECT, related_name="draft", verbose_name=_("pàgina")
    )
    blocks = models.JSONField(_("blocs"), default=list)
    look = models.JSONField(_("aspecte"), default=dict)  # com el de `PageVersion`
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
        verbose_name=_("desat per"),
    )  # fmt: skip
    updated_at = models.DateTimeField(_("desat el"), auto_now=True)
    # Puja a cada desat: una acció feta sobre una revisió antiga es rebutja (CA-M07-32).
    revision = models.PositiveIntegerField(_("revisió"), default=0)
    # RN-M07-24 (T-M07-26): la revisió enviada a revisió; si no és la d'ara, no hi és.
    review_revision = models.PositiveIntegerField(
        _("revisió enviada a revisar"), null=True, blank=True
    )
    review_requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="+",
        verbose_name=_("enviat a revisar per"),
    )  # fmt: skip

    class Meta:
        verbose_name = _("esborrany de pàgina")
        verbose_name_plural = _("esborranys de pàgina")

    def __str__(self):
        return str(self.page)


class Menu(models.Model):
    """Menú de la web pública (addenda 106; decisió 034). El públic en veu 6 enllaços i la resta
    a «Més» (`menus.public_menu`)."""

    code = models.SlugField(_("codi"), max_length=30, unique=True)
    name = models.CharField(_("nom"), max_length=100)

    class Meta:
        verbose_name = _("menú")
        verbose_name_plural = _("menús")

    def __str__(self):
        return self.name


class MenuItem(models.Model):
    """Un enllaç del menú: a una pàgina, a una ruta de la plataforma («/noticies/») o extern, només
    `https:`. Submenús d'un sol nivell; un enllaç de dalt sense destí és un grup."""

    menu = models.ForeignKey(
        Menu, on_delete=models.PROTECT, related_name="items", verbose_name=_("menú")
    )
    parent = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="children",
        verbose_name=_("dins de"),
    )
    label = models.CharField(_("text"), max_length=40)
    page = models.ForeignKey(
        Page,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("pàgina"),
    )
    url = models.CharField(_("adreça"), max_length=300, blank=True)
    order = models.PositiveSmallIntegerField(_("ordre"), default=0)

    class Meta:
        verbose_name = _("enllaç del menú")
        verbose_name_plural = _("enllaços del menú")
        ordering = ["order", "pk"]
        constraints = [
            models.CheckConstraint(
                condition=~(models.Q(page__isnull=False) & ~models.Q(url="")),
                name="website_menuitem_one_target",
            )
        ]

    def __str__(self):
        return self.label

    @property
    def href(self) -> str:
        return f"/{self.page.slug}/" if self.page_id else self.url

    def clean(self):
        errors = {}
        if self.page_id and self.url:
            errors["url"] = _("Tria una pàgina o escriu una adreça, no totes dues.")
        elif self.url and not _valid_menu_url(self.url):
            errors["url"] = _(
                "Només una adreça de la plataforma que existeixi (p. ex. /noticies/) o una "
                "adreça que comenci per https://."
            )
        if self.pk and self.children.exclude(menu_id=self.menu_id).exists():
            errors["menu"] = _("Aquest enllaç té un submenú: no pot canviar de menú.")
        if self.parent_id:
            if self.parent.parent_id or self.parent.menu_id != self.menu_id:
                errors["parent"] = _("Un submenú només pot penjar d'un enllaç de dalt del menú.")
            elif self.pk and self.children.exists():
                errors["parent"] = _("Aquest enllaç té un submenú: no pot anar dins d'un altre.")
            elif not (self.page_id or self.url):
                errors["url"] = _("Un enllaç d'un submenú ha de tenir una pàgina o una adreça.")
        if errors:
            raise ValidationError(errors)


def _valid_menu_url(url: str) -> bool:
    if url.lower().startswith("https:"):
        try:
            URLValidator(schemes=["https"])(url)
        except ValidationError:
            return False
        return True
    # Ruta interna: «//» o «\» els navegadors els llegeixen com un altre domini.
    if not url.startswith("/") or url.startswith("//") or "\\" in url:
        return False
    try:
        match = resolve(url.split("?")[0].split("#")[0])
    except Resolver404:
        return False
    # `/<slug>/` sempre resol (T-M07-24): una pàgina s'enllaça amb `page`, no amb l'adreça.
    return match.view_name != "website:page"


class SiteChrome(AppendOnlyModel):
    """Capçalera i peu de la web pública (addenda 106). Cada desat és una versió nova i el públic
    veu l'última; només d'INSERT, també a la base de dades (migració 0014), com `PageVersion`."""

    number = models.PositiveIntegerField(_("número"), unique=True)
    header_text = models.CharField(_("text de la capçalera"), max_length=120)
    footer_text = models.TextField(_("text del peu"), max_length=1000, blank=True)
    saved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("desada per"),
    )
    saved_at = models.DateTimeField(_("desada el"), auto_now_add=True)
    note = models.CharField(_("nota"), max_length=300, blank=True)

    class Meta:
        verbose_name = _("versió de la capçalera i el peu")
        verbose_name_plural = _("versions de la capçalera i el peu")
        ordering = ["number"]

    def __str__(self):
        return f"v{self.number}"


class PageEditing(models.Model):
    """Qui té obert l'editor d'una pàgina i quan l'ha tocat per últim cop (RN-M07-16, CA-M07-32).
    Només serveix per a l'avís d'edició simultània: no bloqueja res."""

    page = models.ForeignKey(Page, on_delete=models.CASCADE, related_name="+")
    account = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+"
    )
    seen_at = models.DateTimeField(_("vist el"))

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["page", "account"], name="website_editing_unique")
        ]

    def __str__(self):
        return f"{self.page} · {self.account}"


class MapLayout(models.Model):
    """On ha posat cada compte les targetes del mapa de la web (ENC-176): una preferència, com
    `dashboard.DashboardLayout`; no passa pel registre d'activitat."""

    account = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+",
        verbose_name=_("compte"),
    )  # fmt: skip
    positions = models.JSONField(_("posicions"), default=dict)  # {`link_map.Card.key`: [x, y]}

    class Meta:
        verbose_name = _("posicions del mapa de la web")
        verbose_name_plural = _("posicions del mapa de la web")

    def __str__(self):
        return f"{self.account_id}"


class PageEditor(models.Model):
    """Abast «per pàgina» de WP1a i WP1b (`own_pages`; addenda 106, T-M07-26b): les pàgines que
    té assignades cada compte amb aquest abast. És una dada: l'assigna l'administrador
    (T-M07-26b-2). Un compte amb l'abast «Sí» no en necessita cap."""

    page = models.ForeignKey(Page, on_delete=models.CASCADE, related_name="+")
    account = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["page", "account"], name="website_page_editor_unique")
        ]

    def __str__(self):
        return f"{self.page} · {self.account}"


class ScheduledAction(models.Model):
    """Publicació o retirada programada d'una pàgina (RN-M07-17). La fa la cua de tasques una sola
    vegada, amb el registre a nom de qui la va programar; es pot anul·lar fins que s'executa."""

    class Action(models.TextChoices):
        PUBLISH = "publish", _("Publicar")
        RETIRE = "retire", _("Retirar")

    class Status(models.TextChoices):
        PENDING = "pending", _("Programada")
        DONE = "done", _("Feta")
        CANCELLED = "cancelled", _("Anul·lada")
        FAILED = "failed", _("No s'ha pogut fer")

    page = models.ForeignKey(Page, on_delete=models.PROTECT, related_name="scheduled")
    action = models.CharField(_("acció"), max_length=20, choices=Action.choices)
    run_at = models.DateTimeField(_("quan"))
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
        verbose_name=_("programada per"),
    )  # fmt: skip
    status = models.CharField(
        _("estat"), max_length=20, choices=Status.choices, default=Status.PENDING
    )
    error = models.CharField(_("per què no s'ha pogut fer"), max_length=300, blank=True)
    # La revisió de l'esborrany que es va programar per publicar: si ha canviat, no es publica
    # (revisió del lot 3). Buida a les retirades i a les programades abans d'aquest camp.
    revision = models.PositiveIntegerField(_("revisió programada"), null=True, blank=True)

    class Meta:
        verbose_name = _("acció programada")
        verbose_name_plural = _("accions programades")
        ordering = ["run_at", "pk"]

    def __str__(self):
        when = timezone.localtime(self.run_at)
        return f"{self.page} · {self.get_action_display()} · {when:%d/%m/%Y %H:%M}"


class Pattern(models.Model):
    """Patró: un grup de blocs que s'insereix d'un cop (decisió 106). És una dada; el contingut és
    a la seva última `PatternVersion`. En inserir-lo, la pàgina en rep una còpia."""

    name = models.CharField(_("nom"), max_length=100, unique=True)

    class Meta:
        verbose_name = _("patró")
        verbose_name_plural = _("patrons")
        ordering = ["name"]

    def __str__(self):
        return self.name


class SharedBlock(models.Model):
    """Bloc compartit: surt a diverses pàgines i es canvia en un sol lloc (decisió 106). Les
    pàgines hi fan referència amb un bloc `shared`; el contingut és a la seva última versió."""

    name = models.CharField(_("nom"), max_length=100, unique=True)

    class Meta:
        verbose_name = _("bloc compartit")
        verbose_name_plural = _("blocs compartits")
        ordering = ["name"]

    def __str__(self):
        return self.name


class PatternVersion(AppendOnlyModel):
    """Només s'hi afegeixen files (també a la base de dades, `website/0022`)."""

    pattern = models.ForeignKey(Pattern, on_delete=models.PROTECT, related_name="versions")
    number = models.PositiveIntegerField(_("número"))
    blocks = models.JSONField(_("blocs"), default=list)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                   related_name="+")  # fmt: skip
    created_at = models.DateTimeField(_("creada el"), auto_now_add=True)

    class Meta:
        ordering = ["pattern", "number"]
        constraints = [models.UniqueConstraint(fields=["pattern", "number"],
                                               name="website_pattern_version_unique")]  # fmt: skip

    def __str__(self):
        return f"{self.pattern} v{self.number}"


class SharedBlockVersion(AppendOnlyModel):
    """Només s'hi afegeixen files (també a la base de dades, `website/0022`)."""

    shared = models.ForeignKey(SharedBlock, on_delete=models.PROTECT, related_name="versions")
    number = models.PositiveIntegerField(_("número"))
    block = models.JSONField(_("bloc"))
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                   related_name="+")  # fmt: skip
    created_at = models.DateTimeField(_("creada el"), auto_now_add=True)

    class Meta:
        ordering = ["shared", "number"]
        constraints = [models.UniqueConstraint(fields=["shared", "number"],
                                               name="website_shared_version_unique")]  # fmt: skip

    def __str__(self):
        return f"{self.shared} v{self.number}"


class MediaFolder(models.Model):
    """Carpeta de la biblioteca de fotos (ENC-178, RN-M07-29). Només ordena: cap foto no canvia
    d'adreça ni de permís per ser-hi, i esborrar-la no n'esborra cap."""

    name = models.CharField(_("nom"), max_length=80)

    class Meta:
        verbose_name = _("carpeta de fotos")
        verbose_name_plural = _("carpetes de fotos")
        ordering = [Lower("name")]
        constraints = [
            models.UniqueConstraint(
                Lower("name"), name="website_mediafolder_name",
                violation_error_message=_("Ja hi ha una carpeta amb aquest nom."),
            )
        ]  # fmt: skip

    def __str__(self):
        return self.name


class MediaTag(models.Model):
    """Etiqueta d'una foto de la biblioteca (ENC-178, RN-M07-29)."""

    name = models.CharField(_("nom"), max_length=40)

    class Meta:
        verbose_name = _("etiqueta de fotos")
        verbose_name_plural = _("etiquetes de fotos")
        ordering = [Lower("name")]
        constraints = [models.UniqueConstraint(Lower("name"), name="website_mediatag_name")]

    def __str__(self):
        return self.name


class MediaAsset(models.Model):
    """Foto de la web (M07-6, P-M07-C, RN-M07-05). El contingut és a l'emmagatzematge privat de
    la 00, amb una clau aleatòria; cap carpeta pública (P-489): el serveix una vista declarada
    que ho comprova a cada petició (`media.public_asset`). `key` és el que surt als blocs i a
    l'adreça; l'identificador enter no surt enlloc. Sense fila a `core.PrivateFile` (P-591)."""

    class Status(models.TextChoices):
        ACTIVE = "active", _("Activa")
        RETIRED = "retired", _("Retirada")

    key = models.UUIDField(_("clau pública"), default=uuid.uuid4, unique=True, editable=False)
    storage_key = models.CharField(_("clau a l'emmagatzematge"), max_length=100, unique=True)
    content_type = models.CharField(_("tipus de contingut"), max_length=100)
    size_bytes = models.PositiveBigIntegerField(_("mida (bytes)"))
    alt_text = models.CharField(_("text alternatiu"), max_length=300)
    author = models.CharField(_("autor"), max_length=200, blank=True)
    # P-849 (decisió 111, provisional): l'autor, si és una persona de la plataforma. En esborrar-ne
    # les dades, el crèdit passa a `website.unknown_author` i el lligam es treu (`privacy`).
    author_person = models.ForeignKey(
        "core.Person", on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
        verbose_name=_("autor (persona de la plataforma)"),
    )  # fmt: skip
    licence_note = models.CharField(_("permís d'ús"), max_length=300, blank=True)
    shows_people = models.BooleanField(_("s'hi veuen persones"))
    people_consent = models.BooleanField(_("hi ha el consentiment de les persones"), default=False)
    # ENC-024 (P-1050 B, decisió 128): la biblioteca no diu quines persones surten a cada foto; amb
    # menors no es publica mai des d'aquí, només des de les fotos d'una sortida (RN-M02-23). Buit:
    # es va pujar abans de demanar-ho; si s'hi veuen persones, tampoc (`website/0038`).
    shows_minors = models.BooleanField(
        _("hi surten menors d'edat"), default=False, null=True, blank=True
    )
    credit = models.CharField(_("crèdit"), max_length=200, blank=True)
    # Punt focal en % de l'amplada i de l'alçada: on es retalla la foto (T-M07-07b, 106).
    focal_x = models.PositiveSmallIntegerField(
        _("punt focal horitzontal (%)"), default=50, validators=[MaxValueValidator(100)]
    )
    focal_y = models.PositiveSmallIntegerField(
        _("punt focal vertical (%)"), default=50, validators=[MaxValueValidator(100)]
    )
    # Mides automàtiques en WebP: {"480": clau a l'emmagatzematge privat, …} (RN-M07-19).
    renditions = models.JSONField(_("mides automàtiques"), default=dict, blank=True)
    folder = models.ForeignKey(
        MediaFolder, on_delete=models.SET_NULL, null=True, blank=True, related_name="photos",
        verbose_name=_("carpeta"),
    )  # fmt: skip
    tags = models.ManyToManyField(
        MediaTag, blank=True, related_name="photos", verbose_name=_("etiquetes")
    )
    status = models.CharField(
        _("estat"), max_length=20, choices=Status.choices, default=Status.ACTIVE
    )
    retired_reason = models.CharField(_("motiu de la retirada"), max_length=300, blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
        verbose_name=_("pujada per"),
    )  # fmt: skip
    uploaded_at = models.DateTimeField(_("pujada el"), auto_now_add=True)

    class Meta:
        verbose_name = _("foto de la web")
        verbose_name_plural = _("fotos de la web")
        ordering = ["-uploaded_at"]

    def __str__(self):
        return self.alt_text

    @property
    def publishable(self) -> bool:
        """RN-M07-05: es pot posar en un bloc publicat."""
        return bool(
            self.status == self.Status.ACTIVE
            and self.alt_text.strip()
            and self.author.strip()
            and self.licence_note.strip()
            and (not self.shows_people or (self.people_consent and self.shows_minors is False))
            and not self.shows_minors
        )


class ActivityPhoto(models.Model):
    """La foto de la biblioteca que surt amb una activitat del 02 a la web (ENC-178, RN-M07-29).
    Com `FeaturedActivity`, només la referència (`activity_ref`): el 02 no en desa res."""

    activity_ref = models.PositiveIntegerField(_("activitat"), unique=True)
    photo = models.ForeignKey(
        MediaAsset, on_delete=models.PROTECT, related_name="+", verbose_name=_("foto")
    )

    class Meta:
        verbose_name = _("foto d'una activitat a la web")
        verbose_name_plural = _("fotos d'activitats a la web")

    def __str__(self):
        return str(self.activity_ref)


class ContactReason(models.Model):
    """Motiu de contacte (M07-6; RN-M07-07). És una dada (WP8): el nom, si surt al formulari i
    els rols que reben els seus missatges, que fan l'abast per motiu de WP5. D'inici, tots a la
    Secretaria (P-486, provisional)."""

    name = models.CharField(_("nom"), max_length=100, unique=True)
    active = models.BooleanField(_("actiu"), default=True)
    order = models.PositiveSmallIntegerField(_("ordre"), default=0)
    roles = models.ManyToManyField(
        "core.Role", blank=True, related_name="+", verbose_name=_("rols que el reben")
    )

    class Meta:
        verbose_name = _("motiu de contacte")
        verbose_name_plural = _("motius de contacte")
        ordering = ["order", "name"]

    def __str__(self):
        return self.name


class ContactMessage(models.Model):
    """Missatge del formulari de contacte (M07-6). Sense IP (M07-12). `finished_at` és quan es
    respon o es tanca: d'allà compta la conservació i després el bloqueig (RN-M07-07, P-620,
    decisió 115)."""

    class Status(models.TextChoices):
        NEW = "new", _("Nou")
        ANSWERED = "answered", _("Respost")
        CLOSED = "closed", _("Tancat")

    reason = models.ForeignKey(
        ContactReason, on_delete=models.PROTECT, related_name="messages", verbose_name=_("motiu")
    )
    name = models.CharField(_("nom"), max_length=150)
    email = models.EmailField(_("correu electrònic"), max_length=254)
    body = models.TextField(_("missatge"), max_length=5000)
    privacy_text = models.ForeignKey(
        "core.LegalText", on_delete=models.PROTECT, related_name="+",
        verbose_name=_("text de privacitat acceptat"),
    )  # fmt: skip
    status = models.CharField(_("estat"), max_length=20, choices=Status.choices, default=Status.NEW)
    answered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="+", verbose_name=_("respost per"),
    )  # fmt: skip
    answer = models.TextField(_("resposta"), blank=True)
    closed_reason = models.CharField(_("motiu del tancament"), max_length=300, blank=True)
    created_at = models.DateTimeField(_("rebut el"), auto_now_add=True)
    finished_at = models.DateTimeField(_("respost o tancat el"), null=True, blank=True)
    # Decisió 115: passat el bloqueig (o en l'esborrat RGPD, P-623), el contingut es buida.
    anonymised_at = models.DateTimeField(_("anonimitzat el"), null=True, blank=True)

    class Meta:
        verbose_name = _("missatge de contacte")
        verbose_name_plural = _("missatges de contacte")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.reason} · {timezone.localdate(self.created_at):%d/%m/%Y}"


class NewsletterSubscription(models.Model):
    """Subscripció al butlletí (M07-6; RN-M07-06 i 08; P-492: fila pròpia del 07, no una persona
    de la 00). Només el correu i la versió del text acceptada (M07-12). `token` és l'enllaç de
    confirmació i de baixa: es renova en cada petició nova i no surt mai al registre."""

    class Status(models.TextChoices):
        PENDING = "pending", _("Pendent de confirmar")
        CONFIRMED = "confirmed", _("Confirmada")
        UNSUBSCRIBED = "unsubscribed", _("De baixa")

    class Basis(models.TextChoices):
        CONSENT = "consent", _("Consentiment")
        # 108, C.3 (T-M07-36): art. 21.2 LSSI, darrere de `website.client_exception_enabled`.
        CLIENT = "client", _("Excepció de client (art. 21.2 LSSI)")

    email = models.EmailField(_("correu electrònic"), max_length=254, unique=True)
    status = models.CharField(
        _("estat"), max_length=20, choices=Status.choices, default=Status.PENDING
    )
    basis = models.CharField(_("base"), max_length=10, choices=Basis.choices, default=Basis.CONSENT)
    # Buit només amb l'excepció de client: no hi ha cap text acceptat.
    legal_text = models.ForeignKey(
        "core.LegalText", on_delete=models.PROTECT, null=True, blank=True, related_name="+",
        verbose_name=_("text del butlletí acceptat"),
    )  # fmt: skip
    token = models.CharField(_("enllaç"), max_length=64, unique=True)
    requested_at = models.DateTimeField(_("demanada el"))
    confirmed_at = models.DateTimeField(_("confirmada el"), null=True, blank=True)
    unsubscribed_at = models.DateTimeField(_("de baixa el"), null=True, blank=True)
    # T-M07-33 (P-428): l'alternativa triada a la pàgina de baixa, una de
    # `website.newsletter_alternatives`; buida, el butlletí sencer.
    preference = models.CharField(_("preferència"), max_length=200, blank=True)

    class Meta:
        verbose_name = _("subscripció al butlletí")
        verbose_name_plural = _("subscripcions al butlletí")

    def __str__(self):
        return self.get_status_display()


class NewsletterEvent(AppendOnlyModel):
    """Esdeveniments d'una subscripció (M07-6): només s'hi afegeixen files."""

    class Kind(models.TextChoices):
        REQUESTED = "requested", _("Demanada")
        CONFIRMED = "confirmed", _("Confirmada")
        UNSUBSCRIBED = "unsubscribed", _("Baixa")
        CLIENT = "client", _("Alta per l'excepció de client")
        PREFERENCE = "preference", _("Canvi de preferència")  # T-M07-33
        FOLLOWUP = "followup", _("Seguiment per fer-se soci")  # T-M07-35

    subscription = models.ForeignKey(
        NewsletterSubscription, on_delete=models.PROTECT, related_name="events",
        verbose_name=_("subscripció"),
    )  # fmt: skip
    kind = models.CharField(_("tipus"), max_length=20, choices=Kind.choices)
    legal_text = models.ForeignKey(
        "core.LegalText", on_delete=models.PROTECT, null=True, blank=True, related_name="+",
        verbose_name=_("text acceptat"),
    )  # fmt: skip
    at = models.DateTimeField(_("data"), auto_now_add=True)

    class Meta:
        verbose_name = _("esdeveniment del butlletí")
        verbose_name_plural = _("esdeveniments del butlletí")
        ordering = ["subscription", "at", "pk"]


class Newsletter(models.Model):
    """Butlletí (M07-6; P-M07-F, RN-M07-06). Text pla (RN-M07-10). D'esborrany a enviat una sola
    vegada; enviat, ja no es canvia. Els recomptes surten dels enviaments (`newsletter.counts`)."""

    class Status(models.TextChoices):
        DRAFT = "draft", _("Esborrany")
        SENT = "sent", _("Enviat")

    number = models.PositiveIntegerField(_("número"), unique=True)
    subject = models.CharField(_("assumpte"), max_length=200)
    body = models.TextField(_("cos"), max_length=20000)
    status = models.CharField(
        _("estat"), max_length=20, choices=Status.choices, default=Status.DRAFT
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
        verbose_name=_("redactat per"),
    )  # fmt: skip
    created_at = models.DateTimeField(_("redactat el"), auto_now_add=True)
    sent_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="+", verbose_name=_("enviat per"),
    )  # fmt: skip
    sent_at = models.DateTimeField(_("enviat el"), null=True, blank=True)
    # P-1073 A (decisió 130): les alternatives que no es van marcar en enviar-lo.
    excluded_preferences = models.JSONField(
        _("preferències a qui no s'ha enviat"), default=list, blank=True
    )

    class Meta:
        verbose_name = _("butlletí")
        verbose_name_plural = _("butlletins")
        ordering = ["-number"]

    def __str__(self):
        return f"{self.number} · {self.subject}"


class NewsletterDelivery(models.Model):
    """Un enviament d'un butlletí a una subscripció confirmada (CA-M07-08). Una sola fila per
    subscripció i butlletí: el mateix butlletí no arriba dues vegades."""

    newsletter = models.ForeignKey(
        Newsletter, on_delete=models.PROTECT, related_name="deliveries", verbose_name=_("butlletí")
    )
    subscription = models.ForeignKey(
        NewsletterSubscription, on_delete=models.PROTECT, related_name="deliveries",
        verbose_name=_("subscripció"),
    )  # fmt: skip
    email = models.ForeignKey(
        "core.OutgoingEmail", on_delete=models.PROTECT, null=True, blank=True, related_name="+",
        verbose_name=_("correu"),
    )  # fmt: skip
    # Es dona de baixa abans que surti el seu lot: no se li envia (RN-M07-06).
    skipped = models.BooleanField(_("no enviat per baixa"), default=False)

    class Meta:
        verbose_name = _("enviament del butlletí")
        verbose_name_plural = _("enviaments del butlletí")
        constraints = [
            models.UniqueConstraint(
                fields=["newsletter", "subscription"], name="website_delivery_unique"
            )
        ]

    def __str__(self):
        return f"{self.newsletter} · {self.pk}"


class NewsItem(models.Model):
    """Notícia (M07-6, P-M07-B). Només es veu publicada (RN-M07-02); retirar-la demana motiu."""

    class Status(models.TextChoices):
        DRAFT = "draft", _("Esborrany")
        PUBLISHED = "published", _("Publicada")
        RETIRED = "retired", _("Retirada")

    title = models.CharField(_("títol"), max_length=200)
    slug = models.SlugField(_("adreça"), max_length=80, unique=True)
    date = models.DateField(_("data"))
    body = models.TextField(_("cos"))
    image = models.ForeignKey(
        MediaAsset, on_delete=models.PROTECT, null=True, blank=True, related_name="+",
        verbose_name=_("foto"),
    )  # fmt: skip
    status = models.CharField(
        _("estat"), max_length=20, choices=Status.choices, default=Status.DRAFT
    )
    retired_reason = models.CharField(_("motiu de la retirada"), max_length=300, blank=True)

    class Meta:
        verbose_name = _("notícia")
        verbose_name_plural = _("notícies")
        ordering = ["-date", "-pk"]

    def __str__(self):
        return self.title


class FaqTopic(models.Model):
    """Tema de les preguntes freqüents (M07-6, M07b)."""

    name = models.CharField(_("nom"), max_length=100, unique=True)
    order = models.PositiveSmallIntegerField(_("ordre"), default=0)

    class Meta:
        verbose_name = _("tema de l'ajuda")
        verbose_name_plural = _("temes de l'ajuda")
        ordering = ["order", "name"]

    def __str__(self):
        return self.name


class FaqEntry(models.Model):
    """Pregunta freqüent (M07-6). Només es veu publicada; el text s'escapa en mostrar-lo."""

    topic = models.ForeignKey(
        FaqTopic, on_delete=models.PROTECT, related_name="entries", verbose_name=_("tema")
    )
    question = models.CharField(_("pregunta"), max_length=300)
    answer = models.TextField(_("resposta"))
    order = models.PositiveSmallIntegerField(_("ordre"), default=0)
    published = models.BooleanField(_("publicada"), default=False)

    class Meta:
        verbose_name = _("pregunta freqüent")
        verbose_name_plural = _("preguntes freqüents")
        ordering = ["topic__order", "topic__name", "order", "pk"]

    def __str__(self):
        return self.question


class Tutorial(models.Model):
    """Tutorial de l'ajuda (M07-6; RN-M07-10 i 11): els passos escrits en text pla, una foto
    opcional de la web (amb la regla RN-M07-05) i la pantalla on surt «Mira com es fa»
    (`screen_code`, el nom de la ruta: p. ex. `payments:charge`). El vídeo, un MP4 de la biblioteca
    servit pel nostre servidor (RN-M07-26, T-M07-10c), amb la mateixa regla que la foto."""

    title = models.CharField(_("títol"), max_length=200)
    slug = models.SlugField(_("adreça"), max_length=80, unique=True)
    steps = models.TextField(_("passos"), max_length=10000)
    image = models.ForeignKey(
        MediaAsset, on_delete=models.PROTECT, null=True, blank=True, related_name="+",
        verbose_name=_("foto"),
    )  # fmt: skip
    video = models.ForeignKey(
        MediaAsset, on_delete=models.PROTECT, null=True, blank=True, related_name="+",
        verbose_name=_("vídeo"),
    )  # fmt: skip
    screen_code = models.CharField(_("pantalla"), max_length=100, blank=True)
    order = models.PositiveSmallIntegerField(_("ordre"), default=0)
    published = models.BooleanField(_("publicat"), default=False)

    class Meta:
        verbose_name = _("tutorial")
        verbose_name_plural = _("tutorials")
        ordering = ["order", "title"]

    def __str__(self):
        return self.title

    def clean(self):
        if self.screen_code and not route_exists(self.screen_code):
            raise ValidationError({"screen_code": _("Aquesta pantalla no existeix.")})

    @property
    def step_list(self) -> list[str]:
        """Un pas per línia, sense les línies buides."""
        return [line.strip() for line in self.steps.splitlines() if line.strip()]


class FeaturedActivity(models.Model):
    """Activitat destacada a la web (RN-M07-21, T-M07-29; addenda de la 106). Només la referència
    a l'activitat del 02 (`activity_ref`), l'ordre i les dates de visibilitat: cap còpia de les
    seves dades. Es resol a cada petició amb `activities.public.get_activity`, de manera que una
    activitat retirada al 02 desapareix a la petició següent (CA-M07-30)."""

    activity_ref = models.PositiveIntegerField(_("activitat"), unique=True)
    order = models.PositiveSmallIntegerField(_("ordre"), default=0)
    visible_from = models.DateField(_("visible des del"), null=True, blank=True)
    visible_until = models.DateField(_("visible fins al"), null=True, blank=True)

    class Meta:
        verbose_name = _("activitat destacada")
        verbose_name_plural = _("activitats destacades")
        ordering = ["order", "pk"]

    def __str__(self):
        return str(self.activity_ref)


class NewsletterNoticeDismissal(models.Model):
    """L'avís del butlletí a l'àrea del soci, tancat per aquest compte (T-M07-34; decisió 108, C.6).
    És una dada del compte, no una galeta: es recorda a qualsevol dispositiu i no segueix ningú."""

    account = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+",
        verbose_name=_("compte"),
    )  # fmt: skip
    dismissed_at = models.DateTimeField(_("tancat el"), auto_now_add=True)

    class Meta:
        verbose_name = _("avís del butlletí tancat")
        verbose_name_plural = _("avisos del butlletí tancats")

    def __str__(self):
        return str(self.account_id)


class ClientObjection(models.Model):
    """Qui ha dit que no a la informació d'activitats (T-M07-36; art. 21.2 LSSI): la casella en
    donar les dades o una baixa. Només una empremta del correu (HMAC amb la clau de l'aplicació),
    perquè la baixa en substitueix el correu i, si no, un pagament posterior el tornaria a donar
    d'alta. No permet recuperar el correu."""

    email_hash = models.CharField(_("empremta del correu"), max_length=64, unique=True)
    at = models.DateTimeField(_("data"), auto_now_add=True)

    class Meta:
        verbose_name = _("oposició a la informació d'activitats")
        verbose_name_plural = _("oposicions a la informació d'activitats")

    def __str__(self):
        return self.email_hash[:8]


class Redirect(models.Model):
    """L'adreça anterior d'una pàgina publicada (RN-M07-18, T-M07-24): respon amb una 301 cap a
    l'adreça actual de la pàgina. La crea `pages.save_page` en canviar-ne el `slug`."""

    from_path = models.CharField(_("adreça anterior"), max_length=80, unique=True)
    page = models.ForeignKey(
        Page, on_delete=models.PROTECT, related_name="redirects", verbose_name=_("pàgina")
    )
    created_at = models.DateTimeField(_("creada"), auto_now_add=True)

    class Meta:
        verbose_name = _("redirecció")
        verbose_name_plural = _("redireccions")

    def __str__(self):
        return self.from_path
