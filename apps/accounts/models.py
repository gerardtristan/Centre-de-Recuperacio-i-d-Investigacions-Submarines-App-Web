"""Comptes d'accés (spec 00, RN-11 a RN-27; decisions 015, 018 i 029).

Hi ha dos tipus de compte, lligats al perfil únic de la persona:
- personal: entra per l'àrea de socis amb el correu, que és únic;
- administrador: entra per l'entrada d'administració amb un nom d'usuari únic; el seu correu
  només serveix per a notificacions i no és únic.

Els dos identificadors comparteixen la columna `login`. Un correu porta sempre «@» i un nom
d'usuari mai, de manera que una sola restricció d'unicitat compleix les dues regles.
Els rols i els permisos de gestió són dades de la 059 (T-RP-01), no grups de Django.
"""

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator, validate_email
from django.db import models, transaction
from django.db.models import F, Q
from django.db.models.functions import Lower
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.utils.translation import gettext
from django.utils.translation import gettext_lazy as _

from apps.core.models import Person
from apps.core.normalization import normalize_email

_username_format = RegexValidator(
    r"^[a-z0-9][a-z0-9._-]{2,49}$",
    _(
        "El nom d'usuari ha de tenir entre 3 i 50 caràcters: lletres sense accents, xifres, "
        "punts, guions o guions baixos."
    ),
)
# El nom que l'anonimització RGPD posa al compte d'administrador esborrat (`privacy.py`): si algú
# el tingués ja, l'esborrat no es podria fer (el nom d'usuari és únic).
_username_reserved = RegexValidator(
    r"^a-\d+\.admin$", _("Aquest nom d'usuari està reservat."), inverse_match=True
)


def validate_username(value):
    _username_format(value)
    _username_reserved(value)


def normalize_login(value: str) -> str:
    return (value or "").strip().lower()


class AccountManager(BaseUserManager):
    def get_by_natural_key(self, login):
        return self.get(login=normalize_login(login))

    def create_personal(self, person, email, password=None):
        """Compte personal: queda pendent fins que confirma el correu (RN-18)."""
        account = self.model(
            person=person,
            kind=Account.Kind.PERSONAL,
            login=normalize_email(email),
            status=Account.Status.PENDING,
        )
        return self._save_new(account, password)

    def create_admin(self, person, username, password=None, notification_email=""):
        """Compte d'administrador: no es verifica per correu (RN-19)."""
        account = self.model(
            person=person,
            kind=Account.Kind.ADMIN,
            login=normalize_login(username),
            notification_email=normalize_email(notification_email),
            status=Account.Status.ACTIVE,
        )
        return self._save_new(account, password)

    def create_user(self, login, password=None, *, person, **extra_fields):
        """Compatibilitat amb Django: el tipus es dedueix de l'identificador."""
        if "@" in (login or ""):
            return self.create_personal(person, login, password)
        return self.create_admin(person, login, password, **extra_fields)

    @transaction.atomic
    def create_superuser(self, login, password=None, *, person=None, **extra_fields):
        """Primer compte d'administrador (`createsuperuser`). Si no es dona la persona, se'n
        crea un perfil mínim amb el nom d'usuari, que s'ha de completar després."""
        if "@" in (login or ""):
            raise ValueError("Un compte d'administrador entra amb nom d'usuari, no amb correu.")
        if person is None:
            person = Person.objects.create(first_name=login, origin=Person.Origin.IN_PERSON)
        account = self.model(
            person=person,
            kind=Account.Kind.ADMIN,
            login=normalize_login(login),
            notification_email=normalize_email(extra_fields.pop("notification_email", "")),
            status=Account.Status.ACTIVE,
            is_superuser=True,
        )
        account = self._save_new(account, password)
        # `is_superuser` no dona cap permís: el que compta és el rol administrador (059).
        from apps.core.roles import grant_initial_administrator

        grant_initial_administrator(account)
        return account

    def _save_new(self, account, password):
        if password:
            account.set_password(password)
        else:
            account.set_unusable_password()
        account.full_clean(exclude=["password"])
        account.save(using=self._db)
        return account


