"""Configuració comuna a tots els entorns.

Tots els valors sensibles surten de variables d'entorn (o d'un fitxer .env local,
que mai va al repositori). Vegeu .env.example.
"""

from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env()
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("DJANGO_SECRET_KEY")
DEBUG = env.bool("DJANGO_DEBUG", default=False)
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=[])

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.postgres",  # la cerca sense accents dels llistats (`__unaccent`, ENC-120)
    # Plantilles dels ginys de Django, que `templates/django/forms/` pot substituir (CF3d).
    "django.forms",
    # Cua de tasques sobre PostgreSQL (decisió 012). Abans de les apps que hi registren tasques.
    "procrastinate.contrib.django",
    "apps.core",
    "apps.accounts",
    "apps.members",
    "apps.grants",
    "apps.invoicing",
    "apps.payments",
    "apps.treasury",
    "apps.licences",
    "apps.margins",
    # Mòdul 02, Activitats (cursos i sortides): de moment, el catàleg (T-M02-02).
    "apps.activities",
    "apps.equipment",
    "apps.previews",
    "apps.expenses",
    "apps.website",
    "apps.dashboard",  # 08: dashboard (T-M08-02)
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    # Després de la sessió i abans de Common (decisió 061).
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    # Tota vista exigeix sessió; les públiques es declaren amb @login_not_required.
    "apps.accounts.middleware.LoginRequiredMiddleware",
    # Importats de Cluber: acceptar les polítiques a la primera entrada (079, A-27; T-M01-25).
    "apps.members.policies.ImportedPoliciesMiddleware",
    # El menú marca «Cursos» o «Activitats» a les pantalles d'una activitat (ENC-143).
    "apps.activities.middleware.ActivityKindMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    # `DENY`, tret de les pantalles que es poden obrir de costat (ENC-175). El de Django va a fora:
    # respecta el que ha dit el nostre i, si no ha dit res, posa `DENY`.
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.accounts.frames.FrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.template.context_processors.i18n",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                # Menú de l'administració segons els permisos del compte (T-M01-46).
                "apps.accounts.navigation.admin_navigation",
                # Marca de versió del peu, només a la demo i al servidor de proves (T-DX-316).
                "apps.core.version.version_stamp",
            ],
        },
    },
]

# Els formularis es pinten amb el motor de plantilles del projecte: així `templates/django/forms/`
# substitueix les plantilles dels ginys de Django (CF3d: l'opció buida dels desplegables).
FORM_RENDERER = "django.forms.renderers.TemplatesSetting"

# Una sola base de dades PostgreSQL. Format: postgres://usuari:contrasenya@host:port/nom
DATABASES = {"default": env.db("DATABASE_URL")}

# Compte personal o d'administrador, lligat al perfil únic de la persona (spec 00, RN-11).
AUTH_USER_MODEL = "accounts.Account"

# V-01: mínim 12 caràcters; es rebutgen les habituals i les semblants a l'identificador.
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
        "OPTIONS": {"user_attributes": ("login", "notification_email")},
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 12},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LOGIN_URL = "accounts:login"

# Entrada d'administració separada, en una ruta discreta (arquitectura §5).
ADMIN_URL_PATH = env("ADMIN_URL_PATH", default="gestio").strip("/")
TOTP_ISSUER_NAME = env("TOTP_ISSUER_NAME", default="C.R.I.S.")

# Pagaments (05a; decisió 043). Sense proveïdor configurat no es pot cobrar res. Amb l'entorn
# real («live»), cap cobrament sense PAYMENTS_LIVE_CHARGES_ALLOWED, que només s'activa al nivell 2
# amb l'autorització de la junta (RN-M05a-11; decisió 025).
PAYMENTS_PROVIDER = env("PAYMENTS_PROVIDER", default="")
PAYMENTS_ENVIRONMENT = env("PAYMENTS_ENVIRONMENT", default="sandbox")
PAYMENTS_LIVE_CHARGES_ALLOWED = env.bool("PAYMENTS_LIVE_CHARGES_ALLOWED", default=False)
# Decisió 092: el proveïdor i el banc ficticis no arrenquen on això és cert (producció, prod.py).
FAKE_INTEGRATIONS_FORBIDDEN = False

