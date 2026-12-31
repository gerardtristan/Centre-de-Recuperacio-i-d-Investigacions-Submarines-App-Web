"""Models del mòdul 02, Activitats (cursos i sortides). Primera peça: catàlegs, tipus, subtipus,
projectes i preus amb versions (T-M02-02; M02-6; RN-M02-01 i RN-M02-05; VC-20), i llocs amb el
seu preu estàndard (T-M02-37; addenda de llocs; RN-M02-38 i 39; VC-52). Activitats, sessions i
blocs del programa (T-M02-03a; M02-6). Nivells i titulacions (T-M02-23; addenda de la 058).

- Imports en cèntims (enters, ≥ 0: una activitat pot ser gratuïta, L-M02-06). Cap dada de salut,
  de targeta ni d'IBAN (CA-M02-25).
- Fitxes, tipus, projectes i llocs no s'esborren si tenen activitats (PROTECT): es desactiven. Els
  preus només canvien amb `apps.activities.catalogue`.
"""

import uuid

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Lower
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.core.models import AppendOnlyModel, Department, Person


class RequirementsMode(models.TextChoices):
    """Què passa quan algú no compleix els requisits d'una activitat (RN-M02-10)."""

    WARN = "warn", _("Avís")
    BLOCK = "block", _("Bloqueig")


class TrainingCatalogueEntry(models.Model):
    """Fitxa del catàleg de cursos o del d'especialitats: dos catàlegs separats (RN-M02-01)."""

    class Kind(models.TextChoices):
        COURSE = "course", _("Curs")
        SPECIALITY = "speciality", _("Especialitat")

    kind = models.CharField(_("catàleg"), max_length=10, choices=Kind.choices)
    name = models.CharField(_("nom"), max_length=120)
    # RN-M02-64 (P-1103): el nivell que dona el curs, triat de la llista editable de nivells. El
    # text lliure d'abans és `level_note`: es conserva com a nota.
    level = models.ForeignKey(
        "CertificationLevel", on_delete=models.PROTECT, null=True, blank=True,
        related_name="+", verbose_name=_("nivell"),
        help_text=_("El que dona aquest curs, de la llista de nivells."),
    )  # fmt: skip
    level_note = models.CharField(_("nota sobre el nivell"), max_length=60, blank=True)
    description = models.TextField(_("descripció"), blank=True)
    # Els requisits que l'activitat valida i copia en crear-se (RN-M02-27, 29 i 33; RN-M02-64):
    # edat mínima (`min_age`), titulació prèvia (`min_level`) i llicència vigent. El text lliure
    # d'abans és una nota, sense cap comprovació.
    min_level = models.ForeignKey(
        "CertificationLevel", on_delete=models.PROTECT, null=True, blank=True,
        related_name="+", verbose_name=_("titulació prèvia (nivell mínim)"),
        help_text=_("Compleix qui té aquest nivell o un de més alt."),
    )  # fmt: skip
    licence_required = models.BooleanField(_("cal llicència vigent"), default=False)
    # P-1384 (decisió 142; RN-M02-74): només el mira el quadrant. Buit: no es comprova res.
    instructor_level = models.ForeignKey(
        "CertificationLevel", on_delete=models.PROTECT, null=True, blank=True,
        related_name="+", verbose_name=_("titulació d'instructor que demana"),
        help_text=_("El quadrant només proposa qui té aquest nivell o un de més alt, verificat o "
                    "d'un curs del club. Buit: no es comprova."),
    )  # fmt: skip
    requirements = models.TextField(_("altres requisits (nota)"), blank=True)
    default_places = models.PositiveSmallIntegerField(_("places per defecte"))
    # Preu inicial de la fitxa. El preu vigent en una data surt de les versions
    # (`TrainingCataloguePrice`, `catalogue.price_on`): aquests camps no es toquen en canviar-lo.
    price_member_cents = models.PositiveIntegerField(_("preu de soci (cèntims)"))
    price_non_member_cents = models.PositiveIntegerField(_("preu de no soci (cèntims)"))
    # Preu d'una classe de reforç [A validar: junta, S-M02-08].
    reinforcement_price_cents = models.PositiveIntegerField(
        _("preu del reforç (cèntims)"), null=True, blank=True
    )
    open_to_non_members = models.BooleanField(_("oberta a no socis"), default=False)
    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("departament"),
    )
    active = models.BooleanField(_("activa"), default=True)
    # Edat mínima que copien les activitats noves (RN-M02-33). Buit: sense edat mínima.
    min_age = models.PositiveSmallIntegerField(_("edat mínima"), null=True, blank=True)
    # Addenda de la 104 (RN-M02-52): el nivell oficial que es tramita a la federació quan
    # l'alumne queda apte (la primera estrella) [A verificar: responsable de cursos i sortides].
    official_level = models.ForeignKey(
        "CertificationLevel", on_delete=models.PROTECT, null=True, blank=True,
        related_name="+", verbose_name=_("nivell oficial que es tramita"),
    )  # fmt: skip
    # Mode de requisits que copien les activitats noves (RN-M02-29). Buit: val l'ajust general.
    default_requirements_mode = models.CharField(
        _("mode de requisits per defecte"),
        max_length=5,
        choices=RequirementsMode.choices,
        blank=True,
        default="",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("fitxa del catàleg")
        verbose_name_plural = _("fitxes del catàleg")
        ordering = ["kind", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["kind", "name"], name="trainingcatalogueentry_name_unique_per_kind"
            ),
            models.CheckConstraint(
                condition=Q(kind__in=["course", "speciality"]),
                name="trainingcatalogueentry_kind_valid",
            ),
            models.CheckConstraint(
                condition=Q(default_places__gt=0), name="trainingcatalogueentry_places_positive"
            ),
            models.CheckConstraint(
                condition=Q(default_requirements_mode__in=["", "warn", "block"]),
                name="trainingcatalogueentry_default_mode_valid",
            ),
            models.CheckConstraint(
                condition=Q(min_age__isnull=True) | Q(min_age__gte=1, min_age__lte=99),
                name="trainingcatalogueentry_min_age_valid",
            ),
        ]

    def __str__(self):
        return self.name


class TrainingCataloguePrice(AppendOnlyModel):
    """Versió dels preus d'una fitxa amb data d'entrada en vigor (RN-M02-05, VC-20). Només s'hi
    afegeixen files: una correcció és una versió nova."""

    entry = models.ForeignKey(
        TrainingCatalogueEntry,
        on_delete=models.PROTECT,
        related_name="prices",
        verbose_name=_("fitxa"),
    )
    price_member_cents = models.PositiveIntegerField(_("preu de soci (cèntims)"))
    price_non_member_cents = models.PositiveIntegerField(_("preu de no soci (cèntims)"))
    reinforcement_price_cents = models.PositiveIntegerField(
        _("preu del reforç (cèntims)"), null=True, blank=True
    )
    # RN-M02-57 (104; resposta provisional a P-426): el preu ja inclou la primera llicència.
    includes_first_licence = models.BooleanField(_("inclou la primera llicència"), default=False)
    valid_from = models.DateField(_("vigent des del"))
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("canviat per"),
    )
    note = models.TextField(_("motiu"))
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("preu del catàleg")
        verbose_name_plural = _("preus del catàleg")
        indexes = [
            models.Index(fields=["entry", "valid_from"], name="cataloguepriceentry_from_idx")
        ]

    def __str__(self):
        return f"{self.entry} ({self.valid_from:%d/%m/%Y})"


class OutingType(models.Model):
    """Tipus d'activitat (ENC-142): les seves característiques diuen què demana. Conserva el nom de
    codi de quan només n'hi havia de sortides."""

    name = models.CharField(_("nom"), max_length=80, unique=True)
    # Característiques (RN-M02-70): què vol dir cadascuna ho decideix `traits.py` per a tothom.
    is_diving = models.BooleanField(_("és busseig"), default=True)
    has_enrolment = models.BooleanField(_("té inscripció"), default=True)
    has_price = models.BooleanField(_("té preu"), default=True)
    is_environmental = models.BooleanField(_("és de medi ambient"), default=False)
    on_web = models.BooleanField(_("surt a la web"), default=True)
    default_department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("departament per defecte"),
    )
    active = models.BooleanField(_("actiu"), default=True)
    # Mode de requisits que copien les activitats noves (RN-M02-29). Buit: val l'ajust general.
    default_requirements_mode = models.CharField(
        _("mode de requisits per defecte"),
        max_length=5,
        choices=RequirementsMode.choices,
        blank=True,
        default="",
    )

    class Meta:
        verbose_name = _("tipus d'activitat")
        verbose_name_plural = _("tipus d'activitat")
        ordering = ["name"]
        constraints = [
            models.CheckConstraint(
                condition=Q(default_requirements_mode__in=["", "warn", "block"]),
                name="outingtype_default_mode_valid",
            ),
        ]

    def __str__(self):
        return self.name


class EnvironmentalSubtype(models.Model):
    """Subtipus d'una sortida de medi ambient (ampliable pel responsable)."""

    name = models.CharField(_("nom"), max_length=80, unique=True)
    active = models.BooleanField(_("actiu"), default=True)

    class Meta:
        verbose_name = _("subtipus de medi ambient")
        verbose_name_plural = _("subtipus de medi ambient")
        ordering = ["name"]

    def __str__(self):
        return self.name