def login_fingerprint(email: str) -> str:
    """Empremta d'una adreça normalitzada (`limits.recipient_key`): ni la petició d'un enllaç ni el
    registre de límits guarden cap correu."""
    return salted_hmac(
        "apps.accounts.limits.recipient", normalize_email(email), algorithm="sha256"
    ).hexdigest()


class Account(AbstractBaseUser, PermissionsMixin):
    class Kind(models.TextChoices):
        PERSONAL = "personal", _("Personal")
        ADMIN = "admin", _("Administrador")

    class Status(models.TextChoices):
        PENDING = "pending", _("Pendent de verificar")
        ACTIVE = "active", _("Actiu")
        DISABLED = "disabled", _("Desactivat")

    # PROTECT: els comptes es desactiven, no s'esborren (RN-25).
    person = models.ForeignKey(
        Person, on_delete=models.PROTECT, related_name="accounts", verbose_name=_("persona")
    )
    kind = models.CharField(_("tipus"), max_length=10, choices=Kind.choices)
    # Correu d'entrada (personal) o nom d'usuari (administrador), sempre en minúscules.
    login = models.CharField(_("identificador d'entrada"), max_length=254, unique=True)
    notification_email = models.EmailField(_("correu de notificació"), blank=True)
    status = models.CharField(_("estat"), max_length=10, choices=Status.choices)
    is_emergency = models.BooleanField(_("és d'emergència"), default=False)
    # «Bloquejat temporalment» (V-01) no és un estat: un compte pendent també es pot bloquejar,
    # i el bloqueig s'acaba sol quan passa l'hora.
    failed_login_count = models.PositiveSmallIntegerField(_("intents fallits seguits"), default=0)
    locked_until = models.DateTimeField(_("bloquejat fins a"), null=True, blank=True)
    # Forma part de l'empremta de sessió: incrementar-lo tanca totes les sessions del compte
    # a la petició següent, en qualsevol dispositiu (RN-RP-11, RN-RP-20).
    session_epoch = models.PositiveIntegerField(default=0, editable=False)
    # Credencial temporal d'un restabliment per un altre administrador (HU-08, CA-08.1): mentre
    # n'hi ha, la contrasenya és temporal, caduca a aquesta hora (V-01) i s'ha de canviar en
    # entrar. Només en comptes d'administrador.
    password_temporary_until = models.DateTimeField(
        _("contrasenya temporal fins a"), null=True, blank=True
    )
    # Empremta de `login` (només comptes personals): `login_fingerprint`, la mateixa que
    # `limits.recipient_key`. Depèn de SECRET_KEY: si canvia, cal l'ordre
    # `recalcula_empremtes_login` (T-M01-39b).
    login_hash = models.CharField(max_length=64, blank=True, db_index=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = AccountManager()

    USERNAME_FIELD = "login"
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = _("compte")
        verbose_name_plural = _("comptes")
        constraints = [
            # Màxim un compte de cada tipus per persona (RN-13). L'excepció dels comptes
            # d'emergència depèn de Q-02, encara oberta.
            models.UniqueConstraint(fields=["person", "kind"], name="account_one_per_kind"),
            models.CheckConstraint(
                condition=Q(login=Lower(F("login"))), name="account_login_lowercase"
            ),
            # Personal: correu (amb «@»). Administrador: nom d'usuari (sense «@»).
            models.CheckConstraint(
                condition=Q(kind="personal", login__contains="@")
                | (Q(kind="admin") & ~Q(login__contains="@")),
                name="account_login_matches_kind",
            ),
            # Correu de notificació, emergència i superusuari només en comptes d'administrador.
            models.CheckConstraint(
                condition=Q(kind="admin")
                | Q(notification_email="", is_emergency=False, is_superuser=False),
                name="account_admin_only_fields",
            ),
            # RN-16: el compte personal recupera per correu, mai amb una credencial temporal.
            models.CheckConstraint(
                condition=Q(kind="admin") | Q(password_temporary_until__isnull=True),
                name="account_temporary_password_admin_only",
            ),
        ]

    def __str__(self):
        return self.login

    @property
    def is_active(self):
        # Pendent o desactivat: no obté sessió.
        return self.status == self.Status.ACTIVE

    def _get_session_auth_hash(self, secret=None):
        key_salt = "apps.accounts.models.Account.get_session_auth_hash"
        return salted_hmac(
            key_salt, f"{self.password}:{self.session_epoch}", secret=secret, algorithm="sha256"
        ).hexdigest()

    def end_all_sessions(self):
        Account.objects.filter(pk=self.pk).update(session_epoch=F("session_epoch") + 1)
        self.refresh_from_db(fields=["session_epoch"])

    def is_locked(self, now):
        return self.locked_until is not None and self.locked_until > now

    @property
    def must_change_password(self):
        return self.password_temporary_until is not None

    def temporary_password_expired(self, now):
        return self.password_temporary_until is not None and self.password_temporary_until <= now

    @property
    def awaiting_first_access(self):
        """RN-M01-108: compte d'administrador creat per un altre administrador que encara no ha
        fet el primer accés: «pendent», amb la contrasenya temporal. Només aquest compte pendent
        pot entrar (per canviar la contrasenya i activar el doble factor)."""
        return (
            self.kind == self.Kind.ADMIN
            and self.status == self.Status.PENDING
            and self.password_temporary_until is not None
        )

    @property
    def has_totp(self):
        device = getattr(self, "totp_device", None)
        return device is not None and device.confirmed_at is not None

    def clean(self):
        super().clean()
        self.login = normalize_login(self.login)
        if self.kind == self.Kind.PERSONAL:
            try:
                validate_email(self.login)
            except ValidationError:
                raise ValidationError(
                    {"login": gettext("El compte personal entra amb una adreça de correu vàlida.")}
                ) from None
            if self.notification_email or self.is_emergency or self.is_superuser:
                raise ValidationError(
                    gettext(
                        "El correu de notificació, l'emergència i el superusuari només són per a "
                        "comptes d'administrador."
                    )
                )
        elif self.kind == self.Kind.ADMIN:
            validate_username(self.login)

    def save(self, *args, **kwargs):
        self.login = normalize_login(self.login)
        self.notification_email = normalize_email(self.notification_email)
        # T-M01-39b: l'empremta del correu d'entrada, per trobar el compte personal a la tasca de
        # «He oblidat la contrasenya» sense desar cap adreça a la petició. Es recalcula sempre.
        self.login_hash = login_fingerprint(self.login) if self.kind == self.Kind.PERSONAL else ""
        update_fields = kwargs.get("update_fields")
        if update_fields is not None and "login" in update_fields:
            kwargs["update_fields"] = {*update_fields, "login_hash"}
        super().save(*args, **kwargs)


class TotpDevice(models.Model):
    """Factor TOTP (RFC 6238), un per compte. El secret es guarda xifrat."""

    account = models.OneToOneField(Account, on_delete=models.CASCADE, related_name="totp_device")
    secret_encrypted = models.TextField()
    # Null mentre l'alta no s'ha confirmat amb un codi vàlid.
    confirmed_at = models.DateTimeField(null=True, blank=True)
    # Últim interval acceptat: un codi no es pot fer servir dues vegades.
    last_used_step = models.BigIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("factor TOTP")
        verbose_name_plural = _("factors TOTP")

    def __str__(self):
        return f"TOTP de {self.account}"


class RecoveryCode(models.Model):
    """Codi de recuperació d'un sol ús (HU-09). Només se'n guarda l'empremta."""

    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="recovery_codes")
    code_hash = models.CharField(max_length=64, unique=True)
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("codi de recuperació")
        verbose_name_plural = _("codis de recuperació")

    def __str__(self):
        return f"Codi de recuperació de {self.account}"


