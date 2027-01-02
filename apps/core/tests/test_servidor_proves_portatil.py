"""Servidor de proves al portàtil (decisió 099; docs/guies/servidor-de-proves-al-portatil.md):
la configuració de proves mai no cobra ni envia correus a fora, i els secrets que es generen al
portàtil són vàlids i es poden llegir tal qual des de Docker Compose."""

import base64
import importlib
import os
import re
import shutil
import subprocess

import pytest
from cryptography.fernet import Fernet
from django.conf import settings
from django.test import override_settings

from apps.accounts.totp import DEMO_TOTP_SECRET
from apps.core import demo_year
from apps.core.management.commands.seed_demo_data import HAS_DATA
from deploy.proves import credencials, genera_secrets


@pytest.fixture
def staging(monkeypatch):
    for name in ("DJANGO_ALLOWED_HOSTS", "DJANGO_CSRF_TRUSTED_ORIGINS", "DJANGO_SSL_REDIRECT"):
        monkeypatch.delenv(name, raising=False)
    return importlib.reload(importlib.import_module("config.settings.staging"))


def test_staging_never_charges_nor_sends_mail_outside(staging):
    assert staging.DEBUG is False
    assert staging.PAYMENTS_PROVIDER == "fake"
    assert staging.PAYMENTS_ENVIRONMENT == "sandbox"
    assert staging.PAYMENTS_LIVE_CHARGES_ALLOWED is False
    assert staging.EMAIL_HOST == "mailpit"
    assert staging.SESSION_COOKIE_SECURE and staging.CSRF_COOKIE_SECURE


def test_staging_ignores_an_outside_mail_host_in_the_environment(monkeypatch):
    """T-F1-01: amb un EMAIL_HOST de fora a l'entorn (com el .env d'un portàtil), el correu
    continua anant a la bústia de proves."""
    monkeypatch.setenv("EMAIL_HOST", "smtp.example.invalid")
    monkeypatch.setenv("EMAIL_PORT", "587")
    staging = importlib.reload(importlib.import_module("config.settings.staging"))
    assert (staging.EMAIL_HOST, staging.EMAIL_PORT) == ("mailpit", 1025)


def test_staging_never_opens_the_under_construction_screens_to_everyone(monkeypatch):
    """ENC-031 (MAN-39): ni amb la variable encesa a l'entorn; només amb DX1, com a producció."""
    monkeypatch.setenv("SHOW_UNDER_CONSTRUCTION", "true")
    staging = importlib.reload(importlib.import_module("config.settings.staging"))
    assert staging.SHOW_UNDER_CONSTRUCTION is False


def test_staging_accepts_only_the_tunnels_and_the_laptop(staging):
    assert staging.ALLOWED_HOSTS == ["localhost", "127.0.0.1", ".trycloudflare.com", ".ts.net"]
    assert staging.CSRF_TRUSTED_ORIGINS == ["https://*.trycloudflare.com", "https://*.ts.net"]
    # Túnel i Caddy: dos salts davant de Django (V-01).
    assert staging.NUM_PROXIES == 2


def test_generated_secrets_are_valid_and_compose_safe():
    first, second = genera_secrets.genera(), genera_secrets.genera()
    for name, value in first.items():
        assert value and "$" not in value and '"' not in value and "\n" not in value, name
        assert value != second[name] or name == "CARD_QR_ACTIVE_KEY", name
    Fernet(first["FIELD_ENCRYPTION_KEYS"])
    Fernet(first["FILE_ENCRYPTION_KEYS"])
    assert first["FILE_ENCRYPTION_KEYS"] != first["FIELD_ENCRYPTION_KEYS"]
    version, key = first["MANDATE_ENCRYPTION_KEYS"].split(":")
    assert version == "1"
    Fernet(key)
    assert first["CARD_QR_KEYS"].startswith("k1:") and len(first["CARD_QR_KEYS"]) > 3 + 32
    totp = first["STAGING_TOTP_SECRET"]
    assert len(totp) >= 32 and totp != DEMO_TOTP_SECRET
    base64.b32decode(totp)
    assert first["DATABASE_URL"] == f"postgres://cris:{first['POSTGRES_PASSWORD']}@db:5432/cris"