class EnvironmentalProject(models.Model):
    """Projecte de medi ambient: acumula els resultats de les seves sortides (T-M02-20)."""

    class Status(models.TextChoices):
        ACTIVE = "active", _("Actiu")
        FINISHED = "finished", _("Acabat")

    name = models.CharField(_("nom"), max_length=120, unique=True)
    objective = models.TextField(_("objectiu"))
    status = models.CharField(
        _("estat"), max_length=10, choices=Status.choices, default=Status.ACTIVE
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("departament"),
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("projecte de medi ambient")
        verbose_name_plural = _("projectes de medi ambient")
        ordering = ["name"]
        constraints = [
            models.CheckConstraint(
                condition=Q(status__in=["active", "finished"]),
                name="environmentalproject_status_valid",
            ),
        ]

    def __str__(self):
        return self.name


class Place(models.Model):
    """Lloc d'una activitat: un lloc de sortida, una piscina o l'aula del club (addenda de llocs,
    RN-M02-38). És una dada: es crea, s'edita i es desactiva des de l'app; no s'esborra si té
    activitats, sessions o blocs (PROTECT)."""

    name = models.CharField(_("nom"), max_length=120)
    active = models.BooleanField(_("actiu"), default=True)
    notes = models.TextField(
        _("notes internes"),
        max_length=1000,
        blank=True,
        help_text=_("Sense dades personals ni de salut."),
    )
    # RN-M02-63 (P-1102, decisió 126): la ubicació és opcional, tots dos o cap dels dos.
    latitude = models.DecimalField(
        _("latitud"),
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[MinValueValidator(-90), MaxValueValidator(90)],
    )
    longitude = models.DecimalField(
        _("longitud"),
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("creat per"),
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("lloc")
        verbose_name_plural = _("llocs")
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(Lower("name"), name="place_name_unique_ci"),
            models.CheckConstraint(
                condition=Q(latitude__isnull=True, longitude__isnull=True)
                | Q(latitude__isnull=False, longitude__isnull=False),
                name="place_location_both_or_none",
            ),
            models.CheckConstraint(
                condition=Q(latitude__isnull=True) | (Q(latitude__gte=-90) & Q(latitude__lte=90)),
                name="place_latitude_range",
            ),
            models.CheckConstraint(
                condition=Q(longitude__isnull=True)
                | (Q(longitude__gte=-180) & Q(longitude__lte=180)),
                name="place_longitude_range",
            ),
        ]

    def __str__(self):
        return self.name

    @property
    def map_url(self) -> str:
        """RN-M02-63: l'enllaç «Obre al mapa», o buit si el lloc no té ubicació. Una pàgina de
        mapes pública: mai un mapa incrustat ni cap script de tercers (035, 046). El servei és
        l'ajust VC-76 (P-1119 B), que ja té els dos marcadors comprovats."""
        from apps.core import business_settings

        from . import catalogue

        if self.latitude is None or self.longitude is None:
            return ""
        url = business_settings.get(catalogue.MAP_SERVICE_KEY)
        for marker, value in zip(
            catalogue.MAP_MARKERS, (self.latitude, self.longitude), strict=True
        ):
            url = url.replace(marker, format(value, "f"))
        return url


class PlacePrice(AppendOnlyModel):
    """Preu estàndard de la sortida en un lloc, amb data d'entrada en vigor (RN-M02-39). Només
    s'hi afegeixen files, com `TrainingCataloguePrice`. Un lloc sense cap fila no té preu."""

    place = models.ForeignKey(
        Place, on_delete=models.PROTECT, related_name="prices", verbose_name=_("lloc")
    )
    price_member_cents = models.PositiveIntegerField(_("preu de soci (cèntims)"))
    price_non_member_cents = models.PositiveIntegerField(_("preu de no soci (cèntims)"))
    valid_from = models.DateField(_("vigent des del"))
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("canviat per"),
    )
    changed_at = models.DateTimeField(auto_now_add=True)
    note = models.TextField(_("motiu"))

    class Meta:
        verbose_name = _("preu estàndard del lloc")
        verbose_name_plural = _("preus estàndard dels llocs")
        indexes = [models.Index(fields=["place", "valid_from"], name="placeprice_from_idx")]

    def __str__(self):
        return f"{self.place} ({self.valid_from:%d/%m/%Y})"


class SpecialitiesRule(models.TextChoices):
    """Si calen totes les especialitats exigides o n'hi ha prou amb una (RN-M02-28)."""

    ALL = "all", _("Totes")
    ANY = "any", _("Alguna")


