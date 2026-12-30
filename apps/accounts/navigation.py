"""Navegació comuna de l'administració (T-M01-46; sistema de disseny §6.1 i §6.2).

El menú es construeix al servidor amb els permisos del compte: una entrada només hi surt si el
compte té el permís que la ruta declara (`apps/members/permissions.py` per a les rutes del 01;
`BASE_ROUTES` per a les de la 00). No és cap control: cada vista torna a comprovar el permís.
Només ajuda a no ensenyar enllaços que respondrien «no trobat».

- Sense una sessió vàlida de l'administració no hi ha menú i no es fa cap consulta.
- Es calcula com a màxim una vegada per petició, i només si la plantilla el fa servir (un
  fragment d'HTMX no el demana). Els permisos són els de `request_permissions`, els mateixos
  que ja ha calculat la vista.
"""

from dataclasses import dataclass

from django.urls import reverse
from django.utils.functional import SimpleLazyObject
from django.utils.translation import gettext_lazy as _

from apps.core import business_settings, notices, page_titles
from apps.core.business_settings import section_code
from apps.core.permission_catalog import CATALOG, SCOPE_ALL
from apps.core.permissions import has_perm, request_permissions, scope_for
from apps.core.under_construction import PERMISSION as UNDER_CONSTRUCTION
from apps.members.permissions import READ, ROUTES, WRITE
from apps.previews.screens import discover

from . import internal_address
from .security import AREA_ADMIN
from .sessions import session_area_is_valid

