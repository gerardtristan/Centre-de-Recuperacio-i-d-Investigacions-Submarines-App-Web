"""Les seccions plegades de la fitxa del soci (ENC-123, decisió 134): quotes, llicència, historial
d'estats i tipus, correccions de la data d'alta i consentiments i, amb la P-1275 (B), activitats i
pagaments, que llegeixen els serveis del 02 i del 05b, i els documents de les llicències (ENC-134),
que llegeixen els del 06.

Cada secció comprova aquí el seu permís, tant si la demana la fitxa com si és el fragment de
«Carrega'n més»: sense permís no hi ha ni secció, ni línia de resum, ni fragment («no trobat»). La
línia plegada només diu coses que ja són a les files de la secció."""

from dataclasses import dataclass

from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from apps.core import business_settings, charges
from apps.core.consents import IMAGE_KINDS
from apps.core.models import Charge, Consent, Person
from apps.core.permissions import has_perm, permission_required, request_permissions
from apps.members import fees, instalments, journey, licences, member_edit, roster
from apps.members import settings as values
from apps.members.forms import LEGAL_LABELS
from apps.members.models import AnnualFee, Member, MemberStatusChange
from apps.members.permissions import P3A
from apps.members.templatetags.vigencia import vigencia

# shortcut: cada secció llegeix totes les seves files en una consulta i en pinta unes quantes; si
# mai un soci en té milers, que `rows` sigui una consulta i es talli a la base de dades.


def load_member(pk, vis) -> Member:
    members = Member.objects.select_related("person", "type")
    if vis.fees:
        members = roster.with_fee_data(members)
    return get_object_or_404(members, pk=pk)


def _fees(request, member, vis, perms, shown):
    """P10. T-M01-40: amb P22, eximir-ne o anul·lar-ne una de pendent; amb M14 (P-12), registrar-ne
    el pagament a mà; amb P23, els terminis; amb B7, reenviar l'alternativa. Els serveis tornen a
    comprovar el permís, el motiu i el conflicte d'interès."""
    if not vis.fees:
        return None
    from apps.payments import resend as payment_resend  # el 05b importa el 01

    user = request.user
    other = member.person_id != user.person_id
    can_pay = other and has_perm(user, charges.MANUAL_PAYMENT, write=True, permissions=perms)
    can_split = other and instalments.can_edit(user, perms)
    can_resend = has_perm(user, payment_resend.RESEND, write=True, permissions=perms)
    # De la més recent a la més antiga; dins d'un període, els terminis en ordre (1, 2, 3) i
    # després la resta (T-F1-01, V25).
    found = sorted(
        AnnualFee.objects.filter(member=member).select_related("charge", "exemption"),
        key=lambda f: (
            -f.period,
            -f.sequence,
            f.kind != AnnualFee.Kind.INSTALMENT,
            f.instalment,
            -f.pk,
        ),
    )
    visible = found[:shown]
    again = payment_resend.alternatives([f.charge_id for f in visible]) if can_resend else ()
    # Només la quota que venç el dia que es va aprovar l'alta pot ser la d'una alta presencial
    # (`is_in_person_join_fee`): la resta no cal consultar-la, i les consultes no creixen.
    joined = {
        timezone.localdate(j.resolved_at) for j in member.person.approved_joins if j.resolved_at
    }
    rows = []
    for fee in visible:
        is_open = fee.charge.status == Charge.Status.PENDING
        annual = fee.kind == AnnualFee.Kind.ANNUAL
        rows.append(
            {
                "fee": fee,
                "amount": charges.euros(fee.charge.amount_cents),
                "open": is_open,
                "annual": annual,
                "exemption": getattr(fee, "exemption", None),
                "resend": fee.charge_id in again,
                "can_pay": can_pay  # M14 amb el càrrec (nivell d'objecte)
                and is_open
                and has_perm(
                    user, charges.MANUAL_PAYMENT, fee.charge, write=True, permissions=perms
                ),
                # T-M01-49c, part 2: la quota d'una alta presencial, a terminis (P23; P-415).
                "can_split": can_split
                and annual
                and is_open
                and fee.due_on in joined
                and instalments.can_choose_in_person(fee, user, perms),
            }
        )
    # T-F1-01 (V25): un sol «Edita els terminis» per pla, fora de les files (el primer termini
    # obert; la pantalla d'edició mostra tot el pla).
    plans = {}
    for fee in found:
        if fee.kind == AnnualFee.Kind.INSTALMENT and fee.charge.status == Charge.Status.PENDING:
            plans.setdefault((fee.period, fee.sequence), fee)
    return {
        "rows": rows,
        "total": len(found),
        "can_exempt": other and fees.can_exempt(user, perms),
        "can_record_payment": can_pay,
        "can_edit_instalments": can_split,
        "can_resend": can_resend,
        "instalment_plans": list(plans.values()),
        # Una quota antiga per pagar no pot quedar amagada darrere de la línia plegada.
        "unpaid_more": sum(f.charge.status in fees.UNPAID_CHARGE for f in found[1:]),
    }


