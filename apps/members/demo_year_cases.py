"""Les altres gestions dels socis al conjunt «any» (docs/guies/dades-demo-any.md, apartat 6.6): una
funció per gestió, amb el número i el detall que diu la taula."""

import datetime
import re
import secrets

from django.test import RequestFactory

from apps.accounts import invitations, personal_reset, signup
from apps.accounts.demo_year import add_totp
from apps.accounts.models import Account
from apps.core import consents, demo_year, erasure, persons
from apps.core.models import Charge, Consent
from apps.payments.demo_year import pay
from apps.website import newsletter

from . import (
    admissions,
    cards,
    fees,
    instalments,
    member_edit,
    member_requests,
    physical_cards,
)
from .demo_year import code_of, split_name
from .models import AnnualFee, PhysicalCardOrder

DAY = datetime.timedelta(days=1)
WEB = Consent.Channel.WEB


def plan(year):
    for row in demo_year.table("6.6"):
        code, day, action = code_of(row["Qui"]), year.day(row["Dia"]), row["Gestió"]
        if action in ASKED_BEFORE:  # el que la secretaria resol s'ha demanat tres dies abans
            ask, done = ASKED_BEFORE[action]
            year.at(day - 3 * DAY, "11:00", ask, year, code, row)
            year.at(day, "10:30", done, year, code, row["Detall"])
        else:
            year.at(day, "13:00", ACTIONS[action], year, code, row["Detall"])


def _member(year, code):
    return year.get("member", code)


def _account(year, code):
    return year.get("account", code)


def _secretary(year):
    return year.get("admin", "secretaria-demo")


# --- La fitxa i els consentiments -------------------------------------------------------------


def correct_join_date(year, code, detail):
    member_edit.correct_join_date(
        _member(year, code), by=_secretary(year), joined_on=year.day(detail), approximate=False,
        reason=detail.split(": ", 1)[1].capitalize(),
    )  # fmt: skip


def check_birth_date(year, code, _detail):
    persons.mark_birth_date_checked(year.get("person", code), by=_secretary(year))


def clear_email(year, code, _detail):
    member_edit.edit_member_data(
        _member(year, code), by=_secretary(year), fields={"contact_email": ""}
    )


def grant_newsletter(year, code, _detail):
    account = _account(year, code)
    consents.grant(account.person, "newsletter", channel=WEB, by=account)


def withdraw_newsletter(year, code, _detail):
    account = _account(year, code)
    consents.withdraw(account.person, "newsletter", channel=WEB, by=account)
    newsletter.unsubscribe_member(account)


def withdraw_images(year, code, _detail):
    account = _account(year, code)
    consents.withdraw_images(account.person, channel=WEB, by=account)


def withdraw_images_by_secretary(year, code, reason):
    member_edit.withdraw_image_consent(_member(year, code), by=_secretary(year), reason=reason)


# --- El compte --------------------------------------------------------------------------------


def accept_invitation(year, code, _detail):
    person, password = year.get("person", code), secrets.token_urlsafe(16)
    token = invitations.create(person, by=_secretary(year))
    data = {"new_password1": password, "new_password2": password}
    if not invitations.accept(token, data).done:
        raise ValueError(f"La invitació de {code} no s'ha pogut acceptar.")
    account = Account.objects.get(person=person, kind=Account.Kind.PERSONAL)
    account.password = year.password_hash  # la del conjunt, en lloc de la del formulari
    account.save(update_fields=["password"])
    year.put("account", code, account)


def send_invitation(year, code, _detail):
    if code.startswith("G"):
        refused = invitations.resend(year.get("person", code), by=_secretary(year))
    else:
        refused = not admissions.resend_invitation(_member(year, code), by=_secretary(year))
    if refused:
        raise ValueError(f"La invitació de {code} no s'ha enviat: {refused}.")


def sign_up(year, code, detail):
    """Al web, i encara no ha confirmat el correu. Cap contrasenya del document hi entra."""
    name = next(row["Qui"] for row in demo_year.table("6.6") if row["Qui"].startswith(f"{code} "))
    request = RequestFactory().post("/")
    request.session = {}
    email = re.search(r"[\w.]+@[\w.]+\w", detail)[0]
    data = {
        **split_name(name.split(" ", 1)[1]), "email": email,
        "password": secrets.token_urlsafe(16),
    }  # fmt: skip
    signup.create_account(request, data, signup.current_texts())
    year.put("person", code, Account.objects.get(login=email).person)


def turn_on_totp(year, code, _detail):
    add_totp(year, _account(year, code))


def reset_totp(year, code, note):
    personal_reset.reset_personal_totp(
        _account(year, code), by=year.get("admin", "admin-demo"),
        document=year.get("person", code).id_document_number, identity_checked=True, note=note,
    )  # fmt: skip


# --- RGPD -------------------------------------------------------------------------------------


def request_erasure(year, code, _detail):
    erasure.request_erasure(year.get("person", code), by=_account(year, code))


def request_erasure_of_minor(year, code, _detail):
    erasure.register_in_person(year.get("person", code), by=_secretary(year), guardian_checked=True)


def _erasure(year, code):
    return erasure.pending_request(year.get("person", code))