# T-M01-56 (108, D.3): entrar al compte personal amb un enllaç d'un sol ús pel correu, sense
# contrasenya. Autenticació (D2): apagat fins que el responsable ho decideixi (P-707). Mai per a
# l'entrada d'administració.
PERSONAL_EMAIL_LOGIN_ENABLED = env.bool("PERSONAL_EMAIL_LOGIN_ENABLED", default=False)
# T-M01-54 (108, D.2): «Continua amb Google» per als comptes personals. Sense les dues variables no
# surt el botó ni respon cap ruta, encara que l'ajust `accounts.google_login_enabled` estigui encès.
GOOGLE_OIDC_CLIENT_ID = env("GOOGLE_OIDC_CLIENT_ID", default="")
GOOGLE_OIDC_CLIENT_SECRET = env("GOOGLE_OIDC_CLIENT_SECRET", default="")
# Claus d'accés (T-M01-55): el domini i els orígens; buits, els de la petició.
WEBAUTHN_RP_ID = env("WEBAUTHN_RP_ID", default="")
WEBAUTHN_ORIGINS = env.list("WEBAUTHN_ORIGINS", default=[])

# Prefix de les referències de transferència (RN-T20, VC-10): d'1 a 12 majúscules o xifres.
TRANSFER_REFERENCE_PREFIX = env("TRANSFER_REFERENCE_PREFIX", default="CRIS")
# VC-09, només a l'entorn: canviar on paguen els socis és un risc de frau (#valors-configurables)
CLUB_IBAN_TRANSFERENCIES = env("CLUB_IBAN_TRANSFERENCIES", default="")

# Pantalles «En construcció» (T-DX-03; design-system §6.9): disseny i contingut d'exemple, sense
# cap ruta que escrigui. Encès, les veu tothom (local). Apagat (servidor de proves i producció),
# només els comptes d'administrador amb el permís core.under_construction.view (P-90, resposta C).
SHOW_UNDER_CONSTRUCTION = env.bool("SHOW_UNDER_CONSTRUCTION", default=False)

# Marca de versió al peu (T-DX-316; design-system §6.35): el commit curt i la data, perquè
# qui prova la demo sàpiga quina versió veu. Apagada a producció; el servidor de proves l'encén.
# El commit i la data els posa qui desplega (`APP_COMMIT`, `APP_BUILT_AT`); sense commit, res.
SHOW_VERSION_STAMP = env.bool("SHOW_VERSION_STAMP", default=False)
APP_COMMIT = env("APP_COMMIT", default="")
APP_BUILT_AT = env("APP_BUILT_AT", default="")

# Adreça pública de la plataforma, per als enllaços dels correus (verificació i recuperació):
# la cua no té cap petició d'on treure-la. Domini: decisió 019.
PUBLIC_SITE_URL = env("PUBLIC_SITE_URL", default="http://localhost:8000").rstrip("/")

# Claus de xifratge dels camps sensibles (Fernet). La primera xifra; totes desxifren.
FIELD_ENCRYPTION_KEYS = env.list("FIELD_ENCRYPTION_KEYS")
# Claus dels fitxers privats xifrats (051 i 104; `apps/core/crypto.py`), pròpies i amb la mateixa
# rotació. Sense cap clau, aquests fitxers no es desen (no hi ha clau per defecte).
FILE_ENCRYPTION_KEYS = env.list("FILE_ENCRYPTION_KEYS", default=[])

# Claus del QR del carnet (079, RN-M01-85; `apps/members/card_keys.py`): «identificador:clau»
# separades per comes, i l'identificador de la que es fa servir per emetre. Sense cap, en local
# i a les proves se'n deriva una de `SECRET_KEY`; producció les exigeix (prod.py).
CARD_QR_KEYS = env.list("CARD_QR_KEYS", default=[])
CARD_QR_ACTIVE_KEY = env("CARD_QR_ACTIVE_KEY", default="")
CARD_QR_KEYS_REQUIRED = False

