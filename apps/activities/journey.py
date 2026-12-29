"""«Com va» d'un curs i d'una activitat (ENC-172; design-system §6.42): les inscripcions amb plaça
que encara no s'han acabat, a partir dels estats que ja hi ha. Només lectura; com
`members.journey` i `licences.journey`.

- El pagament només surt fet amb el càrrec pagat; si és gratuïta o el càrrec és anul·lat (també
  amb la devolució total), l'etapa no hi és.
- Una classe compta com a feta quan ja ha passat i no s'ha cancel·lat, i el dia, quan ja ha passat:
  si la persona hi era ho diu l'historial (P-1307). El reforç no compta.
- Una activitat deixa de sortir l'endemà de l'últim dia, si no queda res per pagar. Un curs que
  espera el resultat o la titulació continua sortint fins que el club l'acaba (P-1334).
- El material el diu el 03 (`extensions.journey_material`), i no surt si no en cal cap (P-1309).
- La llista d'espera i la plaça oferta no hi surten; tampoc un «no apte» ni una tramitació
  rebutjada, que la peça només sap dir com a «Rebutjada» (P-1308).
- L'administració (`viewer`) hi veu les inscripcions de la fitxa (`reports.enrolments_of`: AC7 i
  AC8) i, de cada dada, l'etapa només amb el permís d'on ja surt. Una etapa que no pot veure no hi
  és, i les altres no en diuen res.
"""

from functools import cache

from django.db.models import Prefetch
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core import texts
from apps.core.models import Charge
from apps.core.permissions import has_perm
from apps.members.journey import payment, stages, with_action

from . import extensions, permissions, reports
from .models import Activity, CertificationFiling, CourseOutcome, Enrolment, Session

A, F, S = Activity.Status, CertificationFiling.Status, Enrolment.Status
COURSE = "texts-activities.recorregut-curs-"
ACTIVITY = "texts-activities.recorregut-activitat-"
PAYMENTS = "payments.view"  # B6, com la secció «Pagaments» de la fitxa


def _sees_results(viewer, activity, perms) -> bool:
    """El resultat (AC13, o AC12 a les seves), la tramitació (AC26) i la titulació (AC29). Si en
    falta cap, no en surt cap: una etapa sola diria com ha anat la que no es veu."""

    def may(code, obj=None):
        return viewer is None or has_perm(viewer, code, obj, permissions=perms)

    decided = may(permissions.CERTIFICATE) or may(permissions.OUTCOME, activity)
    return decided and may(permissions.FILINGS) and may(permissions.CERTIFICATIONS)


def _when(moment) -> dict:
    local = timezone.localtime(moment)
    return {"day": texts.short_date(local), "time": f"{local:%H:%M}"}


def _classes(activity, now) -> tuple[bool, object, str] | None:
    """Si ja s'han fet totes les classes del grup, quan ha acabat l'última i quantes en van. `None`
    si el curs s'ha acabat sense cap: l'etapa no es quedaria mai feta."""
    sessions = activity.sessions.all()  # les del grup, per ordre (`activity_journeys`)
    if not sessions:
        if activity.status in (A.DONE, A.CLOSED) or activity.ends_on < timezone.localdate(now):
            return None
        return False, None, _("Encara no hi ha classes programades.")
    done = sum(s.ends_at <= now for s in sessions)
    note = _("%(done)s de %(total)s fetes.") % {"done": done, "total": len(sessions)}
    following = next((s for s in sessions if s.starts_at > now), None)
    if following:
        note += " " + _("La pròxima: %(day)s, a les %(time)s.") % _when(following.starts_at)
    return done == len(sessions), max(s.ends_at for s in sessions), note


def _results(enrolment) -> list[tuple] | None:
    """Les etapes de després de les classes, o `None` si el recorregut s'ha acabat sense titulació.
    L'homologació, només si la fitxa del curs dona una titulació oficial (RN-M02-52)."""
    outcome = getattr(enrolment, "outcome", None)
    activity = enrolment.activity
    if outcome is None:
        if activity.status == A.CLOSED:  # ja no s'hi pot posar cap resultat
            return None
    elif outcome.result == CourseOutcome.Result.FAIL:
        return None
    filing = next(iter(outcome.filings.all()), None) if outcome else None
    if filing and filing.status == F.REJECTED:
        return None
    issued = bool(outcome and outcome.certificate_number)
    rows = [("avaluacio", _("Avaluació"), outcome is not None, outcome and outcome.decided_at)]
    if filing or (activity.catalogue_entry.official_level_id and not issued):
        filed = filing is not None and filing.status in (F.FILED, F.DONE)
        rows.append(("homologacio", _("Homologació"), filed, filing and filing.filed_at))
        issued = filing is not None and filing.status == F.DONE
    return [*rows, ("titulacio", _("Titulació"), issued, None)]


