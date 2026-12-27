"""Pantalla de la prova de Cluber (T-M01-24; CA-M01-20, CA-20.1), alta presencial (T-M01-13),
llistat, fitxa i exportació de socis (T-M01-15) i altes pendents (T-M01-14), al final del fitxer.

Precisions: files de la T-M01-24 a docs/planning.md#ajustos-060-lectura (pantalla, recepció,
CSRF, registre de la prova i numeració).

- P18 es comprova abans de llegir el fitxer. La vista exterior és exempta de CSRF només perquè
  els gestors de pujada es puguin canviar abans que el CSRF llegeixi el POST (patró documentat
  de Django); `_protected` sí que està protegida.
- Un sol gestor de pujada, en memòria, que compta els bytes rebuts: mai cap fitxer temporal.
  Exactament un fitxer al camp `fitxer`. Si el cos declarat supera 1 MiB + 64 KiB, es rebutja
  abans de llegir-lo (413, sense registre: encara no s'ha comprovat el CSRF).
- Una entrada al registre per intent autoritzat i amb CSRF vàlid. L'empremta, només amb el
  fitxer complet i si no s'ha rebutjat per IBAN. La pantalla només fa servir `summary()`.
"""

import datetime
import unicodedata
from collections import Counter

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.files.uploadhandler import MemoryFileUploadHandler, StopUpload
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse, HttpResponseBadRequest
from django.http.multipartparser import MultiPartParserError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.utils.translation import ngettext
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt, csrf_protect
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from apps.accounts import personal_reset
from apps.core import audit, charges, erasure, persons
from apps.core import privacy as core_privacy
from apps.core.consents import IMAGE_KINDS
from apps.core.listing import (
    PER_PAGE,
    Listing,
    ListingForm,
    between,
    by_label,
    full_name,
    matches,
)
from apps.core.models import Charge, Consent, ImportBatch, ImportLine, Person
from apps.core.permissions import (
    has_perm,
    permission_required,
    request_permissions,
    require_perm,
)
from apps.members import (
    admissions,
    cards,
    fees,
    instalments,
    join,
    member_edit,
    member_requests,
    roster,
    services,
)
from apps.members import birth_date as birth_date_rules
from apps.members.fee_rules import local_today
from apps.members.forms import LEGAL_LABELS, JoinForm
from apps.members.imports import cluber, final
from apps.members.models import AnnualFee, Member, MemberCard, MemberRequest
from apps.members.services import OwnMemberChange
from apps.members.views.public import PREVIEW, render_preview

FIELD = "fitxer"
# Marge per a les capçaleres del multipart: no amplia el límit del CSV (cluber.MAX_BYTES).
BODY_CEILING = cluber.MAX_BYTES + 64 * 1024

RECEPTION_MESSAGES = {
    "too_large": cluber.MESSAGES["too_large"],
    "no_file": _("No s'ha rebut cap fitxer. Tria un fitxer CSV i torna-ho a provar."),
    "too_many_files": _("Cal enviar exactament un fitxer CSV, al camp del formulari."),
    "unreadable": _("No s'ha pogut llegir la pujada. Torna-ho a provar."),
}
RELATION = _("Relació entre el document i el número")
WHOLE_ROW = _("Tot el registre")


class _OneFileInMemory(MemoryFileUploadHandler):
    """Un sol fitxer al camp previst, només en memòria, amb els bytes comptats en arribar."""

    def __init__(self, request=None):
        super().__init__(request)
        self.problem = None
        self.files = 0
        self.received = 0

    def handle_raw_input(self, *args, **kwargs):
        # Sempre en memòria, sigui quina sigui la mida declarada: no hi ha cap gestor de disc.
        self.activated = True

    def new_file(self, field_name, *args, **kwargs):
        self.files += 1
        if field_name != FIELD or self.files > 1:
            self.problem = "too_many_files"
            raise StopUpload(connection_reset=False)
        super().new_file(field_name, *args, **kwargs)

    def receive_data_chunk(self, raw_data, start):
        self.received += len(raw_data)
        if self.received > cluber.MAX_BYTES:
            self.problem = "too_large"
            raise StopUpload(connection_reset=False)
        return super().receive_data_chunk(raw_data, start)


def _declared_length(request) -> int:
    try:
        return int(request.META.get("CONTENT_LENGTH") or 0)
    except ValueError:
        return 0


@csrf_exempt
@never_cache
@require_http_methods(["GET", "POST"])
@permission_required("members.cluber_import.run")
def cluber_preview_view(request):
    handler = _OneFileInMemory(request)
    request.upload_handlers = [handler]  # abans que res llegeixi el POST
    if request.method == "POST" and _declared_length(request) > BODY_CEILING:
        return _page(request, reception="too_large", status=413)
    try:
        return _protected(request, handler)
    except MultiPartParserError:
        return _page(request, reception="unreadable", status=400)


