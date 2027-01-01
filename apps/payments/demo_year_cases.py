"""Els casos de cobrament del conjunt «any» que no surten de pagar una quota (apartats 5.5 i 5.6 de
docs/guies/dades-demo-any.md): un de cada estat, amb el proveïdor fals."""

import datetime
import re
from contextlib import contextmanager
from uuid import uuid4

from django.test.utils import override_settings

from apps.core import business_settings, consents, demo_year, guest_links
from apps.core.models import Charge, GuestLink, Payment
from apps.members import physical_cards
from apps.members.demo_year import code_of
from apps.members.models import AnnualFee

from . import (
    campaigns,
    cards,
    checkout,
    expiry,
    mandates,
    manual_corrections,
    preferences,
    refunds,
    remittances,
    reviews,
    sepa_xml,
    tasks,
)
from .demo_data import _club, _notify, _sign, _start
from .models import CardSetup, FeeMethod, MandateCampaign, PaymentAttempt, ReviewClosure
from .providers import base, get_provider

SWITCHES = {
    checkout.CARD_REVIEW_ENABLED: "Les targetes sense confirmar, a revisar.",
    manual_corrections.SWITCH: "Per corregir un pagament apuntat a qui no era.",
    reviews.EVENT_ACTIONS: "Per lligar o tancar les notificacions desconegudes.",
}
NOTICE = datetime.timedelta(days=14)


def plan(year):
    year.at(demo_year.START, "08:35", turn_on, year)
    year.every_week(campaign_reminders)
    for row in demo_year.table("5.5"):
        code, case, detail = code_of(row["Soci"]), row["Cas"], row["Detall"]
        args = (year, code, detail) if not row["Càrrec"] else (year, code, detail, row["Càrrec"])
        year.at(row["Dia"], HOURS.get(case, "16:00"), CASES[case], *args)
        if case.startswith("Targeta sense confirmar"):
            # La tasca dels cinc minuts la passa «a revisar»; el tresorer ho mira després.
            year.at(row["Dia"], "17:00", tasks.review_unconfirmed_cards, 0)
            if "cobrada" in case:
                year.at(row["Dia"], "18:00", confirm_card, year, code, detail)
    for row in demo_year.table("5.6"):
        # Les del dia D, quan l'app ja ha fet les quotes de la setmana.
        year.at(row["Preparada"], "20:30", prepare_remittance, year, row)


def turn_on(year):
    for key, note in SWITCHES.items():
        business_settings.change(key, True, year.get("admin", "admin-demo"), note)


@contextmanager
def _signing():
    """La campanya demana la signatura de mandats oberta, que fora del local és apagada."""
    with _club(), override_settings(MANDATE_SIGNING_ENABLED=True):
        yield


def campaign_reminders(timestamp):
    if campaigns.open_campaign_now() is None:  # sense campanya, la tasca no fa res
        return
    with _signing():
        tasks.campaign_reminders(timestamp)


def _treasurer(year):
    return year.get("admin", "tresorer-demo")


def _charge(year, code, kind):
    """El carnet físic es demana ara; la quota és la que té pendent."""
    member = year.get("member", code)
    if kind == "Carnet físic":
        return physical_cards.order(member, by=year.get("account", code)).charge
    pending = AnnualFee.objects.filter(member=member, charge__status=Charge.Status.PENDING)
    return pending.earliest("due_on", "pk").charge


def _attempt(year, code, kind, method="card") -> PaymentAttempt:
    return _start(_charge(year, code, kind), method, year.get("account", code))


def _paid(year, code, kind) -> Payment:
    """Un pagament amb targeta fet ara o, si és de la quota, l'última pagada."""
    if kind == "Quota":
        return Payment.objects.filter(
            charge__annual_fee__member=year.get("member", code), cancellation=None
        ).latest("pk")
    attempt = _attempt(year, code, kind)
    _notify(attempt.provider_order_id, base.PAID)
    return attempt.charge.payments.get()


# --- Mandats, targetes guardades i campanyes ---------------------------------------------------


def sign_mandate(year, code, _detail):
    member, account = year.get("member", code), year.get("account", code)
    mandate = _sign(member, account, int(code), consents.current_text("sepa_mandate"))
    preferences.set_preference(member, FeeMethod.DIRECT_DEBIT, by=account)
    return mandate


