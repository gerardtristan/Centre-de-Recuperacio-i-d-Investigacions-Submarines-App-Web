"""El motiu escrit en desfer l'exclusió d'una línia de l'extracte, al registre d'activitat, passat el
termini legal (ENC-179 c; MAN-83, decisió 137; RN-M09-31). No canvia cap fila: ho fa la tasca
diària `treasury.destroy_expired_concepts`, darrere d'un interruptor apagat.

És la funció de la 0129 amb una sola acció més, `treasury.statement_line_exclusion_undone`. El
disparador i la resta de condicions no canvien: només el motiu, només per «Motiu destruït» i només
si la línia ja no té ni el concepte ni el motiu.

Desfer-la torna a posar la funció de la 0129.
"""

from importlib import import_module

from django.db import migrations

EXCLUSION_SQL = import_module(
    "apps.core.migrations.0129_destroyed_exclusion_reasons"
).EXCLUSION_SQL.replace("CREATE FUNCTION", "CREATE OR REPLACE FUNCTION")
ONLY_EXCLUDED = "entry_action <> 'treasury.statement_line_excluded'"
WITH_UNDONE = (
    "entry_action NOT IN (\n"
    "            'treasury.statement_line_excluded', 'treasury.statement_line_exclusion_undone')"
)


class Migration(migrations.Migration):
    # La 0140 és d'una altra PR del mateix lot: quan sigui a master, la dependència hi apunta.
    dependencies = [("core", "0139_invite_new_users")]

    operations = [
        migrations.RunSQL(EXCLUSION_SQL.replace(ONLY_EXCLUDED, WITH_UNDONE), EXCLUSION_SQL)
    ]
