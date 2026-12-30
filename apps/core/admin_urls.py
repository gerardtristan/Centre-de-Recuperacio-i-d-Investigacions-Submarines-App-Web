"""Rutes de la base comuna a l'àrea d'administració: s'inclouen a `apps.accounts.admin_urls`,
dins de l'espai de noms `administration` (sessió d'administració i TOTP)."""

from django.urls import path

from .club_calendar import SECTION as CALENDAR
from .views import (
    audit,
    bank_statement,
    business_settings,
    club_calendar,
    dates,
    gdpr,
    guest,
    legal_texts,
    locked_data,
    notices,
    permission_matrix,
    private_file,
    roles,
    search,
    signatures,
)

urlpatterns = [
    # ENC-153 (RN-M01-110): la cerca global, sense permís propi: cada font hi comprova el seu.
    path("cerca/", search.search_view, name="search"),
    # ENC-004: la safata d'avisos del compte d'administrador, sense permís propi (només els seus).
    path("avisos/", notices.notices_view, name="notices"),
    path("avisos/<int:pk>/llegit/", notices.notice_read_view, name="notice_read"),
    path("avisos/llegits/", notices.notices_read_all_view, name="notices_read_all"),
    path("avisos/<int:pk>/treu/", notices.notice_remove_view, name="notice_remove"),
    path("avisos/treu-llegits/", notices.notices_remove_all_view, name="notices_remove_all"),
    # ENC-168: les signatures de correu; sense permís propi, no ensenyen cap dada.
    path("signatures/", signatures.signatures_view, name="signatures"),
    path("registre/", audit.audit_log_view, name="audit_log"),
    # P-12b: un fitxer privat des de l'administració (el comprovant d'un pagament a mà, M14).
    # La mateixa vista: el compte i l'objecte els comprova `files.can_access`.
    path("fitxers/<uuid:file_id>/", private_file, name="private_file"),
    # T-RP-02: rols d'un compte d'administrador, amb M3 (protegit, només l'administrador).
    path("comptes/<int:pk>/rols/", roles.account_roles_view, name="account_roles"),
    # T-RP-02b: objectes sense responsable vàlid (RN-RP-12), amb M3.
    path("sense-responsable/", roles.orphans_view, name="orphans"),
    # T-RP-03: editor de permisos dels rols, amb M3b (protegit, només l'administrador).
    path("permisos/", permission_matrix.permission_matrix_view, name="permission_matrix"),
    # T-RP-02d: desactivar-lo, també el propi (RN-RP-20), amb M3.
    path("comptes/<int:pk>/desactiva/", roles.account_deactivate_view, name="account_deactivate"),
    # T-M01-22 (P-M01-F, pas 4): sol·licituds d'esborrat RGPD, amb M11.
    path("rgpd/", gdpr.gdpr_requests_view, name="gdpr_requests"),
    path("rgpd/<int:pk>/", gdpr.gdpr_request_detail_view, name="gdpr_request_detail"),
    # T-M01-22c (085, A-1): exportació amb les notes revisades (M11; interruptor apagat).
    path(
        "rgpd/persones/<int:pk>/exportacio-amb-notes/",
        gdpr.gdpr_notes_export_view,
        name="gdpr_notes_export",
    ),
    # T-M01-22c (085, A-2): la secretaria registra l'esborrat demanat en persona (M11b).
    path(
        "rgpd/persones/<int:pk>/esborrat-presencial/",
        gdpr.gdpr_in_person_view,
        name="gdpr_in_person",
    ),
    # T-M00-04: consulta de dades bloquejades, amb M13 (protegit) i motiu.
    path("dades-bloquejades/", locked_data.locked_data_list_view, name="locked_data"),
    path(
        "dades-bloquejades/<int:pk>/",
        locked_data.locked_data_detail_view,
        name="locked_data_detail",
    ),
    # ENC-023 (P-1045 B): el PDF d'una factura bloquejada, amb M13 i motiu; només POST.
    path(
        "dades-bloquejades/<int:pk>/fitxers/<uuid:file_id>/",
        locked_data.locked_data_file_view,
        name="locked_data_file",
    ),
    # Enllaços de convidat (T-M00-02): M5 per a totes tres.
    path("enllacos-convidat/", guest.guest_links_admin_view, name="guest_links"),
    path("enllacos-convidat/<int:pk>/envia/", guest.guest_link_send_view, name="guest_link_send"),
    path(
        "enllacos-convidat/<int:pk>/revoca/",
        guest.guest_link_revoke_view,
        name="guest_link_revoke",
    ),
    # T-M00-01: importació de l'extracte bancari, amb M9 per a totes tres.
    path("importacions/extracte/", bank_statement.bank_statement_view, name="bank_statement"),
    path(
        "importacions/extracte/confirma/",
        bank_statement.bank_statement_confirm_view,
        name="bank_statement_confirm",
    ),
    path(
        "importacions/extracte/<int:pk>/desfes/",
        bank_statement.bank_statement_undo_view,
        name="bank_statement_undo",
    ),
    # T-M00-08b: versions dels textos legals, amb M12.
    path("textos-legals/", legal_texts.legal_texts_view, name="legal_texts"),
    path(
        "textos-legals/<slug:kind>/",
        legal_texts.legal_text_detail_view,
        name="legal_text_detail",
    ),
    # T-AJ-02: ajustos de cada apartat, amb `settings.section.<apartat>` (RN-RP-22).
    path("ajustos/", business_settings.settings_index_view, name="settings"),
    # ENC-170: el calendari d'un camp de data, sense permís propi (cada mòdul filtra el seu).
    path("calendari/", dates.calendar_month_view, name="calendar_month"),
    path("calendari/dia/", dates.calendar_day_view, name="calendar_day"),
    # ENC-170: l'apartat «Calendari del club» té la seva pantalla, amb el mateix nom de ruta (el
    # menú marca «Ajustos» i l'índex hi enllaça com als altres). Abans que la general.
    path(
        f"ajustos/{CALENDAR}/",
        club_calendar.club_calendar_view,
        {"section": CALENDAR},
        name="settings_section",
    ),
    path(
        "ajustos/<slug:section>/",
        business_settings.settings_section_view,
        name="settings_section",
    ),
    path(
        "ajustos/<slug:section>/<str:key>/",
        business_settings.setting_detail_view,
        name="setting_detail",
    ),
]
