"""Els motius escrits a mà d'un moviment i d'una conciliació desfeta, passat el termini legal
(ENC-101; P-1234 C, decisió 132; RN-M01-51): les taules continuen sent «només s'hi afegeixen files»,
amb l'excepció acotada de `core_only_expired_reason` (core/0128). DELETE i TRUNCATE es rebutgen
sempre. Desfer-la torna a posar les funcions de la 0006 i la 0012."""

from django.db import migrations

# Les funcions de la 0006 i la 0012, amb un forat per a cada excepció. NEW només existeix en un UPDATE:
# per això la condició va en dos passos.
IMMUTABLE_SQL = """
CREATE OR REPLACE FUNCTION treasury_movement_immutable() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    -- excepció del moviment
    RAISE EXCEPTION 'Els moviments de tresoreria no es poden modificar ni esborrar (%).', TG_OP
        USING ERRCODE = 'insufficient_privilege';
END;
$$;
CREATE OR REPLACE FUNCTION treasury_reconciliationundo_immutable() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    -- excepció de la desfeta
    RAISE EXCEPTION 'Les desfetes de conciliació no es poden modificar ni esborrar (%).', TG_OP
        USING ERRCODE = 'insufficient_privilege';
END;
$$;
"""
EXCEPTION = """
    IF TG_OP = 'UPDATE' THEN
        IF core_only_expired_reason(to_jsonb(OLD), to_jsonb(NEW), 'reason', ARRAY(%s)) THEN
            RETURN NEW;
        END IF;
    END IF;
"""
# Qui surt a la fila. Un contramoviment no porta el pagament: és el del moviment que anul·la.
PEOPLE = {
    "    -- excepció del moviment\n": """
            SELECT c.person_id FROM core_payment AS p JOIN core_charge AS c ON c.id = p.charge_id
            WHERE p.id = coalesce(OLD.payment_id, (
                SELECT m.payment_id FROM treasury_movement AS m WHERE m.id = OLD.reverses_id
            ))
        """,
    "    -- excepció de la desfeta\n": """
            SELECT c.person_id FROM treasury_reconciliation_matched_charges AS r
            JOIN core_charge AS c ON c.id = r.charge_id
            WHERE r.reconciliation_id = OLD.reconciliation_id
            UNION
            SELECT c.person_id FROM treasury_reconciliation_matched_movements AS r
            JOIN treasury_movement AS m ON m.id = r.movement_id
            JOIN core_payment AS p ON p.id = m.payment_id
            JOIN core_charge AS c ON c.id = p.charge_id
            WHERE r.reconciliation_id = OLD.reconciliation_id
        """,
}
FORWARD, BACKWARD = IMMUTABLE_SQL, IMMUTABLE_SQL
for mark, people in PEOPLE.items():
    FORWARD = FORWARD.replace(mark, EXCEPTION % people)
    BACKWARD = BACKWARD.replace(mark, "")


class Migration(migrations.Migration):
    dependencies = [
        ("treasury", "0020_conciliacio_desfeta"),
        ("core", "0128_expired_concepts_and_reasons"),
    ]

    operations = [
        migrations.RunSQL(FORWARD, BACKWARD),
    ]