# Claus de l'IBAN del mandat (044; `apps/payments/crypto.py`): «versió:clau» separades per comes;
# xifra la de versió més alta. Sense cap clau no es pot xifrar cap IBAN (no hi ha clau per defecte).
MANDATE_ENCRYPTION_KEYS = env.list("MANDATE_ENCRYPTION_KEYS", default=[])

# Signatura del mandat al compte personal (T-M05a-09). Apagada per defecte: no s'encén a
# producció fins que la junta aprovi el text del mandat i el correu G3 (T-M05a-01; D2).
MANDATE_SIGNING_ENABLED = env.bool("MANDATE_SIGNING_ENABLED", default=False)
# T-M01-22c (085, A-1; P-416): exportació RGPD amb les notes de l'administració revisades.
# Lliurar-les no es pot desfer: apagat fins que el propietari ho digui (D2).
GDPR_ADMIN_NOTES_EXPORT_ENABLED = env.bool("GDPR_ADMIN_NOTES_EXPORT_ENABLED", default=False)
# ENC-021 (P-1044 A, decisió 128): esborrar el responsable d'una sol·licitud d'ajut oberta. Es queda
# apagat: l'esborrat no s'aprova fins que la sol·licitud té una altra persona responsable.
GRANTS_ERASE_OPEN_RESPONSIBLE_ALLOWED = env.bool(
    "GRANTS_ERASE_OPEN_RESPONSIBLE_ALLOWED", default=False
)
# ENC-041 (P-1074): destruir el PDF de les factures d'una persona esborrada quan venç el termini
# legal. No es pot desfer: apagat fins que el propietari ho digui (D2).
EXPIRED_INVOICE_PDFS_DESTROY_ENABLED = env.bool(
    "EXPIRED_INVOICE_PDFS_DESTROY_ENABLED", default=False
)
# ENC-052 i ENC-064 (P-1075 A, decisió 130; P-1210 A i P-1211 A, decisió 131): substituir per una
# referència el nom i el NIF dels proveïdors i dels clients que són persones, també al registre
# d'activitat, i destruir els documents que els porten, passat el termini legal. ENC-101 (P-1235 A,
# decisió 132): també el concepte de les línies de l'extracte del banc i el pagador d'«Altres
# ingressos». ENC-113 (P-1263 A i P-1264 A, decisió 133): també el motiu escrit en excloure una
# línia de l'extracte, el comprovant d'un pagament a mà i el document d'un «Altre ingrés». No es pot
# desfer: apagat fins que el propietari ho digui.
EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED = env.bool(
    "EXPIRED_THIRD_PARTY_IDENTITY_DESTROY_ENABLED", default=False
)
# ENC-101 (P-1234 C, decisió 132): substituir per la referència els motius escrits a mà dels
# registres econòmics d'una persona esborrada, també al registre d'activitat, passat el termini
# legal. No es pot desfer: apagat fins que el propietari ho digui.
EXPIRED_ECONOMIC_REASONS_DESTROY_ENABLED = env.bool(
    "EXPIRED_ECONOMIC_REASONS_DESTROY_ENABLED", default=False
)
# ENC-053 (P-1077 A, decisió 130): destruir l'IBAN i el titular d'un mandat que ja no val quan venç
# el termini. No es pot desfer: apagat fins que el propietari ho digui (D2; checklist H8).
EXPIRED_MANDATE_DATA_DESTROY_ENABLED = env.bool(
    "EXPIRED_MANDATE_DATA_DESTROY_ENABLED", default=False
)
# Cobrament automàtic de les quotes amb la targeta guardada (T-M05b-15). Apagat per defecte: es
# pot guardar la targeta i triar-la, però la tasca diària no cobra res fins que s'encén, amb el
# proveïdor real verificat (P-44, P-45).
SAVED_CARD_AUTO_CHARGE_ENABLED = env.bool("SAVED_CARD_AUTO_CHARGE_ENABLED", default=False)
# Identificador de creditor SEPA del club (RN-M05a-04): el dona el banc (P-45 punt 5). Buit, la
# pantalla mostra la marca [A verificar] i no es pot signar.
SEPA_CREDITOR_IDENTIFIER = env("SEPA_CREDITOR_IDENTIFIER", default="")
# Minuts després dels quals signar torna a demanar la contrasenya (RN-M05a-12, VC-12, S-M05a-12).
MANDATE_REAUTH_MINUTES = env.int("MANDATE_REAUTH_MINUTES", default=15)