@csrf_protect
def _protected(request, handler):
    if request.method == "GET":
        return _page(request)
    files = request.FILES.getlist(FIELD)
    problem = handler.problem
    if problem is None and len(files) != 1:
        problem = "no_file" if not files else "too_many_files"
    if problem:
        _record(request, problem)
        status = 413 if problem == "too_large" else 400
        return _page(request, reception=problem, status=status, recorded=True)

    data = files[0].read()
    if request.POST.get("accio") == "importa":
        return _confirm(request, data)
    summary = cluber.preview(data).summary()
    rejected = summary["rejected"]
    # 079 (A-26, P-65 punt 1): l'empremta registrada és la canònica de les columnes llegides,
    # calculada sense la d'IBAN; mai la del fitxer tal com arriba, que depèn de l'IBAN.
    _record(request, rejected, summary["counts"], summary["fingerprint"] or None)
    return _page(request, summary=summary, recorded=True)


def _record(request, rejected, counts=None, sha256=None):
    details = {"rejected": rejected, "counts": counts or {}}
    if sha256:
        details["file_sha256"] = sha256
    audit.record(audit.Action.CLUBER_PREVIEW, actor=request.user, details=details, request=request)


def _page(
    request,
    *,
    summary=None,
    reception=None,
    status=200,
    recorded=False,
    closed=False,
    done=None,
    refused=None,
):
    context = {
        "summary": summary,
        "reception": RECEPTION_MESSAGES.get(reception),
        "recorded": recorded,
        "closed": closed,
        "allowed": final.is_allowed(),
        "batches": ImportBatch.objects.filter(
            kind=ImportBatch.Kind.CLUBER, confirmed_at__isnull=False
        ).order_by("-pk"),
    }
    if summary:
        context.update(_display(summary))
        context["decisions"] = _decisions(summary)
        context["document_types"] = Person.DocumentType.choices
    if refused:
        context["refused"] = final.MESSAGES[refused.code]
        context["refused_rows"] = refused.rows
    if done:
        context["done"] = done
        context["cards"] = MemberCard.objects.filter(member__import_batch=done).count()
        context["not_imported"] = [
            (line.row, line.get_result_display(), [final.MESSAGES[c] for c in line.codes])
            for line in done.lines.exclude(result=ImportLine.Result.NEW).order_by("row")
        ]
    return render(request, "members/cluber_preview.html", context, status=status)


# --- Importació final (ENC-001, T-M05a-20; CA-M01-22, CA-M01-23 i CA-M05a-16) -----------------
# Torna a llegir el mateix fitxer (no se'n desa cap còpia, 085 G-3) i exigeix l'empremta de la
# prova. Tancada per `CLUBER_FINAL_IMPORT_ALLOWED`: llavors no crida el servei ni escriu res.
FIXABLE = {"id_document_type", "last_renewal"}


def _confirm(request, data):
    if not final.is_allowed():
        return _page(request, closed=True, status=403)
    try:
        batch = final.confirm(
            data,
            by=request.user,
            file_sha256=request.POST.get("empremta", ""),
            **_choices(request.POST),
        )
    except final.FinalImportBlocked:
        return _page(request, closed=True, status=403)
    except final.FinalImportRefused as error:
        return _page(request, summary=cluber.preview(data).summary(), refused=error, status=400)
    return _page(request, done=batch)


def _choices(post):
    """Decisions per registre: «exclou», «tipus-N» (079, A-25) i «data-N» (097, punt 1)."""
    try:
        excluded = {int(n) for n in post.getlist("exclou")}
    except ValueError as error:
        raise final.FinalImportRefused("excluded_row_unknown") from error
    types, dates = {}, {}
    for key, value in post.items():
        prefix, _dash, row = key.partition("-")
        if not (value and row.isdigit()) or int(row) in excluded:
            continue
        if prefix == "tipus":
            types[int(row)] = value
        elif prefix == "data":
            try:
                dates[int(row)] = datetime.date.fromisoformat(value)
            except ValueError as error:
                raise final.FinalImportRefused("renewal_date_invalid", (int(row),)) from error
    return {"excluded_rows": excluded, "document_types": types, "renewal_dates": dates}


def _decisions(summary):
    """Files que no s'importen soles (les de baixa a Cluber queden excloses soles): s'han
    d'excloure, o posar-hi el tipus de document o la data de renovació si és l'únic que falta."""
    out = []
    for row in summary["rows"]:
        clean = row["identity"] == "new" and not row["errors"]
        if row["left_in_cluber"] or (clean and not row["pending"]):
            continue
        fixable = clean and set(row["pending"]) <= FIXABLE
        out.append(
            {
                "row": row["row"],
                "what": [
                    *(
                        [IDENTITY_LABELS[row["identity"]]]
                        if row["identity"] in IDENTITY_LABELS
                        else []
                    ),
                    *(cluber.MESSAGES[c] for c in (*row["errors"], *row["pending"])),
                ],
                "type": fixable and "id_document_type" in row["pending"],
                "date": fixable and "last_renewal" in row["pending"],
            }
        )
    return out


IDENTITY_LABELS = {
    "matching": _("Coincideix amb una persona de la plataforma: no s'importa."),
    "ambiguous": _("Pot coincidir amb més d'una persona: no s'importa."),
}