class Activity(models.Model):
    """Una activitat: un curs (d'una fitxa del catàleg) o una altra (d'un tipus). L'estat només
    canviarà amb els serveis d'estats (RN-M02-02, T-M02-03b)."""

    class Kind(models.TextChoices):
        COURSE = "course", _("Curs")
        ACTIVITY = "activity", _("Activitat")

        @classmethod
        def read(cls, value) -> str:
            """La classe que diu un enllaç o un filtre desat; buit si no és cap. `outing` és com es
            deia `activity` abans de l'ENC-142: continua valent."""
            value = "activity" if value == "outing" else value
            return value if value in cls.values else ""

    class Status(models.TextChoices):
        DRAFT = "draft", _("Esborrany")
        OPEN = "open", _("Oberta")
        REGISTRATION_CLOSED = "registration_closed", _("Tancada a inscripcions")
        IN_PROGRESS = "in_progress", _("En curs")
        DONE = "done", _("Finalitzada")
        CLOSED = "closed", _("Tancada econòmicament")
        CANCELLED = "cancelled", _("Cancel·lada")

    kind = models.CharField(_("classe"), max_length=10, choices=Kind.choices)
    title = models.CharField(_("títol"), max_length=140)
    # Objectiu (sortides) o descripció (cursos).
    description = models.TextField(_("descripció"), blank=True)
    catalogue_entry = models.ForeignKey(
        TrainingCatalogueEntry,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="activities",
        verbose_name=_("fitxa del catàleg"),
    )
    outing_type = models.ForeignKey(
        OutingType,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="activities",
        verbose_name=_("tipus d'activitat"),
    )
    # Només si el tipus és de medi ambient (`catalogue.check_outing_classification`, CA-M02-03).
    subtype = models.ForeignKey(
        EnvironmentalSubtype,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="activities",
        verbose_name=_("subtipus"),
    )
    project = models.ForeignKey(
        EnvironmentalProject,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="activities",
        verbose_name=_("projecte"),
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("departament"),
    )
    # Del mateix departament (validació de servei, T-M02-06), com `core.Charge.cost_centre`.
    cost_centre = models.ForeignKey(
        "treasury.CostCentre",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("centre de cost"),
    )
    status = models.CharField(
        _("estat"), max_length=20, choices=Status.choices, default=Status.DRAFT
    )
    starts_on = models.DateField(_("data d'inici"))
    ends_on = models.DateField(_("data de final"))
    # Obligatori a les de busseig fora de l'esborrany (addenda de llocs; RN-M02-44: una còpia amb un
    # lloc desactivat el deixa buit); opcional als cursos, que el tenen a cada sessió.
    place = models.ForeignKey(
        Place,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="activities",
        verbose_name=_("lloc"),
    )
    # El lloc d'una activitat que no és de busseig (RN-M02-70): text lliure, en comptes de `place`.
    place_text = models.CharField(_("lloc (text lliure)"), max_length=140, blank=True)
    # El punt concret de trobada (un moll, una hora): text lliure.
    meeting_point = models.CharField(_("punt de trobada"), max_length=140, blank=True)
    max_places = models.PositiveSmallIntegerField(_("places"))
    registration_closes_at = models.DateTimeField(_("data límit d'inscripció"))
    payment_window_hours = models.PositiveSmallIntegerField(_("termini de pagament (hores)"))
    # Còpia del preu vigent del catàleg el dia que es crea (RN-M02-05); a les sortides, el que
    # escriu el responsable. Canviar el catàleg no els toca mai.
    price_member_cents = models.PositiveIntegerField(_("preu de soci (cèntims)"))
    price_non_member_cents = models.PositiveIntegerField(_("preu de no soci (cèntims)"))
    # Còpia del preu estàndard en crear-la: del lloc (sortides) o del catàleg (cursos); buida si no
    # n'hi havia (RN-M02-40). La nota és obligatòria si un preu en difereix (RN-M02-41, servei).
    standard_price_member_cents = models.PositiveIntegerField(
        _("preu estàndard de soci (cèntims)"), null=True, blank=True
    )
    standard_price_non_member_cents = models.PositiveIntegerField(
        _("preu estàndard de no soci (cèntims)"), null=True, blank=True
    )
    price_override_note = models.TextField(_("motiu del preu diferent de l'estàndard"), blank=True)
    # Còpia de la versió del catàleg en crear-la (RN-M02-57); un canvi posterior no la toca.
    includes_first_licence = models.BooleanField(_("inclou la primera llicència"), default=False)
    open_to_non_members = models.BooleanField(_("oberta a no socis"), default=False)
    required_level = models.CharField(_("titulació mínima"), max_length=60, blank=True)
    # Requisits de l'addenda de la 058 (RN-M02-27 i 28): `required_level` queda com a text
    # informatiu; el que es comprova és `min_level` i les especialitats.
    min_level = models.ForeignKey(
        "CertificationLevel",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="activities",
        verbose_name=_("nivell mínim"),
    )
    required_specialities = models.ManyToManyField(
        TrainingCatalogueEntry,
        blank=True,
        limit_choices_to={"kind": "speciality"},
        related_name="required_by",
        verbose_name=_("especialitats exigides"),
    )
    specialities_rule = models.CharField(
        _("especialitats"), max_length=3, choices=SpecialitiesRule.choices, default="all"
    )
    # RN-M02-33: anys complerts el dia d'inici. Buit: sense edat mínima.
    min_age = models.PositiveSmallIntegerField(_("edat mínima"), null=True, blank=True)
    licence_required = models.BooleanField(_("cal llicència vigent"), default=False)
    requirements_mode = models.CharField(
        _("si no es compleixen els requisits"),
        max_length=5,
        choices=RequirementsMode.choices,
        default=RequirementsMode.WARN,
    )
    responsible = models.ForeignKey(
        Person,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("persona responsable"),
    )
    # Només un enllaç a la previsió marítima, mai un giny ni un script (RN-M02-24).
    forecast_url = models.URLField(_("enllaç a la previsió marítima"), blank=True)
    duplicated_from = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="copies",
        verbose_name=_("duplicada de"),
    )
    cancellation_reason = models.TextField(_("motiu de la cancel·lació"), blank=True)
    published_at = models.DateTimeField(_("publicada el"), null=True, blank=True)
    done_at = models.DateTimeField(_("finalitzada el"), null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("activitat")
        verbose_name_plural = _("activitats")
        ordering = ["starts_on", "pk"]
        indexes = [
            models.Index(fields=["status", "starts_on"], name="activity_status_start_idx"),
            models.Index(fields=["kind", "starts_on"], name="activity_kind_start_idx"),
            models.Index(fields=["project"], name="activity_project_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(kind__in=["course", "activity"]), name="activity_kind_valid"
            ),
            models.CheckConstraint(
                condition=Q(
                    status__in=[
                        "draft",
                        "open",
                        "registration_closed",
                        "in_progress",
                        "done",
                        "closed",
                        "cancelled",
                    ]
                ),
                name="activity_status_valid",
            ),
            models.CheckConstraint(
                condition=Q(requirements_mode__in=["warn", "block"]),
                name="activity_requirements_mode_valid",
            ),
            models.CheckConstraint(
                condition=Q(specialities_rule__in=["all", "any"]),
                name="activity_specialities_rule_valid",
            ),
            models.CheckConstraint(
                condition=Q(min_age__isnull=True) | Q(min_age__gte=1, min_age__lte=99),
                name="activity_min_age_valid",
            ),
            models.CheckConstraint(
                condition=~Q(kind="course") | Q(catalogue_entry__isnull=False),
                name="activity_course_has_catalogue_entry",
            ),
            models.CheckConstraint(
                condition=~Q(kind="activity") | Q(outing_type__isnull=False),
                name="activity_outing_has_type",
            ),
            models.CheckConstraint(
                condition=Q(ends_on__gte=F("starts_on")), name="activity_ends_after_it_starts"
            ),
            # 0, només si el tipus no té inscripció (`traits.check`).
            models.CheckConstraint(condition=Q(max_places__gte=0), name="activity_places_positive"),
            models.CheckConstraint(
                condition=~Q(status="cancelled") | ~Q(cancellation_reason=""),
                name="activity_cancelled_has_reason",
            ),
            models.CheckConstraint(
                condition=~Q(kind="activity")
                | Q(place__isnull=False)
                | ~Q(place_text="")
                | Q(status="draft"),
                name="activity_outing_has_place",
            ),
        ]

    def __str__(self):
        return self.title

    @property
    def place_name(self) -> str:
        """El lloc del catàleg o el de text lliure (RN-M02-70); buit si no en té."""
        return self.place.name if self.place_id else self.place_text


class Session(models.Model):
    """Sessió d'un curs: teoria, piscina o mar, amb els instructors que hi fan classe. «Les seves
    sessions» d'un instructor (RN-43 de la 00) són aquelles on surt a `instructors`."""

    class Kind(models.TextChoices):
        THEORY = "theory", _("Teoria")
        POOL = "pool", _("Piscina")
        SEA = "sea", _("Mar")

    activity = models.ForeignKey(
        Activity, on_delete=models.PROTECT, related_name="sessions", verbose_name=_("activitat")
    )
    kind = models.CharField(_("classe"), max_length=10, choices=Kind.choices)
    starts_at = models.DateTimeField(_("comença"))
    ends_at = models.DateTimeField(_("acaba"))
    place = models.ForeignKey(
        Place, on_delete=models.PROTECT, related_name="sessions", verbose_name=_("lloc")
    )
    instructors = models.ManyToManyField(
        Person, blank=True, related_name="taught_sessions", verbose_name=_("instructors")
    )
    # P-1383 (decisió 142; RN-M02-74): els que calen; el quadrant en busca els que falten.
    instructors_needed = models.PositiveSmallIntegerField(_("instructors que calen"), default=1)
    is_practice = models.BooleanField(_("és una pràctica"), default=False)
    # Si no és buit, és una classe de reforç només d'aquell alumne (T-M02-18; RN-M02-14): no
    # forma part de l'horari del grup ni es copia en duplicar.
    reinforcement_for = models.ForeignKey(
        "activities.Enrolment",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="reinforcement_sessions",
        verbose_name=_("reforç de"),
    )
    # De quina proposta de reforç és (P-1253): buit, a les del grup i a les de reforç d'abans.
    reinforcement_request = models.ForeignKey(
        "activities.ReinforcementRequest",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="sessions",
        verbose_name=_("proposta de reforç"),
    )
    cancelled = models.BooleanField(_("cancel·lada"), default=False)
    cancellation_reason = models.TextField(_("motiu de la cancel·lació"), blank=True)

    class Meta:
        verbose_name = _("sessió")
        verbose_name_plural = _("sessions")
        ordering = ["starts_at", "pk"]
        indexes = [
            models.Index(fields=["activity", "starts_at"], name="session_activity_start_idx")
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(kind__in=["theory", "pool", "sea"]), name="session_kind_valid"
            ),
            models.CheckConstraint(
                condition=Q(ends_at__gt=F("starts_at")), name="session_ends_after_it_starts"
            ),
            models.CheckConstraint(
                condition=Q(instructors_needed__gte=1), name="session_needs_an_instructor"
            ),
            models.CheckConstraint(
                condition=Q(cancelled=False) | ~Q(cancellation_reason=""),
                name="session_cancelled_has_reason",
            ),
        ]

    def __str__(self):
        # Hora local del club: `starts_at` es desa en UTC (T-M02-56).
        return f"{self.activity} ({timezone.localtime(self.starts_at):%d/%m/%Y %H:%M})"


class ProgrammeBlock(models.Model):
    """Bloc del programa del dia d'una sortida (trobada, briefing, immersió, dinar, tornada)."""

    activity = models.ForeignKey(
        Activity,
        on_delete=models.PROTECT,
        related_name="programme_blocks",
        verbose_name=_("activitat"),
    )
    order = models.PositiveSmallIntegerField(_("ordre"))
    starts_at = models.TimeField(_("hora d'inici"))
    ends_at = models.TimeField(_("hora de final"), null=True, blank=True)
    label = models.CharField(_("què s'hi fa"), max_length=80)
    # Buit: el de l'activitat (`shown_place`).
    place = models.ForeignKey(
        Place,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="programme_blocks",
        verbose_name=_("lloc"),
    )
    # Rol o funció («cap d'immersió»), mai un nom ni dades de contacte.
    responsible_label = models.CharField(
        _("qui se n'encarrega (funció)"), max_length=80, blank=True
    )

    class Meta:
        verbose_name = _("bloc del programa")
        verbose_name_plural = _("blocs del programa")
        ordering = ["order"]
        constraints = [
            models.UniqueConstraint(
                fields=["activity", "order"], name="programmeblock_order_unique_per_activity"
            ),
        ]

    def __str__(self):
        return f"{self.starts_at:%H:%M} {self.label}"

    @property
    def shown_place(self):
        """El lloc que es mostra: el del bloc o, si no en té, el de l'activitat (CA-M02-47)."""
        return self.place or self.activity.place


class CertificationAgency(models.Model):
    """Agència o federació que emet titulacions (addenda de la 104; VC-55). És una dada: la
    mantenen els rols amb AC6. Amb titulacions no s'esborra (PROTECT): es desactiva."""

    name = models.CharField(_("nom"), max_length=60, unique=True)
    active = models.BooleanField(_("activa"), default=True)

    class Meta:
        verbose_name = _("agència de titulació")
        verbose_name_plural = _("agències de titulació")
        ordering = ["name"]

    def __str__(self):
        return self.name


class CertificationLevel(models.Model):
    """Nivell de titulació de busseig, amb un ordre: un `rank` més alt és un nivell més alt
    (addenda de la 058; RN-M02-27). La llista la manté el responsable de cursos i sortides; no
    porta dades inicials [A verificar: FECDAS, S-M02-11]."""

    name = models.CharField(_("nom"), max_length=60, unique=True)
    rank = models.PositiveSmallIntegerField(_("ordre"), unique=True)
    agency = models.ForeignKey(
        CertificationAgency, on_delete=models.PROTECT, null=True, blank=True,
        related_name="levels", verbose_name=_("agència o federació"),
    )  # fmt: skip
    active = models.BooleanField(_("actiu"), default=True)

    class Meta:
        verbose_name = _("nivell de titulació")
        verbose_name_plural = _("nivells de titulació")
        ordering = ["rank"]

    def __str__(self):
        return self.name


