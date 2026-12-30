"""RGPD del 02 (M02-8: `activities.export_personal_data` i `activities.anonymise`; L-M02-07;
decisió 028). Es registra a la base comuna des de `ActivitiesConfig.ready`; la 00 no importa mai
el mòdul.

Què guarda el 02 d'una persona, avui: les seves **titulacions** i el vincle amb les **sessions on
fa classe** i les **activitats de què és responsable**.

- **Exportació:** les tres coses, sense dades d'altres persones.
- **Anonimització** (amb la persona ja anonimitzada, dins la transacció de la 00): de les
  titulacions s'esborra el número, l'única dada que identifica; el nivell, la data i l'origen es
  conserven. Les activitats de què era responsable no es reassignen soles: el resum de qui aprova
  l'esborrat ho diu. Treure-la de les sessions futures on feia classe és de la T-M02-04 (decisió
  101).
- **Fotos dels carnets** (T-M02-43; RN-M02-48 i 54; P-552): a l'exportació, només les dades
  de cada foto (titulació, cara i data); la foto es descarrega a part per la vista amb registre.
  En anonimitzar, se n'esborren les files; el fitxer el fa caducar la 00 (`ERASABLE_KINDS`).
- **Inscripcions i assistència** (T-M02-16c; L-M02-07): a l'exportació, les seves inscripcions
  (activitat, estat, canal, preu, data i motiu de la cancel·lació) i la seva assistència (activitat,
  dia i si hi era). En anonimitzar, el motiu de la cancel·lació (text lliure, que pot dir alguna
  cosa de la persona) se substitueix per un text neutre; l'estat, el preu i l'assistència es
  queden. El motiu d'haver acceptat els requisits que faltaven (R18-08; també text lliure) segueix
  el mateix camí: a l'exportació, i neutre en anonimitzar. També els de la proposta de devolució,
  la resolució d'un reforç, el resultat del curs i el rebuig d'una tramitació. Al registre
  d'activitat, el motiu de tots passa a la referència (`audit_targets`; P-1138 B, decisió 131) i,
  al càrrec de la inscripció, només el motiu, que és el mateix (`audit_reasons`).
- **Fotos de què és autora** (T-M02-59; P-849, decisió 111, provisional): les fotos de les
  sortides lligades a la persona (`EnvironmentalPhoto.author_person`). A l'exportació, l'activitat,
  la data i si són publicables a la web, sense el fitxer. En anonimitzar, el crèdit passa a
  l'ajust `website.unknown_author` i el lligam es treu, amb una entrada al registre sense el nom i
  amb la referència, que `audit_targets` fa servir perquè el motiu d'una retirada (text lliure)
  passi a la referència. El resum de qui aprova diu quantes fotos són. Un autor de fora, sense
  lligam, és text lliure.
- **Fotos amb menors on surt** (ENC-024; P-1050 B, decisió 128): les fotos que diuen que hi surt
  (`EnvironmentalPhoto.people`). A l'exportació, l'activitat, la data i si és publicable, sense el
  fitxer. En anonimitzar, les actives es retiren i el lligam es treu, amb la referència al registre.
- **Representant d'un convidat menor de 14 anys** (ENC-025; P-1052 B, decisió 128). A l'exportació
  del menor, només quan es va registrar l'autorització: el nom, el correu i el telèfon són d'una
  altra persona, com el representant d'una alta (CA-M01-18). En anonimitzar el menor, s'esborren;
  l'autorització (quan i qui la va registrar) es queda, i els valors del registre passen a la
  referència (`audit_targets`).
- **Comentaris al fil d'una activitat** (ENC-146): a l'exportació, l'activitat, la data i quants
  fitxers porta, i que el text s'ha de revisar: pot parlar d'altres persones. El text és a les notes
  (`admin_notes`) i només surt si qui atén la sol·licitud l'ha revisat (P-1335 C, decisió 140),
  també el d'un comentari retirat (P-1372 B, decisió 141).
  En anonimitzar, el comentari i els fitxers es queden, perquè són del club; l'autor surt amb la
  referència, i el motiu d'haver-lo retirat (text lliure) es neutralitza, també al registre.
- **Disponibilitat com a instructor** (ENC-171; RN-M02-73): a l'exportació, el que ha dit. En
  anonimitzar, les files s'esborren; el resum de qui aprova no en diu res.
- **Activitats guardades** (ENC-167; RN-M02-72): a l'exportació, el títol i quan la va guardar. En
  anonimitzar, les files s'esborren. El resum de qui aprova l'esborrat no en diu res: ningú més no
  ha de saber què s'ha guardat una persona.
"""