def approve_erasure(year, code, _detail):
    erasure.approve(_erasure(year, code), by=year.get("admin", "admin-demo"))


def reject_erasure(year, code, reason):
    erasure.reject(_erasure(year, code), by=year.get("admin", "admin-demo"), reason=reason)


# --- Canvis de tipus i baixes ---------------------------------------------------------------


def ask_type_change(year, code, _row):
    request = member_requests.request_type_change(_member(year, code), by=_account(year, code))
    year.put("type_change", code, request)


def approve_type_change(year, code, _detail):
    request = year.get("type_change", code)
    member_requests.approve_type_change(request, by=_secretary(year))


def reject_type_change(year, code, reason):
    member_requests.reject(year.get("type_change", code), by=_secretary(year), reason=reason)


def ask_leave(year, code, _row):
    leave = member_requests.request_leave(
        _member(year, code), by=_account(year, code), reason="Vull deixar el club"
    )
    year.put("leave", code, leave)


def reject_leave(year, code, reason):
    member_requests.reject(year.get("leave", code), by=_secretary(year), reason=reason)


def ask_downgrade(year, code, _detail):
    request = member_requests.request_downgrade(_member(year, code), by=_account(year, code))
    year.put("type_change", code, request)


def withdraw_downgrade(year, code, _detail):
    member_requests.withdraw_downgrade(_member(year, code), by=_account(year, code))


def cancel_overdue_supplement(year, code, reason):
    member_requests.cancel_overdue_supplement(
        year.get("type_change", code), by=_secretary(year), reason=reason
    )


# --- Quotes -----------------------------------------------------------------------------------


def cancel_supplement(year, code, reason):
    supplement = AnnualFee.objects.get(
        member=_member(year, code), kind=AnnualFee.Kind.TYPE_CHANGE_SUPPLEMENT,
        charge__status=Charge.Status.PENDING,
    )  # fmt: skip
    fees.cancel_fee(supplement, by=year.get("admin", "tresorer-demo"), reason=reason)


def review_payment(year, code, note):
    member = _member(year, code)
    fee = next(fee for fee in fees.payments_to_review() if fee.member_id == member.pk)
    fees.mark_payment_reviewed(fee, by=year.get("admin", "tresorer-demo"), note=note)


def edit_instalments(year, code, detail):
    """«20/01/2027: cobra a mitjan mes»: l'últim termini passa a vèncer aquell dia."""
    last = AnnualFee.objects.filter(
        member=_member(year, code), charge__status=Charge.Status.PENDING
    ).latest("due_on")  # fmt: skip
    changes = {last.pk: (last.charge.amount_cents, year.day(detail))}
    reason = detail.split(": ", 1)[1].capitalize()
    instalments.edit(last, changes, by=_secretary(year), reason=reason)


# --- El carnet --------------------------------------------------------------------------------


def revoke_card(year, code, reason):
    cards.revoke_by_admin(_member(year, code), by=_secretary(year), reason=reason)


def new_card(year, code, _detail):
    cards.request_new_card(_member(year, code), by=_account(year, code))


def order_physical_card(year, code, _detail=""):
    return physical_cards.order(_member(year, code), by=_account(year, code))


def pay_physical_card(year, code, method):
    pay(year, order_physical_card(year, code).charge, method)


def deliver_physical_card(year, code, _detail):
    order = PhysicalCardOrder.objects.get(card__member=_member(year, code))
    physical_cards.mark_delivered(order, by=_secretary(year))


ASKED_BEFORE = {
    "Canvi de tipus aprovat": (ask_type_change, approve_type_change),
    "Canvi de tipus rebutjat": (ask_type_change, reject_type_change),
    "Baixa rebutjada": (ask_leave, reject_leave),
}
ACTIONS = {
    "Data d'alta corregida": correct_join_date,
    "Data de naixement comprovada": check_birth_date,
    "Correu esborrat": clear_email,
    "Rep el butlletí": grant_newsletter,
    "Deixa de rebre el butlletí": withdraw_newsletter,
    "Consentiment d'imatges retirat": withdraw_images,
    "Imatges retirades per la secretaria": withdraw_images_by_secretary,
    "Crea el compte amb la invitació": accept_invitation,
    "Crea el compte al web": sign_up,
    "Invitació enviada": send_invitation,
    "Doble factor posat": turn_on_totp,
    "Doble factor restablert en persona": reset_totp,
    "Esborrat demanat": request_erasure,
    "Esborrat demanat pel pare al club": request_erasure_of_minor,
    "Esborrat fet": approve_erasure,
    "Esborrat rebutjat": reject_erasure,
    "Demana passar a simpatitzant": ask_downgrade,
    "Retira el pas a simpatitzant": withdraw_downgrade,
    "Suplement vençut anul·lat": cancel_overdue_supplement,
    "Suplement anul·lat pel tresorer": cancel_supplement,
    "Pagament revisat": review_payment,
    "Terminis editats": edit_instalments,
    "Carnet revocat": revoke_card,
    "Carnet nou": new_card,
    "Carnet físic demanat": order_physical_card,
    "Carnet físic pagat": pay_physical_card,
    "Carnet físic lliurat": deliver_physical_card,
}