class DiverCertification(models.Model):
    """Titulació de busseig d'una persona: un nivell o una especialitat (T-M02-23; M02-6 i
    addenda de la 058; RN-M02-10, RN-M02-30 i RN-M02-32). És una dada personal: només la veu qui
    té permís i surt a l'exportació RGPD de la persona. La foto del carnet d'una altra agència és
    `CertificationCardPhoto` (addenda de la 104).

    - `source`: `club_course` (un curs del club), `declared` (ho diu la persona) o `imported`.
    - Verificada: `verified_by` i `verified_at` informats. En mode de bloqueig només compten les
      verificades i les del club (RN-M02-30).
    - Rebutjada (P-1117 C, decisió 131): una declarada que la secretaria no accepta. La persona la
      veu amb el motiu i no compta mai per a cap requisit (`certifications.of` no la torna)."""

    class Source(models.TextChoices):
        CLUB_COURSE = "club_course", _("Curs del club")
        DECLARED = "declared", _("Declarada")
        IMPORTED = "imported", _("Importada")
        # Addenda de la 104: creada en tancar una tramitació a la federació.
        FEDERATION = "federation", _("Tramitada a la federació")

    person = models.ForeignKey(
        Person,
        on_delete=models.PROTECT,
        related_name="diver_certifications",
        verbose_name=_("persona"),
    )
    level = models.ForeignKey(
        CertificationLevel,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="certifications",
        verbose_name=_("nivell"),
    )
    speciality = models.ForeignKey(
        TrainingCatalogueEntry,
        on_delete=models.PROTECT,
        limit_choices_to={"kind": "speciality"},
        null=True,
        blank=True,
        related_name="certifications",
        verbose_name=_("especialitat"),
    )
    agency = models.ForeignKey(
        CertificationAgency, on_delete=models.PROTECT, null=True, blank=True,
        related_name="certifications", verbose_name=_("agència o federació"),
    )  # fmt: skip
    issuer = models.CharField(_("qui l'ha emesa"), max_length=120, blank=True)
    number = models.CharField(_("número de la titulació"), max_length=40, blank=True)
    certificate_number = models.CharField(_("número del certificat"), max_length=40, blank=True)
    issued_on = models.DateField(_("data"), null=True, blank=True)
    source = models.CharField(_("origen"), max_length=12, choices=Source.choices)
    instructor = models.ForeignKey(
        Person,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("instructor"),
    )
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("verificada per"),
    )
    verified_at = models.DateTimeField(_("verificada el"), null=True, blank=True)
    # RN-M02-31: la titulació del club queda lligada al resultat del curs que la dona.
    course_outcome = models.ForeignKey(
        "CourseOutcome", on_delete=models.PROTECT, null=True, blank=True, related_name="+",
        verbose_name=_("resultat del curs"),
    )  # fmt: skip
    # T-M02-31 (decisió 115): el lot de la importació de Cluber que l'ha creada, per desfer-lo.
    import_batch = models.ForeignKey(
        "core.ImportBatch", on_delete=models.PROTECT, null=True, blank=True, related_name="+",
        verbose_name=_("lot d'importació"),
    )  # fmt: skip
    # RN-M02-66 (P-1117 C). El motiu és text lliure, sense dades de salut (RN-M02-17).
    rejected_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="+", verbose_name=_("rebutjada per"),
    )  # fmt: skip
    rejected_at = models.DateTimeField(_("rebutjada el"), null=True, blank=True)
    rejection_reason = models.TextField(_("motiu del rebuig"), blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("titulació")
        verbose_name_plural = _("titulacions")
        ordering = ["person_id", "pk"]
        indexes = [models.Index(fields=["person"], name="divercert_person_idx")]
        constraints = [
            models.CheckConstraint(
                condition=Q(level__isnull=False) | Q(speciality__isnull=False),
                name="divercert_level_or_speciality",
            ),
            models.CheckConstraint(
                condition=Q(source__in=["club_course", "declared", "imported", "federation"]),
                name="divercert_source_valid",
            ),
            models.CheckConstraint(
                condition=Q(verified_by__isnull=True, verified_at__isnull=True)
                | Q(verified_by__isnull=False, verified_at__isnull=False),
                name="divercert_verified_by_and_at_together",
            ),
            models.CheckConstraint(
                condition=Q(rejected_by__isnull=True, rejected_at__isnull=True, rejection_reason="")
                | (
                    Q(rejected_by__isnull=False, rejected_at__isnull=False, verified_by=None)
                    & ~Q(rejection_reason="")
                ),
                name="divercert_rejected_with_reason",
            ),
        ]

    def __str__(self):
        return str(self.level or self.speciality)

    @property
    def is_verified(self) -> bool:
        return self.verified_by_id is not None

    @property
    def is_rejected(self) -> bool:
        return self.rejected_by_id is not None

    @property
    def is_undecided(self) -> bool:
        """Declarada, i la secretaria encara no l'ha verificat ni rebutjat (RN-M02-66)."""
        declared = self.source == self.Source.DECLARED
        return declared and not self.is_verified and not self.is_rejected


class EnvironmentalResult(models.Model):
    """Resultats d'una sortida de medi ambient (T-M02-20; M02-6; P-M02-G; S-M02-14): residus,
    espècies observades i observacions. Un per sortida. No es publica enlloc des del 02
    (RN-M02-23). Les fotos són a `EnvironmentalPhoto`."""

    activity = models.OneToOneField(
        Activity,
        on_delete=models.PROTECT,
        related_name="environmental_result",
        verbose_name=_("sortida"),
    )
    # Els quilos s'escriuen amb decimals i es desen en grams (enter).
    waste_grams = models.PositiveIntegerField(_("residus recollits (grams)"), null=True, blank=True)
    # Una espècie per línia.
    species = models.TextField(_("espècies observades"), blank=True)
    # Sense dades de salut (RN-M02-17).
    observations = models.TextField(_("observacions"), blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("registrat per"),
    )
    recorded_at = models.DateTimeField(_("registrat el"))

    class Meta:
        verbose_name = _("resultats ambientals")
        verbose_name_plural = _("resultats ambientals")

    def __str__(self):
        return str(self.activity)


class EnvironmentalPhoto(models.Model):
    """Foto d'una sortida de medi ambient (T-M02-20; M02-6; CA-M02-22; P-41, oberta). Xifrada a
    l'aplicació (`core.files`, tipus `environment_photo`), mai amb adreça pública: només la
    desxifra la vista de fitxers amb AC14 i registre. El 02 no la publica (RN-M02-23); el 07 sí,
    pel servei públic, si és publicable i té el permís per a la web (P-845). Es retira amb motiu
    i no s'esborra."""

    class Status(models.TextChoices):
        ACTIVE = "active", _("Activa")
        RETIRED = "retired", _("Retirada")

    result = models.ForeignKey(
        EnvironmentalResult, on_delete=models.PROTECT, related_name="photos",
        verbose_name=_("resultats"),
    )  # fmt: skip
    file = models.OneToOneField(
        "core.PrivateFile", on_delete=models.PROTECT, related_name="+", verbose_name=_("fitxer")
    )
    content_type = models.CharField(_("tipus de contingut"), max_length=100)
    author = models.CharField(_("autor"), max_length=120)
    # P-849 (decisió 111, provisional): l'autor, si és una persona de la plataforma. En esborrar-ne
    # les dades, el crèdit passa a `website.unknown_author` i el lligam es treu (`privacy`).
    author_person = models.ForeignKey(
        "core.Person", on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
        verbose_name=_("autor (persona de la plataforma)"),
    )  # fmt: skip
    usage_permission = models.BooleanField(_("permís d'ús de l'autor"), default=False)
    # P-845 (decisió 111, provisional): quan l'autor ha donat el permís amb el text nou (la web del
    # club, amb el seu nom de crèdit). Una foto pujada amb el text antic no en té i no es publica.
    web_permission_at = models.DateTimeField(_("permís per a la web"), null=True, blank=True)
    shows_people = models.BooleanField(_("s'hi veuen persones"), default=False)
    people_consent = models.BooleanField(_("consentiment de les persones"), default=False)
    # ENC-024 (P-1050 B, decisió 128): amb menors, la casella no compta; només es publica si diu
    # quines persones hi surten i totes tenen el consentiment d'imatges registrat. Buit: es va pujar
    # abans de demanar-ho; si s'hi veuen persones, no es publica (`activities/0038`).
    shows_minors = models.BooleanField(_("hi surten menors d'edat"), default=False, null=True)
    people = models.ManyToManyField(
        "core.Person", blank=True, related_name="+", verbose_name=_("persones que hi surten")
    )
    # CA-M02-22: només es pot marcar amb autor, permís i, si hi surten persones, consentiment. Ni
    # així no es publica des del 02 (RN-M02-23).
    publishable = models.BooleanField(_("publicable"), default=False)
    status = models.CharField(
        _("estat"), max_length=10, choices=Status.choices, default=Status.ACTIVE
    )
    retired_reason = models.CharField(_("motiu de la retirada"), max_length=300, blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
        verbose_name=_("pujada per"),
    )  # fmt: skip
    uploaded_at = models.DateTimeField(_("pujada"), auto_now_add=True)

    class Meta:
        verbose_name = _("foto d'una sortida de medi ambient")
        verbose_name_plural = _("fotos de les sortides de medi ambient")
        ordering = ["uploaded_at", "pk"]

    def __str__(self):
        return f"{self.result} · {self.author}"


class ResearchDocument(models.Model):
    """Document de recerca d'un departament (P-545, decisió 115; RN-M02-60). Xifrat a l'aplicació
    (`core.files`, tipus `research_document`), mai amb adreça pública: només l'obre AC14 per la
    vista de fitxers privats, amb registre. No es publica i a la consulta no hi surt cap persona."""

    title = models.CharField(_("títol"), max_length=200)
    department = models.ForeignKey(
        "core.Department", on_delete=models.PROTECT, related_name="+",
        verbose_name=_("departament"),
    )  # fmt: skip
    file = models.OneToOneField(
        "core.PrivateFile", on_delete=models.PROTECT, related_name="+", verbose_name=_("fitxer")
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
        verbose_name=_("pujat per"),
    )  # fmt: skip
    uploaded_at = models.DateTimeField(_("pujat"), auto_now_add=True)
    # R18-15 (P-1111, RN-M02-68): l'adjunt privat d'una sortida de medi ambient és un document de
    # recerca lligat a la sortida. Buit, és un document del departament (P-545).
    activity = models.ForeignKey(
        Activity, on_delete=models.PROTECT, null=True, blank=True,
        related_name="research_documents", verbose_name=_("sortida"),
    )  # fmt: skip
    # ENC-180 (P-1332 B): el projecte d'un document del departament, opcional. El d'un adjunt és el
    # de la seva sortida.
    project = models.ForeignKey(
        EnvironmentalProject, on_delete=models.PROTECT, null=True, blank=True,
        related_name="research_documents", verbose_name=_("projecte"),
    )  # fmt: skip
    # ENC-078 (P-1133 C): un adjunt retirat no surt a la llista ni es pot obrir; el fitxer es
    # conserva i qui l'ha retirat i per què és al registre d'activitat.
    withdrawn_at = models.DateTimeField(_("retirat el"), null=True, blank=True)

    class Meta:
        verbose_name = _("document de recerca")
        verbose_name_plural = _("documents de recerca")
        ordering = ["-uploaded_at", "-pk"]

    def __str__(self):
        return self.title


class ActivityComment(models.Model):
    """Comentari al fil «Comentaris i fitxers» d'una activitat de medi ambient (ENC-146;
    RN-M02-68). Intern: no surt a la web ni a cap consulta. Retirat, la fila i els fitxers es
    conserven, però ningú no el veu ni els obre."""

    activity = models.ForeignKey(
        Activity, on_delete=models.PROTECT, related_name="comments", verbose_name=_("activitat")
    )
    text = models.TextField(_("text"))
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
        verbose_name=_("autor"),
    )  # fmt: skip
    created_at = models.DateTimeField(_("publicat"), auto_now_add=True)
    # La clau del formulari: un doble clic o un reenviament no en crea dos.
    submission = models.UUIDField(
        _("clau d'enviament"), default=uuid.uuid4, unique=True, editable=False
    )
    withdrawn_at = models.DateTimeField(_("retirat el"), null=True, blank=True)
    withdrawn_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="+", verbose_name=_("retirat per"),
    )  # fmt: skip
    withdrawn_reason = models.CharField(_("motiu de la retirada"), max_length=300, blank=True)

    class Meta:
        verbose_name = _("comentari d'una activitat")
        verbose_name_plural = _("comentaris d'una activitat")
        ordering = ["created_at", "pk"]
        constraints = [
            models.CheckConstraint(condition=~Q(text=""), name="activity_comment_has_text"),
            models.CheckConstraint(
                condition=Q(withdrawn_at=None, withdrawn_by=None, withdrawn_reason="")
                | (Q(withdrawn_at__isnull=False, withdrawn_by__isnull=False)
                   & ~Q(withdrawn_reason="")),
                name="activity_comment_withdrawn_has_reason",
            ),
        ]  # fmt: skip

    def __str__(self):
        return _("Comentari %(number)s") % {"number": self.pk}


