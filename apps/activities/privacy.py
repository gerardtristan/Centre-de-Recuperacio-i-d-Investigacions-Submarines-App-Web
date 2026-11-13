"""RGPD del mòdul 02 (M02-8: `activities.export_personal_data` i `activities.anonymise`; L-M02-07;
decisió 028). El 02 les registra a la base comuna des del seu `AppConfig.ready`, i la 00 no
importa mai el mòdul.

Què guarda el 02 d'una persona, avui:

- les seves **inscripcions** (`Enrolment`), amb el preu, l'estat i el que no complia dels
  requisits; els càrrecs i els pagaments són de la 00 i no s'esborren mai (028);
- les seves **titulacions** (`DiverCertification`);
- les **sessions on fa classe** i les **activitats de què és responsable** (el vincle, no cap
  altra dada).

**Exportació.** Les inscripcions, les titulacions, les sessions on fa classe i les activitats de
què és responsable. Cap dada d'altres persones.

**Anonimització** (amb la persona ja anonimitzada, dins la transacció de la 00):

1. de les titulacions se n'esborra el número, que és l'única dada que identifica; el nivell, la
   data i l'origen es conserven, lligats a la persona anonimitzada;
2. surt de les sessions futures on feia classe (les passades conserven el vincle, que ja no porta
   cap nom);
3. les activitats de què era responsable no es reassignen soles: el resum de qui aprova
   l'esborrat ho diu, perquè hi posi una altra persona.

4. les **inscripcions vives** en activitats que encara no s'han fet es cancel·len (la plaça
   passa al següent de la llista) i el càrrec pendent s'anul·la; si ja era pagat, queda una
   proposta de devolució per al tresorer. Les inscripcions d'activitats ja fetes es conserven,
   lligades a la persona anonimitzada: els recomptes de places no canvien (L-M02-07). De totes
   se n'esborra el text dels requisits per revisar.

L'**assistència** queda lligada a la inscripció i no porta cap dada personal més: es conserva
(L-M02-07) i surt a l'exportació.

Les **avaluacions**, les **propostes de reforç** i el **resultat del curs** surten a
l'exportació. En esborrar la persona se n'esborren els textos lliures (observacions i
motius), que són l'única part que parla d'ella; el resultat i el número del certificat es
conserven, lligats a la persona anonimitzada.
"""

from django.utils.translation import gettext as _
from django.utils.translation import ngettext

from . import sessions, states
from .models import (
    Activity,
    CourseOutcome,
    DiverCertification,
    Enrolment,
    PracticeAssessment,
    ReinforcementRequest,
    Session,
)

CERTIFICATION_ANONYMISED = "activities.certification.anonymised"


def _certifications(person):
    return DiverCertification.objects.filter(person=person).select_related("level", "speciality")


def _enrolments(person):
    return Enrolment.objects.filter(person=person).select_related("activity").order_by("id")


def _live_upcoming_enrolments(person):
    from . import cancellation

    return _enrolments(person).filter(
        status__in=Enrolment.LIVE, activity__status__in=cancellation.BEFORE_IT_HAPPENS
    )


def _attended(person):
    from . import attendance

    return attendance.attendance_for(person)


def _live_responsibilities(person):
    return Activity.objects.filter(responsible=person, status__in=states.EDITABLE_STATUSES)


def export_personal_data(person) -> dict:
    """Diccionari per a l'exportació RGPD (M02-8). Només dades de la persona."""
    return {
        "inscripcions": [
            {
                "activitat": e.activity.title,
                "data_d_inici": e.activity.starts_on,
                "estat": e.get_status_display(),
                "canal": e.get_channel_display(),
                "preu_centims": e.price_cents,
                "tipus_de_preu": e.get_price_kind_display(),
                "feta_el": e.created_at,
                "requisits_per_revisar": e.requirements_warning,
                "motiu_de_la_cancellacio": e.cancelled_reason,
            }
            for e in _enrolments(person)
        ],
        "assistencia": [
            {"activitat": item["activity"].title, "dies": item["dates"]}
            for item in _attended(person)
        ],
        "avaluacions": [
            {
                "activitat": a.enrolment.activity.title,
                "sessio": a.session.starts_at,
                "resultat": a.get_result_display(),
                "observacio": a.notes,
            }
            for a in PracticeAssessment.objects.filter(enrolment__person=person)
            .select_related("enrolment__activity", "session")
            .order_by("id")
        ],
        "classes_de_reforc": [
            {
                "activitat": r.enrolment.activity.title,
                "classes": r.classes,
                "estat": r.get_status_display(),
                "motiu": r.reason,
                "preu_centims": r.price_cents,
            }
            for r in ReinforcementRequest.objects.filter(enrolment__person=person)
            .select_related("enrolment__activity")
            .order_by("id")
        ],
        "resultats_de_cursos": [
            {
                "activitat": o.enrolment.activity.title,
                "resultat": o.get_result_display(),
                "motiu": o.reason,
                "certificat": o.certificate_number,
            }
            for o in CourseOutcome.objects.filter(enrolment__person=person)
            .select_related("enrolment__activity")
            .order_by("id")
        ],
        "titulacions": [
            {
                "nivell": c.level.name if c.level_id else None,
                "especialitat": c.speciality.name if c.speciality_id else None,
                "agencia": c.agency,
                "emesa_per": c.issuer,
                "numero": c.number,
                "numero_del_certificat": c.certificate_number,
                "data": c.issued_on,
                "origen": c.get_source_display(),
                "verificada": c.is_verified,
            }
            for c in _certifications(person)
        ],
        "sessions_on_fa_classe": [
            {"activitat": s.activity.title, "comenca": s.starts_at, "classe": s.get_kind_display()}
            for s in Session.objects.filter(instructors=person).select_related("activity")
        ],
        "activitats_de_que_es_responsable": [
            {"activitat": a.title, "data_d_inici": a.starts_on, "estat": a.get_status_display()}
            for a in Activity.objects.filter(responsible=person)
        ],
    }