@never_cache
@permission_required(final.PERMISSION)  # abans del mètode: sense P18, «no trobat», mai 405
@require_POST
def cluber_undo_view(request, pk):
    """Desfà la importació final, amb motiu (CA-M01-108); el servei ho torna a comprovar tot."""
    batch = get_object_or_404(ImportBatch, pk=pk, kind=ImportBatch.Kind.CLUBER)
    try:
        count = final.undo(
            batch, by=request.user, reason=request.POST.get("motiu", ""), request=request
        )
    except final.FinalImportBlocked as error:
        messages.error(request, str(error))
    except final.FinalImportRefused as error:
        messages.error(request, final.MESSAGES[error.code])
    else:
        messages.success(
            request,
            ngettext(
                "Importació desfeta: %(count)s soci ha passat a baixa.",
                "Importació desfeta: %(count)s socis han passat a baixa.",
                count,
            )
            % {"count": count},
        )
    response = redirect("administration:cluber_preview")
    response.status_code = 303
    return response


def _display(summary):
    """Textos per a la pantalla, només a partir del resum segur (codis, files i columnes)."""
    messages = cluber.MESSAGES
    problems = []
    pending = Counter()
    filled = Counter()
    types = Counter()
    for row in summary["rows"]:
        filled.update(row["fields"])
        if row["member_type"]:
            types[row["member_type"], row["member_type_by"]] += 1
        for kind, codes in ((_("Error"), row["errors"]), (_("Advertiment"), row["warnings"])):
            columns = row["error_columns"] if codes is row["errors"] else [""] * len(codes)
            for code, column in zip(codes, columns, strict=True):
                if column:
                    label = column
                elif code == "identity_conflict":
                    label = RELATION
                else:
                    label = WHOLE_ROW
                problems.append((row["row"], label, kind, messages[code]))
        pending.update(row["pending"])
    return {
        "rejection": messages.get(summary["rejected"]) if summary["rejected"] else None,
        "file_warnings": [messages[code] for code in summary["warnings"]],
        "problems": problems,
        "pending": [(messages[code], count) for code, count in sorted(pending.items())],
        # Llista per a la secretaria (072, Q-071): només els números de registre, cap valor.
        "left_rows": [row["row"] for row in summary["rows"] if row.get("left_in_cluber")],
        "omitted": sorted(summary["catalogue_omitted"].items()),
        "encoding": cluber.ENCODING_LABELS.get(summary["encoding"]),
        "format": summary["format"],
        "would_import": [(label, filled[target]) for target, label in cluber.FIELD_LABELS.items()],
        "types": [
            (summary["type_names"][code], cluber.TYPE_BY_LABELS[by], count)
            for (code, by), count in sorted(types.items())
        ],
    }


# --- Alta presencial (T-M01-13; P2; P-M01-A pas 3b) --------------------------------------------
# El mateix formulari i el mateix servei que la web; consentiment presencial amb el compte que el
# registra (CA-17.1). Si hi ha un possible duplicat o una alta pendent, només ho diu a qui també
# pot consultar les sol·licituds (P3a), on ho veurà igualment; si no, la resposta és neutra.

JOIN_DONE_KEY = "members_join_in_person_done"


@never_cache
@require_http_methods(["GET", "POST"])
@permission_required("members.create_in_person")
def join_in_person_view(request):
    texts = join.current_texts()
    if texts is None:
        return render(request, "members/join_in_person.html", {"unavailable": True}, status=503)
    done = request.session.pop(JOIN_DONE_KEY, None) if request.method == "GET" else None
    form = JoinForm(request.POST or None, texts=texts, in_person=True)
    if request.method == "POST" and request.POST.get(PREVIEW):
        return render_preview(request, form)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            outcome = join.submit(
                form.cleaned_data,
                channel=MemberRequest.Channel.IN_PERSON,
                by=request.user,
                request=request,
            )
        can_see = has_perm(request.user, "members.requests.view")
        request.session[JOIN_DONE_KEY] = {
            "duplicate": can_see and outcome.duplicate,
            "already_pending": can_see and outcome.request is None,
        }
        response = redirect("administration:join_in_person")
        response.status_code = 303
        return response
    context = {"form": form, "texts": texts, "done": done}
    return render(request, "members/join_in_person.html", context)


# --- Llistat, fitxa i exportació de socis (T-M01-15; P4, P11; RN-M01-71, CA-M01-64) -----------
# Només lectura. El permís es comprova abans que el mètode: sense permís, sempre «no trobat».
# Què veu cada compte: `apps/members/roster.py`.


@permission_required(roster.LIST)
@require_http_methods(["GET", "POST"])  # el POST només porta la cerca (ENC-120)
def members_list_view(request):
    perms = request_permissions(request)
    vis = roster.visibility_for(request.user, perms)
    form = roster.MemberFilterForm(request, vis)
    members = roster.filtered_members(
        form.filters, can_search_document=vis.identity, can_see_birth_date=vis.birth_date
    )
    if vis.fees:
        members = roster.with_fee_data(members)
    found = Listing(request, form, members, orders=roster.orders_for(vis), default="numero")
    context = {
        "rows": [(m, roster.fee_state(m) if vis.fees else None) for m in found.page],
        "vis": vis,
        "no_members": not Member.objects.exists(),
        "can_export": has_perm(request.user, roster.EXPORT, permissions=perms),
        "export_formats": roster.ExportForm.base_fields["format"].choices,
        "can_import": has_perm(request.user, "members.cluber_import.run", permissions=perms),
        "can_join": has_perm(request.user, "members.create_in_person", permissions=perms),
    }
    return found.render("members/member_list.html", context)