from django.db.models import Count, Q
from django.utils.translation import gettext as _
from django.utils.translation import ngettext

from apps.core import audit, business_settings
from apps.core.models import AuditEntry
from apps.core.privacy import note, notes_export_enabled

from . import environment_photos, public, states
from .attendance import day_of
from .models import (
    Activity,
    ActivityComment,
    Attendance,
    CertificationCardPhoto,
    CertificationFiling,
    CourseOutcome,
    DiverCertification,
    Enrolment,
    EnrolmentGuardian,
    EnvironmentalPhoto,
    InstructorAvailability,
    LeaveRequest,
    PracticeAssessment,
    RefundProposal,
    ReinforcementRequest,
    SavedActivity,
    Session,
)

CERTIFICATION_ANONYMISED = "activities.certification.anonymised"
PHOTO_AUTHOR_ANONYMISED = "activities.environment_photo.author_anonymised"
PHOTO_PERSON_REMOVED = "activities.environment_photo.person_removed"


def _certifications(person):
    return DiverCertification.objects.filter(person=person).select_related("level", "speciality")


def _comments(person):
    """Els que ha escrit la persona, i cap altre."""
    rows = ActivityComment.objects.filter(author__person=person).select_related("activity")
    return rows.annotate(file_count=Count("files")).order_by("created_at", "pk")


def admin_notes(person) -> list[dict]:
    """El text dels seus comentaris, per a l'exportació amb les notes revisades (`core.privacy`)."""
    return [
        note(
            f"activities.comment.{c.pk}",
            (
                _("Comentari seu, retirat, a l'activitat «%(title)s»")
                if c.withdrawn_at
                else _("Comentari seu a l'activitat «%(title)s»")
            )
            % {"title": c.activity.title},
            c.created_at,
            c.text,
        )
        for c in _comments(person)
    ]