# Rutes de la 00 que surten al menú. Com a `ROUTES`, cada grup són els permisos que calen tots
# alhora; aquí n'hi pot haver més d'un, i n'hi ha prou amb un grup (el registre d'activitat es
# veu sencer amb M6 o només la part de socis amb P20). És el que comprova cada vista.
BASE_ROUTES = {
    "administration:home": ((),),
    "administration:notices": ((),),  # ENC-004: sense permís propi, cada compte hi veu els seus
    "administration:signatures": ((),),  # ENC-168: sense permís propi, cap dada
    "administration:accounts": ((("core.accounts.reset_credentials", READ),),),
    "administration:permission_matrix": ((("core.permissions.edit", READ),),),  # M3b (T-RP-03)
    "administration:orphans": ((("core.accounts.manage", READ),),),  # M3 (T-RP-02b; T-DX-198)
    "administration:account_create": ((("core.accounts.manage", READ),),),  # M3 (R18-11, P-1107)
    "administration:audit_log": (
        (("core.audit.view", READ),),
        (("members.audit.view", READ),),
        (("grants.audit.view", READ),),  # AJ11 (ENC-032 c)
    ),
    "administration:gdpr_requests": ((("core.gdpr.handle", READ),),),  # M11 (T-M01-22)
    "administration:guest_links": ((("core.guest_links.manage", READ),),),  # M5 (T-M00-02)
    "administration:locked_data": ((("core.locked_data.view", READ),),),  # M13 (T-M00-04)
    # WP11 (decisió 115; T-DX-214): no va amb M13, per minimització.
    "administration:website_contact_blocked": ((("website.contact_blocked.view", READ),),),
    "administration:legal_texts": ((("core.legal_texts.publish", READ),),),  # M12 (T-DX-236)
    "administration:treasury_accounts": ((("treasury.view", READ),),),  # T1 (T-M04-15)
    "administration:treasury_movements": ((("treasury.view", READ),),),
    "administration:treasury_reconciliation": ((("treasury.view", READ),),),  # T1 (T-M04-15)
    "administration:dashboard": ((("dashboard.view", READ),),),  # DB1 (T-M08-09; T-DX-144)
    "administration:website_contact": ((("website.contact", READ),),),  # WP5 (T-DX-140)
    "administration:website_contact_reasons": ((("website.contact_reasons", READ),),),  # WP8
    "administration:website_newsletters": ((("website.newsletter", READ),),),  # WP6 (T-DX-145)
    "administration:website_news": ((("website.news", READ),),),  # WP2 (T-DX-149)
    # ENC-178: la biblioteca de fotos; qui les puja (WP3) o en pot triar (WP1a, WP2 o AC7).
    "administration:website_library": (
        (("website.media", WRITE),),
        (("website.pages", WRITE),),
        (("website.news", WRITE),),
        (("activities.manage", WRITE),),
    ),
    "administration:website_help": ((("website.help", READ),),),  # WP4 (T-DX-150)
    "administration:website_tutorials": ((("website.help", READ),),),  # WP4 (T-DX-151)
    "administration:website_pages": ((("website.pages", WRITE),),),  # WP1 (T-DX-160)
    # WP1a amb l'abast «Sí»: les destacades són de tota la web (T-M07-26b; T-DX-165).
    "administration:website_featured": ((("website.pages", WRITE, SCOPE_ALL),),),
    "administration:website_menu": ((("website.chrome", WRITE),),),  # WP9 (T-DX-171)
    # T-M04-22 (T-DX-118): T3 o T2 d'escriptura, com `structure_view`.
    "administration:treasury_structure": (
        (("treasury.cost_centres.manage", WRITE),),
        (("treasury.accounts.manage", WRITE),),
    ),
    "administration:bank_statement": ((("core.bank_statement.import", READ),),),  # M9 (T-M00-01)
    "administration:payments_list": ((("payments.view", READ),),),  # B6 (T-M05b-16)
    "administration:payments_refunds": ((("payments.refund", WRITE),),),  # B5 (ENC-002)
    "administration:licences": ((("licences.list", READ),),),  # LC4 (T-M06-09)
    # LC5 (T-M06-24b; T-DX-331): pestanya de «Llicències»; la vista demana LC5 amb edició.
    "administration:licences_unconfirmed": ((("licences.file", WRITE),),),
    # ENC-143: «Cursos» i «Activitats», el mateix permís (AC7)
    "administration:courses": ((("activities.manage", READ),),),
    "administration:activities": ((("activities.manage", READ),),),  # AC7 (T-M02-06)
    # ENC-165: el calendari, amb AC7 o, l'instructor, amb AC9 (la vista filtra les sessions)
    "administration:activity_calendar": (
        (("activities.manage", READ),),
        (("activities.attendance.record", READ),),
    ),
    # ENC-171: la disponibilitat, l'instructor la seva (AC9) i qui gestiona (AC7 amb edició), la de
    # tothom; el quadrant, només qui gestiona.
    "administration:instructor_availability": (
        (("activities.manage", WRITE),),
        (("activities.attendance.record", READ),),
    ),
    "administration:instructor_roster": ((("activities.manage", WRITE),),),
    # ENC-143: com la pantalla de reforç d'un curs (AC11 o AC10b)
    "administration:reinforcements": (
        (("activities.reinforcement.decide", READ),),
        (("activities.reinforcement.propose", READ),),
    ),
    "administration:leave_requests": ((("activities.leave_requests.decide", READ),),),  # AC31
    "administration:places": ((("activities.places.view", READ),),),  # AC21 (T-M02-39)
    "administration:catalogue": ((("activities.catalogue.manage", WRITE),),),  # AC6 (T-M02-05b)
    "administration:filings": ((("activities.filings.manage", READ),),),  # AC26 (T-M02-44b)
    # MG1 amb l'abast «tot»: amb «les seves activitats» no es pot registrar sense repartiment.
    # ENC-009 a2: MG2 (també de consulta) o MG1 «tot», com la vista.
    "administration:expenses": (
        (("expenses.pay", READ),),
        (("expenses.record", WRITE, SCOPE_ALL),),
    ),
    "administration:expense_new": ((("expenses.record", WRITE, SCOPE_ALL),),),  # T-M09-06
    "administration:expenses_without_invoice": ((("expenses.pay", READ),),),  # MG2 (T-M09-15)
    "administration:expense_catalogues": ((("expenses.catalogues", READ),),),  # MG14 (ENC-009 a)
    "administration:other_income": ((("expenses.other_income", READ),),),  # MG4 (ENC-009 b)
    "administration:volunteer_hours": ((("expenses.volunteering", READ),),),  # MG13 (ENC-009 e)
    "administration:grants": ((("grants.view", READ),),),  # AJ3 (T-M09A-18; T-DX-329)
    "administration:grants_calendar": ((("grants.view", READ),),),  # AJ3 (T-M09A-05)
    "administration:margin_periods": ((("expenses.periods.close", READ),),),  # MG11 (T-M09-16)
    "administration:invoice_manual": ((("expenses.invoices.issue", WRITE),),),  # MG9 (ENC-009 f)
    "administration:margin_report": ((("expenses.reports", READ),),),  # MG8 (ENC-009 d)
    "administration:margin_scopes": ((("expenses.reports", READ),),),  # MG8 (ENC-166)
    "administration:treasury_aging": ((("treasury.view", READ),),),  # T1 (ENC-166)
    "administration:licences_prices": ((("licences.prices", READ),),),  # LC8 (T-M06-02)
    "administration:payments_remittances": ((("payments.remittances", READ),),),  # B3
    "administration:payments_returns": ((("payments.returns", READ),),),  # B4 (T-DX-332)
    "administration:payments_mandates": ((("payments.mandates.view", READ),),),  # A4 (T-M05a-14)
    "administration:payments_campaign": ((("payments.mandates.view", READ),),),  # A4 (T-M05a-13b)
    "administration:equipment_inventory": ((("equipment.inventory.manage", READ),),),  # MT3
    # ENC-006 (b): MT7; l'instructor només hi veu les seves activitats (ho filtra la vista).
    "administration:equipment_assignments": ((("equipment.participants.view", READ),),),
    "administration:equipment_reviews": ((("equipment.reviews.manage", READ),),),  # MT11
    # T-M03-19: n'hi ha prou amb un dels tres informes (MT4, MT11 o MT12).
    "administration:equipment_reports": (
        (("equipment.stock.view", READ),),
        (("equipment.reviews.manage", READ),),
        (("equipment.costs.view", READ),),
    ),
    "administration:equipment_types": (  # ENC-152: MT8 o l'apartat «Material» (VC-28)
        (("equipment.centres.manage", READ),),
        (("settings.section.equipment", READ),),
    ),
    "administration:equipment_centres": ((("equipment.centres.manage", READ),),),  # MT8 (ENC-022)
    "administration:equipment_typical": ((("equipment.typical.manage", READ),),),  # MT5 (ENC-022)
    # T-M02-16b: AC9; l'instructor només hi veu les seves sessions (ho filtra la vista).
    "administration:attendance_sessions": ((("activities.attendance.record", READ),),),
    # T-M02-24b: AC20; l'instructor només hi veu les activitats on fa classe (ho filtra el servei).
    "administration:activity_reports": ((("activities.reports.view", READ),),),
    # AC14 amb «Cons.» n'hi ha prou: la junta (P-545, decisió 115; T-M02-64, T-DX-213).
    "administration:environment_overview": ((("activities.environment.manage", READ),),),
    # Importar titulacions de Cluber: AC29 amb edició (T-M02-31; T-DX-310).
    "administration:certification_import": ((("activities.certifications.manage", WRITE),),),
    # Només amb el permís (DX1), encara que SHOW_UNDER_CONSTRUCTION ensenyi les pantalles a tothom.
    "administration:previews:index": (((UNDER_CONSTRUCTION, READ),),),  # T-DX-50
    # T-AJ-02: n'hi ha prou amb veure un apartat d'ajustos (RN-RP-22).
    "administration:settings": tuple(
        ((code, READ),) for code in CATALOG if code.startswith(section_code(""))
    ),
}