def _fee_rows(member):
    """Les quotes del soci per a la fitxa (T-M01-40), de la més recent a la més antiga; dins d'un
    període, els terminis en ordre (1, 2, 3) i després la resta (T-F1-01, V25)."""
    fees = AnnualFee.objects.filter(member=member).select_related("charge", "exemption")
    rows = []
    for fee in sorted(
        fees,
        key=lambda f: (
            -f.period,
            -f.sequence,
            f.kind != AnnualFee.Kind.INSTALMENT,
            f.instalment,
            -f.pk,
        ),
    ):
        rows.append(
            {
                "fee": fee,
                "amount": charges.euros(fee.charge.amount_cents),
                "open": fee.charge.status == Charge.Status.PENDING,
                "annual": fee.kind == AnnualFee.Kind.ANNUAL,
                "instalment": fee.kind == AnnualFee.Kind.INSTALMENT,
                "exemption": getattr(fee, "exemption", None),
            }
        )
    return rows


@never_cache
@permission_required(roster.LIST)
@require_GET
def member_detail_view(request, pk):
    perms = request_permissions(request)
    vis = roster.visibility_for(request.user, perms)
    members = Member.objects.select_related("person", "type")
    if vis.fees:
        members = roster.with_fee_data(members)
    member = get_object_or_404(members, pk=pk)
    history = member.status_changes.select_related(
        "from_type", "to_type", "actor_account"
    ).order_by("-created_at", "-id")
    consents = []
    if vis.identity:
        latest = {}
        for consent in member.person.consents.select_related("legal_text"):
            latest[consent.legal_text.kind] = consent  # ordenats per data: queda l'última
        consents = [
            (LEGAL_LABELS.get(kind, kind), latest[kind]) for kind in sorted(latest)
        ]  # (nom del text, últim consentiment), com a l'àrea del soci
    today = local_today()
    years = None
    if vis.full and member.joined_on:  # Q-075: sense data, sense antiguitat
        joined = member.joined_on
        years = today.year - joined.year - ((today.month, today.day) < (joined.month, joined.day))
    context = {
        "member": member,
        "person": member.person,
        "vis": vis,
        "fee": roster.fee_state(member, today) if vis.fees else None,
        "years": years,
        "history": history,
        "consents": consents,
        # ENC-043: només si en té algun de donat; el servei ho torna a comprovar.
        "can_withdraw_images": any(
            consent.legal_text.kind in IMAGE_KINDS and consent.action == Consent.Action.GRANTED
            for _label, consent in consents
        )
        and member.person_id != request.user.person_id
        and member.person.status == Person.Status.ACTIVE
        and member_edit.can_withdraw_images(request.user, perms),
        "reason_max": member_edit.REASON_MAX,
        "document": roster.document_label(member.person) if vis.identity else "",
        # Sense C1, només la franja d'edat; la data no arriba a la plantilla (RN-M01-48).
        "birth_date": member.person.birth_date if vis.birth_date else None,
        "age_band": None if vis.birth_date else persons.age_band(member.person, today),
        # Decisió 081, punt 16: declarada o comprovada, i l'acció per marcar-la (P5 amb C1).
        "birth_date_checked_at": member.person.birth_date_checked_at if vis.birth_date else None,
        "can_check_birth_date": vis.birth_date
        and member.person.birth_date is not None
        and member.person.birth_date_checked_at is None
        and member.person_id != request.user.person_id
        and birth_date_rules.can_check(request.user, perms),
        # Decisió 081, punt 24 (P-52): restablir en persona el doble factor del compte personal.
        "can_reset_totp": member.person_id != request.user.person_id
        and personal_reset.can_reset(request.user, perms)
        and personal_reset.personal_account_with_totp(member.person) is not None,
        # T-M01-15b: enllaços i historial de la data d'alta. Els serveis ho tornen a comprovar.
        "can_edit": bool(member_edit.editable_fields(request.user, perms)),
        "can_correct_join_date": member_edit.can_correct_join_date(request.user, perms),
        # 079 (RN-M01-87): tornar a enviar la invitació del compte personal (M2 i P4).
        "can_invite": admissions.can_invite(request.user, member, perms),
        # 079 (A-21, RN-M01-92): el carnet vigent i, amb P21, revocar-lo amb motiu.
        "card": cards.active_card(member),
        "can_revoke_card": cards.can_revoke(request.user, perms),
        # T-M01-40: les quotes del soci (P10) i, amb P22, eximir-ne o anul·lar-ne una. Els
        # serveis tornen a comprovar el permís, el motiu i el conflicte d'interès.
        "fee_rows": _fee_rows(member) if vis.fees else [],
        "can_exempt": vis.fees
        and member.person_id != request.user.person_id
        and fees.can_exempt(request.user, perms),
        # T-M01-49c: editar els terminis (P23); el servei ho torna a comprovar.
        "can_edit_instalments": vis.fees
        and member.person_id != request.user.person_id
        and instalments.can_edit(request.user, perms),
        # P-12: el pagament a mà d'una quota pendent (M14), a la pantalla de tresoreria.
        "can_record_payment": vis.fees
        and member.person_id != request.user.person_id
        and has_perm(request.user, charges.MANUAL_PAYMENT, write=True, permissions=perms),
        # T-M01-22c (085, A-1): l'exportació amb notes revisades (M11; interruptor apagat).
        "can_export_notes": core_privacy.notes_export_enabled()
        and member.person_id != request.user.person_id
        and has_perm(request.user, erasure.HANDLE_PERMISSION, permissions=perms),
        # T-M02-52b (AC29, P-572): les titulacions de la persona (el 02 torna a comprovar-ho).
        "can_certifications": member.person_id != request.user.person_id
        and has_perm(request.user, "activities.certifications.manage", permissions=perms),
        # T-M01-22c (085, A-2): l'esborrat d'un menor de 14 anys, demanat en persona (M11b).
        "can_register_erasure": erasure.can_register_in_person(member.person, request.user, perms),
        # T-M01-17: «Crea una baixa» (P7 amb escriptura); el servei ho torna a comprovar.
        "can_create_leave": member.status != Member.Status.LEFT
        and has_perm(
            request.user, member_requests.RESOLVE_PERMISSION, write=True, permissions=perms
        )
        and not member_requests.open_leaves(member).exists(),
        "join_date_changes": (
            member.join_date_changes.select_related("actor_account").order_by("-created_at", "-id")
            if vis.full
            else []
        ),
    }
    from apps.payments import resend as payment_resend  # el 05b importa el 01

    # P-310 A (decisió 131): «Reenvia l'alternativa» (B7); el servei ho torna a comprovar.
    context["can_resend"] = vis.fees and has_perm(
        request.user, payment_resend.RESEND, write=True, permissions=perms
    )
    if context["can_resend"]:
        again = payment_resend.alternatives([row["fee"].charge_id for row in context["fee_rows"]])
        for row in context["fee_rows"]:
            row["resend"] = row["fee"].charge_id in again
    for row in context["fee_rows"]:  # M14 amb el càrrec (nivell d'objecte)
        row["can_pay"] = (
            context["can_record_payment"]
            and row["open"]
            and has_perm(
                request.user,
                charges.MANUAL_PAYMENT,
                row["fee"].charge,
                write=True,
                permissions=perms,
            )
        )
        # T-M01-49c, part 2: la quota d'una alta presencial, a terminis (P23; P-415).
        row["can_split"] = (
            context["can_edit_instalments"]
            and row["annual"]
            and row["open"]
            and instalments.can_choose_in_person(row["fee"], request.user, perms)
        )
    # T-F1-01 (V25): un sol «Edita els terminis…» per pla, fora de les files (el primer termini
    # obert; la pantalla d'edició mostra tot el pla).
    plans = {}
    for row in context["fee_rows"]:
        if row["instalment"] and row["open"]:
            plans.setdefault((row["fee"].period, row["fee"].sequence), row["fee"])
    context["instalment_plans"] = list(plans.values())
    return render(request, "members/member_detail.html", context)