def export(person) -> dict:
    return {
        "titulacions": [
            {
                "nivell": c.level.name if c.level_id else None,
                "especialitat": c.speciality.name if c.speciality_id else None,
                "agencia": c.agency.name if c.agency_id else None,
                "emesa_per": c.issuer,
                "numero": c.number,
                "numero_del_certificat": c.certificate_number,
                "data": c.issued_on,
                "origen": c.get_source_display(),
                "verificada": c.is_verified,
                "rebutjada_el": c.rejected_at,
                "motiu_del_rebuig": c.rejection_reason,
            }
            for c in _certifications(person)
        ],
        # T-M02-43 (P-552): les dades de la foto; la foto, des de «Les meves titulacions».
        "fotos_dels_carnets": [
            {
                "titulacio": str(p.certification.level or p.certification.speciality or ""),
                "cara": p.get_side_display(),
                "pujada_el": p.uploaded_at,
            }
            for p in CertificationCardPhoto.objects.filter(certification__person=person)
            .select_related("certification__level", "certification__speciality")
            .order_by("uploaded_at", "pk")
        ],  # fmt: skip
        "sessions_on_fa_classe": [
            {"activitat": s.activity.title, "comenca": s.starts_at, "classe": s.get_kind_display()}
            for s in Session.objects.filter(instructors=person).select_related("activity")
        ],
        # T-M02-17: les avaluacions de les seves pràctiques, amb l'observació.
        "avaluacions": [
            {
                "activitat": a.session.activity.title,
                "sessio": a.session.starts_at,
                "resultat": a.get_result_display(),
                "observacio": a.notes,
            }
            for a in PracticeAssessment.objects.filter(enrolment__person=person)
            .select_related("session__activity")
            .order_by("session__starts_at", "pk")
        ],  # fmt: skip
        # T-M02-18: les propostes de reforç, amb el motiu pedagògic.
        "propostes_de_reforc": [
            {
                "activitat": r.enrolment.activity.title,
                "classes": r.classes,
                "motiu": r.reason,
                "estat": r.get_status_display(),
                "preu_centims": r.price_cents,
            }
            for r in ReinforcementRequest.objects.filter(enrolment__person=person)
            .select_related("enrolment__activity")
            .order_by("created_at", "pk")
        ],  # fmt: skip
        # T-M02-16c: les seves inscripcions i la seva assistència, sense cap altra persona.
        "inscripcions": [
            {
                "activitat": e.activity.title,
                "estat": e.get_status_display(),
                "canal": e.get_channel_display(),
                "preu_centims": e.price_cents,
                "inscrita_el": e.created_at,
                "motiu_de_la_cancellacio": e.cancelled_reason,
                # R18-08 (RN-M02-65): els requisits que faltaven i van ser acceptats, i el motiu.
                "motiu_dels_requisits_acceptats": e.requirements_accepted_reason,
                # ENC-025: només el fet i la data; les dades del representant són d'altri.
                "autoritzacio_del_representant_registrada_el": (
                    e.guardian.authorised_at if hasattr(e, "guardian") else None
                ),
            }
            for e in Enrolment.objects.filter(person=person)
            .select_related("activity", "guardian")
            .order_by("created_at", "pk")
        ],  # fmt: skip
        # ENC-076 (P-1136 C): les baixes que ha demanat i la resposta.
        "sollicituds_de_baixa": [
            {
                "activitat": r.enrolment.activity.title,
                "demanada_el": r.created_at,
                "motiu": r.reason,
                "estat": r.get_status_display(),
                "resposta": r.decision_reason,
                "resposta_el": r.decided_at,
            }
            for r in LeaveRequest.objects.filter(enrolment__person=person)
            .select_related("enrolment__activity")
            .order_by("created_at", "pk")
        ],  # fmt: skip
        "assistencia": [
            {
                "activitat": a.enrolment.activity.title,
                "dia": day_of(a.enrolment.activity, a.session),
                "hi_era": a.present,
            }
            for a in Attendance.objects.filter(enrolment__person=person)
            .select_related("enrolment__activity", "session")
            .order_by("enrolment__activity__starts_on", "session__starts_at", "pk")
        ],  # fmt: skip
        # T-M02-59 (P-849): les fotos de què és autora, sense el fitxer.
        "fotos_de_que_es_autora": [
            {
                "activitat": p.result.activity.title,
                "pujada_el": p.uploaded_at,
                "publicable_a_la_web": public.publishable_photo(p.pk) is not None,
            }
            for p in EnvironmentalPhoto.objects.filter(author_person=person)
            .select_related("result__activity")
            .order_by("uploaded_at", "pk")
        ],  # fmt: skip
        # ENC-024 (P-1050 B): les fotos amb menors que diuen que hi surt, sense el fitxer.
        "fotos_on_surt": [
            {
                "activitat": p.result.activity.title,
                "pujada_el": p.uploaded_at,
                "estat": p.get_status_display(),
                "publicable_a_la_web": public.publishable_photo(p.pk) is not None,
            }
            for p in EnvironmentalPhoto.objects.filter(people=person)
            .select_related("result__activity")
            .order_by("uploaded_at", "pk")
        ],  # fmt: skip
        # ENC-146 i ENC-180 (P-1335 C): el text, només a les notes revisades (`admin_notes`).
        "comentaris_a_les_activitats": [
            {
                "activitat": c.activity.title,
                "publicat_el": c.created_at,
                "fitxers": c.file_count,
                "retirat_el": c.withdrawn_at,
                "text": _("Retirat: el text no s'inclou.")
                if c.withdrawn_at and not notes_export_enabled()
                else _(
                    "S'ha de revisar abans de donar-te'l, perquè pot parlar d'altres persones. Si "
                    "ja s'ha revisat, és a les notes d'aquest fitxer; si no, demana'l al club."
                ),
            }
            for c in _comments(person)
        ],
        "disponibilitat_com_a_instructor": [
            {
                "pot": a.can,
                "des_del_dia": a.starts_on,
                "fins_al_dia": a.ends_on,
                "cada_setmana": a.weekly,
                "des_de_les": a.starts_at,
                "fins_a_les": a.ends_at,
            }
            for a in InstructorAvailability.objects.filter(person=person).order_by("starts_on")
        ],
        "activitats_guardades": [
            {"activitat": s.activity.title, "guardada_el": s.saved_at}
            for s in SavedActivity.objects.filter(person=person)
            .select_related("activity")
            .order_by("saved_at", "pk")
        ],
        "activitats_de_que_es_responsable": [
            {"activitat": a.title, "data_d_inici": a.starts_on, "estat": a.get_status_display()}
            for a in Activity.objects.filter(responsible=person)
        ],
    }


