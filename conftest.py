"""Fixtures comunes de les proves. Només dades inventades."""

import json
import os
import threading
import time
import zlib
from bisect import bisect
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from functools import cache
from itertools import accumulate
from pathlib import Path
from unittest import mock

import pytest
from django.apps import apps
from django.core.management.color import no_style
from django.db import connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.middleware import csrf
from django.test import TransactionTestCase

from apps.accounts.models import Account
from apps.accounts.sessions import AREA_SESSION_KEY, AUTH_AT_SESSION_KEY
from apps.core.models import Person

# El testimoni CSRF és a l'atzar i surt a cada pàgina: amb tot l'alfabet, a vegades hi havia un
# nom curt («Ana», «Mar») i fallava la prova que comprova que aquell nom no hi surt.
csrf.CSRF_ALLOWED_CHARS = "jkqwxz"

PASSWORD = "contrasenya-de-proves-1954"  # noqa: S105 (dada inventada de proves)
# Quan una prova necessita una segona o una tercera contrasenya (canviar-la, dues peticions
# alhora). Inventades i identificables pel mateix prefix; no són cap secret (CLAUDE.md).
NEW_PASSWORD = "contrasenya-de-proves-1954-nova"  # noqa: S105 gitleaks:allow (2a contrasenya de proves)
OTHER_PASSWORD = "contrasenya-de-proves-1954-altra"  # noqa: S105 gitleaks:allow (3a contrasenya de proves)


# Segons de cada fitxer lent, mesurats al CI, i els de la resta junts (decisió 127).
WEIGHTS = json.loads((Path(__file__).parent / "tools" / "pesos_proves.json").read_text("utf-8"))
if WEIGHTS["resta"] <= 0:  # les proves que no són a la llista podrien no ser a cap part
    raise ValueError("tools/pesos_proves.json: «resta» ha de ser més gran que 0")


@cache
def _parts(total):
    """({fitxer lent: part}, límits de la resta). Els fitxers lents, del que més tarda al que menys,
    cadascun sencer a la part que fins llavors té menys feina; la resta omple el que falta a cada
    part per arribar on la que més en té."""
    load, slow = [0] * total, {}
    for file, seconds in sorted(WEIGHTS["fitxers"].items(), key=lambda entry: (-entry[1], entry)):
        slow[file] = load.index(min(load))
        load[slow[file]] += seconds
    level = max((sum(load) + WEIGHTS["resta"]) / total, *load)
    return slow, list(accumulate(level - seconds for seconds in load))


def in_part(nodeid, part):
    """El repartiment del CI en parts (decisió 127): «2/3» és la segona de tres. Surt del nom de la
    prova: cada una és en una part i només en una, i una de nova hi entra sola. Els fitxers lents
    hi van sencers, i així les dades que carreguen es carreguen un sol cop."""
    number, total = map(int, part.split("/"))
    file, code = nodeid.partition("::")[0], zlib.crc32(nodeid.encode())
    if "/e2e/" in file:  # tenen les seves parts al CI, i cap fitxer hi tarda prou per pesar-lo
        return code % total == number - 1
    slow, room = _parts(total)
    if file in slow:
        return slow[file] == number - 1
    return bisect(room, code / 2**32 * room[-1]) == number - 1


def may_be_in_part(file, part):
    """Si alguna prova del fitxer pot ser a la part."""
    number, total = map(int, part.split("/"))
    slow, room = _parts(total)
    if "/e2e/" in file:
        return True
    return slow[file] == number - 1 if file in slow else room[number - 1] > [0, *room][number - 1]


def pytest_ignore_collect(collection_path, config):
    """Un fitxer sense cap prova de la part no cal ni llegir-lo: la part de l'any de dades només en
    llegeix un, i no els centenars que passen les altres."""
    part = os.environ.get("PROVES_PART")
    if part and collection_path.name.startswith("test_"):
        file = collection_path.relative_to(config.rootpath).as_posix()
        return None if may_be_in_part(file, part) else True


