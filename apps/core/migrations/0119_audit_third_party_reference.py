"""El nom i el NIF d'un proveïdor al registre d'activitat, passat el termini legal (P-1210 A,
decisió 131; RN-M09-31).

Segona excepció acotada al registre (la primera és la de la 0021, l'esborrat RGPD, que no canvia).
Amb el paràmetre `cris.third_party_destroy` a `on` (`apps.core.audit.substitute_third_party`),
s'accepta un UPDATE si es compleix TOT això:

- l'entrada és sobre un proveïdor, i la seva fitxa **ja** porta la referència («PROV-0007»): és
  l'única cosa que s'hi pot escriure, i només la d'aquell mateix proveïdor;
- només canvien el valor anterior i el nou dels camps `name` i `tax_id`, i les claus `name` i
  `tax_id` dels detalls. Cap altra columna ni cap altra clau.

DELETE i TRUNCATE continuen rebutjats sempre. La funció `core_is_third_party_ref` és `plpgsql`: la
taula dels proveïdors es busca quan es crida, i el nucli no depèn de les migracions del mòdul 09.

Desfer-la torna a posar la funció de la 0021.
"""

from django.db import migrations

REFERENCE_SQL = """
CREATE FUNCTION core_is_third_party_ref(entry_type text, entry_id text, candidate text)
RETURNS boolean LANGUAGE plpgsql STABLE AS $$
BEGIN
    IF entry_type <> 'expenses.supplier'
        OR candidate IS DISTINCT FROM
            'PROV-' || lpad(entry_id, greatest(4, length(entry_id)), '0')
    THEN
        RETURN false;
    END IF;
    RETURN EXISTS (
        SELECT 1 FROM expenses_supplier WHERE id::text = entry_id AND tax_id = candidate
    );
END;
$$;
"""

THIRD_PARTY_BLOCK = """
    IF TG_OP = 'UPDATE' AND current_setting('cris.third_party_destroy', true) = 'on' THEN
        IF to_jsonb(NEW) - ARRAY['old_value', 'new_value', 'details']
                = to_jsonb(OLD) - ARRAY['old_value', 'new_value', 'details']
            AND NEW.details - ARRAY['name', 'tax_id'] = OLD.details - ARRAY['name', 'tax_id']
            AND NOT EXISTS (
                SELECT 1 FROM unnest(ARRAY['name', 'tax_id']) AS changed(key)
                WHERE NEW.details -> key IS DISTINCT FROM OLD.details -> key
                    AND NOT (
                        OLD.details ? key
                        AND core_is_third_party_ref(
                            OLD.target_type, OLD.target_id, NEW.details ->> key
                        )
                    )
            )
            AND (
                NEW.old_value IS NOT DISTINCT FROM OLD.old_value
                OR (OLD.field IN ('name', 'tax_id') AND OLD.old_value IS NOT NULL
                    AND core_is_third_party_ref(
                        OLD.target_type, OLD.target_id, NEW.old_value #>> '{}'))
            )
            AND (
                NEW.new_value IS NOT DISTINCT FROM OLD.new_value
                OR (OLD.field IN ('name', 'tax_id') AND OLD.new_value IS NOT NULL
                    AND core_is_third_party_ref(
                        OLD.target_type, OLD.target_id, NEW.new_value #>> '{}'))
            )
        THEN
            RETURN NEW;
        END IF;
    END IF;
"""

# La funció de la 0021, sense canvis, amb un forat per a l'excepció nova.
IMMUTABLE_SQL = """
CREATE OR REPLACE FUNCTION core_auditentry_immutable() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    -- NEW només existeix en un UPDATE: per això la condició va en dos passos.
    IF TG_OP = 'UPDATE' AND current_setting('cris.rgpd_anonymise', true) = 'on' THEN
        IF NEW.id = OLD.id
            AND NEW.created_at = OLD.created_at
            AND NEW.action = OLD.action
            AND NEW.target_type = OLD.target_type
            AND NEW.target_id = OLD.target_id
            AND NEW.field = OLD.field
            AND NEW.actor_kind = OLD.actor_kind
            AND NEW.actor_account_id IS NOT DISTINCT FROM OLD.actor_account_id
            AND NEW.actor_person_id IS NOT DISTINCT FROM OLD.actor_person_id
            AND NEW.actor_roles = OLD.actor_roles
            AND NEW.actor_origin = OLD.actor_origin
            AND NEW.details = OLD.details
            AND (NEW.ip_address IS NULL OR NEW.ip_address IS NOT DISTINCT FROM OLD.ip_address)
            AND (
                NEW.old_value IS NOT DISTINCT FROM OLD.old_value
                OR (jsonb_typeof(NEW.old_value) = 'string'
                    AND core_is_anonymous_ref(NEW.old_value #>> '{}'))
            )
            AND (
                NEW.new_value IS NOT DISTINCT FROM OLD.new_value
                OR (jsonb_typeof(NEW.new_value) = 'string'
                    AND core_is_anonymous_ref(NEW.new_value #>> '{}'))
            )
            AND (NEW.reason = OLD.reason OR core_is_anonymous_ref(NEW.reason))
        THEN
            RETURN NEW;
        END IF;
    END IF;
    -- excepció nova
    RAISE EXCEPTION 'El registre d''activitat no es pot modificar ni esborrar (%).', TG_OP
        USING ERRCODE = 'insufficient_privilege';
END;
$$;
"""


class Migration(migrations.Migration):
    dependencies = [("core", "0118_remove_refund_propose_permission")]

    operations = [
        migrations.RunSQL(
            REFERENCE_SQL + IMMUTABLE_SQL.replace("    -- excepció nova\n", THIRD_PARTY_BLOCK),
            IMMUTABLE_SQL.replace("    -- excepció nova\n", "")
            + "DROP FUNCTION core_is_third_party_ref(text, text, text);",
        )
    ]