# ENC-143: les pantalles que s'obren des de la fitxa d'una activitat. Marquen «Cursos» o
# «Activitats» segons la classe, que la vista deixa a `request.nav_kind` (sense, «Activitats»).
ACTIVITY_SCREENS = (
    "administration:activity_detail",
    "administration:activity_edit",
    "administration:session_series",  # ENC-170: s'obre des de la fitxa
    "administration:activity_environment",  # T-M02-20b: s'obre des de la fitxa
    "administration:activity_message",  # T-M02-21c: s'obre des de la fitxa
    # T-DX-236 (P1-10): els participants, l'horari i el marge també s'obren des de la fitxa
    "administration:activity_participants",
    "administration:activity_desk_enrolment",  # ENC-144: des de la fitxa
    "administration:activity_schedule",
    "administration:activity_accept_requirements",  # R18-08 (P-1104): des de la fila
    "administration:activity_participant_card",  # R18-03 (P-1114): el diàleg del nom
    "administration:activity_participant_manage",  # ENC-005: «Gestiona», des de la fila
    "administration:activity_margin",
    "administration:activity_margin_planned",
    "administration:activity_margin_close",
    "administration:activity_margin_recompute",
)

# Ruta de l'entrada, text i les altres pantalles que en pengen (també la marquen com a actual).
ENTRIES = (
    ("administration:home", _("Inici"), ()),
    (
        "administration:notices",
        _("Avisos"),
        (),
    ),  # T-DX-343 (§6.36): solta, entre «Inici» i el dashboard
    ("administration:dashboard", _("Dashboard"), ("administration:dashboard_panel",)),  # T-DX-144
    (
        "administration:website_pages",
        _("Pàgines"),
        (
            "administration:website_page_editor",
            "administration:website_page_editor_action",
            "administration:website_page_versions",
            "administration:website_page_editors",  # T-DX-236 (P1-10): s'obre des de la llista
        ),
    ),  # T-DX-160 (part 2): l'editor i les versions marquen «Pàgines»
    (
        "administration:website_library",
        _("Fotos"),
        (
            "administration:website_library_add",
            "administration:website_library_photo",
            "administration:website_library_retire",
            "administration:website_library_folder_add",
            "administration:website_library_folder",
            "administration:website_library_activities",
            "administration:website_library_activity",
            "administration:website_library_move",
            "administration:website_library_use",
            "administration:website_library_undo",
        ),
    ),  # ENC-178
    (
        "administration:website_featured",
        _("Activitats destacades"),
        ("administration:website_featured_add", "administration:website_featured_change"),
    ),  # T-DX-165
    (
        "administration:website_menu",
        _("Menú, capçalera i peu"),
        (
            "administration:website_menu_item_add",
            "administration:website_menu_item_edit",
            "administration:website_menu_item_remove",
        ),
    ),  # T-DX-171
    (
        "administration:website_news",
        _("Notícies"),
        (
            "administration:website_news_add",
            "administration:website_news_edit",
            "administration:website_news_publish",
            "administration:website_news_retire",
        ),
    ),  # T-DX-149
    (
        "administration:website_help",
        _("Preguntes freqüents"),
        (
            "administration:website_help_topic_add",
            "administration:website_help_add",
            "administration:website_help_edit",
            "administration:website_help_publish",
        ),
    ),  # T-DX-150
    (
        "administration:website_tutorials",
        _("Tutorials"),
        (
            "administration:website_tutorial_add",
            "administration:website_tutorial_edit",
            "administration:website_tutorial_publish",
        ),
    ),  # T-DX-151
    (
        "administration:website_contact",
        _("Missatges de contacte"),
        (
            "administration:website_contact_message",
            "administration:website_contact_reply",
            "administration:website_contact_close",
        ),
    ),  # T-DX-140 i 141
    (
        "administration:website_contact_reasons",
        _("Motius de contacte"),
        ("administration:website_contact_reason_add", "administration:website_contact_reason_edit"),
    ),  # T-DX-142 i 143: entrada pròpia, perquè WP8 no va lligat a WP5
    (
        "administration:website_newsletters",
        _("Butlletí"),
        (
            "administration:website_newsletter_add",
            "administration:website_newsletter_edit",
            "administration:website_newsletter_send",
            "administration:website_subscribers",  # ENC-030 (WP7)
        ),
    ),  # T-DX-145
    ("administration:physical_card_orders", _("Carnets físics"), ()),  # T-DX-310 (decisió 119)
    ("administration:certification_import", _("Importació de titulacions"), ()),  # T-DX-310
    (
        "administration:non_members",  # ENC-138 (P24): llistat i fitxa
        _("No socis"),
        ("administration:non_member_detail", "administration:non_member_edit"),
    ),
    (
        "administration:members_list",
        _("Llistat de socis"),
        (
            "administration:member_detail",
            "administration:person_certifications",  # T-M02-52b: des de la fitxa del soci
            "administration:member_edit",
            "administration:member_join_date",
            "administration:licence_add",
            "administration:licence_edit",
            "administration:member_leave_create",
            # T-DX-76 (V5): les subpàgines de la fitxa del soci.
            "administration:member_birth_date_check",
            "administration:member_card_revoke",
            "administration:member_fee_cancel",
            "administration:member_fee_choose_instalments",
            "administration:member_fee_exempt",
            "administration:member_fee_instalments",
            "administration:member_invite",
            "administration:member_totp_reset",
            "administration:members_export",
            "administration:treasury_manual_payment",  # s'obre des de la fitxa
        ),
    ),
    (
        "administration:join_requests",
        _("Altes pendents"),
        (
            "administration:join_request_detail",
            "administration:join_approve",
            "administration:join_reject",
        ),
    ),
    ("administration:join_in_person", _("Alta presencial"), ()),
    (
        "administration:member_requests",
        _("Sol·licituds de canvi i baixa"),
        ("administration:member_request_detail",),
    ),
    # T-DX-100: un nom que no es confongui amb «Llicències per confirmar» del 06.
    (
        "administration:licence_bulk_confirm",
        _("Llicències per confirmar (fitxa)"),
        (),  # ENC-028: només per a qui no té la llista única (`REPLACED_BY`)
    ),
    (
        "administration:licences",
        _("Llicències"),
        (
            "administration:licences_activate",
            "administration:licences_file",
            "administration:licences_export",
            "administration:licences_cancel",  # ENC-007
            "administration:licences_declare",  # ENC-045 (LC3)
            "administration:licence_documents",  # ENC-134
        ),
    ),  # T-M06-09 (vistes v1); text i lloc per revisar amb DISSENY
    (
        "administration:licences_unconfirmed",
        _("Llicències per confirmar"),
        (
            "administration:licences_confirm",
            "administration:licences_import_m01",  # ENC-012: el pas dels registres de la fitxa
            "administration:licence_bulk_confirm",  # ENC-028: un enviament amb errors
        ),
    ),  # T-M06-24b; T-DX-331: pestanya «Per confirmar» de «Llicències»
    (
        "administration:licences_prices",
        _("Tipus i preus de llicència"),
        ("administration:licence_type_quick_add",),  # ENC-126
    ),  # T-M06-02 (v2)
    ("administration:courses", _("Cursos"), ("administration:activity_course_add",)),  # ENC-143
    ("administration:activities", _("Activitats"), ("administration:activity_outing_add",)),
    (
        "administration:activity_calendar",
        _("Calendari"),
        (
            "administration:activity_calendar_month",
            "administration:activity_calendar_day",
            "administration:activity_move",
            "administration:session_reassign",
        ),
    ),  # ENC-165
    (
        "administration:instructor_availability",
        _("Disponibilitat"),
        (
            "administration:instructor_availability_person",
            "administration:instructor_availability_remove",
        ),
    ),  # ENC-171
    ("administration:instructor_roster", _("Quadrant"), ()),  # ENC-171
    # ENC-147: els documents de recerca són una pestanya de «Medi ambient», i no una entrada a part.
    (
        "administration:environment_overview",
        _("Medi ambient"),
        (
            "administration:research_document_upload",
            "administration:research_document_project",  # ENC-181
            "administration:environmental_project",  # la fitxa d'un projecte (ENC-147)
        ),
    ),  # T-DX-213 (P-545)
    (
        "administration:places",
        _("Llocs"),
        (
            "administration:place_add",
            "administration:place_detail",
            "administration:equipment_centre_prices",
            "administration:place_quick_add",  # ENC-126
        ),
    ),  # T-M02-39; text i lloc per revisar amb DISSENY
    (
        "administration:catalogue",
        _("Catàleg de cursos"),
        (
            "administration:catalogue_entry_add",
            "administration:catalogue_entry",
            "administration:outing_type_quick_add",  # ENC-126, com els tres de sota
            "administration:subtype_quick_add",
            "administration:project_quick_add",
            "administration:level_quick_add",
        ),
    ),  # T-M02-05b; text i lloc per revisar amb DISSENY
    ("administration:leave_requests", _("Sol·licituds de baixa"), ()),  # ENC-076 (P-1136 C)
    (
        "administration:filings",
        _("Homologacions"),
        (
            "administration:filing_detail",
            "administration:filing_filed",
            "administration:filing_done",
            "administration:filing_reject",
            "administration:filing_request",
            "administration:certification_photo",  # T-M02-42b (AC25)
            "administration:course_filings",  # T-M02-45b; enllaç a «Homologacions» (ENC-045)
            "administration:filings_csv",
            "administration:filing_identity",  # ENC-134: la còpia del DNI d'una homologació
        ),
    ),  # T-M02-44b; text i lloc per revisar amb DISSENY
    (
        "administration:attendance_sessions",
        _("Passar llista"),
        (
            "administration:attendance_roll",
            "administration:attendance_roll_session",
            "administration:assessment_sheet",  # T-M02-17b: s'obre des de la llista
            "administration:course_outcomes",  # T-M02-19b: també
            "administration:course_certificate",
        ),
    ),  # T-M02-16b; text i lloc provisionals per a DISSENY
    (
        "administration:reinforcements",  # ENC-143
        _("Reforços"),
        ("administration:reinforcement_list", "administration:reinforcement_propose"),
    ),
    (
        "administration:activity_reports",
        _("Informes"),
        (),
    ),  # T-M02-24b; text i lloc provisionals per a DISSENY
    (
        "administration:membership_types",
        _("Tipus de soci"),
        ("administration:membership_type_edit",),
    ),  # T-DX-56 (T-M01-52)
    (
        "administration:fees",
        _("Quotes i impagats"),
        (
            "administration:fee_mark_unpaid",
            "administration:fee_unmark_unpaid",
            "administration:fee_payment_reviewed",
        ),
    ),
    # T-DX-49: les pantalles que s'obren des d'una entrada la deixen marcada com a actual.
    (
        "administration:equipment_inventory",
        _("Inventari"),
        (
            "administration:equipment_item",
            "administration:equipment_load",  # T-M03-17 (MT13)
            "administration:equipment_load_confirm",
            "administration:equipment_load_template",
            "administration:equipment_load_undo",
        ),
    ),  # ENC-006 (a); text i lloc provisionals per a DISSENY
    (
        "administration:equipment_assignments",
        _("Material dels participants"),
        (
            "administration:equipment_activity_assignments",
            "administration:equipment_assignment_cancel",  # ENC-116: «Treu-la», des de la fila
            "administration:equipment_rental_list",  # ENC-006 (d): s'obre des de l'activitat
        ),
    ),  # ENC-006 (b); text i lloc provisionals per a DISSENY
    (
        "administration:equipment_reviews",
        _("Revisions"),
        ("administration:equipment_review",),
    ),  # ENC-006 (c); text i lloc provisionals per a DISSENY
    (
        "administration:equipment_reports",
        _("Informes"),
        ("administration:equipment_activity_cost",),
    ),  # T-M03-19; text i lloc provisionals per a DISSENY
    (
        "administration:equipment_types",
        _("Catàleg de material"),
        (
            "administration:equipment_type",
            "administration:equipment_type_quick_add",  # ENC-126
            "administration:equipment_usage_rates",  # l'adreça antiga
        ),
    ),  # ENC-039, T-M03-22 i ENC-152
    (
        "administration:equipment_centres",
        _("Centres de busseig"),
        ("administration:equipment_centre", "administration:equipment_centre_quick_add"),
    ),  # ENC-022 (a) i ENC-152
    (
        "administration:equipment_typical",
        _("Llistes de material"),
        ("administration:equipment_typical_owner", "administration:equipment_activity_typical"),
    ),  # ENC-022 (b) i ENC-152
    (
        "administration:expenses",
        _("Despeses"),
        # ENC-009 c: «Reparteix entre activitats» penja de la fitxa (provisional, DISSENY).
        (
            "administration:expense",
            "administration:expense_edit",
            "administration:expense_allocate",
        ),
    ),  # ENC-009 a2; text i lloc: DISSENY
    ("administration:expense_new", _("Despesa nova"), ()),  # T-M09-06; text i lloc: DISSENY
    (
        "administration:expenses_without_invoice",
        _("Despeses sense factura"),
        # El marge d'una activitat penja de «Cursos» o «Activitats»: l'enllaça la fitxa (T-DX-236).
        ("administration:expense_documents",),  # T-M09-04b: documents d'una despesa
    ),  # T-M09-15; text i lloc per revisar amb DISSENY
    (
        "administration:other_income",
        _("Altres ingressos"),
        (),
    ),  # ENC-009 b; T-DX-343: abans dels catàlegs
    (
        "administration:invoice_manual",
        _("Factura manual"),
        ("administration:invoice_rectifications",),
    ),  # ENC-009 f; DISSENY (#934): només amb la facturació encesa (SWITCHES)
    ("administration:volunteer_hours", _("Hores de voluntariat"), ()),  # ENC-009 e; DISSENY (#932)
    ("administration:margin_report", _("Informe per departament"), ()),  # ENC-009 d; DISSENY (#929)
    ("administration:margin_scopes", _("Finances per àmbit"), ()),  # ENC-166
    ("administration:treasury_aging", _("Pendents per antiguitat"), ()),  # ENC-166
    ("administration:expense_catalogues", _("Proveïdors i categories"), ()),  # ENC-009 a; DISSENY
    (
        "administration:margin_periods",
        _("Tancament de períodes"),
        (
            "administration:margin_period_create",
            "administration:margin_period_close",
            "administration:margin_period_reopen",
            "administration:invoice_failed",  # ENC-051: s'hi arriba també amb la facturació apagada
        ),
    ),  # T-M09-16; text i lloc revisats per DISSENY (#494)
    (
        "administration:grants",
        _("Convocatòries d'ajut"),  # el títol de la pantalla; no es confon amb el calendari
        (
            "administration:grant_call_new",
            "administration:grant_call",
            "administration:grant_call_edit",
            "administration:grant_call_copy",
            "administration:grant_call_eligibility",  # T-M09A-19
            "administration:grant_application_new",
            "administration:grant_application",
        ),
    ),  # T-M09A-18; entrada pròpia i les seves pantalles (T-DX-329)
    (
        "administration:grants_calendar",
        _("Calendari d'ajuts"),
        ("administration:grant_justification", "administration:grant_responsible"),
    ),  # T-M09A-05, 10c i 17 (T-DX-199); lloc: DISSENY
    (
        "administration:treasury_accounts",
        _("Comptes i saldos"),
        (
            "administration:treasury_transfer",
            "administration:treasury_cash_count",
            "administration:treasury_settlements",
        ),
    ),
    (
        "administration:treasury_movements",
        _("Moviments"),
        ("administration:treasury_export", "administration:treasury_reverse"),
    ),
    (
        "administration:treasury_reconciliation",
        _("Conciliació"),
        (
            "administration:treasury_confirm_line",
            "administration:treasury_undo_reconciliation",
            "administration:treasury_review",
            "administration:treasury_exclude_line",
            "administration:treasury_match_line",
            "administration:treasury_match_movements",
            "administration:treasury_confirm_settlement_line",
            "administration:treasury_undo_exclusion",
            "administration:treasury_settlement_review_close",
        ),
    ),  # T-DX-44
    (
        "administration:treasury_structure",
        _("Departaments, centres de cost i comptes"),
        (
            "administration:treasury_structure_create",
            "administration:treasury_structure_edit",
            "administration:department_quick_add",  # ENC-126
        ),
    ),  # T-M04-22; lloc: DISSENY (T-DX-118)
    (
        "administration:payments_list",
        _("Pagaments"),
        (
            "administration:payments_detail",  # ENC-131
            "administration:payments_receipt",  # P-1294
            "administration:payments_review_close",
            "administration:payments_charge_review_close",
            "administration:payments_event_review",  # T-DX-266
            "administration:payments_refund",  # ENC-002: «Torna els diners»
            "administration:payments_manual_revert",  # ENC-017 (P-333)
            "administration:payments_resend",  # ENC-032 (B7)
        ),
    ),  # T-DX-47
    (
        "administration:payments_refunds",
        _("Devolucions"),
        ("administration:payments_refund_decision",),
    ),  # ENC-002
    (
        "administration:payments_remittances",
        _("Remeses"),
        (
            "administration:payments_remittance",
            "administration:payments_remittance_file",
            "administration:payments_remittance_notices",
            "administration:payments_remittance_sent",
            "administration:payments_remittance_settle",
            "administration:payments_remittance_cancel",
        ),
    ),  # T-DX-47
    (
        "administration:payments_returns",
        _("Retornats"),
        (
            "administration:payments_returns_file",
            "administration:payments_returns_file_confirm",
            "administration:payments_return_decision",
        ),
    ),  # T-M05b-12; T-DX-332: pestanya «Retornats» (abans, s'obria des de les remeses)
    (
        "administration:payments_mandates",
        _("Mètodes i mandats"),
        ("administration:payments_mandate_revoke",),
    ),  # T-DX-43
    ("administration:payments_campaign", _("Campanya de mandats"), ()),  # T-DX-46
    (
        "administration:bank_statement",
        _("Extracte bancari"),
        ("administration:bank_statement_confirm", "administration:bank_statement_undo"),
    ),
    ("administration:cluber_preview", _("Importació de Cluber (prova)"), ()),
    (
        "administration:guest_links",
        _("Pagaments de persones sense compte"),  # ENC-140: abans «Enllaços de convidat»
        ("administration:guest_link_send", "administration:guest_link_revoke"),
    ),
    (
        "administration:gdpr_requests",
        _("Sol·licituds RGPD"),
        (
            "administration:gdpr_request_detail",
            "administration:gdpr_in_person",
            "administration:gdpr_notes_export",
        ),
    ),
    (
        "administration:locked_data",
        _("Dades bloquejades"),
        ("administration:locked_data_detail",),
    ),
    (
        "administration:website_contact_blocked",
        _("Missatges de contacte bloquejats"),
        ("administration:website_contact_blocked_detail",),
    ),  # T-DX-214 (T-M07-48)
    (
        "administration:accounts",
        _("Comptes d'administrador"),
        (
            "administration:reset_credentials",
            "administration:account_roles",  # T-DX-55
            "administration:account_deactivate",  # T-RP-02d
        ),
    ),
    ("administration:account_create", _("Crea un compte d'administrador"), ()),  # R18-11 (P-1107)
    ("administration:orphans", _("Elements sense responsable"), ()),  # T-RP-02b (T-DX-198)
    ("administration:permission_matrix", _("Rols i permisos"), ()),  # T-RP-03
    ("administration:audit_log", _("Registre d'activitat"), ()),
    ("administration:signatures", _("Signatures de correu"), ()),  # ENC-168
    (
        "administration:settings",
        _("Ajustos"),
        (
            "administration:settings_section",
            "administration:setting_detail",
        ),
    ),
    # T-DX-236 (P1-10): entrada pròpia; abans era filla d'«Ajustos» i no sortia al menú (M12).
    ("administration:legal_texts", _("Textos legals"), ("administration:legal_text_detail",)),
    (
        "administration:previews:index",
        _("Pantalles en construcció"),
        tuple(f"administration:previews:{name}" for name, _module in discover()),
    ),  # T-DX-50
)

