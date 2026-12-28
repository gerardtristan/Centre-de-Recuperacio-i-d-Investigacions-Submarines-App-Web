"""Rutes del M01 a l'àrea d'administració: s'inclouen a `apps.accounts.admin_urls`, dins de
l'espai de noms `administration` (sessió d'administració i TOTP)."""

from django.urls import path

from .views import (
    admin,
    admin_licences,
    admin_member_edit,
    admin_member_sections,
    admin_non_members,
    admin_requests,
    admin_types,
)

urlpatterns = [
    path("importacions/cluber/", admin.cluber_preview_view, name="cluber_preview"),
    # ENC-001 (T-M05a-20): desfer la importació final, amb motiu (P18).
    path("importacions/cluber/<int:pk>/desfes/", admin.cluber_undo_view, name="cluber_undo"),
    # «Altes pendents» té dues pestanyes amb el mateix nom de ruta: mateix permís (P3a) i mateixa
    # entrada del menú. La de sempre va l'última: és la que dona `reverse` sense paràmetres.
    path(
        "socis/altes/historial/",
        admin.join_history_view,
        {"vista": "historial"},
        name="join_requests",
    ),
    path("socis/altes/", admin.join_requests_view, name="join_requests"),
    path("socis/altes/nova/", admin.join_in_person_view, name="join_in_person"),
    path("socis/altes/<int:pk>/", admin.join_request_detail_view, name="join_request_detail"),
    path("socis/altes/<int:pk>/aprova/", admin.join_approve_view, name="join_approve"),
    path("socis/altes/<int:pk>/rebutja/", admin.join_reject_view, name="join_reject"),
    path("socis/", admin.members_list_view, name="members_list"),
    path("socis/exporta/", admin.members_export_view, name="members_export"),
    # RN-M01-109 (ENC-138): qui no és soci (P24). L'adreça d'abans porta a la nova, amb el
    # mateix nom de ruta: la bona va l'última, que és la que dona `reverse`.
    path("socis/sense-fitxa/", admin_non_members.old_address_view, name="non_members"),
    path("no-socis/", admin_non_members.non_members_view, name="non_members"),
    path("no-socis/<int:pk>/", admin_non_members.non_member_view, name="non_member_detail"),
    path(
        "no-socis/<int:pk>/edita/", admin_non_members.non_member_edit_view, name="non_member_edit"
    ),
    path(
        "no-socis/<int:pk>/seccio/<slug:key>/",
        admin_non_members.non_member_section_view,
        name="non_member_section",
    ),
    # T-M01-52: tipus de soci (091, RN-M01-107), amb els permisos dels ajustos de socis.
    path("socis/tipus/", admin_types.types_view, name="membership_types"),
    path("socis/tipus/<int:pk>/", admin_types.type_edit_view, name="membership_type_edit"),
    path("socis/<int:pk>/", admin.member_detail_view, name="member_detail"),
    # ENC-123: les files d'una secció de la fitxa, per a «Carrega'n més».
    path(
        "socis/<int:pk>/seccio/<slug:key>/",
        admin_member_sections.member_section_view,
        name="member_section",
    ),
    # Decisió 119 (punt 6): comandes de carnet físic per lliurar (P21).
    path(
        "socis/carnets-fisics/",
        admin_member_edit.physical_card_orders_view,
        name="physical_card_orders",
    ),
    path(
        "socis/carnets-fisics/<int:pk>/lliurat/",
        admin_member_edit.physical_card_delivered_view,
        name="physical_card_delivered",
    ),
    path("quotes/", admin.fees_view, name="fees"),
    path("quotes/<int:pk>/impagat/", admin.fee_mark_unpaid_view, name="fee_mark_unpaid"),
    path("quotes/<int:pk>/desmarca/", admin.fee_unmark_unpaid_view, name="fee_unmark_unpaid"),
    # 079 (A-17, RN-M01-89): pagament d'un soci de baixa, marcat com a revisat (P8 i P10).
    path(
        "quotes/pagaments/<int:pk>/revisat/",
        admin.fee_payment_reviewed_view,
        name="fee_payment_reviewed",
    ),
    path("socis/<int:pk>/edita/", admin_member_edit.member_edit_view, name="member_edit"),
    path(
        "socis/<int:pk>/data-alta/",
        admin_member_edit.member_join_date_view,
        name="member_join_date",
    ),
    # 079 (RN-M01-87): tornar a enviar la invitació del compte personal (M2 i P4).
    path(
        "socis/<int:pk>/invitacio/",
        admin_member_edit.member_invite_view,
        name="member_invite",
    ),
    # 081, punt 24 (P-52): restablir en persona el doble factor del compte personal (M2, P4).
    path(
        "socis/<int:pk>/doble-factor/",
        admin_member_edit.member_totp_reset_view,
        name="member_totp_reset",
    ),
    # Decisió 081, punt 16: marcar la data de naixement com a comprovada (P5 amb C1, i P4).
    path(
        "socis/<int:pk>/naixement/comprovada/",
        admin_member_edit.member_birth_date_check_view,
        name="member_birth_date_check",
    ),
    # ENC-043: retirar el consentiment d'imatges de qui ho demana al club (P5 amb C2, i P4).
    path(
        "socis/<int:pk>/imatges/retira/",
        admin_member_edit.member_images_withdraw_view,
        name="member_images_withdraw",
    ),
    # 079 (A-21, RN-M01-92): revocar el carnet d'un soci amb motiu (P21 i P4).
    path(
        "socis/<int:pk>/carnet/revoca/",
        admin_member_edit.member_card_revoke_view,
        name="member_card_revoke",
    ),
    path(
        "socis/<int:pk>/quotes/<int:fee_pk>/eximeix/",
        admin_member_edit.member_fee_exempt_view,
        name="member_fee_exempt",
    ),
    path(
        "socis/<int:pk>/quotes/<int:fee_pk>/anulla/",
        admin_member_edit.member_fee_cancel_view,
        name="member_fee_cancel",
    ),
    # T-M01-49c (072, tercera instrucció, punt 2): editar els terminis d'una quota (P23).
    path(
        "socis/<int:pk>/quotes/<int:fee_pk>/terminis/",
        admin_member_edit.member_fee_instalments_view,
        name="member_fee_instalments",
    ),
    # T-M01-49c, part 2: triar-los a la quota d'una alta presencial (P23; P-415).
    path(
        "socis/<int:pk>/quotes/<int:fee_pk>/terminis/tria/",
        admin_member_edit.member_fee_choose_instalments_view,
        name="member_fee_choose_instalments",
    ),
    path(
        "socis/<int:pk>/llicencies/nova/",
        admin_licences.licence_add_view,
        name="licence_add",
    ),
    path(
        "socis/<int:pk>/llicencies/<int:record_pk>/",
        admin_licences.licence_edit_view,
        name="licence_edit",
    ),
    # T-M01-17: canvis de tipus i baixes (P3a per consultar, P7 per resoldre).
    path("socis/sollicituds/", admin_requests.requests_list_view, name="member_requests"),
    path(
        "socis/sollicituds/<int:pk>/",
        admin_requests.request_detail_view,
        name="member_request_detail",
    ),
    path(
        "socis/<int:pk>/baixa/nova/", admin_requests.leave_create_view, name="member_leave_create"
    ),
]
urlpatterns += [
    path(
        "llicencies/pendents/",
        admin_licences.licence_bulk_confirm_view,
        name="licence_bulk_confirm",
    ),
]
