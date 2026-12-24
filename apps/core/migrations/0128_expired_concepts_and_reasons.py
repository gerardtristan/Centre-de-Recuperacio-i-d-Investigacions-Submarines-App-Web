"""Passat el termini legal (ENC-101; decisió 132; RN-M09-31 i RN-M01-51), dues coses. Cap de les
dues no canvia cap fila: ho fan les tasques diàries, darrere d'un interruptor apagat.

1. El concepte d'una línia de l'extracte (P-1235 A): la columna de l'empremta amb clau que hi queda.
2. Els motius escrits a mà dels registres econòmics d'una persona esborrada (P-1234 C): l'excepció
   acotada dels disparadors «només s'hi afegeixen files». `core_only_expired_reason` diu que sí si es
   compleix TOT això:
   - la transacció ha posat `cris.rgpd_anonymise` a `on` (`audit.identity_substitution`);
   - no canvia cap altra columna;
   - el motiu nou és exactament la referència d'una persona de la fila (`people`: qui paga, o tothom
     que surt a la conciliació);
   - totes les persones de la fila són anonimitzades i ja no tenen la identitat bloquejada: tenen
     algun càrrec, o sigui que se'ls va bloquejar, i `locked_data.destroy_expired` ja l'ha destruïda
     perquè el termini ha vençut.
   Aquí la fa servir l'anul·lació d'un pagament; la tresoreria i els pagaments, a les seves
   migracions. DELETE i TRUNCATE continuen rebutjats sempre.

Desfer-la torna a posar la funció de la 0034 i treu la columna: les línies ja buidades es queden sense
empremta.
"""

from django.db import migrations, models

EXPIRED_REASON_SQL = """
CREATE FUNCTION core_only_expired_reason(
    old_row jsonb, new_row jsonb, reason_field text, people bigint[]
) RETURNS boolean LANGUAGE sql STABLE AS $$
    SELECT coalesce(current_setting('cris.rgpd_anonymise', true), '') = 'on'
        AND new_row - reason_field = old_row - reason_field
        AND EXISTS (
            SELECT 1 FROM core_person AS p
            WHERE p.id = ANY(people) AND p.anonymous_ref = new_row ->> reason_field
        )
        AND NOT EXISTS (
            SELECT 1 FROM core_person AS p LEFT JOIN core_lockedidentity AS l ON l.person_id = p.id
            WHERE p.id = ANY(people) AND (p.status <> 'anonymised' OR l.id IS NOT NULL)
        );
$$;
"""

# La funció de la 0034, amb un forat per a l'excepció. NEW només existeix en un UPDATE: per això la
# condició va en dos passos.
IMMUTABLE_SQL = """
CREATE OR REPLACE FUNCTION core_paymentcancellation_immutable() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    -- excepció
    RAISE EXCEPTION 'Les anul·lacions de pagament no es poden modificar ni esborrar (%).', TG_OP
        USING ERRCODE = 'insufficient_privilege';
END;
$$;
"""
EXCEPTION = """
    IF TG_OP = 'UPDATE' THEN
        IF core_only_expired_reason(to_jsonb(OLD), to_jsonb(NEW), 'reason', ARRAY(
            SELECT c.person_id FROM core_payment AS p JOIN core_charge AS c ON c.id = p.charge_id
            WHERE p.id = OLD.payment_id
        )) THEN
            RETURN NEW;
        END IF;
    END IF;
"""


class Migration(migrations.Migration):
    dependencies = [("core", "0125_saved_card_notice_permission")]

    operations = [
        migrations.AddField(
            model_name="importline",
            name="concept_fingerprint",
            field=models.CharField(
                blank=True,
                default="",
                editable=False,
                max_length=64,
                verbose_name="empremta del concepte",
            ),
        ),
        migrations.AddConstraint(
            model_name="importline",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("concept_fingerprint", ""),
                    models.Q(("concept", ""), ("result", "new")),
                    _connector="OR",
                ),
                name="importline_fingerprint_replaces_concept",
            ),
        ),
        migrations.RunSQL(
            EXPIRED_REASON_SQL + IMMUTABLE_SQL.replace("    -- excepció\n", EXCEPTION),
            IMMUTABLE_SQL.replace("    -- excepció\n", "")
            + "DROP FUNCTION core_only_expired_reason(jsonb, jsonb, text, bigint[]);",
        ),
    ]