# Fase B del mapa de funcions (T-DX-331; P-1120 A, 19/12/2026): entrades germanes que són pestanyes
# d'una sola entrada del menú. Cada pestanya és una pantalla completa (una ruta de `ENTRIES`); la
# clau és la ruta que el grup posa a la llista, i l'entrada del menú porta a la primera pestanya que
# el compte veu. Cap permís no canvia: una pestanya que el compte no veu no hi surt, i cada vista
# continua comprovant el seu permís.
TAB_SETS = {
    "administration:join_requests": (
        _("Altes i sol·licituds"),
        (
            ("administration:join_requests", _("Altes")),
            ("administration:member_requests", _("Canvis i baixes")),
            ("administration:join_in_person", _("Alta presencial")),
        ),
    ),
    "administration:payments_remittances": (
        _("Remeses i retornats"),
        (
            ("administration:payments_remittances", _("Remeses")),
            ("administration:payments_returns", _("Retornats")),
        ),
    ),
    "administration:payments_mandates": (
        _("Mandats i campanya"),
        (
            ("administration:payments_mandates", _("Mètodes i mandats")),
            ("administration:payments_campaign", _("Campanya de mandats")),
        ),
    ),
    "administration:website_pages": (
        _("Pàgines i destacades"),
        (
            ("administration:website_pages", _("Pàgines")),
            ("administration:website_featured", _("Activitats destacades")),
        ),
    ),
    "administration:website_help": (
        _("Ajuda de la web"),
        (
            ("administration:website_help", _("Preguntes freqüents")),
            ("administration:website_tutorials", _("Tutorials")),
        ),
    ),
    "administration:website_contact": (
        _("Contacte"),
        (
            ("administration:website_contact", _("Missatges")),
            ("administration:website_contact_reasons", _("Motius")),
        ),
    ),
    "administration:licences": (
        _("Llicències"),
        (
            ("administration:licences", _("Llistat")),
            ("administration:licences_unconfirmed", _("Per confirmar")),
            ("administration:licence_bulk_confirm", _("Registres de la fitxa")),
        ),
    ),
    "administration:expenses": (  # T-DX-341 (P-1126 A)
        _("Despeses"),
        (
            ("administration:expenses", _("Llistat")),
            ("administration:expense_new", _("Nova")),
            ("administration:expenses_without_invoice", _("Sense factura")),
        ),
    ),
}