@never_cache
@permission_required(roster.EXPORT)
@require_POST
def members_export_view(request):
    """.xlsx o CSV amb els filtres del llistat (RN-M01-71). Es genera en memòria i no es desa
    enlloc; el registre només guarda els filtres, el nombre de files i el format, mai el text de
    la cerca. Un format no vàlid es rebutja sense fitxer ni registre; amb un filtre no vàlid,
    surt el llistat amb l'error (ENC-120)."""
    perms = request_permissions(request)
    require_perm(request, roster.LIST)  # s'exporta el que es pot llistar
    vis = roster.visibility_for(request.user, perms)
    form = roster.ExportForm(request, vis)
    if "format" in form.errors:
        return HttpResponseBadRequest(_("Format d'exportació no vàlid."))
    if form.errors:
        request.path = reverse("administration:members_list")  # on envia la barra del llistat
        return members_list_view(request)
    data = form.cleaned_data
    content_type, extension, write = roster.FORMATS[data["format"]]
    columns = roster.export_columns(vis)
    members = roster.filtered_members(
        data, can_search_document=vis.identity, can_see_birth_date=vis.birth_date
    )
    rows = [roster.export_row(member, columns) for member in members]
    response = HttpResponse(write([label for _key, label in columns], rows), content_type)
    response["Content-Disposition"] = (
        f'attachment; filename="socis-{local_today():%Y-%m-%d}.{extension}"'
    )
    audit.record(
        audit.Action.MEMBERS_EXPORTED,
        actor=request.user,
        details={
            "filters": {
                "type": data.get("tipus") or "",
                "status": data.get("estat") or "",
                "search": bool((data.get("q") or "").strip()),
                "joined_from": str(data.get("des_de") or ""),
                "joined_to": str(data.get("fins_a") or ""),
                "without_birth_date": bool(data.get("sense_data")),
                "exempt_unchecked_birth_date": bool(data.get("sense_comprovar")),
            },
            "rows": len(rows),
            "format": data["format"],
        },
        request=request,
    )
    return response


# --- Altes pendents: aprovar i rebutjar (T-M01-14; P3a, P3, C1, C2; CA-M01-03 a 05) -----------
# Consultar amb P3a; aprovar i rebutjar amb P3. El servei torna a comprovar el permís i el
# conflicte d'interès: amagar un botó no és cap control. La data de naixement només arriba a la
# plantilla amb C1, i els documents (sol·licitant i representant), només amb C2.