class InstructorAvailability(models.Model):
    """Quan pot, o no pot, un instructor (ENC-171; RN-M02-73). Un dia o uns quants seguits o, amb
    `weekly`, el mateix dia de cada setmana; sense hores, tot el dia. **No té cap camp de text, i no
    n'ha de tenir:** el motiu no es demana mai, perquè podria ser una dada de salut."""

    person = models.ForeignKey(
        Person, on_delete=models.CASCADE, related_name="+", verbose_name=_("instructor")
    )
    can = models.BooleanField(_("pot"))
    starts_on = models.DateField(_("des del dia"))
    ends_on = models.DateField(_("fins al dia"), null=True, blank=True)
    weekly = models.BooleanField(_("cada setmana"), default=False)
    starts_at = models.TimeField(_("des de les"), null=True, blank=True)
    ends_at = models.TimeField(_("fins a les"), null=True, blank=True)

    class Meta:
        verbose_name = _("disponibilitat d'un instructor")
        verbose_name_plural = _("disponibilitat dels instructors")
        constraints = [
            models.CheckConstraint(
                condition=Q(weekly=True, ends_on=None) | Q(ends_on__gte=models.F("starts_on")),
                name="availability_ends_after_start",
            ),
            models.CheckConstraint(
                condition=Q(starts_at=None, ends_at=None)
                | Q(starts_at__isnull=False, ends_at__gt=models.F("starts_at")),
                name="availability_both_hours_or_none",
            ),
        ]

    def __str__(self):
        return _("Disponibilitat d'un instructor")


class SavedActivity(models.Model):
    """Una activitat que algú s'ha guardat (ENC-167; RN-M02-72). Només la veu qui l'ha guardada: cap
    pantalla, recompte, exportació d'altri ni registre no diu qui ho ha fet."""

    person = models.ForeignKey(
        Person, on_delete=models.CASCADE, related_name="+", verbose_name=_("persona")
    )
    activity = models.ForeignKey(
        Activity, on_delete=models.CASCADE, related_name="+", verbose_name=_("activitat")
    )
    saved_at = models.DateTimeField(_("guardada el"), auto_now_add=True)

    class Meta:
        verbose_name = _("activitat guardada")
        verbose_name_plural = _("activitats guardades")
        constraints = [
            models.UniqueConstraint(fields=["person", "activity"], name="saved_activity_once")
        ]

    def __str__(self):
        return _("Activitat guardada")


class ActivityCommentFile(models.Model):
    """Fitxer d'un comentari (`core.files`, tipus `activity_file`), xifrat."""

    comment = models.ForeignKey(
        ActivityComment, on_delete=models.PROTECT, related_name="files",
        verbose_name=_("comentari"),
    )  # fmt: skip
    file = models.OneToOneField(
        "core.PrivateFile", on_delete=models.PROTECT, related_name="+", verbose_name=_("fitxer")
    )
    # El nom que tenia, només per ensenyar-lo al fil: el de la descàrrega el posa el codi.
    name = models.CharField(_("nom"), max_length=255)

    class Meta:
        verbose_name = _("fitxer d'un comentari")
        verbose_name_plural = _("fitxers d'un comentari")
        ordering = ["pk"]

    def __str__(self):
        return self.name


class CustomField(models.Model):
    """Dada pròpia (ENC-164; RN-M02-71): un camp que el club afegeix als resultats de medi ambient o
    a la fitxa de les activitats. Interna: no surt mai a la web. No s'esborra: es desactiva, i els
    valors es continuen veient. Els serveis són a `custom_fields.py`."""

    class Kind(models.TextChoices):
        NUMBER = "number", _("Nombre")
        EUROS = "euros", _("Import en euros")
        TEXT = "text", _("Text curt")
        LONG_TEXT = "long_text", _("Text llarg")
        YES_NO = "yes_no", _("Sí o no")
        DATE = "date", _("Data")
        CHOICE = "choice", _("Una opció d'una llista")
        CHOICES = "choices", _("Una opció o més d'una llista")

    class Place(models.TextChoices):
        RESULTS = "results", _("Als resultats d'«Impacte ambiental»")
        ACTIVITY = "activity", _("A la fitxa de l'activitat")

    name = models.CharField(_("nom"), max_length=80, unique=True)
    help_text = models.CharField(_("ajuda"), max_length=200, blank=True)
    kind = models.CharField(_("tipus de dada"), max_length=10, choices=Kind.choices)
    unit = models.CharField(_("unitat"), max_length=20, blank=True)
    options = models.TextField(_("opcions de la llista"), blank=True)  # una per línia
    shown_in = models.CharField(_("on surt"), max_length=10, choices=Place.choices)
    # Sense cap tipus ni subtipus, surt a totes; si n'hi ha, a les que en tenen algun.
    outing_types = models.ManyToManyField(
        OutingType, blank=True, related_name="+", verbose_name=_("tipus d'activitat")
    )
    subtypes = models.ManyToManyField(
        EnvironmentalSubtype, blank=True, related_name="+",
        verbose_name=_("subtipus de medi ambient"),
    )  # fmt: skip
    required = models.BooleanField(_("obligatori"), default=False)
    order = models.PositiveSmallIntegerField(_("ordre"), default=0)
    active = models.BooleanField(_("actiu"), default=True)

    class Meta:
        verbose_name = _("dada pròpia")
        verbose_name_plural = _("dades pròpies")
        ordering = ["order", "name"]
        constraints = [
            models.CheckConstraint(
                condition=Q(unit="") | Q(kind="number"), name="custom_field_unit_only_number"
            ),
            models.CheckConstraint(
                condition=Q(required=False) | Q(shown_in="results"),
                name="custom_field_required_only_results",
            ),
        ]

    def __str__(self):
        return self.name

    @property
    def label(self) -> str:
        """El nom amb la unitat: «Superfície netejada (m²)»."""
        return f"{self.name} ({self.unit})" if self.unit else self.name