# T-DX-62 (sistema de disseny §6.1): el menú en 6 grups plegables (B15 i B16), en l'ordre de
# ENTRIES; «Inici» queda solt a dalt. Un grup sense cap entrada visible no surt.
GROUPS = (
    (
        _("Persones"),  # T-DX-328: abans «Socis»; hi són també els no socis i els convidats
        "users",
        (
            "administration:members_list",
            "administration:non_members",  # ENC-138 (P24): llistat i fitxa
            "administration:join_requests",  # T-DX-331: «Altes i sol·licituds» (3 pestanyes)
            "administration:licences",  # T-DX-331: «Llicències» (3 pestanyes)
            "administration:physical_card_orders",  # T-DX-310: només amb l'interruptor encès
        ),
    ),
    (
        _("Cursos"),  # ENC-143
        "graduation-cap",
        (
            "administration:courses",
            "administration:catalogue",
            "administration:attendance_sessions",
            "administration:reinforcements",
            "administration:filings",
            "administration:certification_import",  # T-DX-310 (T-M02-31); T-DX-323: de Socis
        ),
    ),
    (
        _("Activitats"),
        "calendar-days",
        (
            "administration:activities",
            "administration:activity_calendar",  # ENC-165
            "administration:instructor_availability",  # ENC-171
            "administration:instructor_roster",
            "administration:environment_overview",  # T-DX-213 (P-545)
            "administration:places",
            "administration:leave_requests",  # ENC-076
            "administration:activity_reports",  # T-M02-24b: DISSENY
        ),
    ),
    (
        _("Material"),  # T-DX-322: el menú és per a qui treballa, no per mòduls (mapa, §7.1)
        "sliders-horizontal",
        (
            "administration:equipment_inventory",  # ENC-152: l'ordre del grup Material
            "administration:equipment_types",
            "administration:equipment_typical",
            "administration:equipment_centres",
            "administration:equipment_reviews",
            "administration:equipment_reports",
            "administration:equipment_assignments",  # P-1380: l'instructor hi té les seves sessions
        ),
    ),
    (
        _("Cobraments"),  # T-DX-324: els diners, en tres grups per feina (mapa, §7.2)
        "credit-card",
        (
            "administration:fees",
            "administration:payments_list",
            "administration:treasury_aging",  # ENC-166: el que es deu, del més antic al més nou
            "administration:guest_links",  # ENC-140: abans, a «Persones»
            "administration:payments_refunds",  # ENC-002
            "administration:payments_remittances",  # T-DX-332: «Remeses i retornats» (2 pestanyes)
            "administration:payments_mandates",  # T-DX-332: «Mandats i campanya» (2 pestanyes)
        ),
    ),
    (
        _("Tresoreria"),
        "coins",
        (
            "administration:treasury_accounts",
            "administration:treasury_movements",
            "administration:treasury_reconciliation",
            "administration:bank_statement",
            "administration:treasury_structure",
        ),
    ),
    (
        _("Despeses i ajuts"),
        "receipt",
        (
            "administration:expenses",  # T-DX-341: «Despeses» (3 pestanyes)
            "administration:other_income",  # ENC-009 b; T-DX-343: la feina abans dels catàlegs
            "administration:invoice_manual",  # ENC-009 f; DISSENY (#934)
            "administration:volunteer_hours",  # ENC-009 e: provisional, DISSENY
            "administration:margin_report",  # ENC-009 d: provisional, DISSENY
            "administration:margin_scopes",  # ENC-166
            "administration:expense_catalogues",  # ENC-009 a
            "administration:margin_periods",
            "administration:grants",  # T-DX-329
            "administration:grants_calendar",
        ),
    ),
    (
        _("Web pública"),
        "globe",
        (
            "administration:website_pages",  # T-DX-333: «Pàgines i destacades» (2 pestanyes)
            "administration:website_library",  # ENC-178
            "administration:website_menu",  # T-DX-171
            "administration:website_news",
            "administration:website_help",  # T-DX-333: «Ajuda de la web» (2 pestanyes)
            "administration:website_contact",  # T-DX-333: «Contacte» (2 pestanyes)
            "administration:website_newsletters",
        ),
    ),  # T-DX-140 a 145
    (
        _("Accés i RGPD"),  # T-DX-325: abans «Seguretat i RGPD»
        "shield-check",
        (
            "administration:gdpr_requests",
            "administration:locked_data",
            "administration:website_contact_blocked",  # T-DX-214
            "administration:accounts",
            "administration:account_create",  # R18-11 (P-1107)
            "administration:orphans",
            "administration:permission_matrix",
            "administration:audit_log",
        ),
    ),
    (
        _("Configuració"),  # T-DX-236: no «Ajustos › Ajustos»
        "settings",
        (
            "administration:settings",
            "administration:legal_texts",  # T-DX-236 (P1-10)
            "administration:signatures",  # ENC-168
            "administration:membership_types",  # T-DX-326: de «Socis»
            "administration:licences_prices",  # T-DX-326: de «Socis»
            "administration:cluber_preview",  # T-DX-326: del grup «Importacions», que desapareix
            "administration:previews:index",
        ),
    ),
)

