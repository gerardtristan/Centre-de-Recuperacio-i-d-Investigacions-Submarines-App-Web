"""El motiu escrit en excloure una línia de l'extracte, al registre d'activitat, passat el termini
legal (ENC-113; P-1263 A, decisió 133; RN-M09-31). No canvia cap fila: ho fa la tasca diària
`treasury.destroy_expired_concepts`, darrere d'un interruptor apagat.

Una altra excepció acotada, com la de la 0119 i amb el mateix paràmetre, `cris.third_party_destroy`
(`apps.core.audit.destroy_exclusion_reasons`). S'accepta un UPDATE si es compleix TOT això:

- l'entrada és la d'excloure una línia, i només en canvia el motiu;
- el motiu nou és exactament «Motiu destruït»;
- la línia ja no té el concepte, i el seu estat tampoc no porta cap motiu escrit.

DELETE i TRUNCATE continuen rebutjats sempre. La funció és `plpgsql`: les taules de la tresoreria es
busquen quan es crida, i el nucli no depèn de les migracions del mòdul 04.

Desfer-la torna a posar la funció de la 0119.
"""

from importlib import import_module

from django.db import migrations

_0119 = import_module("apps.core.migrations.0119_audit_third_party_reference")
GAP = "    -- excepció nova\n"

EXCLUSION_SQL = """
CREATE FUNCTION core_is_destroyed_exclusion(entry_action text, entry_type text, entry_id text)
RETURNS boolean LANGUAGE plpgsql STABLE AS $$
BEGIN
    IF entry_action <> 'treasury.statement_line_excluded'
        OR entry_type <> 'treasury.statementlinestate'
    THEN
        RETURN false;
    END IF;
    RETURN EXISTS (
        SELECT 1 FROM treasury_statementlinestate AS s
        JOIN core_importline AS l ON l.id = s.statement_line_id
        WHERE s.id = entry_id::bigint AND l.concept = ''
            AND s.exclusion_reason IN ('', 'Motiu destruït')
    );
END;
$$;
"""

EXCLUSION_BLOCK = """
    IF TG_OP = 'UPDATE' AND current_setting('cris.third_party_destroy', true) = 'on' THEN
        IF to_jsonb(NEW) - 'reason' = to_jsonb(OLD) - 'reason'
            AND NEW.reason = 'Motiu destruït'
            AND core_is_destroyed_exclusion(OLD.action, OLD.target_type, OLD.target_id)
        THEN
            RETURN NEW;
        END IF;
    END IF;
"""


class Migration(migrations.Migration):
    dependencies = [("core", "0128_expired_concepts_and_reasons")]

    operations = [
        migrations.RunSQL(
            EXCLUSION_SQL
            + _0119.IMMUTABLE_SQL.replace(GAP, _0119.THIRD_PARTY_BLOCK + EXCLUSION_BLOCK),
            _0119.IMMUTABLE_SQL.replace(GAP, _0119.THIRD_PARTY_BLOCK)
            + "DROP FUNCTION core_is_destroyed_exclusion(text, text, text);",
        )
    ]
