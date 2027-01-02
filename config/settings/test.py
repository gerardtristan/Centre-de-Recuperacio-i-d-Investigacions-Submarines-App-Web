"""Proves automàtiques. Només dades inventades."""

import atexit
import os
import shutil
import tempfile

from cryptography.fernet import Fernet

# Valor fix només per a les proves: no protegeix res i no s'usa en cap altre entorn.
os.environ.setdefault("DJANGO_SECRET_KEY", "nomes-per-a-proves")
# Clau nova a cada execució: les proves no depenen de cap clau guardada.
os.environ.setdefault("FIELD_ENCRYPTION_KEYS", Fernet.generate_key().decode())
os.environ.setdefault("FILE_ENCRYPTION_KEYS", Fernet.generate_key().decode())
os.environ.setdefault("MANDATE_ENCRYPTION_KEYS", "1:" + Fernet.generate_key().decode())

from .base import *  # noqa: E402, F403

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# Correu en memòria de Django: cap correu surt de les proves.
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

# Fitxers privats en una carpeta temporal, fora del repositori, que s'esborra en acabar les
# proves (T-DX-269: sense esborrar-la, n'havien quedat 5.070, 33 GB, i el disc es va omplir).
PRIVATE_TEST_FILES = tempfile.mkdtemp(prefix="cris-fitxers-proves-")
atexit.register(shutil.rmtree, PRIVATE_TEST_FILES, ignore_errors=True)
STORAGES = {
    **STORAGES,  # noqa: F405
    "private": {
        "BACKEND": "apps.core.files.LocalSignedStorage",
        "OPTIONS": {"location": PRIVATE_TEST_FILES},
    },
}

# Proveïdor de pagaments fals, sense xarxa (T-M05a-03): cap prova surt cap a fora.
PAYMENTS_PROVIDER = "fake"
PAYMENTS_ENVIRONMENT = "sandbox"
PAYMENTS_LIVE_CHARGES_ALLOWED = False

# Com al CI: el .env local no encén «En construcció»; la prova que ho vol ho diu (T-DX-91).
SHOW_UNDER_CONSTRUCTION = False

# Al CI, la base de cada procés és una còpia d'una que ja té les migracions (decisió 127).
if os.environ.get("PROVES_PLANTILLA"):
    DATABASES["default"]["TEST"] = {"TEMPLATE": os.environ["PROVES_PLANTILLA"]}  # noqa: F405