class CustomFieldValue(models.Model):
    """El valor d'una dada pròpia en una activitat, a la columna del seu tipus: un nombre, un import
    en cèntims o un text (la data en ISO, «yes» o «no», i les opcions triades, una per línia).
    Sense valor no hi ha fila."""

    activity = models.ForeignKey(
        Activity, on_delete=models.PROTECT, related_name="custom_values",
        verbose_name=_("activitat"),
    )  # fmt: skip
    field = models.ForeignKey(
        CustomField, on_delete=models.PROTECT, related_name="values", verbose_name=_("dada pròpia")
    )
    number = models.DecimalField(
        _("nombre"), max_digits=12, decimal_places=3, null=True, blank=True
    )
    cents = models.PositiveIntegerField(_("import (cèntims)"), null=True, blank=True)
    text = models.TextField(_("text"), blank=True)

    class Meta:
        verbose_name = _("valor d'una dada pròpia")
        verbose_name_plural = _("valors de dades pròpies")
        constraints = [
            models.UniqueConstraint(
                fields=["activity", "field"], name="custom_field_value_once_per_activity"
            ),
            models.CheckConstraint(
                condition=(Q(number__isnull=False, cents=None, text=""))
                | Q(number=None, cents__isnull=False, text="")
                | (Q(number=None, cents=None) & ~Q(text="")),
                name="custom_field_value_in_one_column",
            ),
        ]

    def __str__(self):
        return f"{self.field}: {self.activity}"


class Enrolment(models.Model):
    """Inscripció d'una persona a una activitat (M02-6; RN-M02-03, RN-M02-04 i RN-M02-07). El model
    arriba amb la T-M02-10 (confirmar-la quan es paga el càrrec); inscriure's és de la T-M02-11.

    Ocupen plaça les inscripcions pendents de pagament, confirmades i amb una plaça oferta
    (`OCCUPYING`). Una persona només pot tenir una inscripció viva per activitat."""

    class Status(models.TextChoices):
        PENDING_PAYMENT = "pending_payment", _("Pendent de pagament")
        CONFIRMED = "confirmed", _("Confirmada")
        WAITLISTED = "waitlisted", _("En llista d'espera")
        OFFERED = "offered", _("Plaça oferta")
        CANCELLED = "cancelled", _("Cancel·lada")
        EXPIRED = "expired", _("Caducada")

    class Channel(models.TextChoices):
        ACCOUNT = "account", _("Compte personal")
        GUEST = "guest", _("Convidat")
        DESK = "desk", _("Presencial")

    class PriceKind(models.TextChoices):
        MEMBER = "member", _("Soci")
        NON_MEMBER = "non_member", _("No soci")

    OCCUPYING = (Status.PENDING_PAYMENT, Status.CONFIRMED, Status.OFFERED)
    LIVE = (*OCCUPYING, Status.WAITLISTED)
    ENDED = (Status.CANCELLED, Status.EXPIRED)

    activity = models.ForeignKey(
        Activity, on_delete=models.PROTECT, related_name="enrolments", verbose_name=_("activitat")
    )
    person = models.ForeignKey(
        Person,
        on_delete=models.PROTECT,
        related_name="activity_enrolments",
        verbose_name=_("persona"),
    )
    status = models.CharField(_("estat"), max_length=20, choices=Status.choices)
    channel = models.CharField(_("canal"), max_length=10, choices=Channel.choices)
    # Fixats en inscriure's: no canvien encara que canviï el catàleg o l'estat de soci (RN-M02-04).
    price_kind = models.CharField(_("preu aplicat"), max_length=10, choices=PriceKind.choices)
    price_cents = models.PositiveIntegerField(_("preu (cèntims)"))
    # Buit si és gratuïta o si encara és a la llista d'espera.
    charge = models.ForeignKey(
        "core.Charge",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("càrrec"),
    )
    waitlist_position = models.PositiveIntegerField(
        _("posició a la llista d'espera"), null=True, blank=True
    )
    payment_due_at = models.DateTimeField(_("termini de pagament"), null=True, blank=True)
    offer_expires_at = models.DateTimeField(_("termini de l'oferta"), null=True, blank=True)
    # Què no complia en inscriure's. Sense dades de salut ni de la llicència (RN-M01-48).
    requirements_warning = models.TextField(_("requisits per revisar"), blank=True)
    # R18-08 (RN-M02-65; AC30): qui ha acceptat el que faltava, quan i per què. Només afecta aquesta
    # inscripció. El motiu és text lliure, mai dades de salut.
    requirements_accepted_at = models.DateTimeField(
        _("requisits acceptats el"), null=True, blank=True
    )
    requirements_accepted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="+", verbose_name=_("requisits acceptats per"),
    )  # fmt: skip
    requirements_accepted_reason = models.TextField(_("motiu de l'acceptació"), blank=True)
    cancelled_reason = models.TextField(_("motiu de la cancel·lació"), blank=True)
    # RN-M02-37: cancel·lada amb un pagament en curs; el càrrec s'anul·la quan l'intent acaba.
    void_pending_since = models.DateTimeField(
        _("càrrec per anul·lar des de"), null=True, blank=True
    )
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("cancel·lada per"),
    )
    # Buit = el mateix participant o el seu enllaç.
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("feta per"),
    )
    created_at = models.DateTimeField(_("feta el"))
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("inscripció")
        verbose_name_plural = _("inscripcions")
        ordering = ["created_at", "id"]
        indexes = [models.Index(fields=["activity", "status"], name="enrolment_activity_status")]
        constraints = [
            models.UniqueConstraint(
                fields=["activity", "person"],
                condition=~Q(status__in=["cancelled", "expired"]),
                name="enrolment_one_live_per_person",
            ),
            models.CheckConstraint(
                condition=Q(status="waitlisted") | Q(waitlist_position__isnull=True),
                name="enrolment_position_only_waitlisted",
            ),
            models.CheckConstraint(
                condition=~Q(status="cancelled") | ~Q(cancelled_reason=""),
                name="enrolment_cancelled_needs_reason",
            ),
            models.CheckConstraint(
                condition=Q(requirements_accepted_at__isnull=True)
                | (Q(requirements_accepted_by__isnull=False) & ~Q(requirements_accepted_reason="")),
                name="enrolment_accepted_needs_reason_and_by",
            ),
            models.CheckConstraint(
                condition=Q(
                    status__in=[
                        "pending_payment",
                        "confirmed",
                        "waitlisted",
                        "offered",
                        "cancelled",
                        "expired",
                    ]
                ),
                name="enrolment_status_valid",
            ),
        ]

    def __str__(self):
        return f"{self.activity} · {self.get_status_display()}"

    @property
    def occupies_place(self) -> bool:
        return self.status in self.OCCUPYING