def audit_targets(person) -> dict:
    ids = [str(pk) for pk in _certifications(person).values_list("pk", flat=True)]
    # Revisió T-M02-59: les fotos de què era autora, per l'entrada que deixa `anonymise` (el
    # lligam ja no hi és): el motiu d'una retirada, text lliure, passa a la referència. També les
    # fotos on sortia (ENC-024).
    photos = (
        AuditEntry.objects.filter(
            action__in=(PHOTO_AUTHOR_ANONYMISED, PHOTO_PERSON_REMOVED),
            details__ref=person.anonymous_ref,
        )
        .values_list("target_id", flat=True)
        .distinct()
    )
    guardians = EnrolmentGuardian.objects.filter(enrolment__person=person)
    targets = {
        "activities.divercertification": ids,
        "activities.environmentalphoto": list(photos),
        "activities.enrolmentguardian": list(guardians.values_list("pk", flat=True)),
        # P-1138 B (decisió 131): els objectes amb un motiu escrit a mà sobre la persona.
        "activities.enrolment": _pks(Enrolment, person=person),
        "activities.refundproposal": _pks(RefundProposal, enrolment__person=person),
        "activities.reinforcementrequest": _pks(ReinforcementRequest, enrolment__person=person),
        "activities.courseoutcome": _pks(CourseOutcome, enrolment__person=person),
        "activities.certificationfiling": _pks(CertificationFiling, person=person),
        "activities.leaverequest": _pks(LeaveRequest, enrolment__person=person),  # ENC-076
        "activities.activitycomment": _pks(ActivityComment, author__person=person),  # ENC-146
    }
    return {label: pks for label, pks in targets.items() if pks}


def _pks(model, **match) -> list:
    return list(model.objects.filter(**match).values_list("pk", flat=True))


def audit_reasons(person) -> dict:
    """El motiu de cancel·lar la inscripció també és al registre dels càrrecs que anul·la: el seu
    i els dels reforços (ENC-097)."""
    paid = Enrolment.objects.filter(person=person, charge__isnull=False)
    extra = ReinforcementRequest.objects.filter(enrolment__person=person, charge__isnull=False)
    return {
        "core.charge": [
            *paid.values_list("charge_id", flat=True),
            *extra.values_list("charge_id", flat=True),
        ]
    }


def describe(person) -> list[str]:
    lines = []
    # Revisió T-M02-59: també fa que la purga de «Crea el compte» se salti un autor de fotos.
    if count := EnvironmentalPhoto.objects.filter(author_person=person).count():
        unknown = business_settings.get(environment_photos.UNKNOWN_AUTHOR)
        lines.append(
            ngettext(
                "És autora d'%(count)s foto de les sortides: el crèdit passarà a «Foto: "
                "%(unknown)s».",
                "És autora de %(count)s fotos de les sortides: el crèdit passarà a «Foto: "
                "%(unknown)s».",
                count,
            )
            % {"count": count, "unknown": unknown}
        )
    if count := EnvironmentalPhoto.objects.filter(people=person).count():
        lines.append(
            ngettext(
                "Surt a %(count)s foto de les sortides on hi ha menors d'edat: es retirarà.",
                "Surt a %(count)s fotos de les sortides on hi ha menors d'edat: es retiraran.",
                count,
            )
            % {"count": count}
        )
    if count := _certifications(person).count():
        lines.append(
            ngettext(
                "Té %(count)s titulació: se n'esborraran el número i el motiu si s'ha rebutjat.",
                "Té %(count)s titulacions: se n'esborraran el número i el motiu si s'han rebutjat.",
                count,
            )
            % {"count": count}
        )
    guardians = EnrolmentGuardian.objects.filter(enrolment__person=person).exclude(email="")
    if count := guardians.count():
        lines.append(
            ngettext(
                "Té %(count)s inscripció amb les dades del representant: s'esborraran.",
                "Té %(count)s inscripcions amb les dades del representant: s'esborraran.",
                count,
            )
            % {"count": count}
        )
    if count := ActivityComment.objects.filter(author__person=person).count():
        lines.append(
            ngettext(
                "Ha escrit %(count)s comentari en una activitat: es queda, amb la referència en "
                "lloc del nom.",
                "Ha escrit %(count)s comentaris en activitats: es queden, amb la referència en "
                "lloc del nom.",
                count,
            )
            % {"count": count}
        )
    live = Activity.objects.filter(responsible=person, status__in=states.EDITABLE_STATUSES)
    if count := live.count():
        lines.append(
            ngettext(
                "És responsable de %(count)s activitat en preparació o en marxa: cal posar-hi "
                "una altra persona.",
                "És responsable de %(count)s activitats en preparació o en marxa: cal posar-hi "
                "una altra persona.",
                count,
            )
            % {"count": count}
        )
    return [str(line) for line in lines]