# Entrades soltes sota «Inici», amb la seva icona (T-DX-144): el dashboard no és de cap grup.
SOLTS = {
    "administration:notices": "list",  # T-DX-343: la mateixa icona que l'entrada del soci
    "administration:dashboard": "layout-dashboard",
}
# Entrades que només surten amb un ajust encès, com la vista (`website.newsletter_enabled`, que
# és `newsletter.ENABLED`): sense, el menú no enllaça a un «no trobat» (T-DX-145).
SWITCHES = {
    "administration:website_newsletters": "website.newsletter_enabled",
    "administration:physical_card_orders": "members.cards.physical_and_number_enabled",  # T-DX-310
    # ENC-009 f: buit = apagada (P-02, P-47); el valor es desa canònic, «» quan no hi ha cap tipus
    "administration:invoice_manual": "billing.enabled_charge_kinds",
}

_REQUEST_CACHE_ATTR = "_cris_admin_nav"


@dataclass(frozen=True)
class Entry:
    name: str
    url: str
    label: str
    current: bool
    count: int = 0  # T-DX-343: avisos sense llegir; 0 vol dir cap número ni cap punt


@dataclass(frozen=True)
class Tab:
    label: str
    url: str
    current: bool


@dataclass(frozen=True)
class Group:
    label: str
    icon: str
    entries: tuple[Entry, ...]

    @property
    def current(self) -> bool:
        """El grup de la pantalla actual surt obert."""
        return any(entry.current for entry in self.entries)


