"""Editar les dades d'un soci (P5) i corregir la data d'alta (P6) des de la fitxa (T-M01-15b).

El permís es comprova abans que el mètode i, de nou, al servei (`apps/members/member_edit.py`),
que també comprova els camps i el conflicte d'interès: amagar un enllaç no és cap control.
Sense permís, sempre «no trobat».
"""

from datetime import timedelta

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST

from apps.accounts import personal_reset, reauth
from apps.accounts.forms import PersonalTotpResetForm
from apps.accounts.security import AREA_ADMIN, WRONG_CODE, WRONG_PASSWORD, confirm_code
from apps.core import charges
from apps.core.models import Charge, Person
from apps.core.permissions import permission_required, request_permissions, require_perm
from apps.members import (
    admissions,
    birth_date,
    cards,
    fees,
    instalments,
    member_edit,
    physical_cards,
    roster,
)
from apps.members.forms import FeeResolveForm, InstalmentsEditForm
from apps.members.models import AnnualFee, Member, PhysicalCardOrder
from apps.members.services import OwnMemberChange, ensure_not_own_member


def _to_detail(member, section=""):
    """La fitxa, amb la secció plegada d'on ve l'acció oberta (ENC-123)."""
    url = reverse("administration:member_detail", args=[member.pk])
    response = redirect(f"{url}?obre={section}" if section else url)
    response.status_code = 303
    return response


def _member(request, pk):
    require_perm(request, roster.LIST)  # RN-RP-21
    return get_object_or_404(Member.objects.select_related("person"), pk=pk)


def _handle(request, member, form, template, context, save, section=""):
    """GET: el formulari. POST: el servei ho torna a comprovar tot; el conflicte d'interès es
    registra encara que el formulari no sigui vàlid."""
    own = member.person_id == request.user.person_id
    anonymised = member.person.status != Person.Status.ACTIVE
    if request.method == "POST":
        try:
            if own:
                member_edit.authorize(member, request.user, context["permission"], request=request)
            if form.is_valid():
                changed = save(form)
                if changed:
                    messages.success(request, _("Canvis desats. Queden al registre d'activitat."))
                else:
                    messages.info(request, _("No hi havia cap canvi per desar."))
                return _to_detail(member, section)
        except OwnMemberChange as error:
            messages.error(request, error.args[0])
            return _to_detail(member, section)
        except ValidationError as error:
            form.add_error(None, error)
    context.update({"member": member, "person": member.person, "form": form, "own": own})
    context["anonymised"] = anonymised
    context["back_url"] = reverse("administration:member_detail", args=[member.pk])
    return render(request, template, context)


@never_cache
@permission_required(member_edit.EDIT)
@require_http_methods(["GET", "POST"])
def member_edit_view(request, pk):
    member = _member(request, pk)
    fields = member_edit.editable_fields(request.user, request_permissions(request))
    form = member_edit.MemberDataForm(
        request.POST if request.method == "POST" else None, person=member.person, fields=fields
    )

    def save(form):
        return member_edit.edit_member_data(
            member, by=request.user, fields=form.person_fields(), request=request
        )

    context = {"permission": member_edit.EDIT}
    return _handle(request, member, form, "members/member_edit.html", context, save)


@never_cache
@permission_required(member_edit.EDIT_JOIN_DATE)
@require_http_methods(["GET", "POST"])
def member_join_date_view(request, pk):
    member = _member(request, pk)
    if not member_edit.can_correct_join_date(request.user, request_permissions(request)):
        raise Http404  # P6 demana P4 sencer: «dades mínimes» no veu la data d'alta
    form = member_edit.JoinDateForm(
        request.POST if request.method == "POST" else None, member=member
    )

    def save(form):
        return member_edit.correct_join_date(
            member,
            by=request.user,
            joined_on=form.cleaned_data["joined_on"],
            approximate=form.cleaned_data["approximate"],
            reason=form.cleaned_data["reason"],
            request=request,
        )

    context = {"permission": member_edit.EDIT_JOIN_DATE}
    return _handle(
        request, member, form, "members/member_join_date.html", context, save, "data-alta"
    )


@never_cache
@permission_required(admissions.INVITE_PERMISSION)
@require_POST
def member_invite_view(request, pk):
    """079 (RN-M01-87, especificació punt 7): tornar a enviar la invitació del compte personal.
    M2 amb edició i P4; el servei ho torna a comprovar. Invalida la invitació anterior."""
    member = _member(request, pk)
    if admissions.resend_invitation(member, by=request.user, request=request):
        messages.success(
            request,
            _("Invitació enviada. L'enllaç anterior, si n'hi havia, ja no serveix."),
        )
    else:
        messages.error(
            request,
            _(
                "No s'ha enviat cap invitació: la persona ja té compte personal, no té correu "
                "propi o és menor de 14 anys."
            ),
        )
    return _to_detail(member)


