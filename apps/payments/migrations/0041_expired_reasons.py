"""La nota de l'anul·lació d'un rebut, passat el termini legal (ENC-101; P-1234 C, decisió 132;
RN-M01-51): la taula continua sent «només s'hi afegeixen files», amb l'excepció acotada de
`core_only_expired_reason` (core/0128). DELETE i TRUNCATE es rebutgen sempre. Desfer-la torna a
posar la funció de la 0008."""

from django.db import migrations

# La funció de la 0008, amb un forat per a l'excepció. NEW només existeix en un UPDATE: per això la
# condició va en dos passos.
IMMUTABLE_SQL = """
CREATE OR REPLACE FUNCTION payments_receiptcancellation_immutable() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    -- excepció
    RAISE EXCEPTION 'Les anul·lacions de rebut no es poden modificar ni esborrar (%).', TG_OP
        USING ERRCODE = 'insufficient_privilege';
END;
$$;
"""
EXCEPTION = """
    IF TG_OP = 'UPDATE' THEN
        IF core_only_expired_reason(to_jsonb(OLD), to_jsonb(NEW), 'note', ARRAY(
            SELECT c.person_id FROM payments_receipt AS r
            JOIN payments_paymentattempt AS a ON a.id = r.attempt_id
            JOIN core_charge AS c ON c.id = a.charge_id
            WHERE r.id = OLD.receipt_id
        )) THEN
            RETURN NEW;
        END IF;
    END IF;
"""


class Migration(migrations.Migration):
    dependencies = [
        ("payments", "0039_remittance_prenotice_email"),
        ("core", "0128_expired_concepts_and_reasons"),
    ]

    operations = [
        migrations.RunSQL(
            IMMUTABLE_SQL.replace("    -- excepció\n", EXCEPTION),
            IMMUTABLE_SQL.replace("    -- excepció\n", ""),
        )
    ]