def expire_mandate(year, code, _detail):
    """És l'únic mandat actiu d'aquell dia: la tasca els mira tots amb la data que se li dona."""
    member, account = year.get("member", code), year.get("account", code)
    mandate = _sign(member, account, int(code), consents.current_text("sepa_mandate"))
    expiry.expire_mandates(expiry.expires_on(mandate))


def revoke_mandate(year, code, reason):
    mandates.revoke_mandate(year.get("member", code), by=_treasurer(year), reason=reason)


def pay_each_time(year, code, _detail):
    member, account = year.get("member", code), year.get("account", code)
    preferences.set_preference(member, FeeMethod.PAY_EACH_TIME, by=account)


def save_card(year, code, _detail, status=base.PAID):
    member = year.get("member", code)
    cards.start_setup(member, year.get("account", code))
    setup = CardSetup.objects.filter(person=member.person).latest("pk")
    _notify(setup.provider_order_id, status)


def refuse_card(year, code, detail):
    save_card(year, code, detail, status=base.DENIED)


def open_campaign(year, _code, name):
    with _signing():
        campaign = campaigns.open_campaign(name, by=_treasurer(year))
        campaigns.send_invitations(campaign, by=_treasurer(year))


def close_campaign(year, _code, name):
    campaigns.close_campaign(MandateCampaign.objects.get(name=name), by=_treasurer(year))


# --- Pagaments amb el proveïdor -----------------------------------------------------------------


def denied_then_paid(year, code, _detail, kind):
    attempt = _attempt(year, code, kind)
    _notify(attempt.provider_order_id, base.DENIED)
    again = _start(attempt.charge, "card", year.get("account", code))
    _notify(again.provider_order_id, base.PAID)


def expired_bizum(year, code, _detail, kind):
    _notify(_attempt(year, code, kind, "bizum").provider_order_id, base.EXPIRED)


def notified_twice(year, code, _detail, kind):
    attempt = _attempt(year, code, kind)
    for _time in range(2):
        _notify(attempt.provider_order_id, base.PAID, event_id=f"demo-repetida-{code}")
    _notify(attempt.provider_order_id, base.PAID, signed=False)


def start_transfer(year, code, _detail, kind):
    with _club():
        _attempt(year, code, kind, "transfer")


def other_amount(year, code, detail, kind):
    cents = demo_year.cents(re.match(r"[\d.,]+ €", detail)[0])
    attempt = _attempt(year, code, kind)
    _notify(attempt.provider_order_id, base.PAID, amount_cents=cents)
    return attempt


def other_amount_reviewed(year, code, note, kind):
    attempt = other_amount(year, code, note, kind)
    reviews.close(attempt, outcome=ReviewClosure.Outcome.FAILED, note=note, by=_treasurer(year))


def start_card(year, code, _detail, kind):
    _attempt(year, code, kind)


def confirm_card(year, code, note):
    attempt = PaymentAttempt.objects.get(
        charge__person=year.get("person", code), status=PaymentAttempt.Status.TO_REVIEW
    )
    reviews.close(attempt, outcome=ReviewClosure.Outcome.PAID, note=note, by=_treasurer(year))


# --- Notificacions que no són de cap intent ------------------------------------------------------


def unknown_event(_year, _code, _detail, charge=None):
    """Una ordre oberta directament al proveïdor fals: la plataforma no la coneix."""
    charge = charge or Charge.objects.filter(status=Charge.Status.PAID).latest("pk")
    urls = base.OrderUrls("https://a.invalid", "https://b.invalid", "https://c.invalid")
    order = get_provider().create_order(charge, base.CARD, urls, uuid4())
    return _notify(order.external_id, base.PAID).event


def unknown_event_closed(year, code, note):
    reviews.discard_event(unknown_event(year, code, note), reason=note, by=_treasurer(year))


def event_linked(year, code, note, kind):
    charge = _charge(year, code, kind)
    event = unknown_event(year, code, note, charge)
    reviews.link_event(event, charge, reason=note, method="card", by=_treasurer(year))


# --- Devolucions, pagaments a mà i enllaços ------------------------------------------------------