class LeaveRequest(models.Model):
    """Sol·licitud de baixa d'una activitat (ENC-076; P-1136 C, decisió 131; RN-M02-67): la demana
    el soci quan ja no pot cancel·lar sol i la resol qui té AC31 (`leave_requests.decide`). Els dos
    motius són text lliure, sense dades de salut (RN-M02-17)."""

    class Status(models.TextChoices):
        PENDING = "pending", _("Pendent")
        ACCEPTED = "accepted", _("Acceptada")
        REFUSED = "refused", _("No acceptada")

    enrolment = models.ForeignKey(
        Enrolment, on_delete=models.PROTECT, related_name="leave_requests",
        verbose_name=_("inscripció"),
    )  # fmt: skip
    reason = models.TextField(_("motiu"))
    status = models.CharField(
        _("estat"), max_length=8, choices=Status.choices, default=Status.PENDING
    )
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="+", verbose_name=_("resolta per"),
    )  # fmt: skip
    decided_at = models.DateTimeField(_("resolta el"), null=True, blank=True)
    decision_reason = models.TextField(_("motiu de la resposta"), blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("sol·licitud de baixa d'una activitat")
        verbose_name_plural = _("sol·licituds de baixa d'activitats")
        constraints = [
            models.UniqueConstraint(
                fields=["enrolment"], condition=Q(status="pending"),
                name="activities_leave_one_pending",
            ),
            models.CheckConstraint(
                condition=Q(status="pending", decided_by=None, decided_at=None, decision_reason="")
                | (
                    Q(status__in=["accepted", "refused"], decided_by__isnull=False,
                      decided_at__isnull=False)
                    & ~Q(decision_reason="")
                ),
                name="activities_leave_decided_with_reason",
            ),
        ]  # fmt: skip

    def __str__(self):
        return f"{self.enrolment} · {self.get_status_display()}"


class RefundProposal(models.Model):
    """Proposta de devolució d'una inscripció cancel·lada després de pagar-la (M02-6; RN-M02-12 i
    RN-M02-13; CA-M02-14 i CA-M02-15; S-M02-23). Cap devolució automàtica: el tresorer (AC18) la
    fa amb el 05b (`payments.refund`, idempotent per `refund_key`) o la rebutja amb motiu. Una per
    càrrec pagat: el de la inscripció, el de cada reforç (ENC-097) i el de cada lloguer de material
    cancel·lat (P-531 B)."""

    class Status(models.TextChoices):
        PROPOSED = "proposed", _("Proposada")
        DONE = "done", _("Feta")
        REJECTED = "rejected", _("Rebutjada")

    enrolment = models.ForeignKey(
        Enrolment, on_delete=models.PROTECT, related_name="refund_proposals",
        verbose_name=_("inscripció"),
    )  # fmt: skip
    charge = models.OneToOneField(
        "core.Charge", on_delete=models.PROTECT, related_name="+", verbose_name=_("càrrec")
    )
    amount_cents = models.PositiveIntegerField(_("import (cèntims)"))
    reason = models.TextField(_("motiu"))
    # Buit = el sistema (cancel·lació del participant o de l'activitat).
    proposed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="+", verbose_name=_("proposada per"),
    )  # fmt: skip
    status = models.CharField(
        _("estat"), max_length=8, choices=Status.choices, default=Status.PROPOSED
    )
    refund = models.ForeignKey(
        "payments.RefundRequest", on_delete=models.PROTECT, null=True, blank=True,
        related_name="+", verbose_name=_("devolució"),
    )  # fmt: skip
    refund_key = models.UUIDField(_("clau de la devolució"), default=uuid.uuid4, unique=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="+", verbose_name=_("decidida per"),
    )  # fmt: skip
    decision_reason = models.TextField(_("motiu de la decisió"), blank=True)
    decided_at = models.DateTimeField(_("decidida el"), null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("proposta de devolució d'una inscripció")
        verbose_name_plural = _("propostes de devolució d'inscripcions")
        constraints = [
            models.CheckConstraint(
                condition=Q(amount_cents__gt=0), name="activities_refund_amount_positive"
            ),
            models.CheckConstraint(
                condition=Q(status__in=["proposed", "done", "rejected"]),
                name="activities_refund_status_valid",
            ),
            models.CheckConstraint(
                condition=Q(status="proposed") | Q(decided_by__isnull=False),
                name="activities_refund_decided_has_author",
            ),
        ]

    def __str__(self):
        return f"{self.enrolment} · {self.get_status_display()}"


class Attendance(models.Model):
    """Assistència d'un inscrit a una sessió d'un curs o, sense sessió, al dia d'una sortida
    (T-M02-16; M02-6; P-M02-E). Es pot corregir: cada canvi queda al registre d'activitat amb el
    valor anterior. Només canvia amb `apps.activities.attendance`."""

    enrolment = models.ForeignKey(
        Enrolment, on_delete=models.PROTECT, related_name="attendance", verbose_name=_("inscripció")
    )
    # Buit = el dia de la sortida.
    session = models.ForeignKey(
        Session,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="attendance",
        verbose_name=_("sessió"),
    )
    present = models.BooleanField(_("hi és"))
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("registrat per"),
    )
    recorded_at = models.DateTimeField(_("registrat el"))

    class Meta:
        verbose_name = _("assistència")
        verbose_name_plural = _("assistències")
        constraints = [
            models.UniqueConstraint(
                fields=["enrolment", "session"],
                condition=Q(session__isnull=False),
                name="attendance_one_per_session",
            ),
            models.UniqueConstraint(
                fields=["enrolment"],
                condition=Q(session__isnull=True),
                name="attendance_one_per_outing",
            ),
        ]

    def __str__(self):
        return f"{self.enrolment_id} · {self.present}"


class EnrolmentGuardian(models.Model):
    """Representant d'un convidat menor de 14 anys en una inscripció, i la seva autorització per a
    l'activitat (ENC-025; P-1052 B, decisió 128; RN-M02-35). El mínim: nom, correu i telèfon; cap
    document ni cap dada de salut. Els camps són buits després de l'esborrat RGPD i en la resta de
    menors: d'ells només es desa que el club la té, qui ho registra i quan (RN-M02-69). Desfeta
    (`guardians.undo`; P-1221 B), la fila es queda buida i sense data: l'esborrat RGPD hi troba el
    que en diu el registre d'activitat."""

    enrolment = models.OneToOneField(
        Enrolment, on_delete=models.PROTECT, related_name="guardian", verbose_name=_("inscripció")
    )
    name = models.CharField(_("nom i cognoms del representant"), max_length=200, blank=True)
    email = models.EmailField(_("correu del representant"), blank=True)
    phone = models.CharField(_("telèfon del representant"), max_length=30, blank=True)
    authorised_at = models.DateTimeField(_("autorització registrada el"), null=True, blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
        verbose_name=_("registrada per"),
    )  # fmt: skip

    class Meta:
        verbose_name = _("representant d'un convidat menor")
        verbose_name_plural = _("representants de convidats menors")

    def __str__(self):
        return str(self.enrolment_id)


class ReminderSent(AppendOnlyModel):
    """Avís enviat a un inscrit (T-M02-21; RN-M02-19). Només INSERT: la fila i el correu van junts,
    i la restricció única fa que la tasca diària no torni a enviar el mateix avís (una sessió d'un
    curs; una sortida, sense sessió)."""

    class Kind(models.TextChoices):
        REMINDER = "reminder", _("Recordatori")
        CONFIRMED = "confirmed", _("Inscripció confirmada")  # T-M02-21b
        PAYMENT = "payment", _("Termini de pagament")
        OFFER = "offer", _("Plaça oferta")
        CANCELLED = "cancelled", _("Inscripció cancel·lada")

    enrolment = models.ForeignKey(
        Enrolment, on_delete=models.PROTECT, related_name="+", verbose_name=_("inscripció")
    )
    session = models.ForeignKey(
        "Session", on_delete=models.PROTECT, null=True, blank=True, related_name="+",
        verbose_name=_("sessió"),
    )  # fmt: skip
    kind = models.CharField(_("tipus"), max_length=10, choices=Kind.choices)
    sent_at = models.DateTimeField(_("enviat"), auto_now_add=True)

    class Meta:
        verbose_name = _("avís enviat")
        verbose_name_plural = _("avisos enviats")
        ordering = ["pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["enrolment", "session", "kind"],
                condition=Q(session__isnull=False),
                name="remindersent_once_per_session",
            ),
            models.UniqueConstraint(
                fields=["enrolment", "kind"],
                condition=Q(session__isnull=True),
                name="remindersent_once_per_outing",
            ),
        ]


class Incident(AppendOnlyModel):
    """Incidència operativa d'una activitat (T-M02-16; M02-6; P-M02-E pas 3): retard, embarcació,
    material, meteorologia o una altra. Només s'hi afegeixen. **Mai dades de salut** (RN-M02-17):
    un accident segueix el protocol del club fora de la plataforma."""

    class Kind(models.TextChoices):
        DELAY = "delay", _("Retard")
        BOAT = "boat", _("Embarcació")
        EQUIPMENT = "equipment", _("Material")
        WEATHER = "weather", _("Meteorologia")
        OTHER = "other", _("Una altra")

    activity = models.ForeignKey(
        Activity, on_delete=models.PROTECT, related_name="incidents", verbose_name=_("activitat")
    )
    session = models.ForeignKey(
        Session,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="incidents",
        verbose_name=_("sessió"),
    )
    kind = models.CharField(_("classe"), max_length=10, choices=Kind.choices)
    # Sense dades de salut (RN-M02-17).
    description = models.TextField(_("descripció"), max_length=1000)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("registrada per"),
    )
    recorded_at = models.DateTimeField(_("registrada el"))

    class Meta:
        verbose_name = _("incidència")
        verbose_name_plural = _("incidències")
        ordering = ["-recorded_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(kind__in=["delay", "boat", "equipment", "weather", "other"]),
                name="incident_kind_valid",
            ),
        ]

    def __str__(self):
        return f"{self.get_kind_display()} · {self.activity}"