def anonymise(person, *, by, request=None) -> None:
    # T-M02-43 (RN-M02-54): les fotos dels carnets s'esborren al moment. La 00 fa caducar els
    # fitxers (`ERASABLE_KINDS`) a la mateixa transacció i els esborra en confirmar-la.
    CertificationCardPhoto.objects.filter(certification__person=person).delete()
    SavedActivity.objects.filter(person=person).delete()  # ENC-167
    InstructorAvailability.objects.filter(person=person).delete()  # ENC-171
    # T-M02-16c, R18-08 i P-1138 B: els motius són text lliure. L'estat, el preu, qui i quan es
    # queden. La base de dades demana un motiu (cancel·lada, acceptada, no apte, rebutjada): un
    # text neutre.
    neutral = _("Esborrat RGPD de la persona.")
    own_photos = Q(author_person=person) | Q(people=person)
    for rows, field in (
        (Enrolment.objects.filter(person=person), "cancelled_reason"),
        (Enrolment.objects.filter(person=person), "requirements_accepted_reason"),
        (RefundProposal.objects.filter(enrolment__person=person), "reason"),
        (RefundProposal.objects.filter(enrolment__person=person), "decision_reason"),
        (ReinforcementRequest.objects.filter(enrolment__person=person), "decision_reason"),
        (CourseOutcome.objects.filter(enrolment__person=person), "reason"),
        (CertificationFiling.objects.filter(person=person), "reason"),
        (LeaveRequest.objects.filter(enrolment__person=person), "reason"),
        (LeaveRequest.objects.filter(enrolment__person=person), "decision_reason"),
        (EnvironmentalPhoto.objects.filter(own_photos), "retired_reason"),
        (ActivityComment.objects.filter(author__person=person), "withdrawn_reason"),
    ):
        rows.exclude(**{field: ""}).update(**{field: neutral})
    # ENC-025: les dades del representant s'esborren; que hi va haver autorització, i quan, no.
    EnrolmentGuardian.objects.filter(enrolment__person=person).update(name="", email="", phone="")
    # T-M02-17: l'observació pot dir alguna cosa de la persona; el resultat es queda.
    PracticeAssessment.objects.filter(enrolment__person=person).exclude(notes="").update(notes="")
    # T-M02-18: el motiu del reforç també pot dir alguna cosa de la persona.
    ReinforcementRequest.objects.filter(enrolment__person=person).exclude(reason="").update(
        reason=""
    )
    # T-M02-59 (P-849): el crèdit de les seves fotos passa a l'autor desconegut i es treu el lligam.
    unknown = business_settings.get(environment_photos.UNKNOWN_AUTHOR)
    for photo in EnvironmentalPhoto.objects.filter(author_person=person):
        photo.author, photo.author_person = unknown, None
        photo.save(update_fields=["author", "author_person"])
        audit.record(PHOTO_AUTHOR_ANONYMISED, actor=by, target=photo, field="author",
                     reason=neutral,
                     details={"ref": person.anonymous_ref}, request=request)  # fmt: skip
    # ENC-024 (P-1050 B): les fotos amb menors on surt es retiren i en perden el lligam.
    environment_photos.retire_with_person(person, by=by, reason=neutral, request=request)
    for photo in EnvironmentalPhoto.objects.filter(people=person):
        photo.people.remove(person)
        audit.record(PHOTO_PERSON_REMOVED, actor=by, target=photo, field="people", reason=neutral,
                     details={"ref": person.anonymous_ref}, request=request)  # fmt: skip
    # RN-M02-66: el motiu del rebuig és text lliure; una rebutjada n'ha de tenir un.
    _certifications(person).exclude(rejected_at=None).update(
        rejection_reason=_("Esborrat RGPD de la persona.")
    )
    for certification in _certifications(person).exclude(number=""):
        certification.number = ""
        certification.save(update_fields=["number"])
        audit.record(
            CERTIFICATION_ANONYMISED,
            actor=by,
            target=certification,
            field="number",
            reason=neutral,
            request=request,
        )