@never_cache
@permission_required(personal_reset.PERMISSION, write=True)
@require_http_methods(["GET", "POST"])
def member_totp_reset_view(request, pk):
    """Decisió 081, punt 24 (P-52; RN-M01-104): la secretaria restableix en persona el doble
    factor del compte personal del soci (M2 amb edició i P4). Comprovació presencial de la
    identitat amb el document, motiu i un codi TOTP nou de qui ho fa a la mateixa petició. El
    servei ho torna a comprovar tot."""
    member = _member(request, pk)
    account = personal_reset.personal_account_with_totp(member.person)
    own = member.person_id == request.user.person_id
    form = PersonalTotpResetForm(request.POST or None)
    if request.method == "POST" and account is not None and not own and form.is_valid():
        error = confirm_code(request, request.user, AREA_ADMIN, form.cleaned_data["code"])
        if error is not None:
            form.add_error("code" if error == WRONG_CODE else None, error)
        else:
            try:
                queued = personal_reset.reset_personal_totp(
                    account,
                    by=request.user,
                    document=form.cleaned_data["document"],
                    identity_checked=form.cleaned_data["identity_checked"],
                    note=form.cleaned_data["note"],
                    request=request,
                )
            except ValidationError as exc:
                form.add_error(None, exc)
            else:
                messages.success(
                    request,
                    _("Doble factor restablert. El soci ja pot entrar amb la contrasenya.")
                    if queued
                    else _(
                        "Doble factor restablert. No s'ha pogut enviar l'avís al soci: "
                        "explica-li-ho en persona."
                    ),
                )
                return _to_detail(member)
    return render(
        request,
        "members/member_totp_reset.html",
        {"member": member, "person": member.person, "account": account, "own": own, "form": form},
    )


@never_cache
@permission_required(member_edit.EDIT, write=True)
@require_POST
def member_birth_date_check_view(request, pk):
    """Decisió 081, punt 16 (RN-M01-99): la secretaria marca la data de naixement com a
    comprovada amb el document (P5 amb C1, i P4). No condiciona l'exempció ni cap altra cosa que
    la data ja fa; no es desa cap còpia del document."""
    member = _member(request, pk)
    try:
        changed = birth_date.mark_checked(
            member, by=request.user, confirmed=bool(request.POST.get("confirmo")), request=request
        )
    except OwnMemberChange as error:
        messages.error(request, error.args[0])
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        if changed:
            messages.success(request, _("Data de naixement marcada com a comprovada."))
        else:
            messages.info(request, _("La data de naixement ja constava com a comprovada."))
    return _to_detail(member)


@never_cache
@permission_required(member_edit.EDIT, write=True)
@require_POST
def member_images_withdraw_view(request, pk):
    """ENC-043: retira el consentiment d'imatges de qui ho demana al club (P5 amb C2, i P4). El
    servei ho torna a comprovar, registra el conflicte d'interès i exigeix el motiu."""
    member = _member(request, pk)
    try:
        withdrawn = member_edit.withdraw_image_consent(
            member, by=request.user, reason=request.POST.get("motiu", ""), request=request
        )
    except OwnMemberChange as error:
        messages.error(request, error.args[0])
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        if withdrawn is None:
            messages.info(request, _("No hi constava cap consentiment d'imatges per retirar."))
        else:
            messages.success(
                request, _("Consentiment d'imatges retirat. Queda al registre d'activitat.")
            )
    return _to_detail(member, "consentiments")


@never_cache
@permission_required(cards.REVOKE_PERMISSION, write=True)
@require_POST
def member_card_revoke_view(request, pk):
    """079 (A-21, RN-M01-92; P21): la secretaria revoca el carnet d'un soci amb motiu. P21 amb
    edició i P4; el servei ho torna a comprovar, registra el conflicte d'interès i exigeix el
    motiu. No n'emet cap de nou: el soci el demana des de la seva pàgina del carnet."""
    member = _member(request, pk)
    try:
        revoked = cards.revoke_by_admin(
            member, by=request.user, reason=request.POST.get("motiu", ""), request=request
        )
    except OwnMemberChange as error:
        messages.error(request, error.args[0])
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        if revoked is None:
            messages.info(request, _("Aquest soci no tenia cap carnet per revocar."))
        else:
            messages.success(
                request,
                _(
                    "Carnet revocat: el seu codi QR ja no és vàlid. El soci en pot demanar un "
                    "de nou des de la seva pàgina del carnet."
                ),
            )
    return _to_detail(member)


