"""Les proves que desfan i tornen a fer migracions no canvien les dades de les migracions (rols,
matriu de permisos, ajustos). En refer-les, es tornen a crear amb claus noves, i la neteja de
`CommittedDataTestCase` se les enduria: les proves que venien després, o la passada següent amb
`--reuse-db`, es quedaven sense permisos ni ajustos (com a la PR #434; ENC-079)."""

from django.db import connection
from django.db.migrations.executor import MigrationExecutor

from apps.core.models import Person
from conftest import CommittedDataTestCase, copy_rows, restore_rows


def contents():
    """Les files de cada taula, sense l'ordre."""
    return {key: sorted(data.splitlines()) for key, data in copy_rows().items()}


class TestMigrationDataSurvivesTheCleanup(CommittedDataTestCase):
    def test_after_undoing_migrations_the_database_is_exactly_as_before(self):
        before = contents()
        Person.objects.create(first_name="Abans", origin="in_person")  # aquesta sí que s'esborra
        leaves = MigrationExecutor(connection).loader.graph.leaf_nodes()
        try:  # desfer el nucli desfà gairebé totes les altres aplicacions
            MigrationExecutor(connection).migrate([("core", "0009_private_files")])
        finally:
            MigrationExecutor(connection).migrate(leaves)
        Person.objects.create(first_name="Després", origin="in_person")  # i aquesta
        self._fixture_teardown()  # la neteja del final de la prova
        after = contents()
        assert [key[0] for key in before if before[key] != after[key]] == []

    def test_the_new_keys_continue_after_the_restored_rows(self):
        """Refer una taula en torna a començar el comptador de claus: una fila nova repetia la clau
        d'una de restaurada."""
        rows = copy_rows()
        with connection.cursor() as cursor:
            cursor.execute("ALTER SEQUENCE core_setting_id_seq RESTART")
            restore_rows(rows)
            cursor.execute("SELECT nextval('core_setting_id_seq') > MAX(id) FROM core_setting")
            assert cursor.fetchone()[0]
