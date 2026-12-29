"""Les característiques d'una activitat (ENC-142; RN-M02-70): **l'únic lloc que diu què té una
activitat**, sigui un curs o d'un tipus. La resta del codi ho pregunta aquí: `has` per a una
activitat i `having` per a una consulta. Només qui tria un tipus en llegeix els camps.

Mirar `Activity.kind` només val per al que és d'un curs i no d'un tipus: la fitxa del catàleg, les
sessions, els resultats i els estats.
"""

from django.core.exceptions import ValidationError
from django.db.models import Q
from django.utils.translation import gettext as _
from django.utils.translation import ngettext

from .models import Activity, Enrolment

NAMES = ("is_diving", "has_enrolment", "has_price", "is_environmental", "on_web")
# Un curs no té tipus: és busseig, amb inscripció i preu, i surt a la web.
COURSE = dict.fromkeys(NAMES, True) | {"is_environmental": False}


def has(activity, name) -> bool:
    if activity.kind == Activity.Kind.COURSE:
        return COURSE[name]
    return getattr(activity.outing_type, name)


def of(activity) -> dict[str, bool]:
    """Totes alhora, per a una plantilla: `{% if has.has_price %}`."""
    return {name: has(activity, name) for name in NAMES}


def label(activity) -> str:
    """Com se'n diu a qui la mira: «Curs», o el nom del seu tipus («Conferència»)."""
    if activity.kind == Activity.Kind.COURSE:
        return activity.get_kind_display()
    return activity.outing_type.name


def having(name) -> Q:
    """Les activitats que tenen la característica, per a un `filter` d'`Activity`."""
    rows = Q(kind=Activity.Kind.ACTIVITY, **{f"outing_type__{name}": True})
    return rows | Q(kind=Activity.Kind.COURSE) if COURSE[name] else rows


def prices(activity) -> tuple[int, int]:
    """(soci, no soci), en cèntims: sense preu, és gratuïta."""
    if not has(activity, "has_price"):
        return 0, 0
    return activity.price_member_cents, activity.price_non_member_cents


def check_place(outing_type, place, text) -> None:
    """De busseig, un lloc del catàleg; si no, un text."""
    if outing_type.is_diving:
        if text:
            raise ValidationError(_("Una activitat de busseig porta un lloc del catàleg."))
        if place is None:
            raise ValidationError(_("Cal triar el lloc de la sortida."))
        return
    if place is not None:
        raise ValidationError(_("Aquest tipus no és de busseig: escriu el lloc, sense triar-lo."))
    if not text:
        raise ValidationError(_("Escriu el lloc de l'activitat."))


def check(outing_type, values, specialities=()) -> None:
    """El nivell, les places i el preu encaixen amb el tipus. `values`: els camps, per nom."""
    if not outing_type.is_diving and (values.get("min_level") is not None or specialities):
        raise ValidationError(
            _("Aquest tipus no és de busseig: no demana nivell ni especialitats.")
        )
    if outing_type.has_enrolment and values["max_places"] < 1:
        raise ValidationError(_("Les places han de ser un enter més gran que zero."))
    if not outing_type.has_price and (
        values["price_member_cents"] or values["price_non_member_cents"]
    ):
        raise ValidationError(_("Aquest tipus no té preu: l'activitat és gratuïta."))


def check_activity(activity) -> None:
    """Tot plegat, abans de publicar-la: el tipus pot haver canviat des que es va desar. I, si ja ho
    és, abans de canviar el tipus."""
    names = ("min_level", "max_places", "price_member_cents", "price_non_member_cents")
    check_place(activity.outing_type, activity.place, activity.place_text)
    values = {name: getattr(activity, name) for name in names}
    check(activity.outing_type, values, activity.required_specialities.all())
    if activity.outing_type.is_environmental and activity.subtype_id is None:
        raise ValidationError(_("Una sortida de medi ambient ha de tenir subtipus."))


def check_unused(activities) -> None:
    """Cap d'aquestes activitats no té inscripcions; tampoc d'acabades, que en són l'historial. Els
    càrrecs d'una activitat pengen sempre d'una inscripció. S'ha de cridar amb les files de les
    activitats bloquejades, com fa `enrolment.enrol`."""
    if Enrolment.objects.filter(activity__in=activities).exists():
        raise ValidationError(
            _(
                "No es pot canviar què fa aquest tipus: hi ha activitats que ja tenen inscripcions "
                "o càrrecs. Crea un tipus nou."
            )
        )


def check_no_environmental_data(activities) -> None:
    """Un tipus que deixa de ser de medi ambient no pot amagar cap dada ni treure-la dels totals
    (P-1281)."""
    data = Q()
    for name in ("subtype", "project", "environmental_result", "research_documents"):
        data |= Q(**{f"{name}__isnull": False})
    if activities.filter(data).exists():
        raise ValidationError(
            _(
                "No es pot treure «és de medi ambient» d'aquest tipus: hi ha activitats amb "
                "subtipus, projecte, resultats o documents. Crea un tipus nou."
            )
        )


def check_not_published(activities) -> None:
    """Posar «surt a la web» a un tipus no pot publicar de cop el que ja s'ha fet per a dins del
    club, amb el seu lloc (P-1283)."""
    hidden = (Activity.Status.DRAFT, Activity.Status.CANCELLED)
    if count := activities.exclude(status__in=hidden).count():
        raise ValidationError(
            ngettext(
                "No es pot marcar «surt a la web»: hi ha %(count)s activitat d'aquest tipus ja "
                "publicada o feta, i hi sortiria. Crea un tipus nou.",
                "No es pot marcar «surt a la web»: hi ha %(count)s activitats d'aquest tipus ja "
                "publicades o fetes, i hi sortirien. Crea un tipus nou.",
                count,
            )
            % {"count": count}
        )


def check_new_type(activity, outing_type) -> None:
    """Posar un altre tipus a una activitat amb inscripcions no en pot canviar el que fa. El de medi
    ambient té la seva pròpia regla (`catalogue.check_outing_classification`)."""
    names = [name for name in NAMES if name != "is_environmental"]
    if any(getattr(outing_type, n) != getattr(activity.outing_type, n) for n in names):
        check_unused([activity.pk])