@dataclass(frozen=True)
class AdminNav:
    entries: tuple[Entry, ...]
    username: str
    totp_active: bool
    # ENC-154: l'adreça de «Fes-ne una drecera», sense el text d'una cerca. Buida: no se'n pot fer.
    shortcut_url: str = ""

    @property
    def address_filters(self) -> str:
        """ENC-155: els paràmetres que la barra de pestanyes pot desar, els mateixos que el
        servidor. La resta (el text d'una cerca: un nom, un correu) no queda al navegador."""
        return " ".join(sorted(internal_address.FILTERS))

    @property
    def sections(self):
        """Les entrades sense «Inici»: la llista de la pàgina d'inici de l'administració."""
        return self.entries[1:]

    @property
    def home(self) -> Entry:
        return self.entries[0]

    @property
    def solts(self) -> tuple[tuple[Entry, str], ...]:
        """Les entrades soltes sota «Inici», amb la icona (T-DX-144)."""
        return tuple((e, SOLTS[e.name]) for e in self.entries if e.name in SOLTS)

    @property
    def has_access(self) -> bool:
        """Si el compte veu alguna entrada que demani permís: «Inici», «Avisos» i «Signatures de
        correu» les té tothom i no compten."""
        return any(route_needs(e.name) != ((),) for e in self.entries)

    @property
    def unread(self) -> bool:
        """Per al punt del botó «Menú» del mòbil (§6.36)."""
        return any(e.count for e in self.entries)

    @property
    def settings_extras(self) -> tuple[Entry, ...]:
        """T-DX-236 (P1-10): les altres entrades del grup «Configuració» que el compte veu, perquè
        l'índex d'ajustos i el menú tinguin la mateixa llista."""
        names = next(names for _label, _icon, names in GROUPS if "administration:settings" in names)
        skip = {"administration:settings", "administration:previews:index"}
        return tuple(e for e in self.entries if e.name in names and e.name not in skip)

    @property
    def groups(self) -> tuple[Group, ...]:
        """Els grups amb alguna entrada visible, en l'ordre del menú (T-DX-62)."""
        by_name = {entry.name: entry for entry in self.entries}
        groups = (
            Group(label, icon, tuple(_group_entries(names, by_name)))
            for label, icon, names in GROUPS
        )
        return tuple(group for group in groups if group.entries)

    @property
    def tabs(self) -> tuple[Tab, ...]:
        """Les pestanyes de l'entrada de la pantalla actual que el compte veu (T-DX-331); res si
        la pantalla no és de cap conjunt o el compte només en veu una (no hi ha res on canviar)."""
        by_name = {entry.name: entry for entry in self.entries}
        for _label, tab_routes in TAB_SETS.values():
            tabs = tuple(
                Tab(text, by_name[route].url, by_name[route].current)
                for route, text in tab_routes
                if route in by_name
            )
            if len(tabs) > 1 and any(tab.current for tab in tabs):
                return tabs
        return ()