def audit_targets(person) -> dict:
    """Objectes no econòmics del 02 lligats a la persona: els valors de les seves entrades del
    registre d'activitat se substitueixen per la referència."""
    targets = {}
    ids = [str(pk) for pk in _certifications(person).values_list("pk", flat=True)]
    if ids:
        targets["activities.divercertification"] = ids
    enrolment_ids = [str(pk) for pk in _enrolments(person).values_list("pk", flat=True)]
    if enrolment_ids:
        targets["activities.enrolment"] = enrolment_ids
    return targets


def describe(person) -> list[str]:
    """Frases sense dades personals per a qui aprova l'esborrat."""
    lines = []
    count = _certifications(person).count()
    if count:
        lines.append(
            ngettext(
                "Té %(count)s titulació: se n'esborrarà el número.",
                "Té %(count)s titulacions: se n'esborrarà el número.",
                count,
            )
            % {"count": count}
        )
    live = _live_upcoming_enrolments(person).count()
    if live:
        lines.append(
            ngettext(
                "Té %(count)s inscripció viva en una activitat que encara no s'ha fet: es "
                "cancel·larà.",
                "Té %(count)s inscripcions vives en activitats que encara no s'han fet: es "
                "cancel·laran.",
                live,
            )
            % {"count": live}
        )
    teaching = sessions._future_sessions(_now()).filter(instructors=person).count()
    if teaching:
        lines.append(
            ngettext(
                "Fa classe en %(count)s sessió futura: quedarà sense instructor.",
                "Fa classe en %(count)s sessions futures: quedaran sense instructor.",
                teaching,
            )
            % {"count": teaching}
        )
    responsible = _live_responsibilities(person).count()
    if responsible:
        lines.append(
            ngettext(
                "És responsable de %(count)s activitat en preparació o en marxa: cal posar-hi "
                "una altra persona.",
                "És responsable de %(count)s activitats en preparació o en marxa: cal posar-hi "
                "una altra persona.",
                responsible,
            )
            % {"count": responsible}
        )
    return [str(line) for line in lines]


def _now():
    from django.utils import timezone

    return timezone.now()


def anonymise(person, *, by, request=None) -> None:
    """La part del 02 de l'esborrat d'una persona ja anonimitzada. Qui crida ja ha comprovat el
    permís i és dins d'una transacció: si res falla, es desfà tot."""
    from apps.core import audit

    if not person.anonymous_ref:
        raise ValueError("La persona encara no està anonimitzada.")
    for certification in _certifications(person).exclude(number=""):
        certification.number = ""
        certification.save(update_fields=["number"])
        audit.record(
            CERTIFICATION_ANONYMISED,
            actor=by,
            target=certification,
            field="number",
            reason=_("Esborrat RGPD de la persona."),
            request=request,
        )
    # Una persona anonimitzada ja no pot fer classe: surt de les sessions futures.
    sessions.release_former_instructors(actor=by)
    # Les inscripcions vives en activitats que encara no s'han fet es cancel·len (L-M02-07), i de
    # totes se n'esborra el text dels requisits per revisar.
    from . import cancellation

    cancellation.cancel_for_erasure(person, request=request)
    _enrolments(person).exclude(requirements_warning="").update(requirements_warning="")
    # Els textos lliures que parlen de la persona: observacions i motius.
    erased = _("Esborrat RGPD de la persona.")
    PracticeAssessment.objects.filter(enrolment__person=person).exclude(notes="").update(notes="")
    ReinforcementRequest.objects.filter(enrolment__person=person).update(reason=erased)
    CourseOutcome.objects.filter(enrolment__person=person).exclude(reason="").update(reason=erased)
