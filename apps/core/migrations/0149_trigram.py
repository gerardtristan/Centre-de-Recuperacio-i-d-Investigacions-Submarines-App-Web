"""ENC-153 (decisions 134 i 140): l'extensió `pg_trgm` de PostgreSQL, perquè la cerca global trobi
un nom semblant («Gracia» troba «Garcia»). A producció, qui administra la base de dades la crea
abans de migrar, com `unaccent` (P-474; checklist, A8): si ja hi és, aquí no es fa res."""

from django.contrib.postgres.operations import TrigramExtension
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("core", "0148_global_search_settings")]

    operations = [TrigramExtension()]