def _activities(request, member, vis, perms, shown):
    """AC7 i AC8, amb l'abast de la llista de participants: ho decideix el servei del 02."""
    from apps.activities.reports import enrolments_of  # el 02 importa el 01

    found = enrolments_of(member.person, viewer=request.user, perms=perms)
    return None if found is None else _enrolments(found, shown)


def _enrolments(found, shown):
    """La línia plegada diu la més recent que encara val, si n'hi ha cap: una de cancel·lada no
    amaga la que està pendent (P-1276 B)."""
    found = list(found)
    first = next((row for row in found if row.status not in row.ENDED), None)
    return {"rows": found[:shown], "total": len(found), "first": first or (found and found[0])}


def _payments(request, member, vis, perms, shown):
    """B6, com el llistat de pagaments. «Quotes» diu què es deu; aquí, cada intent de pagament
    (també el fallit) de qualsevol càrrec, amb l'enllaç a la seva fitxa (ENC-131)."""
    from apps.payments.attempts import of_person  # el 05b importa el 01

    found = of_person(member.person, viewer=request.user, perms=perms)
    if found is None:
        return None
    rows = [{"attempt": a, "amount": charges.euros(a.amount_cents)} for a in found]
    return {"rows": rows[:shown], "total": len(rows)}


def _licences(request, member, vis, perms, shown):
    """P19 (T-M01-23). ENC-133: s'afegeix amb el formulari del 06 (LC3), que ho torna a comprovar.
    El resum diu la de caducitat confirmada més tardana (com `licence_record`, RN-M01-50)."""
    user = request.user
    if not licences.can_view(user, perms):
        return None
    found = list(member.licence_records.order_by("-issued_on", "-id"))
    current = max(
        (r for r in found if r.expires_on and not r.expiry_declared and r.cancelled_on is None),
        key=lambda r: r.expires_on,
        default=None,
    )
    first = current or next((r for r in found if r.cancelled_on is None), None)
    return {
        "rows": found[:shown],
        "total": len(found),
        "first": first or (found[0] if found else None),
        # Una de nova per confirmar no pot quedar amagada darrere d'una de confirmada i caducada.
        "to_confirm": sum(
            r.expiry_declared and r.cancelled_on is None for r in found if r != first
        ),
        "expiry": vigencia(current.expires_on, "llicencia") if current else None,
        "can_manage": licences.can_manage(user, perms),
        "can_add": member.person.status == Person.Status.ACTIVE and licences.can_add(user, perms),
        "own": member.person_id == user.person_id,
    }


def _documents(request, member, vis, perms, shown):
    """LC12 i, per a la còpia del DNI, C2 (RN-M06-29). Sense cap llicència al 06, cap secció."""
    from apps.licences import documents  # el 06 importa el 01

    user, person = request.user, member.person
    if not documents.may(user, person, identity=False, permissions=perms):
        return None
    found = list(person.licences.select_related("licence_type").order_by("-expires_on", "-pk"))
    if not found:
        return None
    saved = {}
    for row in documents.shown(user, person, licence__person=person):
        if row["can_open"]:
            saved.setdefault(row["attachment"].licence_id, []).append(row["attachment"])
    sees_identity = documents.may(user, person, identity=True, permissions=perms)
    missing = documents.missing_identity(found) if sees_identity else ()
    rows = [
        {"licence": row, "documents": saved.get(row.pk, []), "missing": row.pk in missing}
        for row in found[:shown]
    ]
    return {
        "rows": rows,
        "total": len(found),
        "saved": sum(map(len, saved.values())),
        "missing": bool(missing),
        "can_upload": documents.may(user, person, identity=False, write=True, permissions=perms),
    }


def journeys(user, person, perms) -> list[dict]:
    """ENC-172: els recorreguts oberts que veu la persona («Com va»), amb el permís de cada dada:
    l'alta, P3a, i l'etapa de la quota, P10; les activitats, AC7 i AC8 (`activities.journey`); les
    llicències, LC4. Mai cap acció."""
    from apps.activities.journey import activity_journeys  # el 02 i el 06 importen el 01
    from apps.licences import listing
    from apps.licences.journey import licence_journeys

    if person.status != Person.Status.ACTIVE:
        return []
    found = []
    if has_perm(user, P3A, permissions=perms):
        show_fee = has_perm(user, roster.FEES, permissions=perms)
        join = journey.join_journey(person, show_fee=show_fee)
        found += [join] if join else []
    found += activity_journeys(person, viewer=user, perms=perms)
    if has_perm(user, listing.LIST_PERMISSION, permissions=perms):
        found += licence_journeys(person)
    return found


def _history(request, member, vis, perms, shown):
    """P4, també amb «dades mínimes». «Des del» només surt d'un canvi fet a la plataforma: el d'un
    soci importat és la data d'alta, que «dades mínimes» no veu."""
    found = list(
        member.status_changes.select_related("from_type", "to_type", "actor_account").order_by(
            "-created_at", "-id"
        )
    )
    change = next((c for c in found if c.from_status != c.to_status), None)
    platform = change is not None and change.origin == MemberStatusChange.Origin.PLATFORM
    return {
        "rows": found[:shown],
        "total": len(found),
        "since": change.effective_on if platform and change.to_status == member.status else None,
    }