REQUESTS_VIEW = "members.requests.view"


def _joins():
    return MemberRequest.objects.filter(kind=MemberRequest.Kind.JOIN).select_related(
        "person", "requested_type", "person__member", "person__member__type"
    )


def _pending_joins():
    return _joins().filter(status=MemberRequest.Status.PENDING).order_by("created_at", "id")


def _join_row(join_request, user, perms, *, birth_date, identity, today):
    """Les dades d'una alta pendent; la llista i la fitxa en fan servir la mateixa."""
    person = join_request.person
    return {
        "request": join_request,
        "person": person,
        "former": getattr(person, "member", None),
        "own": join_request.person_id == user.person_id,
        # Sense C2, una alta que demana comprovar el document no mostra cap casella
        # (075, CA-M01-86); el servei ho torna a comprovar.
        "blocker": admissions.approval_blocker(join_request)
        or admissions.document_blocker(join_request, identity),
        "identity_check": admissions.needs_identity_check(join_request),
        "guardian_check": admissions.needs_guardian_check(join_request),
        "new_contact": bool(join_request.new_contact_email or join_request.new_contact_phone),
        "matches": sorted({w.get("match") for w in join_request.duplicate_warning}),
        # 079 (A-15): persones amb el mateix nom, cognoms i data de naixement que un
        # menor sense document. Només el que cal per revisar-ho: si és soci i el número.
        "similar": [
            getattr(other, "member", None) for other in admissions.similar_minors(join_request)
        ],
        "birth_conflict": admissions.birth_date_conflict(join_request),
        "birth_date": join_request.birth_date if birth_date else None,
        # Sense C1, només la franja (CA-M01-45, RN-M01-48). `age_band` només llegeix
        # `birth_date`, que a l'alta és a la sol·licitud.
        "age_band": None if birth_date else persons.age_band(join_request, today),
        "document": roster.document_label(person) if identity else "",
        "guardian_document": (
            f"{join_request.get_guardian_id_document_type_display()} "
            f"{join_request.guardian_id_document_number}"
            if identity and join_request.guardian_id_document_number
            else ""
        ),
    }


def _plain(text) -> str:
    """Per ordenar noms: sense accents ni majúscules («Àlex» va amb la A)."""
    return unicodedata.normalize("NFKD", str(text)).casefold()


# ENC-124: les columnes que es poden ordenar (§6.37), en l'ordre de la taula; «data» és l'ordre
# de sempre (la més antiga primer).
JOIN_ORDERS = {
    "persona": (_("Persona"), lambda row: _plain(row["person"])),
    "tipus": (_("Tipus"), lambda row: _plain(row["request"].requested_type.name)),
    "data": (_("Sol·licitud"), lambda row: (row["request"].created_at, row["request"].pk)),
}


def _join_flags(request):
    perms = request_permissions(request)
    return perms, {
        "can_resolve": has_perm(request.user, admissions.APPROVE_PERMISSION, permissions=perms),
        "show_birth_date": has_perm(request.user, "members.field.birth_date", permissions=perms),
        "show_identity": has_perm(request.user, "members.field.identity", permissions=perms),
    }


@never_cache
@permission_required(REQUESTS_VIEW)
@require_GET
def join_requests_view(request):
    perms, context = _join_flags(request)
    today = local_today()
    context["rows"] = [
        _join_row(
            jr,
            request.user,
            perms,
            birth_date=context["show_birth_date"],
            identity=context["show_identity"],
            today=today,
        )
        for jr in _pending_joins()
    ]
    order = request.GET.get("ordre")
    order = order if order in JOIN_ORDERS else "data"
    descending = request.GET.get("sentit") == "desc"
    context["rows"].sort(key=JOIN_ORDERS[order][1], reverse=descending)
    context |= {
        "order": order,
        "descending": descending,
        "columns": [{"code": code, "label": label} for code, (label, _key) in JOIN_ORDERS.items()],
    }
    context["pending_count"] = len(context["rows"])
    return render(request, "members/join_requests.html", context)


RESOLVED = [MemberRequest.Status.APPROVED, MemberRequest.Status.REJECTED]


class JoinHistoryForm(ListingForm):
    estat = forms.ChoiceField(
        label=_("Estat"),
        required=False,
        choices=[("", _("Tots")), *((status.value, status.label) for status in RESOLVED)],
    )


JOIN_HISTORY_ORDERS = {
    "persona": ["person__last_name", "person__first_name"],
    "tipus": ["requested_type__name"],
    "estat": [by_label("status", MemberRequest.Status.choices)],
    "data": ["resolved_at"],
}