def pytest_collection_modifyitems(items):
    if part := os.environ.get("PROVES_PART"):
        items[:] = [item for item in items if in_part(item.nodeid, part)]
    # Els fitxers lents, primer: si en quedés un per al final, la part s'esperaria només per ell.
    items.sort(key=lambda item: -WEIGHTS["fitxers"].get(item.nodeid.partition("::")[0], 0))


@pytest.fixture
def make_person(db):
    def make(first_name="Anna", last_name="Puig", **fields):
        return Person.objects.create(
            first_name=first_name, last_name=last_name, origin=Person.Origin.WEB, **fields
        )

    return make


@pytest.fixture
def personal_account(make_person):
    account = Account.objects.create_personal(make_person(), "anna@example.org", PASSWORD)
    account.status = Account.Status.ACTIVE
    account.save()
    return account


@pytest.fixture
def admin_account(make_person):
    return Account.objects.create_admin(
        make_person("Joan", "Vila"), "joan.vila", PASSWORD, notification_email="joan@example.org"
    )


def _integer_pk_tables():
    tables = []
    for model in apps.get_models(include_auto_created=True):
        pk = model._meta.pk
        if pk.get_internal_type() in {"AutoField", "BigAutoField", "SmallAutoField"}:
            tables.append((model._meta.db_table, pk.column))
    return sorted(set(tables))


def send_new_invitations():
    """ENC-140: fa la feina de la cua que convida qui no és soci a crear el compte."""
    from procrastinate.contrib.django.models import ProcrastinateJob

    from apps.accounts import tasks

    for job in ProcrastinateJob.objects.filter(task_name="accounts.invite_new").order_by("pk"):
        if set(job.args) != {"person_id"}:  # cap dada personal a la cua
            raise RuntimeError(job.args)
        tasks.invite_new(**job.args)


class CommittedDataTestCase(TransactionTestCase):
    """Proves de concurrència amb PostgreSQL real: les dades es confirmen de debò perquè els
    fils, cadascun amb la seva connexió, les vegin.

    És un `TransactionTestCase` perquè pytest-django prepari la base de dades de proves, però
    sense el TRUNCATE de la neteja, que els disparadors del registre d'activitat (T-M01-07)
    impedeixen. En acabar, s'esborren les files noves de cada taula dins d'una sola transacció,
    amb els disparadors de l'usuari desactivats només dins d'aquesta transacció (ALTER TABLE és
    transaccional a PostgreSQL). No toca les dades de les migracions (rols, matriu, «General»).

    Dues condicions: (1) tota clau forana s'ha de poder ajornar (DEFERRABLE), perquè l'ordre dels
    DELETE és alfabètic; les que crea Django ja ho són i les compostes amb RunSQL ho han de
    declarar (members/0001). Les de la cua (procrastinate) no, però l'ordre ja els va bé, llevat
    de `procrastinate_periodic_defers`, que cap prova no crea. (2) Només s'esborren les files
    noves: una prova que modifiqui una fila de les migracions (per exemple, el comptador de
    números) l'ha de deixar com estava.

    Desfer i refer migracions també torna a crear les files de les migracions, amb claus noves, i
    la neteja se les enduria (ENC-079). Per això, la primera vegada que la prova en mou alguna, se
    n'ha guardat abans una còpia, i la neteja comença per tornar-la a posar.
    """

    @classmethod
    def _fixture_setup(cls):
        # Es crida abans de cada prova (Django 5.2 el declara mètode de classe).
        cls._tables, cls._start = committed_snapshot()
        cls._copy = {}
        migrate = MigrationExecutor.migrate

        def copy_and_migrate(executor, *args, **kwargs):
            cls._copy = cls._copy or copy_rows()
            return migrate(executor, *args, **kwargs)

        cls._patch = mock.patch.object(MigrationExecutor, "migrate", copy_and_migrate)
        cls._patch.start()

    def _fixture_teardown(self):
        self._patch.stop()
        if self._copy:
            restore_rows(self._copy)
        delete_committed_rows(self._tables, self._start)


