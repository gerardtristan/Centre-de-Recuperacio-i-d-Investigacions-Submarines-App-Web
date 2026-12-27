"""ENC-120 (decisió 134): l'extensió `unaccent` de PostgreSQL, perquè la cerca dels llistats no
distingeixi accents («garcia» troba «García»). A producció, qui administra la base de dades la crea
abans de migrar, com `btree_gist` (P-474; checklist, A8): si ja hi és, aquí no es fa res."""

from django.contrib.postgres.operations import UnaccentExtension
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("core", "0133_filing_waiting_days_permission")]

    operations = [UnaccentExtension()]