@never_cache
@permission_required(REQUESTS_VIEW)
@require_http_methods(["GET", "POST"])  # el POST només porta la cerca (ENC-120)
def join_history_view(request, vista):
    """L'historial d'altes (P-1290, decisió 135): les aprovades i les rebutjades, la més recent
    primer, amb el nom perquè se sàpiga de qui era cada una. El número de soci, només amb P4 (ni
    es veu ni s'hi busca). D'una persona anonimitzada, la referència: ni el número ni la cerca no
    hi porten."""
    numbers = has_perm(request.user, roster.LIST, permissions=request_permissions(request))
    form = JoinHistoryForm(
        request,
        search_label=_("Nom o número de soci") if numbers else _("Nom"),
        date_label=_("Resolta"),
    )
    data = form.filters
    joins = _joins().filter(between(data, "resolved_at__date"), status__in=RESOLVED)
    if data.get("estat"):
        joins = joins.filter(status=data["estat"])
    if text := data.get("q"):
        found = matches(text, "full_name")
        if numbers and text.isdecimal():
            found |= Q(status=MemberRequest.Status.APPROVED, person__member__member_number=text)
        joins = joins.alias(full_name=full_name("person__")).filter(
            found, person__status=Person.Status.ACTIVE
        )
    found = Listing(
        request,
        form,
        joins.select_related("resolved_by__person"),
        orders=JOIN_HISTORY_ORDERS,
        default="-data",
    )
    context = {
        "rows": [(jr, _join_member(jr, numbers)) for jr in found.page],
        "numbers": numbers,
        "pending_count": _pending_joins().count(),
    }
    return found.render("members/join_history.html", context)


def _join_member(join_request, numbers):
    """El soci que va sortir d'una alta aprovada, per ensenyar-ne el número: només amb P4, com la
    fitxa del soci (el President no en té, 074), i mai d'una persona anonimitzada."""
    person = join_request.person
    approved = join_request.status == MemberRequest.Status.APPROVED
    if numbers and approved and person.status == Person.Status.ACTIVE:
        return getattr(person, "member", None)
    return None


@never_cache
@permission_required(REQUESTS_VIEW)
@require_GET
def join_request_detail_view(request, pk):
    """Fitxa d'una alta: tot el que s'ha escrit i acceptat, i aprovar-la o rebutjar-la (ENC-136,
    decisió 134) amb les mateixes rutes que la llista. Mateixos permisos que la llista: P3a per
    veure-la, C1 per la data de naixement i C2 per document i adreça. D'una alta ja resolta, la
    plantilla només en pinta el nom, l'estat, qui l'ha resolta i quan, el motiu, el tipus demanat
    i, amb P4, el número de soci: cap altra dada de la persona (P-1290, decisió 135)."""
    perms, context = _join_flags(request)
    join_request = get_object_or_404(
        _joins().select_related("resolved_by__person").prefetch_related("acceptances__legal_text"),
        pk=pk,
    )
    context["jr"] = join_request
    if join_request.status != MemberRequest.Status.PENDING:
        numbers = has_perm(request.user, roster.LIST, permissions=perms)
        context["member"] = _join_member(join_request, numbers)
        context["existing_person"] = admissions.needs_identity_check(join_request)
        return render(request, "members/join_request_detail.html", context)
    row = _join_row(
        join_request,
        request.user,
        perms,
        birth_date=context["show_birth_date"],
        identity=context["show_identity"],
        today=local_today(),
    )
    context.update(
        row=row,
        acceptances=[
            (LEGAL_LABELS.get(a.legal_text.kind, a.legal_text.kind), a)
            for a in join_request.acceptances.all()
        ],
        # Altres sol·licituds de la mateixa persona (cap és aquesta), de la més recent a l'antiga.
        history=MemberRequest.objects.filter(person=join_request.person)
        .exclude(pk=join_request.pk)
        .select_related("requested_type")
        .order_by("-created_at", "-id"),
    )
    return render(request, "members/join_request_detail.html", context)


def _back_to_requests(request, pk):
    # ENC-136: els formularis de la fitxa porten `torna=fitxa` i s'hi torna; els de la llista, no.
    if request.POST.get("torna") == "fitxa":
        response = redirect("administration:join_request_detail", pk)
    else:
        response = redirect("administration:join_requests")
    response.status_code = 303
    return response


def _resolve(request, pk, action):
    join_request = get_object_or_404(MemberRequest, pk=pk, kind=MemberRequest.Kind.JOIN)
    # T-M01-45 (1): l'error surt a dalt de la llista; diu de quina sol·licitud és amb el nom, que
    # qui hi arriba (P3a) ja veu a la targeta i a l'historial.
    failed = _("%(person)s: %(error)s")
    who = join_request.person
    try:
        message = action(join_request)
    except OwnMemberChange as error:
        messages.error(request, failed % {"person": who, "error": error.args[0]})
    except ValidationError as error:
        text = " ".join(error.messages)
        messages.error(request, failed % {"person": who, "error": text})
    else:
        messages.success(request, message)
    return _back_to_requests(request, pk)


@never_cache
@permission_required(admissions.APPROVE_PERMISSION)
@require_POST
def join_approve_view(request, pk):
    def approve(join_request):
        member = admissions.approve_join(
            join_request,
            by=request.user,
            identity_checked=request.POST.get("identitat_comprovada") == "1",
            guardian_checked=request.POST.get("representant_comprovat") == "1",
            update_contact=request.POST.get("actualitza_contacte") == "1",
            duplicates_reviewed=request.POST.get("duplicats_revisats") == "1",
            request=request,
        )
        if member.status == Member.Status.ACTIVE:
            text = _("Alta aprovada: %(person)s, soci número %(number)s, actiu i exempt per edat.")
        else:
            text = _(
                "Alta aprovada: %(person)s, soci número %(number)s, pendent fins que pagui "
                "la quota."
            )
        text = text % {"person": member.person, "number": member.member_number}
        # 079 (RN-M01-87): no es diu si ha estat una invitació o un avís a qui ja té compte.
        if member.access_mail_sent:
            return text + " " + _("Se li ha enviat el correu d'accés a l'àrea de socis.")
        return (
            text
            + " "
            + _("No se li ha enviat cap correu d'accés: és menor de 14 anys o no té correu propi.")
        )

    return _resolve(request, pk, approve)