class ReinforcementRequest(models.Model):
    """Proposta de classes de reforç per a un alumne (T-M02-18; M02-6; P-M02-F passos 2 a 4;
    RN-M02-15). L'instructor la proposa i el responsable la confirma o la rebutja. El motiu és
    pedagògic: sense dades de salut (RN-M02-17)."""

    class Status(models.TextChoices):
        PROPOSED = "proposed", _("Proposada")
        CONFIRMED = "confirmed", _("Confirmada")
        REJECTED = "rejected", _("Rebutjada")

    enrolment = models.ForeignKey(
        Enrolment,
        on_delete=models.PROTECT,
        related_name="reinforcement_requests",
        verbose_name=_("inscripció"),
    )
    proposed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="+",
        verbose_name=_("proposada per"),
    )
    classes = models.PositiveSmallIntegerField(_("classes proposades"))
    reason = models.TextField(_("motiu"), max_length=500)
    status = models.CharField(
        _("estat"), max_length=10, choices=Status.choices, default=Status.PROPOSED
    )
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("resolta per"),
    )
    decided_at = models.DateTimeField(_("resolta el"), null=True, blank=True)
    decision_reason = models.TextField(_("motiu de la resolució"), blank=True)
    # El preu de la proposta en confirmar-la (RN-M02-15) i el seu càrrec, si no és 0.
    price_cents = models.PositiveIntegerField(_("preu (cèntims)"), null=True, blank=True)
    charge = models.ForeignKey(
        "core.Charge",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("càrrec"),
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("proposta de reforç")
        verbose_name_plural = _("propostes de reforç")
        constraints = [
            models.CheckConstraint(
                condition=Q(classes__gte=1) & Q(classes__lte=10),
                name="reinforcement_classes_1_to_10",
            ),
            models.UniqueConstraint(
                fields=["enrolment"],
                condition=Q(status="proposed"),
                name="reinforcement_one_open_per_enrolment",
            ),
            models.CheckConstraint(
                condition=~Q(status="rejected") | ~Q(decision_reason=""),
                name="reinforcement_rejected_needs_reason",
            ),
        ]

    def __str__(self):
        return f"{self.enrolment_id} · {self.get_status_display()}"


class PracticeAssessment(models.Model):
    """Avaluació d'un alumne en una sessió pràctica (T-M02-17; M02-6; P-M02-F pas 1). Es pot
    corregir; cada canvi queda al registre. Sense dades de salut (RN-M02-17)."""

    class Result(models.TextChoices):
        ACHIEVED = "achieved", _("Assolit")
        NOT_ACHIEVED = "not_achieved", _("No assolit")
        NEEDS_REINFORCEMENT = "needs_reinforcement", _("Necessita reforç")

    session = models.ForeignKey(
        Session, on_delete=models.PROTECT, related_name="assessments", verbose_name=_("sessió")
    )
    enrolment = models.ForeignKey(
        Enrolment, on_delete=models.PROTECT, related_name="assessments",
        verbose_name=_("inscripció"),
    )  # fmt: skip
    result = models.CharField(_("resultat"), max_length=20, choices=Result.choices)
    # Observació curta. Sense dades de salut (RN-M02-17).
    notes = models.TextField(_("observació"), max_length=500, blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
        verbose_name=_("registrada per"),
    )  # fmt: skip
    recorded_at = models.DateTimeField(_("registrada el"))

    class Meta:
        verbose_name = _("avaluació d'una pràctica")
        verbose_name_plural = _("avaluacions de pràctiques")
        constraints = [
            models.UniqueConstraint(
                fields=["session", "enrolment"], name="assessment_one_per_session_and_student"
            ),
            models.CheckConstraint(
                condition=Q(result__in=["achieved", "not_achieved", "needs_reinforcement"]),
                name="assessment_result_valid",
            ),
        ]

    def __str__(self):
        return f"{self.enrolment_id} · {self.get_result_display()}"


class CourseOutcome(models.Model):
    """Resultat final d'un alumne en un curs i, si és apte, el certificat del club (T-M02-19;
    M02-6; RN-M02-16). El certificat no es desa com a fitxer: es genera a demanda."""

    class Result(models.TextChoices):
        PASS = "pass", _("Apte")
        FAIL = "fail", _("No apte")

    enrolment = models.OneToOneField(
        Enrolment, on_delete=models.PROTECT, related_name="outcome", verbose_name=_("inscripció")
    )
    result = models.CharField(_("resultat"), max_length=10, choices=Result.choices)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
        verbose_name=_("instructor que el posa"),
    )  # fmt: skip
    decided_at = models.DateTimeField(_("posat el"))
    # Obligatori si és «no apte». Sense dades de salut (RN-M02-17).
    reason = models.TextField(_("motiu"), max_length=500, blank=True)
    # `C-AAAA-NNNN` (VC-26, format al codi). Buit fins que s'emet.
    certificate_number = models.CharField(_("número del certificat"), max_length=20, blank=True)
    certificate_issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="+", verbose_name=_("certificat emès per"),
    )  # fmt: skip
    certificate_issued_at = models.DateTimeField(_("certificat emès el"), null=True, blank=True)

    class Meta:
        verbose_name = _("resultat del curs")
        verbose_name_plural = _("resultats dels cursos")
        constraints = [
            models.UniqueConstraint(
                fields=["certificate_number"],
                condition=~Q(certificate_number=""),
                name="outcome_certificate_number_unique",
            ),
            models.CheckConstraint(
                condition=Q(result__in=["pass", "fail"]), name="outcome_result_valid"
            ),
            models.CheckConstraint(
                condition=~Q(result="fail") | ~Q(reason=""), name="outcome_fail_needs_reason"
            ),
            models.CheckConstraint(
                condition=Q(certificate_number="") | Q(result="pass"),
                name="outcome_certificate_only_if_pass",
            ),
        ]

    def __str__(self):
        return f"{self.enrolment_id} · {self.get_result_display()}"


class CertificationCardPhoto(models.Model):
    """Foto d'una cara del carnet d'una titulació d'una altra agència (addenda de la 104,
    RN-M02-47 a 49 i 54; T-M02-42). `file` és un fitxer privat xifrat a l'aplicació (051,
    `core.files`): mai té cap adreça pública i només el desxifra la vista de fitxers amb permís
    (el titular o AC24) i registre. `delete_after` el posa la cua de conservació (T-M02-47)."""

    class Side(models.TextChoices):
        FRONT = "front", _("Anvers")
        BACK = "back", _("Revers")

    certification = models.ForeignKey(
        DiverCertification, on_delete=models.PROTECT, related_name="card_photos",
        verbose_name=_("titulació"),
    )  # fmt: skip
    side = models.CharField(_("cara"), max_length=5, choices=Side.choices)
    file = models.OneToOneField(
        "core.PrivateFile", on_delete=models.PROTECT, related_name="+", verbose_name=_("fitxer")
    )
    content_type = models.CharField(_("tipus de contingut"), max_length=100)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
        verbose_name=_("pujada per"),
    )  # fmt: skip
    uploaded_at = models.DateTimeField(_("pujada"), auto_now_add=True)
    delete_after = models.DateField(_("s'esborra a partir de"), null=True, blank=True)

    class Meta:
        verbose_name = _("foto del carnet d'una titulació")
        verbose_name_plural = _("fotos dels carnets de titulació")
        constraints = [
            models.UniqueConstraint(
                fields=["certification", "side"], name="card_photo_one_per_side"
            ),
            models.CheckConstraint(
                condition=models.Q(side__in=["front", "back"]), name="card_photo_side_valid"
            ),
        ]

    def __str__(self):
        return f"{self.get_side_display()} {self.certification_id}"


class CertificationFiling(models.Model):
    """Tramitació d'una titulació a la federació (addenda de la 104; RN-M02-50 a 53). La
    tramitació mateixa es fa fora de la plataforma (036): aquí se'n fa el seguiment.

    Una tramitació `course` (la primera estrella, RN-M02-52) va lligada al resultat del curs que
    l'ha originada (`course_outcome`): n'hi ha com a molt una per resultat (T-M02-45)."""

    class Kind(models.TextChoices):
        HOMOLOGATION = "homologation", _("Homologació")
        COURSE = "course", _("Titulació d'un curs del club")

    class Status(models.TextChoices):
        REQUESTED = "requested", _("Demanada")
        FILED = "filed", _("Tramitada")
        DONE = "done", _("Feta")
        REJECTED = "rejected", _("Rebutjada")

    OPEN = (Status.REQUESTED, Status.FILED)

    kind = models.CharField(_("tipus"), max_length=12, choices=Kind.choices)
    person = models.ForeignKey(
        Person, on_delete=models.PROTECT, related_name="certification_filings",
        verbose_name=_("persona"),
    )  # fmt: skip
    source_certification = models.ForeignKey(
        DiverCertification, on_delete=models.PROTECT, null=True, blank=True,
        related_name="filings", verbose_name=_("titulació d'origen"),
    )  # fmt: skip
    # Nivell de l'agència de destinació; pot ser buit fins que l'homologació es tanca.
    target_level = models.ForeignKey(
        CertificationLevel, on_delete=models.PROTECT, null=True, blank=True, related_name="+",
        verbose_name=_("nivell de destinació"),
    )  # fmt: skip
    status = models.CharField(_("estat"), max_length=10, choices=Status.choices)
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
        verbose_name=_("demanada per"),
    )  # fmt: skip
    requested_at = models.DateTimeField(_("demanada el"))
    filed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="+", verbose_name=_("tramitada per"),
    )  # fmt: skip
    filed_at = models.DateTimeField(_("tramitada el"), null=True, blank=True)
    closed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="+", verbose_name=_("tancada per"),
    )  # fmt: skip
    closed_at = models.DateTimeField(_("tancada el"), null=True, blank=True)
    result_certification = models.ForeignKey(
        DiverCertification, on_delete=models.PROTECT, null=True, blank=True, related_name="+",
        verbose_name=_("titulació resultant"),
    )  # fmt: skip
    reason = models.TextField(_("motiu del rebuig"), blank=True)
    charge = models.ForeignKey(
        "core.Charge", on_delete=models.PROTECT, null=True, blank=True, related_name="+",
        verbose_name=_("càrrec"),
    )  # fmt: skip
    course_outcome = models.ForeignKey(
        CourseOutcome, on_delete=models.PROTECT, null=True, blank=True, related_name="filings",
        verbose_name=_("resultat del curs"),
    )  # fmt: skip

    class Meta:
        verbose_name = _("tramitació a la federació")
        verbose_name_plural = _("tramitacions a la federació")
        ordering = ["requested_at", "pk"]
        constraints = [
            models.CheckConstraint(
                condition=Q(kind__in=["homologation", "course"]), name="filing_kind_valid"
            ),
            models.CheckConstraint(
                condition=Q(status__in=["requested", "filed", "done", "rejected"]),
                name="filing_status_valid",
            ),
            models.CheckConstraint(
                condition=~Q(kind="homologation") | Q(source_certification__isnull=False),
                name="filing_homologation_has_source",
            ),
            models.CheckConstraint(
                condition=~Q(status="rejected") | ~Q(reason=""), name="filing_rejected_has_reason"
            ),
            models.UniqueConstraint(
                fields=["source_certification"],
                condition=Q(status__in=["requested", "filed"]),
                name="filing_one_open_per_source",
            ),
            models.UniqueConstraint(
                fields=["course_outcome"],
                condition=Q(course_outcome__isnull=False),
                name="filing_one_per_course_outcome",
            ),
        ]

    def __str__(self):
        return f"{self.get_kind_display()} · {self.get_status_display()}"
