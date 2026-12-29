"""Rutes del 05a a l'àrea d'administració: s'inclouen a `apps.accounts.admin_urls`, dins de
l'espai de noms `administration` (sessió d'administració i TOTP). Cap ruta pública."""

from django.urls import path

from . import (
    admin_views,
    payment_admin_views,
    payment_detail_views,
    refund_views,
    remittance_views,
    resend_views,
    return_views,
)

urlpatterns = [
    path("pagaments/", payment_admin_views.payments_view, name="payments_list"),  # T-M05b-16
    path(
        "pagaments/<int:attempt_id>/", payment_detail_views.payment_view, name="payments_detail"
    ),  # ENC-131: la fitxa d'un intent
    path(
        "pagaments/<int:attempt_id>/rebut/",
        payment_detail_views.receipt_view,
        name="payments_receipt",
    ),  # P-1294 B (decisió 137)
    path(
        "pagaments/revisar/<int:attempt_id>/tanca/",
        payment_admin_views.review_close_view,
        name="payments_review_close",
    ),  # T-M05b-16b
    path(
        "pagaments/revisar/carrec/<int:entry_id>/tanca/",
        payment_admin_views.charge_review_close_view,
        name="payments_charge_review_close",
    ),  # P-406
    path(
        "pagaments/revisar/notificacio/<int:event_id>/",
        payment_admin_views.event_review_view,
        name="payments_event_review",
    ),  # P-935 A (T-DX-266)
    # ENC-002: «Torna els diners» d'un pagament i la llista «Devolucions» (B5).
    path(
        "pagaments/<int:payment_id>/devolucio/",
        refund_views.refund_view,
        name="payments_refund",
    ),
    # ENC-017 (P-333 A, darrere de l'interruptor): anul·lar un pagament registrat a mà.
    path(
        "pagaments/<int:payment_id>/anulla/",
        payment_admin_views.manual_revert_view,
        name="payments_manual_revert",
    ),
    path("pagaments/devolucions/", refund_views.refunds_view, name="payments_refunds"),
    path(
        "pagaments/devolucions/<str:kind>/<int:pk>/",
        refund_views.refund_decision_view,
        name="payments_refund_decision",
    ),
    path("pagaments/reenviar/", resend_views.resend_view, name="payments_resend"),  # B7 (ENC-032)
    path("pagaments/mandats/", admin_views.mandates_view, name="payments_mandates"),
    path(
        "pagaments/mandats/<int:mandate_id>/revoca/",
        admin_views.mandate_revoke_view,
        name="payments_mandate_revoke",
    ),
    path("pagaments/campanya/", admin_views.campaign_view, name="payments_campaign"),
    # Remeses (T-M05b-09 i 10; B3).
    path("pagaments/remeses/", remittance_views.remittances_view, name="payments_remittances"),
    path(
        "pagaments/remeses/<int:remittance_id>/",
        remittance_views.remittance_view,
        name="payments_remittance",
    ),
    path(
        "pagaments/remeses/<int:remittance_id>/avisos/",
        remittance_views.remittance_notices_view,
        name="payments_remittance_notices",
    ),
    path(
        "pagaments/remeses/<int:remittance_id>/fitxer/",
        remittance_views.remittance_file_view,
        name="payments_remittance_file",
    ),
    path(
        "pagaments/remeses/<int:remittance_id>/enviada/",
        remittance_views.remittance_sent_view,
        name="payments_remittance_sent",
    ),
    path(
        "pagaments/remeses/<int:remittance_id>/anulla/",
        remittance_views.remittance_cancel_view,
        name="payments_remittance_cancel",
    ),
    path(
        "pagaments/remeses/<int:remittance_id>/abonament/",
        remittance_views.remittance_settle_view,
        name="payments_remittance_settle",
    ),
    # Retornats (T-M05b-12 i 27; B4).
    path("pagaments/retornats/", return_views.returns_view, name="payments_returns"),
    path(
        "pagaments/retornats/fitxer/",
        return_views.returns_file_view,
        name="payments_returns_file",
    ),
    path(
        "pagaments/retornats/fitxer/confirma/",
        return_views.returns_file_confirm_view,
        name="payments_returns_file_confirm",
    ),
    path(
        "pagaments/retornats/<int:item_id>/decisio/",
        return_views.return_decision_view,
        name="payments_return_decision",
    ),
]