def _day(activity) -> str:
    first, last = texts.short_date(activity.starts_on), texts.short_date(activity.ends_on)
    if first == last:
        return f"{first}."
    return _("Del %(first)s al %(last)s.") % {"first": first, "last": last}


def _rows(enrolment, material, viewer, perms, now) -> tuple[list[tuple], dict] | None:
    """(clau, títol, feta, moment) de cada etapa i les notes que va calculant el servidor."""
    activity = enrolment.activity
    rows = [("inscripcio", _("Inscripció"), True, enrolment.created_at)]
    charge, owed = enrolment.charge, False
    if (
        charge
        and charge.status != Charge.Status.CANCELLED  # tornat o anul·lat: no hi ha res a pagar
        and (viewer is None or has_perm(viewer, PAYMENTS, permissions=perms))
    ):
        paid, moment = payment(charge)
        owed = not paid
        rows.append(("pagament", _("Pagament"), paid, moment))
    if activity.kind == Activity.Kind.COURSE:
        notes, classes = {}, _classes(activity, now)
        if classes:
            done, moment, notes["classes"] = classes
            rows.append(("classes", _("Classes"), done, moment))
        if _sees_results(viewer, activity, perms):
            results = _results(enrolment)
            if results is None:
                return None
            rows += results
        elif activity.status == A.CLOSED:  # per a tothom igual: no diu com ha anat
            return None
        return rows, notes
    passed = activity.ends_on < timezone.localdate(now)
    if passed and not owed:  # qui no veu els pagaments tampoc no els dedueix de si hi és
        return None
    if material:
        rows.append(("material", _("Material"), *material))
    # «Feta» no surt mai feta: llavors el recorregut ja s'ha acabat.
    rows += [("dia", _("El dia"), passed, None), ("feta", _("Feta"), False, None)]
    return rows, {"dia": _day(activity)}


def activity_journeys(
    person, *, activity=None, payable=None, viewer=None, perms=None, now=None
) -> list[dict]:
    """Un per inscripció, per la data de l'activitat. `payable`, com a `join_journey`. Sense
    `viewer`, són els de la mateixa persona. `activity`: només els d'aquesta (la seva clau)."""
    enrolments = Enrolment.objects.filter(person=person)
    if viewer is not None:
        enrolments = reports.enrolments_of(person, viewer=viewer, perms=perms)
        if enrolments is None:
            return []
    if activity is not None:
        enrolments = enrolments.filter(activity=activity)
    group = Session.objects.filter(cancelled=False, reinforcement_for=None).order_by("starts_at")
    enrolments = (
        enrolments.filter(status__in=(S.PENDING_PAYMENT, S.CONFIRMED))
        .exclude(activity__status__in=(A.DRAFT, A.CANCELLED))
        .exclude(activity__kind=Activity.Kind.ACTIVITY, activity__status__in=(A.DONE, A.CLOSED))
        .select_related("activity__catalogue_entry", "charge", "outcome")
        .prefetch_related(
            "charge__payments__cancellation",
            "outcome__filings",
            Prefetch("activity__sessions", queryset=group),
        )
        .order_by("activity__starts_on", "pk")
    )
    outings = [e for e in enrolments if e.activity.kind == Activity.Kind.ACTIVITY]
    material = extensions.journey_material(outings, viewer=viewer, permissions=perms)
    text = cache(texts.current)  # el mateix a totes: es llegeix una vegada
    found = []
    for enrolment in enrolments:
        activity = enrolment.activity
        built = _rows(enrolment, material.get(enrolment.pk), viewer, perms, now or timezone.now())
        if built is None or built[0][-1][2]:  # sense final, o amb l'última etapa ja feta
            continue
        rows, notes = built
        prefix = COURSE if activity.kind == Activity.Kind.COURSE else ACTIVITY
        shown = stages([(prefix + key, *rest) for key, *rest in rows], text)
        for stage, (key, *_rest) in zip(shown, rows, strict=True):
            stage["detall"] = f"{notes.get(key, '')} {stage['detall']}".strip()
        journey = {
            "id": f"recorregut-inscripcio-{enrolment.pk}",
            "titol": activity.title,
            "etapes": shown,
        }
        journey = with_action(journey, enrolment.charge, payable, _("Paga la inscripció"))
        if "accio_url" in journey and enrolment.payment_due_at:
            until = _("Es pot pagar fins al %(day)s, a les %(time)s.") % _when(
                enrolment.payment_due_at
            )
            journey["accio_detall"] += f" {until}"
        found.append(journey)
    return found