class EmailLinkRequest(models.Model):
    """Petició pública acceptada d'un enllaç pel correu (recuperació o reenviament de la
    verificació), per als límits de RN-M01-58 (`limits.py`). Les limitades per origen no es
    desen; les limitades per destinatari sí, perquè compten per a l'origen (066). Del
    destinatari només hi ha l'empremta, i només si s'ha posat el correu a la cua. S'esborren
    passades 24 hores (tasca diària).

    També hi van les sol·licituds del formulari «Fer-se soci» (T-M01-13), amb els seus propis
    llindars provisionals: no compten per als límits de RN-M01-58 ni al revés. I les consultes de
    la verificació pública del carnet (T-M01-20), només amb l'origen, per al límit de V-01.
    I, dels enllaços de convidat (T-M00-02; V-02), els testimonis que no han funcionat (només
    l'origen) i les peticions d'un enllaç nou amb el correu."""

    class Purpose(models.TextChoices):
        RESET_PASSWORD = "reset", _("Recuperació de la contrasenya")
        VERIFY_EMAIL = "verify", _("Verificació del correu")
        JOIN = "join", _("Sol·licitud d'alta de soci")
        CARD_VERIFY = "card", _("Verificació del carnet")
        # Canvi del correu d'entrada des del perfil (RN-M01-79): el destinatari és l'adreça nova.
        CHANGE_EMAIL = "email", _("Canvi del correu d'entrada")
        GUEST_LINK_FAILED = "guestfail", _("Enllaç de convidat que no ha funcionat")
        GUEST_LINK_REQUEST = "guestnew", _("Petició d'un enllaç de convidat nou")
        GUEST_LICENCE = "licguest", _("Sol·licitud de llicència d'un convidat")  # P-450
        SIGNUP = "signup", _("Compte personal nou")  # T-M01-53
        EMAIL_LOGIN = "login", _("Entrada amb un enllaç pel correu")  # T-M01-56

    class Status(models.TextChoices):
        # T-M01-39b: només la recuperació de la contrasenya passa per la cua. La resta de
        # finalitats no fan servir l'estat (buit).
        NONE = "", _("Sense estat")
        PENDING = "pending", _("Pendent")
        SENT = "sent", _("Enviada")
        NOT_SENT = "not_sent", _("No enviada")
        LIMITED = "limited", _("Limitada per destinatari")
        EXPIRED = "expired", _("Caducada")

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    # Buida passats 30 minuts a les de recuperació (T-M01-39b): només cal per al límit d'origen.
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    purpose = models.CharField(max_length=10, choices=Purpose.choices)
    recipient_hash = models.CharField(max_length=64, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, blank=True, default="")

    class Meta:
        verbose_name = _("petició d'enllaç pel correu")
        verbose_name_plural = _("peticions d'enllaç pel correu")
        indexes = [
            models.Index(fields=["ip_address", "created_at"], name="emaillink_ip_idx"),
            models.Index(
                fields=["recipient_hash", "purpose", "created_at"], name="emaillink_to_idx"
            ),
        ]

    def __str__(self):
        return f"{self.purpose} {timezone.localtime(self.created_at):%Y-%m-%d %H:%M}"