# Servidor de proves (decisions 090 i 099; docs/guies/servidor-de-proves-al-portatil.md).
# Només el posa a cert config/settings/staging.py: deixa córrer `seed_demo_data` amb DEBUG
# apagat, contra la base del servidor de proves, i amb un secret TOTP propi del servidor en lloc
# del de prova (RN-M01-84).
DEMO_DATA_ALLOWED = False
DEMO_DATA_DB_HOSTS: list[str] = []
STAGING_TOTP_SECRET = ""
# Contrasenya curta de tots els comptes de `seed_demo_data --conjunt any`: només la llegeixen dev i
# staging. Mai al repositori; buida, la contrasenya de proves única.
DEMO_PASSWORD = ""

# Proxies de confiança davant de Django: decideix d'on es llegeix l'IP d'origen
# per al límit d'intents (V-01). 0 = connexió directa.
NUM_PROXIES = env.int("DJANGO_NUM_PROXIES", default=0)

# Formulari «Fer-se soci» (T-M01-13): llindars acceptats pel responsable com a valors inicials
# configurables (Q-040 de la 072, 09/11/2026).
# Per origen: com a màxim N sol·licituds en M minuts; en arribar-hi, limitat M minuts més. Per
# destinatari: com a màxim N rebuts en 24 hores. Els terminis no poden passar de 24 hores, el
# que es conserven les peticions (`apps/accounts/limits.py`, RETENTION).
JOIN_FORM_ORIGIN_MAX = env.int("JOIN_FORM_ORIGIN_MAX", default=5)
JOIN_FORM_ORIGIN_MINUTES = env.int("JOIN_FORM_ORIGIN_MINUTES", default=60)
JOIN_FORM_RECIPIENT_MAX_PER_DAY = env.int("JOIN_FORM_RECIPIENT_MAX_PER_DAY", default=3)

# Decisió 061: el català és l'única llengua activa i la de reserva. No s'hi afegeix cap llengua
# sense les seves traduccions revisades (P-49).
LANGUAGE_CODE = "ca"
LANGUAGES = [("ca", "Català")]
LOCALE_PATHS = [BASE_DIR / "locale"]
TIME_ZONE = "Europe/Madrid"
USE_I18N = True
USE_TZ = True