def _join_date(request, member, vis, perms, shown):
    """P4 sencer: «dades mínimes» no veu la data d'alta. Sense cap correcció, no hi ha secció."""
    if not vis.full:
        return None
    found = list(
        member.join_date_changes.select_related("actor_account").order_by("-created_at", "-id")
    )
    return {"rows": found[:shown], "total": len(found)} if found else None


def _consents(request, member, vis, perms, shown):
    """C2: l'últim estat de cada consentiment, com a l'àrea del soci."""
    if not vis.identity:
        return None
    latest = {}
    for consent in member.person.consents.select_related("legal_text"):
        latest[consent.legal_text.kind] = consent  # ordenats per data: queda l'última
    granted = {k for k, c in latest.items() if c.action == Consent.Action.GRANTED}
    found = [(LEGAL_LABELS.get(kind, kind), latest[kind]) for kind in sorted(latest)]
    return {
        "rows": found[:shown],
        "total": len(found),
        "granted": len(granted),
        "withdrawn": len(found) - len(granted),
        # ENC-043: només si en té algun de donat; el servei ho torna a comprovar.
        "can_withdraw_images": not granted.isdisjoint(IMAGE_KINDS)
        and member.person_id != request.user.person_id
        and member.person.status == Person.Status.ACTIVE
        and member_edit.can_withdraw_images(request.user, perms),
        "reason_max": member_edit.REASON_MAX,
    }


# Clau (adreça i àncora) → títol, plantilla de les files i qui les busca, en l'ordre de la fitxa.
SECTIONS = {
    "quotes": (_("Quotes"), "members/_member_fees.html", _fees),
    "activitats": (_("Activitats"), "members/_member_activities.html", _activities),
    "llicencia": (_("Llicència"), "members/_licence_records.html", _licences),
    "documents": (
        _("Documents de les llicències"),
        "members/_member_documents.html",
        _documents,
    ),
    "pagaments": (_("Pagaments"), "members/_member_payments.html", _payments),
    "historial": (_("Historial d'estats i tipus"), "members/_member_history.html", _history),
    "data-alta": (
        _("Correccions de la data d'alta"),
        "members/_join_date_history.html",
        _join_date,
    ),
    "consentiments": (_("Consentiments"), "members/_member_consents.html", _consents),
}


@dataclass(frozen=True)
class Screen:
    """Una fitxa amb seccions: les seves i les dues rutes de «Carrega'n més». La del no soci
    (`admin_non_members`) fa servir les mateixes peces, amb `member.person` i `member.pk`."""

    sections: dict
    page: str
    rows: str


MEMBER = Screen(SECTIONS, "administration:member_detail", "administration:member_section")


def _section(key, request, member, vis, perms, step, shown, screen) -> dict | None:
    title, template, find = screen.sections[key]
    section = find(request, member, vis, perms, shown)
    if section is None:
        return None
    left = section["total"] - len(section["rows"])
    return section | {
        "key": key,
        "title": title,
        "template": template,
        "others": section["total"] - 1,
        "paged": section["total"] > step,
        "more": min(step, left),
        "next": len(section["rows"]) + step,
        "page_url": reverse(screen.page, args=[member.pk]),
        "rows_url": reverse(screen.rows, args=[member.pk, key]),
    }


def _shown(request, step) -> int:
    """Quantes files es demanen a l'adreça; un valor que no val torna a les d'entrada."""
    asked = request.GET.get("files", "")
    return max(int(asked), step) if asked.isdecimal() and len(asked) < 6 else step


def sections_for(request, member, vis, perms, screen=MEMBER) -> list[dict]:
    """Les seccions que el compte pot veure. `?obre=<clau>` en deixa una d'oberta (en tornar d'un
    formulari o d'un error, i a «Carrega'n més» sense JavaScript, amb `&files=`)."""
    step = business_settings.get(values.DETAIL_ROWS)
    opened = request.GET.get("obre")
    found = (
        _section(
            key, request, member, vis, perms, step,
            _shown(request, step) if key == opened else step, screen,
        )
        for key in screen.sections
    )  # fmt: skip
    return [section | {"open": section["key"] == opened} for section in found if section]


def section_rows(request, member, vis, perms, key, screen=MEMBER):
    """Les files d'una secció (HTMX). Una secció sense permís, o que no existeix, «no trobat»."""
    if key not in screen.sections:
        raise Http404
    step = business_settings.get(values.DETAIL_ROWS)
    section = _section(key, request, member, vis, perms, step, _shown(request, step), screen)
    if section is None:
        raise Http404
    return render(request, section["template"], {"member": member, "s": section})


@never_cache
@permission_required(roster.LIST)
@require_GET
def member_section_view(request, pk, key):
    perms = request_permissions(request)
    vis = roster.visibility_for(request.user, perms)
    return section_rows(request, load_member(pk, vis), vis, perms, key)