PRIVATE_FILES = "core_privatefile"


def _max_ids(tables):
    """La clau més alta de cada taula que existeix (amb les migracions desfetes, n'hi falten)."""
    existing = set(connection.introspection.table_names())
    out = {}
    with connection.cursor() as cursor:
        for table, column in tables:
            if table in existing:
                cursor.execute(f'SELECT COALESCE(MAX("{column}"), 0) FROM "{table}"')  # noqa: S608
                out[table] = cursor.fetchone()[0]
    return out


def committed_snapshot():
    """Taules amb clau entera i el seu valor màxim abans de la prova (`CommittedDataTestCase` i
    proves e2e, on el servidor en viu té la seva connexió i les dades s'han de confirmar)."""
    # Protecció: mai fora de la base de dades de proves.
    if not connection.settings_dict["NAME"].startswith("test_"):
        raise RuntimeError("Aquestes proves només s'executen a la base de proves.")
    tables = _integer_pk_tables()
    start = _max_ids(tables)
    with connection.cursor() as cursor:
        # Els fitxers privats tenen la clau en UUID: es guarden els que ja hi eren (P-12b, un
        # pagament hi apunta i s'esborren tots dos a la mateixa transacció).
        cursor.execute("SELECT id FROM core_privatefile")
        start[PRIVATE_FILES] = [row[0] for row in cursor.fetchall()]
    return tables, start


@contextmanager
def _triggers_off(tables):
    """Un cursor dins d'una transacció sense els disparadors de l'usuari a `tables`."""
    with transaction.atomic(), connection.cursor() as cursor:
        # Primer es desactiven tots: un ALTER TABLE no es pot fer amb comprovacions de
        # claus foranes pendents a la mateixa taula.
        for table in tables:
            cursor.execute(f'ALTER TABLE "{table}" DISABLE TRIGGER USER')
        # Les restriccions diferibles que es comproven a l'instant (members/0001) esperen
        # al final: l'ordre dels DELETE no segueix el de les claus foranes.
        cursor.execute("SET CONSTRAINTS ALL DEFERRED")
        yield cursor
        cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")
        for table in tables:
            cursor.execute(f'ALTER TABLE "{table}" ENABLE TRIGGER USER')


def delete_committed_rows(tables, start):
    """Esborra les files noves de cada taula dins d'una sola transacció (vegeu
    `CommittedDataTestCase`)."""
    with _triggers_off([table for table, _ in tables]) as cursor:
        for table, column in tables:
            cursor.execute(
                f'DELETE FROM "{table}" WHERE "{column}" > %s',  # noqa: S608
                [start[table]],
            )
        cursor.execute(
            "DELETE FROM core_privatefile WHERE NOT (id = ANY(%s))", [start[PRIVATE_FILES]]
        )
        cursor.execute("DELETE FROM django_session")


def copy_rows():
    """{(taula, columnes): files} de tota la base. Les columnes hi van pel nom: refer una migració
    en pot canviar l'ordre. Les migracions del projecte no toquen les taules de la cua."""
    rows = {}
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT table_name, string_agg(quote_ident(column_name), ', ' ORDER BY column_name) "
            "FROM information_schema.columns JOIN information_schema.tables "
            "USING (table_schema, table_name) WHERE table_schema = current_schema() "
            "AND table_type = 'BASE TABLE' AND is_generated = 'NEVER' "
            "AND table_name <> 'django_migrations' AND table_name NOT LIKE 'procrastinate%' "
            "GROUP BY table_name"
        )
        for table, columns in cursor.fetchall():
            with cursor.copy(f'COPY "{table}" ({columns}) TO STDOUT') as copy:
                rows[table, columns] = b"".join(copy)
    return rows


