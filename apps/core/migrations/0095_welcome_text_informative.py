"""T-M07-43 (decisió 110, P-770 provisional): la benvinguda passa a ser un correu informatiu del
compte, sense ofertes ni preus. El text per defecte és al codi (`apps/core/texts.py`); un valor
desat buit ja fa servir el nou. Si l'últim valor desat és encara el text per defecte antic (l'editor
el desa buit, però una versió desada abans o per un altre camí el podria tenir sencer), s'hi
afegeix una versió buida, que torna al per defecte nou. Desfer-la hi afegeix una versió amb el text
antic. Les versions només s'afegeixen (RN-AJ-02): no se n'esborra ni se'n canvia cap."""

from django.db import migrations

KEY = "texts-members.benvinguda-compte"
# Còpia fixa del text per defecte de la T-M07-35: una migració no importa el codi.
OLD = (
    "Benvingut o benvinguda al C.R.I.S.\n\nHola,\n\n"
    "Ja tens el compte del C.R.I.S. Hi pots veure les activitats del club i "
    "apuntar-t'hi.\n\n"
    "Si et fas soci, formaràs part del club i podràs participar en les activitats com a "
    "soci. Aquí tens les quotes i el formulari per fer-te'n:\n{enllac}\n\n"
    "Si tens cap dubte, respon aquest correu."
)
NOTE = "Torna al text per defecte nou de la benvinguda (T-M07-43; decisió 110, P-770)."
UNDO = "Es desfà la T-M07-43: torna el text de la benvinguda d'abans."


def _last(apps):
    return (
        apps.get_model("core", "SettingVersion")
        .objects.filter(setting__key=KEY)
        .order_by("-changed_at", "-id")
        .first()
    )


def _add(apps, last, value, note):
    apps.get_model("core", "SettingVersion").objects.create(
        setting_id=last.setting_id, value=value, previous_value=last.value,
        changed_by_id=last.changed_by_id, note=note,
    )  # fmt: skip


def load(apps, schema_editor):
    last = _last(apps)
    value = last.value if last is not None else None
    if isinstance(value, str) and value.replace("\r\n", "\n").strip() == OLD.strip():
        _add(apps, last, "", NOTE)


def unload(apps, schema_editor):
    last = _last(apps)
    if last is not None and last.note == NOTE:
        _add(apps, last, last.previous_value, UNDO)


class Migration(migrations.Migration):
    dependencies = [("core", "0094_client_exception_months")]

    operations = [migrations.RunPython(load, unload)]