@never_cache
@permission_required(admissions.APPROVE_PERMISSION)
@require_POST
def join_reject_view(request, pk):
    def reject(join_request):
        admissions.reject_join(
            join_request, by=request.user, reason=request.POST.get("motiu", ""), request=request
        )
        return _("Sol·licitud rebutjada. No s'ha creat cap soci.")

    return _resolve(request, pk, reject)


# --- Quotes i impagats (T-M01-18; P10 per veure-ho, P9 per marcar; RN-M01-09, 040) ----------
# La generació de quotes i els recordatoris no hi són: depenen de decisions obertes (fees.py).
# El servei torna a comprovar P9 i el conflicte d'interès, i en registra l'intent.


WITHOUT_ADDRESS_SHOWN = 20


@never_cache
@permission_required(fees.VIEW)
@require_GET
def fees_view(request):
    form = fees.FeeFilterForm(request.GET or None)
    data = form.cleaned_data if form.is_valid() else {}
    today = local_today()
    candidates = fees.unpaid_candidates(today)  # T-M01-18d (085, J-4): només es proposen
    page = Paginator(fees.rows_for_review(data, today, candidates), PER_PAGE).get_page(
        request.GET.get("pagina")
    )
    # P-1112 (126): «Registra un pagament a mà» a cada càrrec pendent del soci, només amb M14
    # (la ruta ho torna a demanar, i el servei, les guardes). L'usuari ja té P10: veu la pantalla.
    perms = request_permissions(request)
    for member, _state in page:
        member.manual_fees = [
            fee
            for fee in (*member.annual_fees, *member.instalment_fees)
            if charges.can_record_manual_payment(request.user, fee.charge, permissions=perms)
        ]
    to_review = []
    for fee in fees.payments_to_review():  # 079 (A-17, RN-M01-89)
        payments = charges.active_payments(fee.charge)
        to_review.append(
            {
                "fee": fee,
                "member": fee.member,
                "paid_at": max((p.paid_at for p in payments if p.paid_at), default=None),
                "amount": charges.euros(fee.charge.amount_cents),
                "own": fee.member.person_id == request.user.person_id,
            }
        )
    context = {
        "form": form,
        "page": page,
        "can_mark": has_perm(request.user, services.UNPAID_PERMISSION),
        "today": today,
        "to_review": to_review,
        "can_review": has_perm(request.user, fees.EDIT_PERMISSION, write=True),
        "filtered": any(data.values()),  # R18-01b: l'estat buit no culpa uns filtres que no hi són
        # Només els candidats que surten en aquesta pàgina.
        "candidates": candidates & {m.pk for m, _fee in page},
    }
    if page.number == 1:  # T-M01-43d: només a la primera pàgina del llistat
        without_address = fees.renewal_notices_without_address(today)
        context["without_address"] = without_address[:WITHOUT_ADDRESS_SHOWN]
        context["without_address_more"] = len(without_address) - WITHOUT_ADDRESS_SHOWN
    return render(request, "members/fees.html", context)


@never_cache
@permission_required(fees.EDIT_PERMISSION, write=True)
@require_POST
def fee_payment_reviewed_view(request, pk):
    """079 (A-17, CA-M01-98): marca com a revisat el pagament d'un soci de baixa, amb una nota.
    P8 amb edició, a més de P10 per veure la pantalla; el servei ho torna a comprovar."""
    require_perm(request, fees.VIEW)
    fee = get_object_or_404(AnnualFee.objects.select_related("member__person"), pk=pk)
    try:
        fees.mark_payment_reviewed(
            fee, by=request.user, note=request.POST.get("nota", ""), request=request
        )
    except OwnMemberChange as error:
        messages.error(request, error.args[0])
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, _("Pagament marcat com a revisat."))
    response = redirect("administration:fees")
    response.status_code = 303
    return response


def _unpaid_action(request, pk, service, done):
    member = get_object_or_404(Member.objects.select_related("person"), pk=pk)
    try:
        service(
            member,
            by=request.user,
            effective_on=fees.parse_date(request.POST.get("data")),
            reason=request.POST.get("motiu", ""),
            request=request,
        )
    except OwnMemberChange as error:
        messages.error(request, error.args[0])
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, done % {"person": member.person})
    response = redirect("administration:fees")
    response.status_code = 303
    return response


@never_cache
@permission_required(services.UNPAID_PERMISSION)
@require_POST
def fee_mark_unpaid_view(request, pk):
    return _unpaid_action(
        request, pk, services.mark_unpaid, _("%(person)s queda marcat com a impagat.")
    )


@never_cache
@permission_required(services.UNPAID_PERMISSION)
@require_POST
def fee_unmark_unpaid_view(request, pk):
    return _unpaid_action(
        request, pk, services.unmark_unpaid, _("%(person)s ja no és impagat: torna a ser actiu.")
    )