def restore_rows(rows):
    """Deixa cada taula amb les files de `copy_rows` i prou."""
    with _triggers_off([table for table, _ in rows]) as cursor:
        for table, _ in rows:
            cursor.execute(f'DELETE FROM "{table}"')  # noqa: S608
        for (table, columns), data in rows.items():
            with cursor.copy(f'COPY "{table}" ({columns}) FROM STDIN') as copy:
                copy.write(data)
        # Refer una taula en torna a començar el comptador de claus: ha de seguir després d'elles.
        tables = {table for table, _ in rows}
        models = [
            m for m in apps.get_models(include_auto_created=True) if m._meta.db_table in tables
        ]
        for sql in connection.ops.sequence_reset_sql(no_style(), models):
            cursor.execute(sql)


def run_together(functions):
    """Executa les funcions alhora, cadascuna en un fil amb la seva connexió, i en torna els
    resultats en el mateix ordre. Una barrera les fa començar al mateix moment."""
    barrier = threading.Barrier(len(functions))

    def run(function):
        try:
            barrier.wait()
            return function()
        finally:
            connection.close()

    with ThreadPoolExecutor(max_workers=len(functions)) as pool:
        return list(pool.map(run, functions))


@pytest.fixture
def login_as(client):
    """Obre una sessió com si s'hagués entrat per l'entrada indicada (sense passar pel
    formulari): per a les proves que no són de l'entrada mateixa."""

    def login(account, area):
        client.force_login(account)
        session = client.session
        session[AREA_SESSION_KEY] = area
        session[AUTH_AT_SESSION_KEY] = time.time()
        session.save()
        return client

    return login


def run_with_production_settings(code, extra_env=None):
    """Executa `code` amb la configuració de producció en un procés a part, amb valors de mostra
    generats aquí (cap secret real). No envia res ni toca cap base."""
    import os
    import secrets
    import subprocess
    import sys

    from cryptography.fernet import Fernet
    from django.conf import settings

    # Sense les variables de qui executa les proves que canviarien el resultat.
    env = {
        k: v
        for k, v in os.environ.items()
        if k != "EMAIL_ALERT_TO" and not k.startswith("ERROR_TRACKING")
    }
    env.update(
        {
            "DJANGO_SETTINGS_MODULE": "config.settings.prod",
            "DJANGO_SECRET_KEY": secrets.token_urlsafe(50),
            "FIELD_ENCRYPTION_KEYS": Fernet.generate_key().decode(),
            "MANDATE_ENCRYPTION_KEYS": "1:" + Fernet.generate_key().decode(),
            "CARD_QR_KEYS": f"ci:{secrets.token_urlsafe(32)}",
            "CARD_QR_ACTIVE_KEY": "ci",
            "DJANGO_ALLOWED_HOSTS": "cris1954.cat",
            "EMAIL_HOST": "smtp.example.invalid",
            "EMAIL_HOST_USER": "proves",
            "EMAIL_HOST_PASSWORD": PASSWORD,
            "S3_BUCKET_FITXERS": "cris-ci",
            "S3_ENDPOINT_URL": "https://s3.example.invalid",
            "S3_ACCESS_KEY_ID": "proves",
            "S3_SECRET_ACCESS_KEY": PASSWORD,
            **(extra_env or {}),
        }
    )
    env.setdefault("DATABASE_URL", "postgres://cris:cris-ci@localhost:5432/cris")
    return subprocess.run(  # noqa: S603 (ordre fixa de les proves)
        [sys.executable, "-c", code],
        cwd=settings.BASE_DIR,
        env=env,
        capture_output=True,
        text=True,
        # Al portàtil carregat triga de 45 a més de 110 s: 2 s de processador i la resta, llegir
        # els mòduls del disc (mesurat el 22/12/2026). No es penja; si ho fa, aquí s'acaba.
        timeout=180,
    )