# Correu (annex A de la spec 00; decisions 004, 019 i 042). El transport és SMTP estàndard, que
# ofereixen tant Brevo com Scaleway Transactional Email: canviar de proveïdor és canviar aquestes
# variables. Les credencials només surten de l'entorn. Per defecte, la bústia de proves local
# (Mailpit al port 1025); producció les exigeix totes.
EMAIL_BACKEND = env("EMAIL_BACKEND", default="django.core.mail.backends.smtp.EmailBackend")
EMAIL_HOST = env("EMAIL_HOST", default="localhost")
EMAIL_PORT = env.int("EMAIL_PORT", default=1025)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=False)
EMAIL_TIMEOUT = env.int("EMAIL_TIMEOUT", default=30)
# Remitent: l'adreça del club, cris@cris1954.cat, que també rep les respostes (decisió 116, que
# substitueix el cris.es de la 085). El proveïdor de correu ha de tenir cris1954.cat autenticat
# (SPF i DKIM): condició de producció.
# El nom que es mostra es canvia amb la mateixa variable: "Nom <adreça>".
EMAIL_FROM_TRANSACCIONAL = env("EMAIL_FROM_TRANSACCIONAL", default="C.R.I.S. <cris@cris1954.cat>")
# NIF del club (decisió 132): surt al carnet i als rebuts, i ha de ser el dels textos legals.
CLUB_TAX_ID = env("CLUB_TAX_ID", default="G61454070")
EMAIL_REPLY_TO = env("EMAIL_REPLY_TO", default="cris@cris1954.cat")
DEFAULT_FROM_EMAIL = EMAIL_FROM_TRANSACCIONAL
SERVER_EMAIL = EMAIL_FROM_TRANSACCIONAL
# Intents d'enviament d'un correu abans de donar-lo per fallit (i esborrar-ne el cos).
EMAIL_MAX_ATTEMPTS = env.int("EMAIL_MAX_ATTEMPTS", default=5)
# Límit diari del proveïdor, sumant totes les categories (RN-A3), i la part que el butlletí no
# pot gastar perquè es reserva per als transaccionals (RN-A4, V-07). Els dies són en hora local.
EMAIL_DAILY_LIMIT = env.int("EMAIL_DAILY_LIMIT", default=300)
EMAIL_TRANSACTIONAL_RESERVE = env.int("EMAIL_TRANSACTIONAL_RESERVE", default=100)
# Un sol avís al dia quan els enviaments arriben a aquest percentatge del límit (RN-A6). El rep
# només l'administrador (decisió 081, punt 21). Aquí, per a desenvolupament i proves, no hi ha
# cap adreça per defecte i l'avís només queda al registre d'activitat; producció hi posa la del
# club (prod.py, decisió 084).
EMAIL_ALERT_THRESHOLD_PCT = env.int("EMAIL_ALERT_THRESHOLD_PCT", default=80)
EMAIL_ALERT_TO = env.list("EMAIL_ALERT_TO", default=[])
# Avisos de venciment de llicències que la cua posa al correu en cada tasca (RN-M06-12, VC-43):
# així cap tasca no en genera centenars de cop. És tècnic, no de negoci [A validar: informàtica].
LICENCE_REMINDER_BATCH_SIZE = env.int("LICENCE_REMINDER_BATCH_SIZE", default=50)
# Segons que el dashboard guarda les xifres d'un panell, compartides per a tots els comptes
# (RN-M08-09; M08-6: tècnic, entorn). Només xifres, mai dades personals.
DASHBOARD_CACHE_SECONDS = env.int("DASHBOARD_CACHE_SECONDS", default=300)

# Fitxers privats (annex B de la spec 00; decisió 005; V-08). Fora de producció, un
# emmagatzematge local que imita Scaleway; producció hi posa Scaleway (prod.py).
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    "private": {
        "BACKEND": "apps.core.files.LocalSignedStorage",
        "OPTIONS": {"location": BASE_DIR / "var" / "fitxers-privats"},
    },
}
PRIVATE_FILES_LOCAL_ALLOWED = True
# Durada de les URL signades: 5 minuts (V-08).
PRIVATE_FILES_SIGNED_URL_TTL = env.int("S3_SIGNED_URL_TTL_SECONDS", default=300)
# Mida màxima d'un fitxer pujat: 10 MB (V-08 de la spec 00; la checklist C10 només demana
# que estigui limitada).
UPLOAD_MAX_BYTES = env.int("UPLOAD_MAX_BYTES", default=10 * 1024 * 1024)
# Perfil del CSV de l'extracte bancari (T-M00-01). Supòsit fins que el banc doni una mostra
# anonimitzada (P-45 punt 10, S-M04-03; P-89): noms de les columnes de la capçalera (sense
# distingir majúscules; «balance» buit si no n'hi ha), separador, data i separador decimal.
BANK_STATEMENT_CSV_PROFILE = {
    "delimiter": ";",
    "date": "Data",
    "date_format": "%d/%m/%Y",
    "concept": "Concepte",
    "amount": "Import",
    "balance": "Saldo",
    "decimal": ",",
}
# Dies que es conserva una exportació RGPD abans d'esborrar-la (V-08).
GDPR_EXPORT_RETENTION_DAYS = env.int("GDPR_EXPORT_RETENTION_DAYS", default=7)

STATIC_URL = "/static/"
# Els logotips es serveixen des d'assets/marca/, sense una segona còpia (T-M01-38).
STATICFILES_DIRS = [BASE_DIR / "static", ("marca", BASE_DIR / "assets" / "marca")]
STATIC_ROOT = BASE_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
X_FRAME_OPTIONS = "DENY"

# Esdeveniments de seguretat (entrades, bloquejos). Fins a la T-M01-07 només van al registre
# del servidor; mai hi surten contrasenyes, codis ni secrets.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {"cris.security": {"handlers": ["console"], "level": "INFO"}},
}