# --- Comandes de carnet físic (decisió 119, punt 6; T-DX-227b) -------------------------------


def _physical_cards_on(request):
    require_perm(request, roster.LIST)
    if not physical_cards.enabled():
        raise Http404


@never_cache
@permission_required(cards.REVOKE_PERMISSION, write=True)
@require_http_methods(["GET"])
def physical_card_orders_view(request):
    """Les comandes pagades per lliurar, amb P21 i P4, darrere de l'interruptor."""
    _physical_cards_on(request)
    rows = [
        {
            "order": order,
            "number": physical_cards.card_number(order.card),
            "deliver_by": order.paid_at + timedelta(days=order.delivery_days),
        }
        for order in physical_cards.to_deliver()
    ]
    return render(request, "members/physical_card_orders.html", {"rows": rows})


@never_cache
@permission_required(cards.REVOKE_PERMISSION, write=True)
@require_POST
def physical_card_delivered_view(request, pk):
    """Marca la comanda com a lliurada; el servei ho torna a comprovar i ho registra."""
    _physical_cards_on(request)
    try:
        physical_cards.mark_delivered(
            get_object_or_404(PhysicalCardOrder, pk=pk), by=request.user, request=request
        )
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, _("Carnet físic marcat com a lliurat."))
    response = redirect("administration:physical_card_orders")
    response.status_code = 303
    return response


# --- Eximir o anul·lar una quota (T-M01-40) ---------------------------------------------------

EXEMPT, CANCEL = "exempt", "cancel"


def _fee_resolve(request, pk, fee_pk, mode):
    """P22 amb edició, P4 i P10. Motiu i reautenticació a la mateixa petició (RN-M01-94); el
    servei torna a comprovar el permís, el motiu, l'estat del càrrec i el conflicte d'interès.
    Una quota d'un altre soci o que no existeix: «no trobat»."""
    member = _member(request, pk)
    require_perm(request, roster.FEES)
    fee = get_object_or_404(
        AnnualFee.objects.select_related("charge"), pk=fee_pk, member_id=member.pk
    )
    own = member.person_id == request.user.person_id
    form = FeeResolveForm(request.POST or None, has_totp=request.user.has_totp)
    if request.method == "POST":
        try:
            if own:
                ensure_not_own_member(member, request.user, request=request)
            if form.is_valid():
                error = reauth.require_recent_auth(
                    request,
                    0,
                    password=form.cleaned_data["password"],
                    code=form.cleaned_data.get("code", ""),
                )
                if error is not None:
                    field = {WRONG_PASSWORD: "password", WRONG_CODE: "code"}.get(error)
                    form.add_error(field, error)
                    form.data = form.data.copy()
                    form.data.pop("code", None)
                else:
                    service = fees.exempt_fee if mode == EXEMPT else fees.cancel_fee
                    service(
                        fee, by=request.user, reason=form.cleaned_data["reason"], request=request
                    )
                    member.refresh_from_db()
                    if mode == CANCEL:
                        message = _("Quota anul·lada. Queda al registre d'activitat.")
                    elif member.status == Member.Status.UNPAID:
                        message = _(
                            "Quota eximida. El soci continua marcat com a impagat: si ja no "
                            "deu res, desmarca'l a «Quotes»."
                        )
                    else:
                        message = _("Quota eximida. El soci és actiu i té el carnet vigent.")
                    messages.success(request, message)
                    return _to_detail(member, "quotes")
        except OwnMemberChange as error:
            messages.error(request, error.args[0])
            return _to_detail(member, "quotes")
        except ValidationError as error:
            form.add_error(None, error)
    context = {
        "member": member,
        "person": member.person,
        "fee": fee,
        "amount": charges.euros(fee.charge.amount_cents),
        "mode": mode,
        "own": own,
        "open": fee.charge.status == Charge.Status.PENDING,
        "until": fees.twelve_months_after(fee.due_on),
        "form": form,
    }
    return render(request, "members/member_fee_resolve.html", context)


@never_cache
@permission_required(fees.EXEMPT_PERMISSION, write=True)
@require_http_methods(["GET", "POST"])
def member_fee_exempt_view(request, pk, fee_pk):
    """RN-M01-72 i RN-M01-94 (CA-M01-65 a 67): eximir la quota d'un període."""
    return _fee_resolve(request, pk, fee_pk, EXEMPT)