def refund_all(year, code, reason, kind):
    payment = _paid(year, code, kind)
    refunds.refund(
        payment, payment.amount_cents, reason=reason, key=uuid4(), by=_treasurer(year)
    )  # fmt: skip


def refund_part(year, code, detail, kind):
    amount, reason = re.match(r"([\d.,]+ €)\. (.+)", detail).groups()
    refunds.refund(
        _paid(year, code, kind), demo_year.cents(amount), reason=reason, key=uuid4(),
        by=_treasurer(year),
    )  # fmt: skip


def refund_waiting(year, code, _detail, kind):
    """Demanada i sense resposta del proveïdor: el que en queda quan la crida falla."""
    payment = _paid(year, code, kind)
    return refunds._request(
        payment, payment.amount_cents, "El va demanar dues vegades", uuid4(), _treasurer(year)
    )


def refund_discarded(year, code, reason, kind):
    request = refund_waiting(year, code, reason, kind)
    refunds.discard(request, reason=reason, by=_treasurer(year))


def manual_payment_reverted(year, code, reason, kind):
    from .demo_year import pay

    charge = _charge(year, code, kind)
    payment = pay(year, charge, "manual")
    manual_corrections.revert(payment, reason=reason.split(";")[0], by=_treasurer(year))
    pay(year, Charge.objects.get(pk=charge.pk), "Bizum")


def guest_link(year, code, _detail, kind):
    charge, by = _charge(year, code, kind), year.get("admin", "secretaria-demo")
    if link := GuestLink.objects.filter(charge=charge, replaced_by=None).first():
        guest_links.resend(link, by=by)
    else:
        guest_links.create(charge.person, charge, by=by)


# --- Remeses que encara no s'han cobrat (5.6) ----------------------------------------------------


def prepare_remittance(year, row):
    treasurer = _treasurer(year)
    if row["Preparada"] == "D":  # les quotes que l'app faria aquesta nit
        from apps.members import tasks as members_tasks

        members_tasks.daily_fees(0)
    day = max(year.day(row["Cobrament"]), year.day(row["Preparada"]) + NOTICE)
    with _club():
        try:
            remittance = remittances.build_remittance(f"{day:%Y-%m}", day, treasurer)
        except remittances.EmptyRemittance:
            if row["Preparada"].startswith("D"):  # segons el dia, totes han entrat a l'anterior
                return
            raise
        if row["Queda"] == "Enviada al banc":
            sepa_xml.remittance_file(remittance, treasurer)
    if row["Queda"] == "Enviada al banc":
        remittances.mark_remittance_sent(remittance, file_deleted=True, by=treasurer)
    elif row["Queda"] == "Anul·lada":
        remittances.cancel_remittance(remittance, reason=row["Motiu"], by=treasurer)


# El mandat que caduca ha de ser l'únic actiu; la resta, a la tarda.
HOURS = {"Mandat caducat": "09:00"}
CASES = {
    "Mandat caducat": expire_mandate,
    "Mandat signat": sign_mandate,
    "Mandat revocat pel tresorer": revoke_mandate,
    "Tria pagar cada vegada": pay_each_time,
    "Targeta guardada": save_card,
    "Targeta que el banc no accepta": refuse_card,
    "Campanya oberta": open_campaign,
    "Campanya tancada": close_campaign,
    "Targeta denegada": denied_then_paid,
    "Bizum caducat": expired_bizum,
    "Notificació repetida i una altra amb la firma dolenta": notified_twice,
    "Transferència que no arriba": start_transfer,
    "Transferència anunciada": start_transfer,
    "Import diferent": other_amount,
    "Import diferent, revisat": other_amount_reviewed,
    "Targeta sense confirmar": start_card,
    "Targeta sense confirmar, cobrada": start_card,
    "Notificació desconeguda": unknown_event,
    "Notificació desconeguda, tancada": unknown_event_closed,
    "Notificació lligada a un càrrec": event_linked,
    "Devolució total": refund_all,
    "Devolució parcial": refund_part,
    "Devolució pendent": refund_waiting,
    "Devolució descartada": refund_discarded,
    "Pagament a mà anul·lat": manual_payment_reverted,
    "Enllaç de pagament": guest_link,
}
