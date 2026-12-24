"""Els motius escrits a mà d'un moviment i d'una conciliació desfeta, passat el termini legal
(ENC-101; P-1234 C, decisió 132; RN-M01-51): les taules continuen sent «només s'hi afegeixen files»,
amb l'excepció acotada de `core_only_expired_reason` (core/0128). DELETE i TRUNCATE es rebutgen
sempre. Desfer-la torna a posar les funcions de la 0006 i la 0012."""

from django.db import migrations

# Les funcions de la 0006 i la 0012, amb un forat per a l'excepció. NEW només existeix en un UPDATE:
# per això la condició va en dos passos.
IMMUTABLE_SQL = """
CREATE OR REPLACE FUNCTION treasury_movement_immutable() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    -- excepció
    RAISE EXCEPTION 'Els moviments de tresoreria no es poden modificar ni esborrar (%).', TG_OP
        USING ERRCODE = 'insufficient_privilege';
END;
$$;
CREATE OR REPLACE FUNCTION treasury_reconciliationundo_immutable() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    -- excepció
    RAISE EXCEPTION 'Les desfetes de conciliació no es poden modificar ni esborrar (%).', TG_OP
        USING ERRCODE = 'insufficient_privilege';
END;
$$;
"""
EXCEPTION = """
    IF TG_OP = 'UPDATE' THEN
        IF core_only_expired_reason(to_jsonb(OLD), to_jsonb(NEW), 'reason') THEN
            RETURN NEW;
        END IF;
    END IF;
"""


class Migration(migrations.Migration):
    dependencies = [
        ("treasury", "0020_conciliacio_desfeta"),
        ("core", "0128_expired_concepts_and_reasons"),
    ]

    operations = [
        migrations.RunSQL(
            IMMUTABLE_SQL.replace("    -- excepció\n", EXCEPTION),
            IMMUTABLE_SQL.replace("    -- excepció\n", ""),
        )
    ]
