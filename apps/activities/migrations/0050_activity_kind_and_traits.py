"""ENC-142 (a) (decisió 134; RN-M02-70): cada sortida (`outing`) passa a ser una activitat
(`activity`) amb el tipus que ja tenia, i els tipus d'ara queden amb totes les característiques, que
és el que feien. Es pot desfer: enrere, les taules queden com eren. Si hi ha res que abans no hi
cabia, s'atura i no canvia res.

Desfer-la **no toca els blocs de la web** desats mentrestant amb el filtre `activity`: el codi d'abans
no l'entén i caldria tornar-hi a triar «Sortida». Els desats amb `outing` valen sempre."""

from django.db import migrations, models
from django.db.models import Q

NEW_TRAITS = ("is_diving", "has_enrolment", "has_price", "on_web")


def forwards(apps, schema_editor):
    apps.get_model("activities", "Activity").objects.filter(kind="outing").update(kind="activity")


def backwards(apps, schema_editor):
    activities = apps.get_model("activities", "Activity").objects
    types = apps.get_model("activities", "OutingType").objects
    lost = Q()
    for name in NEW_TRAITS:
        lost |= Q(**{name: False})
    found = [
        f"tipus «{name}»"
        for name in types.filter(lost).order_by("pk").values_list("name", flat=True)
    ] + [
        f"activitat {pk}"
        for pk in activities.filter(~Q(place_text="") | Q(max_places=0))
        .order_by("pk")
        .values_list("pk", flat=True)
    ]
    if found:
        raise RuntimeError(
            "No es pot desfer activities/0050: abans no hi havia tipus sense busseig, inscripció, "
            "preu o web, ni activitats amb el lloc en text lliure o sense places. No s'ha canviat "
            "res. Revisa: " + ", ".join(found)
        )
    activities.filter(kind="activity").update(kind="outing")


def check(name, condition):
    return migrations.AddConstraint(
        model_name="activity", constraint=models.CheckConstraint(condition=condition, name=name)
    )


def trait(name, label):
    return migrations.AddField(
        model_name="outingtype", name=name,
        field=models.BooleanField(default=True, verbose_name=label),
    )  # fmt: skip


class Migration(migrations.Migration):
    dependencies = [("activities", "0049_filing_identity_copy")]

    operations = [
        trait("is_diving", "és busseig"),
        trait("has_enrolment", "té inscripció"),
        trait("has_price", "té preu"),
        trait("on_web", "surt a la web"),
        migrations.AddField(
            model_name="activity",
            name="place_text",
            field=models.CharField(blank=True, max_length=140, verbose_name="lloc (text lliure)"),
        ),
        migrations.AlterField(
            model_name="activity",
            name="kind",
            field=models.CharField(
                choices=[("course", "Curs"), ("activity", "Sortida")],
                max_length=10,
                verbose_name="classe",
            ),
        ),
        *(
            migrations.RemoveConstraint(model_name="activity", name=name)
            for name in (
                "activity_kind_valid",
                "activity_outing_has_type",
                "activity_outing_has_place",
                "activity_places_positive",
            )
        ),
        migrations.RunPython(forwards, backwards),
        check("activity_kind_valid", Q(kind__in=["course", "activity"])),
        check("activity_outing_has_type", ~Q(kind="activity") | Q(outing_type__isnull=False)),
        check("activity_places_positive", Q(max_places__gte=0)),
        check(
            "activity_outing_has_place",
            ~Q(kind="activity") | Q(place__isnull=False) | ~Q(place_text="") | Q(status="draft"),
        ),
    ]