@never_cache
@permission_required(fees.EXEMPT_PERMISSION, write=True)
@require_http_methods(["GET", "POST"])
def member_fee_cancel_view(request, pk, fee_pk):
    """072 (quarta instrucció, punt 4) i 085 (G-2): anul·lar una quota amb motiu."""
    return _fee_resolve(request, pk, fee_pk, CANCEL)


# --- Editar els terminis d'una quota (T-M01-49c) ----------------------------------------------


@never_cache
@permission_required(instalments.EDIT_PERMISSION, write=True)
@require_http_methods(["GET", "POST"])
def member_fee_instalments_view(request, pk, fee_pk):
    """072, tercera instrucció, punt 2: P23 amb edició (P-413), P4 i P10. Motiu i
    reautenticació a la mateixa petició; el servei torna a comprovar el permís, el motiu, que
    cada termini no tingui cap pagament, la suma i el conflicte d'interès."""
    member = _member(request, pk)
    require_perm(request, roster.FEES)
    fee = get_object_or_404(
        AnnualFee.objects.select_related("charge"), pk=fee_pk, member_id=member.pk
    )
    plan = instalments.siblings(fee) if fee.kind == AnnualFee.Kind.INSTALMENT else []
    rows = [(f, charges.euros(f.charge.amount_cents), instalments.is_editable(f)) for f in plan]
    editable = [f for f, _amount, ok in rows if ok]
    own = member.person_id == request.user.person_id
    total_cents = sum(f.charge.amount_cents for f in plan)
    form = InstalmentsEditForm(
        request.POST or None,
        has_totp=request.user.has_totp,
        editable=editable,
        total_cents=total_cents,
    )
    if request.method == "POST" and editable:
        try:
            if own:
                ensure_not_own_member(member, request.user, request=request)
            if form.is_valid():
                error = reauth.require_recent_auth(
                    request,
                    0,
                    password=form.cleaned_data["password"],
                    code=form.cleaned_data.get("code", ""),
                )
                if error is not None:
                    field = {WRONG_PASSWORD: "password", WRONG_CODE: "code"}.get(error)
                    form.add_error(field, error)
                    form.data = form.data.copy()
                    form.data.pop("code", None)
                else:
                    edited = instalments.edit(
                        fee,
                        form.changes(),
                        by=request.user,
                        reason=form.cleaned_data["reason"],
                        request=request,
                    )
                    if edited:
                        messages.success(
                            request, _("Terminis desats. Queden al registre d'activitat.")
                        )
                    else:
                        messages.info(request, _("No hi havia cap canvi per desar."))
                    return _to_detail(member, "quotes")
        except OwnMemberChange as error:
            messages.error(request, error.args[0])
            return _to_detail(member, "quotes")
        except ValidationError as error:
            form.add_error(None, error)
    context = {
        "member": member,
        "person": member.person,
        "rows": rows,
        "total": charges.euros(total_cents),
        "editable": editable,
        "own": own,
        "form": form,
    }
    return render(request, "members/member_fee_instalments.html", context)


@never_cache
@permission_required(instalments.EDIT_PERMISSION, write=True)
@require_http_methods(["GET", "POST"])
def member_fee_choose_instalments_view(request, pk, fee_pk):
    """T-M01-49c, part 2 (P-415): triar els terminis per al soci a la quota d'una alta
    presencial. P23 amb edició, P4 i P10. El servei torna a comprovar el permís, que la quota
    sigui la d'una alta presencial i que es pugui pagar a terminis, i el conflicte d'interès."""
    member = _member(request, pk)
    require_perm(request, roster.FEES)
    fee = get_object_or_404(
        AnnualFee.objects.select_related("charge"), pk=fee_pk, member_id=member.pk
    )
    own = member.person_id == request.user.person_id
    error = None
    if request.method == "POST":
        try:
            instalments.choose_in_person(fee, by=request.user, request=request)
            messages.success(request, _("Terminis creats. Queden al registre d'activitat."))
            return _to_detail(member, "quotes")
        except OwnMemberChange as exc:
            messages.error(request, exc.args[0])
            return _to_detail(member, "quotes")
        except ValidationError as exc:
            error = exc.messages[0]
    possible = instalments.can_choose_in_person(fee, request.user)
    context = {
        "member": member,
        "person": member.person,
        "fee": fee,
        "amount": charges.euros(fee.charge.amount_cents),
        "schedule": [(charges.euros(c), d) for c, d in instalments.schedule(fee)]
        if possible
        else [],
        "possible": possible and not own,
        "own": own,
        "error": error,
    }
    return render(request, "members/member_fee_choose_instalments.html", context)