class FailedLogin(models.Model):
    """Intent d'entrada fallit, per al límit per origen (V-01, CA-07.6)."""

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    ip_address = models.GenericIPAddressField()
    # Null si l'identificador no correspon a cap compte d'aquesta entrada.
    account = models.ForeignKey(Account, on_delete=models.SET_NULL, null=True, blank=True)
    area = models.CharField(max_length=10)

    class Meta:
        verbose_name = _("intent fallit")
        verbose_name_plural = _("intents fallits")
        indexes = [models.Index(fields=["ip_address", "created_at"], name="failedlogin_ip_idx")]

    def __str__(self):
        return f"{self.ip_address} {timezone.localtime(self.created_at):%Y-%m-%d %H:%M}"


class AccountInvitation(models.Model):
    """Invitació per crear el compte personal (079, RN-M01-87; especificació al pla,
    `#M01-079-invitacio`). Només se'n desa l'empremta SHA-256 del testimoni: el testimoni en clar
    només existeix dins del correu. Un sol ús, amb caducitat, i una de viva per persona (crear-ne
    una de nova invalida les anteriors). Cap dada personal pròpia: l'adreça és la de la persona."""

    person = models.ForeignKey(Person, on_delete=models.PROTECT, related_name="account_invitations")
    token_hash = models.CharField(_("empremta del testimoni"), max_length=64, unique=True)
    expires_at = models.DateTimeField(_("caduca el"))
    used_at = models.DateTimeField(_("feta servir el"), null=True, blank=True)
    # Substituïda per una de nova o anul·lada (p. ex. en anonimitzar la persona).
    invalidated_at = models.DateTimeField(_("invalidada el"), null=True, blank=True)
    created_by = models.ForeignKey(
        Account, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("invitació del compte personal")
        verbose_name_plural = _("invitacions del compte personal")
        constraints = [
            models.CheckConstraint(
                # Format de l'empremta, no cap contrasenya.
                condition=Q(token_hash__regex=r"^[0-9a-f]{64}$"),  # noqa: S106
                name="accountinvitation_token_hash_sha256_hex",
            ),
            models.UniqueConstraint(
                fields=["person"],
                condition=Q(used_at__isnull=True, invalidated_at__isnull=True),
                name="accountinvitation_one_live_per_person",
            ),
        ]

    def __str__(self):
        return f"{self.person_id} {timezone.localdate(self.created_at):%Y-%m-%d}"


class GoogleIdentity(models.Model):
    """Compte de Google enllaçat a un compte personal (T-M01-54; decisió 108, D.2). Només
    l'identificador estable de Google (`sub`): ni el testimoni ni cap altra dada. Un compte de
    Google per compte personal. S'esborra en anonimitzar la persona (`privacy.anonymise`)."""

    account = models.OneToOneField(
        Account, on_delete=models.CASCADE, related_name="google_identity"
    )
    subject = models.CharField(_("identificador de Google"), max_length=255, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("compte de Google enllaçat")
        verbose_name_plural = _("comptes de Google enllaçats")

    def __str__(self):
        return f"Google de {self.account_id}"


class Passkey(models.Model):
    """Clau d'accés (WebAuthn) d'un compte personal (T-M01-55; decisió 108, D.3). Només la clau
    pública, l'identificador de la credencial i el comptador: cap dada biomètrica (l'empremta o
    la cara no surten mai del dispositiu). S'esborren en anonimitzar la persona."""

    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="passkeys")
    name = models.CharField(_("nom"), max_length=60)
    credential_id = models.BinaryField(_("identificador de la credencial"), unique=True)
    public_key = models.BinaryField(_("clau pública"))
    sign_count = models.PositiveBigIntegerField(_("comptador"), default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(_("última entrada"), null=True, blank=True)

    class Meta:
        verbose_name = _("clau d'accés")
        verbose_name_plural = _("claus d'accés")
        ordering = ["created_at"]

    def __str__(self):
        return self.name


class Shortcut(models.Model):
    """Drecera de la pàgina d'inici de l'administració (ENC-154): el nom el posa la persona. Només
    la veu el seu compte (`shortcuts.py`), i s'esborra en anonimitzar la persona."""

    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="shortcuts")
    name = models.CharField(_("nom"), max_length=40)
    path = models.CharField(_("camí intern, amb els filtres"), max_length=500)
    icon = models.CharField(_("icona"), max_length=30)
    position = models.PositiveIntegerField(_("ordre"))

    class Meta:
        verbose_name = _("drecera")
        verbose_name_plural = _("dreceres")
        ordering = ["position", "pk"]

    def __str__(self):
        return self.name


class PinnedTab(models.Model):
    """Pestanya fixada de l'administració (ENC-156): surt a qualsevol ordinador. El títol no es
    desa: el posa el servidor cada cop. Només la veu el seu compte (`tabs.py`)."""

    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="pinned_tabs")
    path = models.CharField(_("camí intern, amb els filtres"), max_length=500)
    position = models.PositiveIntegerField(_("ordre"))

    class Meta:
        verbose_name = _("pestanya fixada")
        verbose_name_plural = _("pestanyes fixades")
        ordering = ["position", "pk"]
        constraints = [
            models.UniqueConstraint(fields=["account", "path"], name="accounts_pinnedtab_once")
        ]

    def __str__(self):
        return self.path