def _group_entries(names, by_name):
    """Les entrades d'un grup que el compte veu; un conjunt de pestanyes és una sola entrada, amb
    el nom del conjunt, que porta a la primera pestanya visible i és l'actual en qualsevol."""
    for name in names:
        if name not in TAB_SETS:
            if name in by_name:
                yield by_name[name]
            continue
        label, tab_routes = TAB_SETS[name]
        shown = [by_name[route] for route, _text in tab_routes if route in by_name]
        if shown:
            yield Entry(shown[0].name, shown[0].url, label, any(e.current for e in shown))


def route_needs(name):
    """Grups de permisos de la ruta `name`: n'hi ha prou amb un grup sencer."""
    return BASE_ROUTES[name] if name in BASE_ROUTES else (ROUTES[name]["GET"],)


def need_met(account, need, permissions=None) -> bool:
    """Un permís d'un grup: `(codi, escriure)` o `(codi, escriure, abast)` si cal un abast
    concret (per exemple, «tot»)."""
    code, write, *scope = need
    if not has_perm(account, code, write=write, permissions=permissions):
        return False
    return not scope or scope_for(account, code, permissions=permissions) == scope[0]


def groups_met(account, groups, permissions) -> bool:
    """N'hi ha prou amb un grup sencer. També per a la cerca global (ENC-153)."""
    return any(all(need_met(account, need, permissions) for need in group) for group in groups)


def _allowed(account, name, permissions) -> bool:
    return groups_met(account, route_needs(name), permissions)


# ENC-028 (052): qui pot obrir la llista única del 06 (LC5) hi té també els registres de la fitxa;
# l'entrada del 01 només surt a qui els pot confirmar i no té aquella llista.
REPLACED_BY = {"administration:licence_bulk_confirm": "administration:licences_unconfirmed"}


def visible_entries(account, permissions) -> list[tuple]:
    """Les files de `ENTRIES` que el compte veu ara: permís, interruptor i entrada substituïda."""
    return [
        (name, label, children)
        for name, label, children in ENTRIES
        if _allowed(account, name, permissions)
        and (name not in SWITCHES or business_settings.get(SWITCHES[name]))
        and not (name in REPLACED_BY and _allowed(account, REPLACED_BY[name], permissions))
    ]


@dataclass(frozen=True)
class Screen:
    url: str
    label: str
    place: str  # el grup i, si és una pestanya, l'entrada del menú; buit si és solta
    icon: str


def screens(account, permissions) -> list[Screen]:
    """Les pantalles del menú que el compte veu, amb el lloc on són: per a la cerca global i els
    títols de les pantalles obertes (ENC-153)."""
    places = {name: ("", icon) for name, icon in SOLTS.items()}
    for group, icon, names in GROUPS:
        for name in names:
            tab_set, tab_routes = TAB_SETS.get(name, ("", ((name, ""),)))
            place = f"{group} › {tab_set}" if tab_set else str(group)
            places |= {route: (place, icon) for route, _text in tab_routes}
    return [
        Screen(reverse(name), str(label), *places.get(name, ("", "house")))
        for name, label, _children in visible_entries(account, permissions)
    ]


def _build(request) -> AdminNav | None:
    if not hasattr(request, "session") or not session_area_is_valid(request, AREA_ADMIN):
        return None
    account = request.user
    permissions = request_permissions(request)
    current = getattr(request.resolver_match, "view_name", None)
    if current == "administration:payments_refund_decision":
        # MAN-74: el reforç sense pagar s'anul·la des del marge del curs, no des de la llista
        if request.resolver_match.kwargs["kind"] == "reforc":
            current = "administration:courses"
    if current in ACTIVITY_SCREENS:
        course = getattr(request, "nav_kind", None) == "course"
        current = "administration:courses" if course else "administration:activities"
    unread = notices.unread_count(
        account
    )  # una sola consulta: aquest `_build` es fa un cop per petició
    entries = tuple(
        Entry(
            name,
            reverse(name),
            label,
            current == name or current in children,
            unread if name == "administration:notices" else 0,
        )
        for name, label, children in visible_entries(account, permissions)
    )
    here = getattr(request.resolver_match, "view_name", None)
    shortcut_url = ""
    if page_titles.has_title(here) or any(entry.name == here for entry in entries):
        shortcut_url = internal_address.clean(request, request.get_full_path()) or ""
    return AdminNav(entries, account.get_username(), account.has_totp, shortcut_url)


def admin_nav_for(request) -> AdminNav | None:
    if not hasattr(request, _REQUEST_CACHE_ATTR):
        setattr(request, _REQUEST_CACHE_ATTR, _build(request))
    return getattr(request, _REQUEST_CACHE_ATTR)


def admin_navigation(request):
    """Processador de context: `admin_nav` és `None` fora d'una sessió d'administració."""
    return {"admin_nav": SimpleLazyObject(lambda: admin_nav_for(request))}