def test_the_database_writes_no_query_to_its_log():
    """ENC-153 (RN-M01-110): una consulta, lenta o amb error, porta el text que es busca."""
    path = settings.BASE_DIR / "deploy" / "proves" / "docker-compose.yml"
    compose = path.read_text(encoding="utf-8")
    for option in ("log_statement=none", "log_min_duration_statement=-1",
                   "log_min_error_statement=panic"):  # fmt: skip
        assert f'"-c", "{option}"' in compose


@pytest.mark.skipif(shutil.which("sh") is None, reason="cal un sh")
@pytest.mark.parametrize(
    ("seed_code", "exit_code", "last_order", "message"),
    [
        (0, 0, "manage.py shell", ""),
        (HAS_DATA, 0, "manage.py posa_contrasenya_demo", "La base ja té dades"),
        (1, 1, "manage.py seed_demo_data", "HA FALLAT (codi 1)"),
        (137, 137, "manage.py seed_demo_data", "s'ha acabat la memòria"),
    ],
)
def test_a_failed_load_is_never_taken_for_a_loaded_database(
    tmp_path, seed_code, exit_code, last_order, message
):
    """Només el codi `HAS_DATA` vol dir que la base ja té dades; qualsevol altre atura l'arrencada
    i l'aplicació no se serveix buida."""
    fake = tmp_path / "python"
    fake.write_bytes(
        b'#!/bin/sh\necho "$1 $2" >> ordres.txt\n'
        b'if [ "$2" = seed_demo_data ]; then exit %d; fi\n' % seed_code
    )
    fake.chmod(0o755)
    result = subprocess.run(  # noqa: S603
        [shutil.which("sh"), str(settings.BASE_DIR / "deploy/proves/entrypoint.sh"), "carrega"],
        cwd=tmp_path, env={**os.environ, "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}"},
        capture_output=True, encoding="utf-8", check=False,
    )  # fmt: skip
    assert result.returncode == exit_code
    assert (tmp_path / "ordres.txt").read_text().splitlines()[-1] == last_order
    assert message in result.stdout


def test_nothing_is_served_until_the_load_ends_well():
    """La càrrega és un contenidor a part que no torna a començar sol; l'aplicació i la cua
    l'esperen sense cap límit de temps."""
    path = settings.BASE_DIR / "deploy" / "proves" / "docker-compose.yml"
    compose = path.read_text(encoding="utf-8")
    services = dict(re.findall(r"^  (\w+):\n((?:    .*\n|\n)+)", compose, re.M))
    assert 'restart: "no"' in services["carrega"]
    waits = "      carrega:\n        condition: service_completed_successfully\n"
    assert waits in services["web"] and waits in services["worker"]


def test_the_laptop_script_shows_every_demo_account_and_saves_the_password_locally():
    """La contrasenya curta es demana i es queda a `local/` (fora del repositori); els dotze
    comptes que ensenya l'script són els de la guia."""
    folder = settings.BASE_DIR / "deploy" / "proves"
    script = (folder / "arrenca.ps1").read_text(encoding="utf-8")
    accounts = [row["Usuari"] for row in demo_year.table("2.1")]
    assert len(accounts) == 12
    assert [name for name in accounts if name not in script] == []
    assert "Desa 'demo.env' @(\"DEMO_PASSWORD=$curta\")" in script
    assert "local/" in (folder / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "local/demo.env" in (folder / "docker-compose.yml").read_text(encoding="utf-8")


def test_the_access_email_shows_the_short_password(mailoutbox):
    with override_settings(
        SETTINGS_MODULE="config.settings.staging",
        DEMO_DATA_ALLOWED=True,
        STAGING_TOTP_SECRET="A" * 32,
        DEMO_PASSWORD="curta",  # noqa: S106
    ):
        credencials.envia()
    body = mailoutbox[0].body
    assert "per a tothom: curta" in body
    assert "comunicacio-demo  (Responsable de comunicació)" in body
