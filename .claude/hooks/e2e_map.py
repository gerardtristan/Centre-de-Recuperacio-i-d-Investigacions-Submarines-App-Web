"""Quina prova e2e cobreix quins fitxers (T-M00-07, CA-M00-07f; decisió 081, punt 1).

El hook de fi de torn fa servir aquest mapa per triar les proves e2e que passa:

- **Conjunt mínim** (`SMOKE`): sempre que hi ha canvis, els quatre fluxos crítics.
- **Fitxers del mapa** (`MAP`): les proves del mapa per a cada fitxer canviat, més el conjunt
  mínim, si el temps estimat hi cap.
- **Fitxers compartits** (`SHARED`): plantilles base, estils, configuració, models, migracions,
  serveis comuns, permisos, sessions... Afecten moltes pantalles: el hook només passa el conjunt
  mínim i ho diu; la verificació completa la fa el CI abans de la fusió (decisió 129).
- **Fitxers desconeguts** (cap patró): igual que els compartits. Una prova unitària, una
  plantilla de correu o un fitxer nou que no és al mapa no el pot verificar el hook.

Els patrons són de `fnmatch` sobre camins amb «/»: `*` també travessa carpetes. Una prova
(`test_e2e_map_*` a `apps/core/tests/test_verificacio_t_m00_07.py`) comprova que cada prova e2e
és al mapa i que cada patró correspon a algun fitxer.

`SECONDS` són temps de referència per fitxer de prova, en local amb la base reutilitzada; el hook
els substitueix pels que mesura cada vegada (`.e2e-captures/.verificacio.json`).
"""

from fnmatch import fnmatch

E2E_DIR = "apps/core/tests/e2e"
SMOKE = "test_smoke.py"

SHARED = (
    "templates/base*.html",
    "templates/403.html",
    "templates/accounts/_camp.html",
    "templates/accounts/_admin_nav.html",
    "templates/members/_personal_nav.html",
    "static/css/*",
    "static/js/tema.js",
    "static/vendor/*",
    "static/fonts/*",
    "config/*",
    "conftest.py",
    "pyproject.toml",
    "manage.py",
    "apps/*/migrations/*",
    "apps/*/models.py",
    "apps/*/apps.py",
    "apps/*/urls.py",
    "apps/*/admin_urls.py",
    "apps/*/permissions.py",
    "apps/*/checks.py",
    "apps/*/templatetags/*",
    "apps/*/management/*",
    "apps/core/audit.py",
    "apps/core/permissions.py",
    "apps/core/permission_catalog.py",
    "apps/core/roles.py",
    "apps/core/mail.py",
    "apps/core/persons.py",
    "apps/core/charges.py",
    "apps/core/crypto.py",
    "apps/core/files.py",
    "apps/core/consents.py",
    "apps/core/normalization.py",
    "apps/core/business_settings.py",
    "apps/core/tasks.py",
    "apps/accounts/middleware.py",
    "apps/accounts/sessions.py",
    "apps/accounts/security.py",
    "apps/accounts/views.py",
    "apps/accounts/forms.py",
    "apps/accounts/totp.py",
    "apps/accounts/reauth.py",
    "apps/members/services.py",
    "apps/members/forms.py",
    "apps/members/demo_data.py",
    "apps/core/tests/e2e/conftest.py",
    "apps/core/tests/conftest.py",
    ".claude/hooks/*",
    "tools/*",
    ".github/workflows/*",
)

MAP = {
    SMOKE: (
        "apps/members/join.py",
        "apps/members/views/public.py",
        "templates/members/join.html",
        "templates/members/_join_*.html",
        "templates/members/member_list.html",
        "templates/accounts/login*.html",
    ),
    # ENC-157: la comparació de recursos
    "test_comparacio_enc157.py": (
        "templates/previews/recursos_comparacio.html",
        "static/css/solapas.css",
        "static/css/tramite.css",
        "static/css/teletipo.css",
    ),
    # ENC-172: «Com va»
    "test_recorregut_enc172.py": (
        "templates/members/_recorregut.html",
        "templates/previews/recorregut.html",
        "static/css/tramite.css",
    ),
    "test_com_va_enc172.py": (
        "apps/members/journey.py",
        "apps/licences/journey.py",
        "apps/activities/journey.py",
        "apps/activities/views/public_pages.py",
        "templates/activities/public_detail.html",
        "apps/equipment/detail.py",
        "apps/members/templatetags/member_notices.py",
        "templates/members/_journeys.html",
        "templates/members/_recorregut.html",
    ),
    # ENC-144: els passos i el material de la inscripció presencial
    "test_inscripcio_passos_enc144.py": (
        "templates/core/_passos.html",
        "templates/core/inscripcio/_material.html",
        "templates/previews/inscripcio_passos.html",
        "apps/previews/screens/inscripcio_passos.py",
        "static/css/inscripcio.css",
        "static/css/tramite.css",
    ),
    # En imprimir, cap navegació
    "test_impressio_admin.py": (
        "static/css/comptes.css",
        "static/css/ramillete.css",
        "static/css/solapas.css",
        "templates/base.html",
        "templates/base_admin.html",
    ),
    # Onada 5: les peces del material
    "test_material_enc148.py": (
        "templates/core/inscripcio/_material_tria.html",
        "templates/equipment/_llista_material.html",
        "templates/previews/material_llista.html",
        "apps/previews/screens/material_llista.py",
        "static/css/material.css",
    ),
    "test_ho_porto_tot_enc180.py": (
        "static/js/porto-tot.js",
        "templates/core/inscripcio/_material_tria.html",
        "templates/activities/member_enrol.html",
        "templates/equipment/needs_change.html",
    ),
    "test_material_enc150.py": (
        "templates/equipment/_graella_material.html",
        "templates/previews/material_graella.html",
        "apps/previews/screens/material_graella.py",
        "static/css/material.css",
    ),
    "test_material_enc151.py": (
        "templates/equipment/_canvi_preu.html",
        "templates/equipment/_costos_material.html",
        "templates/previews/material_costos.html",
        "apps/previews/screens/material_costos.py",
        "static/css/material.css",
    ),
    # ENC-146: el fil de comentaris amb fitxers
    "test_fil_comentaris_enc146.py": (
        "templates/core/_fil_comentaris.html",
        "templates/previews/comentaris.html",
        "apps/previews/screens/comentaris.py",
        "static/css/fil.css",
        "static/js/fil.js",
        "static/js/dialeg.js",
        "static/img/icones.svg",
    ),
    # ENC-165 (c): canviar una activitat de data des del mes
    "test_moure_activitat_enc165.py": (
        "templates/core/calendari/_mes.html",
        "templates/core/calendari/_moure.html",
        "templates/activities/activity_move.html",
        "apps/activities/month.py",
        "apps/activities/moving.py",
        "apps/activities/views/moving.py",
        "static/js/calendari-moure.js",
        "static/js/dialeg.js",
        "static/css/horario.css",
    ),
    # ENC-165 (a): el calendari de l'administració
    "test_calendari_administracio_enc165.py": (
        "templates/activities/calendar.html",
        "templates/core/calendari/*.html",
        "apps/activities/calendar.py",
        "apps/activities/month.py",
        "apps/activities/views/calendar.py",
        "apps/equipment/calendar.py",
        "static/css/horario.css",
    ),
    "test_altes_079.py": (
        "apps/members/admissions.py",
        "apps/accounts/invitations.py",
        "templates/members/join_requests.html",
        "templates/members/_join_*.html",
        "templates/accounts/invitation.html",
    ),
    # ENC-136: aprovar o rebutjar una alta des de la seva fitxa; la pestanya, sense el nom
    "test_alta_fitxa_enc136.py": (
        "apps/members/views/admin.py",
        "templates/members/join_request_detail.html",
        "templates/members/_join_request_resolve.html",
        # P-1290 (decisió 135): «Per respondre» i «Historial»
        "templates/members/join_requests.html",
        "templates/members/join_history.html",
        "templates/core/_pestanyes_historial.html",
    ),
    # ENC-122: el nom porta a la fitxa de soci, o és text sense P4 (l'etiqueta `persona`)
    "test_nom_porta_a_la_fitxa_enc122.py": (
        "apps/members/templatetags/fitxes.py",
        "templates/licences/list.html",
    ),
    # ENC-123: les seccions plegades de la fitxa del soci
    "test_fitxa_seccions_enc123.py": (
        "apps/members/views/admin_member_sections.py",
        "templates/members/member_detail.html",
        "templates/members/_section_*.html",
        "templates/members/_member_fees.html",
        "templates/members/_member_history.html",
        "templates/members/_member_consents.html",
        "templates/members/_licence_records.html",
        "templates/members/_join_date_history.html",
    ),
    "test_fitxa_activitats_pagaments_enc123.py": (
        "templates/members/_member_activities.html",
        "templates/members/_member_payments.html",
        "templates/members/_enrolment_status.html",
        "templates/members/_licence_records.html",
    ),
    "test_fitxa_carrega_mes_enc123.py": (
        "apps/members/views/admin_member_sections.py",
        "templates/members/_section_more.html",
        "static/js/fitxa-seccions.js",
    ),
    # ENC-120: el servei comú de llistats (socis i pagaments)
    "test_llistats_enc120.py": (
        "apps/core/listing.py",
        "apps/members/roster.py",
        "apps/payments/payment_admin_views.py",
        "templates/core/_llistat_*.html",
        "templates/members/member_list.html",
        "templates/payments/payments.html",
        "static/js/llistat.js",
        "static/js/menu-exporta.js",
    ),
    # ENC-121 (a): el mateix servei, als llistats de tresoreria i de pagaments
    "test_llistats_enc121.py": (
        "apps/core/listing.py",
        "apps/payments/listings.py",
        "apps/payments/admin_views.py",
        "apps/payments/remittance_views.py",
        "apps/treasury/views.py",
        "templates/core/_llistat_*.html",
        "templates/payments/mandates.html",
        "templates/payments/remittances.html",
        "templates/treasury/movements.html",
        "templates/treasury/reconciliation.html",
        "static/js/llistat.js",
        "static/js/conciliacio.js",
    ),
    # ENC-132 (c): «Mode consulta»; les pantalles, totes, a test_mode_consulta_enc132 (unitària)
    "test_mode_consulta_enc132.py": (
        "templates/core/_mode_consulta.html",
        "templates/licences/prices.html",
        "templates/treasury/reconciliation.html",
    ),
    # ENC-120 (retoc): la barra de filtres, amb «Filtra» a la fila i cap opció tallada
    "test_barra_filtres_enc120.py": ("templates/core/_llistat_barra.html",),
    # ENC-121 (c): inventari, revisions, missatges de contacte, subscriptors i registre d'activitat
    "test_llistats_enc121c.py": (
        "apps/core/views/audit.py",
        "apps/equipment/views_inventory.py",
        "apps/equipment/views_reviews.py",
        "apps/website/admin_views.py",
        "apps/website/newsletter.py",  # ENC-139: els subscriptors per estat i el fitxer filtrat
        "templates/core/audit_log.html",
        "templates/equipment/inventory.html",
        "templates/equipment/reviews.html",
        "templates/website/admin/contact_inbox.html",
        "templates/website/admin/subscribers.html",
    ),
    "test_carnet_079.py": (
        "apps/members/cards.py",
        "apps/members/card_keys.py",
        "apps/members/validity.py",
        "apps/members/views/personal_card.py",
        "apps/members/views/public_card.py",
        "templates/members/personal_card.html",
        "templates/members/card_verify.html",
        "templates/members/_card_renew.html",
        "static/js/imprimeix.js",
    ),
    "test_carnet_3d.py": (
        "apps/members/views/personal_card.py",
        "templates/members/personal_card.html",
        "templates/members/_card_renew.html",
        "static/js/carnet.js",
    ),
    "test_carnet_dx233.py": (
        "templates/members/personal_card.html",
        "static/css/comptes.css",
    ),
    "test_duermevela.py": (
        "static/js/tema.js",
        "static/js/eclipse.js",
        "static/css/eclipse.css",
        "templates/_eclipse.html",
    ),
    "test_botons_opcio_dx230.py": ("static/css/tokens.css",),
    "test_pwa_079.py": (
        "static/js/service-worker.js",
        "static/js/carnet-copia.js",
        "static/js/carnet.js",
        "static/js/pwa.js",
        "static/manifest.json",
        "static/img/*",
        "apps/core/views/pwa.py",
        "apps/members/cards.py",
        "apps/members/views/personal_card.py",
        "templates/members/personal_card.html",
        "templates/core/install_help_iphone.html",
    ),
    "test_color_avisos_dx231.py": ("static/css/tokens.css",),
    "test_comptes_emergencia.py": (
        "apps/accounts/emergency.py",
        "templates/accounts/_avis_emergencia.html",
        "templates/accounts/admin_accounts.html",
        "templates/accounts/admin_home.html",
    ),
    "test_crear_compte_administrador_r18_11.py": (  # R18-11 (P-1107)
        "apps/accounts/admin_creation_views.py",
        "apps/accounts/admin_urls.py",
        "apps/accounts/security.py",
        "apps/accounts/sessions.py",
        "apps/core/roles.py",
        "templates/accounts/admin_account_create.html",
        "templates/accounts/admin_account_created.html",
        "templates/accounts/admin_accounts.html",
        "static/js/credencial.js",
        "templates/accounts/temporary_password_change.html",
        "templates/accounts/totp_enrol.html",
    ),
    "test_paleta_clara_dx232.py": ("static/css/tokens.css",),
    "test_matriu_permisos_dx250.py": (
        "templates/core/permission_matrix.html",
        "static/css/avisador.css",
    ),
    "test_permisos.py": (
        "apps/core/permission_matrix.py",
        "apps/core/views/permission_matrix.py",
        "templates/core/permission_matrix.html",
        "templates/emails/avis-canvi-permisos.*",
        "static/css/avisador.css",
    ),
    "test_taula_apilada_dx234.py": ("static/css/comptes.css",),
    "test_rols.py": (
        "apps/core/roles.py",
        "apps/core/admin_urls.py",
        "apps/core/views/roles.py",
        "templates/emails/avis-canvi-rol.*",
        "templates/emails/avis-desactivacio-admin.*",
        "templates/core/account_roles.html",
        "templates/core/account_deactivate.html",
        "templates/accounts/login.html",
        "templates/accounts/admin_accounts.html",
    ),
    "test_menu_admin_dx236.py": (
        "apps/accounts/navigation.py",
        "templates/core/settings_index.html",
    ),
    "test_activitats_crear.py": (
        "apps/activities/views/*",
        "apps/activities/services.py",  # ENC-114: un tipus desactivat
        "apps/activities/forms.py",
        "templates/activities/activity_form.html",
    ),
    "test_boto_perill_dx237.py": (
        "static/css/tokens.css",
        "templates/members/personal_leave.html",
        "templates/members/personal_erase.html",
    ),
    "test_activitats_cost_material.py": (
        "apps/equipment/costs.py",
        "templates/equipment/_material_previst.html",
        "apps/activities/views/admin_activities.py",
        "templates/activities/activity_detail.html",
    ),
    "test_sense_relleu_dx240.py": ("static/css/tokens.css",),
    "test_activitats_inscripcio.py": (
        "apps/activities/views/guest_enrolment.py",
        "apps/activities/views/admin_activities.py",
        "apps/activities/views/desk_enrolment.py",
        "apps/activities/guests.py",
        "apps/accounts/invitations.py",
        "templates/activities/public_detail.html",
        "templates/activities/activity_detail.html",
        "templates/activities/desk_enrolment.html",
        "templates/core/inscripcio/_material.html",
    ),
    "test_activitats_inscripcio_soci.py": (
        "apps/activities/views/member_enrolment.py",
        "templates/activities/member_enrol.html",
    ),
    "test_activitats_public.py": (
        "apps/activities/views/public_pages.py",
        "templates/activities/public_*.html",
    ),
    "test_activitats_requisits_fitxa.py": (
        "apps/activities/views/public_pages.py",
        "apps/activities/views/member_enrolment.py",
        "apps/activities/requirements.py",
        "templates/activities/public_detail.html",
        "templates/activities/member_enrol.html",
    ),
    "test_activitats_meves.py": (
        "apps/activities/views/my_activities.py",
        "templates/activities/my_activities.html",
        "templates/activities/certificate.html",
    ),
    "test_activitats_informes.py": (
        "apps/activities/views/reports.py",
        "apps/activities/reports.py",
        "templates/activities/report*.html",
    ),
    "test_acceptar_requisits_r18_08.py": (  # R18-08 (P-1104, RN-M02-65, AC30)
        "apps/activities/requirement_acceptance.py",
        "apps/activities/views/requirement_acceptance.py",
        "templates/activities/requirements_accept.html",
        "templates/activities/report_participants.html",
    ),
    "test_baixa_soci_r18_10.py": (  # R18-10 (P-1106, RN-M02-67, AJ02-28)
        "apps/activities/member_cancellation.py",
        "apps/activities/views/member_cancellation.py",
        "templates/activities/member_cancel.html",
        "templates/activities/my_activities.html",
        "apps/activities/leave_requests.py",  # ENC-076 (P-1136, AC31)
        "apps/activities/views/leave_requests.py",
        "templates/activities/leave_requests.html",
        "templates/activities/leave_history.html",  # ENC-145
        "templates/core/_pestanyes_historial.html",
    ),
    "test_llista_espera_enc005.py": (  # ENC-005 (RN-M02-09, RN-M02-12, AC5, AC16)
        "apps/activities/views/participant_manage.py",
        "apps/activities/waitlist.py",
        "apps/activities/views/my_activities.py",
        "templates/activities/participant_manage.html",
        "templates/activities/report_participants.html",
        "templates/activities/my_activities.html",
    ),
    "test_dialeg_participant_r18_03.py": (  # R18-03 (P-1114, decisió 126)
        "apps/activities/views/reports.py",
        "apps/activities/reports.py",
        "templates/activities/_participant_card*.html",
        "templates/activities/participant_card.html",
        "static/js/fitxa-participant.js",
    ),
    "test_menu_documents_recerca_dx306.py": ("apps/accounts/navigation.py",),
    "test_tria_fitxer_dx307.py": (
        "templates/activities/certification_import.html",
        "templates/activities/research_document_form.html",
    ),
    "test_inici_admin_botons_dx314.py": (
        "templates/accounts/admin_home.html",
        "templates/accounts/_admin_nav.html",
        "static/css/comptes.css",
    ),
    "test_menu_pestanyes_dx341.py": (
        "apps/accounts/navigation.py",
        "templates/accounts/_pestanyes_entrada.html",
        "templates/expenses/list.html",
        "templates/expenses/new.html",
        "templates/expenses/without_invoice.html",
        "templates/equipment/centres.html",
        "templates/equipment/lists.html",
    ),
    "test_taules_dx348.py": (
        "templates/core/audit_log.html",
        "templates/equipment/activity_assignments_cell.html",  # ENC-150
        "static/css/comptes.css",
        "static/css/disposicio.css",
    ),
    "test_text_llarg_dx345.py": (
        "templates/core/setting_detail.html",
        "static/css/tokens.css",
    ),
    "test_ressaltat_dx315.py": (
        "static/css/tokens.css",
        "templates/payments/payments.html",
        "templates/accounts/_cua_de_feina.html",
        "templates/activities/catalogue.html",
    ),
    "test_marca_versio_dx316.py": (
        "templates/base.html",
        "apps/core/version.py",
        "static/css/tokens.css",
    ),
    "test_fitxa_ajust_dx308.py": ("templates/core/setting_detail.html",),
    "test_matriu_color_dx313.py": (
        "static/css/avisador.css",
        "templates/core/permission_matrix.html",
    ),
    "test_insignia_protegit_dx309.py": ("static/css/avisador.css",),
    "test_menu_socis_dx310.py": ("apps/accounts/navigation.py",),
    # ENC-146 (b): els comentaris amb fitxers, a la pestanya «Impacte ambiental»
    "test_comentaris_enc146.py": (
        "apps/activities/comments.py",
        "apps/activities/views/environment.py",
        "templates/activities/environment_results.html",
        "templates/core/_fil_comentaris.html",
        "static/css/fil.css",
        "static/js/fil.js",
    ),
    "test_activitats_medi_ambient.py": (
        "apps/activities/views/environment.py",
        "templates/activities/environment_results.html",
        "templates/activities/_pestanyes_activitat.html",  # ENC-146
        "apps/activities/tabs.py",  # ENC-150
        "templates/activities/project_detail.html",
        "templates/activities/_project_status.html",  # ENC-108
        "apps/activities/research_documents.py",  # P-545
        "templates/activities/research_document_form.html",
    ),
    "test_activitats_fotos_medi_ambient.py": (
        "apps/activities/views/environment.py",
        "apps/activities/environment_photos.py",
        "templates/activities/environment_results.html",
    ),
    "test_curs_sense_instructor.py": (
        "apps/activities/states.py",
        "apps/activities/views/admin_activities.py",
        "templates/activities/activity_detail.html",
    ),
    "test_titulacions_declarades.py": (
        "apps/activities/certification_records.py",
        "apps/activities/views/admin_certifications.py",
        "apps/activities/views/member_certifications.py",
        "templates/activities/my_certifications.html",
        "templates/activities/person_certifications.html",
    ),
    "test_r18_01b_arreglos.py": (
        "apps/activities/forms.py",
        "apps/activities/views/admin_catalogue.py",
        "apps/members/views/admin.py",
        "templates/activities/catalogue.html",
        "templates/activities/report_participants.html",
        "templates/core/bank_statement.html",
        "templates/members/fees.html",
        "templates/members/join_request_detail.html",
        "templates/treasury/reconciliation.html",
    ),
    "test_fes_lo_soci_enc138.py": (
        "apps/members/join.py",
        "apps/members/member_edit.py",
        "apps/members/non_members.py",
        "apps/members/views/admin_non_members.py",
        "templates/members/_non_member_certifications.html",
        "templates/members/_non_member_licences.html",
        "templates/members/join_in_person.html",
        "templates/members/member_edit.html",
        "templates/members/non_member_detail.html",
    ),
    "test_fitxa_no_soci_enc138.py": (
        "apps/accounts/invitations.py",
        "apps/members/non_members.py",
        "apps/members/views/admin_member_sections.py",
        "apps/members/views/admin_non_members.py",
        "templates/activities/report_participants.html",
        "templates/members/_non_member_payments.html",
        "templates/members/non_member_detail.html",
    ),
    "test_persones_sense_fitxa_r18_12.py": (
        "apps/members/admin_urls.py",
        "apps/members/permissions.py",
        "apps/members/views/admin_non_members.py",
        "templates/members/non_members.html",
    ),
    "test_activitats_nivells_requisits.py": (
        "apps/activities/catalogue.py",
        "apps/activities/certificates.py",
        "apps/activities/forms.py",
        "apps/activities/views/admin_catalogue.py",
        "templates/activities/catalogue.html",
    ),
    "test_enllac_pagament_a_ma_r18_02.py": (
        "apps/core/charges.py",
        "apps/members/views/admin.py",
        "apps/payments/payment_admin_views.py",
        "templates/members/fees.html",
        "templates/payments/payments.html",
    ),
    "test_llocs_ubicacio.py": (
        "apps/activities/catalogue.py",
        "apps/activities/forms.py",
        "apps/activities/views/admin_places.py",
        "apps/equipment/places.py",
        "templates/activities/_place_map_link.html",
        "templates/activities/activity_detail.html",
        "templates/activities/place_detail.html",
    ),
    "test_activitats_preu_base_centre.py": (
        "apps/activities/catalogue.py",
        "apps/activities/extensions.py",
        "apps/equipment/centre_prices.py",
        "apps/equipment/views.py",
        "templates/activities/places.html",
        "templates/equipment/centre_prices.html",
    ),
    "test_medi_ambient_blocs_adjunts_r18_15.py": (
        "apps/activities/environment.py",
        "apps/activities/research_documents.py",
        "apps/activities/views/environment.py",
        "templates/activities/environment_results.html",
    ),
    "test_medi_ambient_pestanyes_enc147.py": (
        "apps/activities/environment.py",
        "apps/activities/research_documents.py",
        "apps/activities/views/environment.py",
        "templates/activities/_pestanyes_medi_ambient.html",
        "templates/activities/_puja_document.html",
        "templates/activities/research_document_project.html",  # ENC-181
        "templates/activities/environment_documents.html",
        "templates/activities/environment_overview.html",
        "templates/activities/environment_projects.html",
        "templates/activities/project_detail.html",
    ),
    "test_dades_propies_enc164.py": (
        "apps/activities/custom_fields.py",
        "apps/activities/environment.py",  # ENC-180: dues persones alhora
        "apps/activities/views/custom_fields.py",
        "templates/activities/activity_form.html",
        "templates/activities/custom_fields.html",
        "templates/activities/environment_overview.html",
        "templates/activities/environment_results.html",
    ),
    "test_activitats_cataleg.py": (
        "apps/activities/views/admin_catalogue.py",
        "apps/activities/forms.py",
        "templates/activities/catalogue*.html",
        "templates/activities/_project_status.html",  # ENC-108
    ),
    "test_activitats_llocs.py": (
        "apps/activities/views/admin_places.py",
        "apps/activities/forms.py",
        "templates/activities/place*.html",
    ),
    "test_meu_progres.py": (
        "apps/activities/views/my_activities.py",
        "apps/activities/assessment.py",
        "templates/activities/my_progress.html",
        "templates/activities/my_activities.html",
    ),
    "test_meves_titulacions.py": (
        "apps/activities/views/member_certifications.py",
        "templates/activities/my_certifications.html",
    ),
    "test_importacio_titulacions.py": (
        "apps/activities/certification_import.py",
        "apps/activities/views/admin_certification_import.py",
        "templates/activities/certification_import.html",
    ),
    "test_importacio_final_cluber.py": (
        "apps/members/imports/final.py",
        "apps/members/views/admin.py",
        "templates/members/cluber_preview.html",
    ),
    "test_tria_fitxer_dx245.py": (
        "static/js/zona-magnetica.js",
        "templates/members/cluber_preview.html",
        "templates/previews/comprovant_transferencia.html",
        "templates/previews/publicar_activitat.html",
        "templates/core/bank_statement.html",
        "templates/payments/returns.html",
        "templates/treasury/manual_payment.html",
    ),
    "test_fotos_titulacions.py": (
        "apps/activities/views/card_photos.py",
        "apps/activities/card_photos.py",
        "templates/activities/*card_photo*.html",
    ),
    "test_activitats_estats.py": (
        "apps/activities/views/admin_activities.py",
        "templates/activities/activity_detail.html",
    ),
    "test_activitats_sessions.py": (
        "apps/activities/views/admin_activities.py",
        "apps/activities/forms.py",
        "templates/activities/activity_detail.html",
    ),
    "test_activitats_duplicar.py": (
        "apps/activities/duplicate.py",
        "apps/activities/views/admin_activities.py",
        "templates/activities/activity_detail.html",
        "templates/activities/activity_list.html",  # ENC-125: «Duplica» a cada fila
    ),
    "test_pastilla_dx318.py": (
        "static/css/comptes.css",
        "static/css/tokens.css",
        "templates/activities/_activity_status.html",
    ),
    "test_objectius_dx320.py": (
        "static/css/tokens.css",
        "templates/core/setting_detail.html",
    ),
    "test_activitats_admin.py": (
        "apps/activities/views/*",
        "apps/activities/admin_urls.py",
        "templates/activities/*",
    ),
    "test_material.py": (
        "apps/equipment/views*.py",
        "apps/equipment/grid.py",  # ENC-150
        "apps/equipment/bulk.py",
        "apps/equipment/usage_rates.py",  # ENC-151
        "apps/equipment/rental_charges.py",
        "apps/equipment/need_changes.py",
        "apps/equipment/detail.py",
        "apps/equipment/admin_urls.py",
        "apps/equipment/urls.py",
        "templates/equipment/*",
    ),
    # ENC-151 (b): «Costos i preus»
    "test_material_preus.py": (
        "apps/equipment/rental_charges.py",  # ENC-180 (c)
        "apps/equipment/prices.py",
        "apps/equipment/views_prices.py",
        "templates/equipment/activity_prices.html",
        "templates/equipment/_costos_material.html",
        "apps/equipment/price_rises.py",
        "apps/equipment/views_price_rises.py",
        "templates/equipment/_canvi_preu.html",
    ),
    "test_material_centres.py": (
        "apps/equipment/views_centres.py",
        "apps/equipment/centres.py",
        "templates/equipment/centre*.html",
    ),
    "test_material_tipic.py": (
        "apps/equipment/views_lists.py",
        "apps/equipment/lists.py",
        "apps/equipment/views_typical.py",
        "apps/equipment/typical.py",
        "apps/equipment/needs.py",
        "templates/equipment/list*.html",
        "templates/equipment/_lini*.html",
        "templates/equipment/typical_activity.html",
    ),
    "test_passar_llista.py": (  # i l'autorització dels menors (ENC-054, RN-M02-69)
        "apps/activities/guardians.py",
        "apps/activities/views/participant_manage.py",
        "templates/activities/participant_manage.html",
        "templates/activities/report_participants.html",
        "apps/activities/attendance.py",
        "apps/activities/views/attendance.py",
        "apps/activities/admin_urls.py",
        "templates/activities/attendance_*",
        "static/js/passar-llista.js",
        "apps/activities/views/assessment.py",
        "templates/activities/assessment_sheet.html",
        "apps/activities/views/outcomes.py",
        "templates/activities/course_outcomes.html",
        "templates/activities/certificate.html",
        "apps/activities/views/reinforcement.py",
        "templates/activities/reinforcement*",
    ),
    "test_missatge_activitat.py": (
        "apps/activities/views/message.py",
        "templates/activities/activity_message.html",
    ),
    "test_despeses.py": (
        "apps/expenses/views.py",
        "apps/expenses/catalogues.py",
        "apps/expenses/admin_urls.py",
        "templates/expenses/*",
        "apps/invoicing/admin_views.py",  # factures: manual, rectificatives i fallides
        "templates/invoicing/*",
    ),
    "test_despesa_mobil.py": (
        "apps/expenses/views.py",
        "apps/expenses/documents.py",
        "templates/expenses/documents.html",
        "static/js/zona-magnetica.js",
        "apps/core/files.py",
    ),
    "test_marge_activitat.py": (
        "apps/margins/views.py",
        "apps/margins/admin_urls.py",
        "templates/margins/*",
        "apps/margins/closing.py",  # ENC-084: tancar una cancel·lada
        "templates/payments/refund_decision.html",  # ENC-104: anul·lar un reforç
        "apps/expenses/allocation_views.py",
    ),
    "test_convocatories_ajuts.py": (
        "apps/grants/views.py",
        "apps/grants/admin_urls.py",
        "apps/grants/forms.py",
        "apps/grants/services.py",
        "templates/grants/*",
    ),  # T-M09A-18
    "test_sollicitud_ajut.py": (
        "apps/grants/views.py",
        "apps/grants/admin_urls.py",
        "apps/grants/forms.py",
        "apps/grants/services.py",
        "templates/grants/*",
    ),  # T-M09A-19
    "test_calendari_ajuts.py": (
        "apps/grants/views.py",
        "apps/grants/admin_urls.py",
        "apps/grants/calendar.py",
        "apps/grants/services.py",
        "templates/grants/*",
    ),
    "test_justificacio_ajut.py": (
        "apps/grants/views.py",
        "apps/grants/admin_urls.py",
        "apps/grants/package.py",
        "apps/grants/justification.py",
        "apps/grants/retention.py",
        "apps/expenses/retention.py",
        "apps/payments/retention.py",
        "templates/expenses/documents.html",
        "templates/grants/*",
        "templates/treasury/movements.html",
    ),
    "test_despeses_ajut.py": (  # ENC-009 (a3)
        "apps/grants/views.py",
        "apps/grants/forms.py",
        "apps/grants/justification.py",
        "templates/grants/application.html",
    ),
    "test_biblioteca_fotos_enc178.py": (
        "apps/website/photo_*.py",
        "apps/website/media.py",
        "apps/website/admin_urls.py",
        "apps/activities/photo_folders.py",
        "templates/website/admin/library*.html",
        "templates/website/admin/_library_*.html",
        "templates/activities/public_detail.html",
    ),
    "test_butlleti_admin.py": (
        "apps/website/admin_views.py",
        "apps/website/admin_urls.py",
        "apps/website/newsletter.py",
        "templates/website/admin/newsletter*.html",
        "templates/website/admin/subscribers.html",
    ),
    "test_contacte_bloquejats.py": (  # T-M07-48 (decisió 115)
        "apps/website/contact.py",
        "apps/website/admin_views.py",
        "templates/website/admin/contact_blocked_*.html",
        "templates/core/locked_data_list.html",
    ),
    "test_contacte_admin.py": (
        "apps/website/admin_views.py",
        "apps/website/admin_urls.py",
        "apps/website/contact.py",
        "templates/website/admin/*",
    ),
    "test_dashboard.py": (
        "apps/dashboard/views.py",
        "apps/dashboard/admin_urls.py",
        "apps/dashboard/panels.py",
        "templates/dashboard/*",
    ),
    "test_dashboard_llavor.py": (
        "apps/dashboard/views.py",
        "apps/dashboard/panels.py",
        "apps/core/management/commands/seed_demo_data.py",
        "templates/dashboard/*",
    ),
    "test_dashboard_dx115.py": (
        "templates/dashboard/*",
        "static/css/disposicio.css",
        "static/css/grafic.css",
        "templates/_grafic_barres.html",
    ),
    "test_selector_persones_dx205.py": (
        "templates/_selector_persones*.html",
        "static/js/selector-persones.js",
        "templates/previews/selector_persones.html",
    ),
    "test_carrega_inventari.py": (
        "apps/equipment/imports.py",
        "apps/equipment/inventory.py",
        "apps/equipment/views_imports.py",
        "templates/equipment/load.html",
    ),
    "test_tipus_material.py": (
        "apps/equipment/kinds.py",
        "apps/equipment/needs.py",
        "apps/equipment/views_kinds.py",
        "templates/equipment/type.html",
        "templates/equipment/types.html",
    ),
    "test_retirar_imatges_enc043.py": (
        "apps/core/consents.py",
        "apps/members/member_edit.py",
        "templates/members/member_detail.html",
        "templates/members/personal_profile.html",
    ),
    "test_casella_ajuda_dx206.py": (
        "templates/accounts/_camp.html",
        "templates/activities/environment_results.html",
        "templates/members/membership_types.html",
        "static/css/tokens.css",
    ),
    "test_tipus_amb_socis_58.py": (
        "apps/members/types.py",
        "apps/members/views/admin_types.py",
        "templates/members/membership_type_edit.html",
        "templates/members/membership_type_confirm.html",
    ),
    "test_probador_editor.py": (
        "static/js/probador-previa.js",
        "static/css/editor-web.css",
        "static/css/probador.css",
        "templates/website/admin/page_editor.html",
    ),
    "test_editor_web.py": (
        "apps/website/editor.py",
        "apps/website/editor_forms.py",
        "apps/website/editor_views.py",
        "apps/website/editor_live.py",
        "apps/website/versions_views.py",
        "apps/website/schedule.py",
        "apps/website/admin_urls.py",
        "static/js/editor-web.js",
        "static/js/previa-web.js",
        "static/js/video-web.js",
        "apps/website/video.py",
        "templates/website/admin/page*.html",
        "templates/website/admin/_editor_trossos.html",
        "templates/website/admin/_selector_fotos.html",
        "apps/website/render.py",
        "templates/website/blocs/image.html",
        "templates/website/blocs/gallery.html",
        "apps/website/pdf_clean.py",
    ),
    "test_editor_web_sense_recarregar.py": (  # ENC-158
        "apps/website/editor.py",
        "apps/website/review.py",
        "apps/website/editor_forms.py",
        "apps/website/editor_views.py",
        "apps/website/editor_live.py",
        "static/js/editor-web.js",
        "templates/website/admin/_editor_trossos.html",
        "templates/website/admin/page_editor.html",
        "templates/website/admin/page_preview.html",
    ),
    "test_escriure_sobre_la_pagina.py": (  # ENC-159
        "apps/website/blocks.py",
        "apps/website/editor_forms.py",
        "apps/website/editor_live.py",
        "apps/website/initial_pages.json",
        "apps/website/render.py",
        "static/js/editor-web.js",
        "static/js/escriu-text.js",
        "static/js/escriu-web.js",
        "static/js/previa-web.js",
        "static/vendor/prosemirror/*",
        "templates/website/admin/_editor_trossos.html",
        "templates/website/admin/page_editor.html",
        "templates/website/admin/page_preview.html",
        "templates/website/blocs/*.html",
    ),
    "test_web_blocs_carrusel_mapa_r18_13.py": (  # R18-13 (P-1109, RN-M07-27)
        "apps/website/blocks.py",
        "apps/website/editor_forms.py",
        "apps/website/media.py",
        "apps/website/render.py",
        "static/js/carrusel-web.js",
        "templates/website/blocs/carousel.html",
        "templates/website/blocs/map.html",
    ),
    "test_editor_web_principi_a_fi.py": (
        "apps/website/editor.py",
        "apps/website/editor_views.py",
        "apps/website/editor_live.py",
        "apps/website/versions_views.py",
        "apps/website/pages.py",
        "apps/website/page_templates.py",
        "apps/website/initial_pages.py",
        "apps/website/initial_pages.json",
        "apps/website/blocks.py",
        "apps/website/schedule.py",
        "static/js/editor-web.js",
        "templates/website/admin/page*.html",
    ),
    "test_plantilla_en_marc_enc177.py": (
        "apps/website/editor_live.py",
        "apps/website/page_templates.py",
        "templates/website/admin/page_preview.html",
    ),
    "test_editor_web_per_pagina.py": (
        "apps/website/page_editors.py",
        "apps/website/page_editors_views.py",
        "apps/website/pages.py",
        "apps/website/editor_views.py",
        "apps/website/admin_urls.py",
        "templates/website/admin/pages.html",
        "templates/website/admin/page_editors.html",
    ),
    "test_web_admin_continguts.py": (
        "apps/website/news_admin_views.py",
        "apps/website/help_admin_views.py",
        "apps/website/admin_urls.py",
        "templates/website/admin/news_*.html",
        "templates/website/admin/help_*.html",
    ),
    "test_periodes.py": (
        "apps/margins/views.py",
        "apps/margins/admin_urls.py",
        "apps/margins/period_closing.py",
        "templates/margins/periods.html",
    ),
    "test_enllacos_enc045.py": (  # ENC-045: «Titulacions…» i el marge de cada activitat
        "apps/activities/views/reports.py",
        "templates/activities/report_participants.html",
        "apps/margins/report_views.py",
        "apps/margins/reports.py",
        "templates/margins/report.html",
    ),
    "test_primera_estrella.py": (
        "apps/activities/catalogue.py",
        "apps/activities/forms.py",
        "apps/activities/views/admin_filings.py",
        "apps/activities/filings.py",
        "templates/activities/filings.html",
        "templates/activities/course_filings.html",
    ),
    "test_web_contacte.py": (
        "apps/website/views.py",
        "apps/website/urls.py",
        "apps/website/contact.py",
        "templates/website/contact.html",
    ),
    "test_web_butlleti.py": (
        "apps/website/views.py",
        "apps/website/urls.py",
        "apps/website/newsletter.py",
        "templates/website/newsletter*.html",
        "templates/website/_newsletter_alternatives.html",
    ),
    "test_web_noticies.py": (
        "apps/website/news.py",
        "apps/website/news_views.py",
        "apps/website/media.py",
        "templates/website/news_*.html",
    ),
    "test_web_ajuda.py": (
        "apps/website/help.py",
        "apps/website/help_views.py",
        "templates/website/help.html",
        "static/css/recoveco.css",
    ),
    "test_web_tutorials.py": (
        "apps/website/help.py",
        "apps/website/help_views.py",
        "templates/website/tutorial.html",
        "templates/website/_mira_com_es_fa.html",
        "templates/payments/charge.html",
    ),
    "test_web_menu.py": (
        "apps/website/menu_admin_views.py",
        "apps/website/menus.py",
        "templates/website/admin/menu*.html",
    ),
    "test_compte_rapid.py": (
        "apps/accounts/signup.py",
        "apps/accounts/signup_views.py",
        "templates/accounts/signup.html",
        "apps/members/views/public.py",
        "templates/members/join.html",
    ),
    "test_entrada_correu.py": (
        "apps/accounts/email_login_views.py",
        "templates/accounts/email_login*.html",
    ),
    "test_entrada_google.py": (
        "apps/accounts/google.py",
        "apps/accounts/google_views.py",
        "templates/accounts/*google.html",
    ),
    "test_clau_acces.py": (
        "apps/accounts/passkeys.py",
        "apps/accounts/passkey_views.py",
        "static/js/clau-acces.js",
        "templates/accounts/passkeys.html",
    ),
    "test_tutorials_admin.py": (
        "apps/website/tutorial_admin_views.py",
        "apps/website/help.py",
        "templates/website/admin/tutorial_*.html",
    ),
    "test_butlleti_soci.py": (
        "apps/website/views.py",
        "apps/website/newsletter.py",
        "templates/website/my_newsletter.html",
        "templates/website/_newsletter_alternatives.html",
    ),
    "test_web_destacades.py": (
        "apps/website/featured_views.py",
        "apps/website/featured.py",
        "templates/website/admin/featured.html",
    ),
    "test_avis_butlleti.py": (
        "apps/website/templatetags/website_nav.py",
        "templates/website/_avis_butlleti.html",
        "templates/core/home.html",
    ),
    "test_web_noticies_pagines.py": (
        "apps/website/news_views.py",
        "apps/website/news.py",
        "templates/website/news_list.html",
    ),
    "test_web_fluxos_07.py": (
        "apps/website/views.py",
        "apps/website/admin_views.py",
        "apps/website/contact.py",
        "apps/website/newsletter.py",
        "templates/website/*",
    ),
    "test_homologacions.py": (
        "apps/activities/views/admin_filings.py",
        "apps/activities/filings.py",
        "templates/activities/filing*.html",
        "templates/activities/_filing_status.html",
    ),
    "test_meves_factures.py": (
        "apps/invoicing/views.py",
        "apps/invoicing/urls.py",
        "templates/invoicing/*",
    ),
    "test_documents_llicencia_enc134.py": (
        "apps/licences/documents.py",
        "apps/licences/document_views.py",
        "templates/licences/documents.html",
        "templates/licences/_document_origin.html",
        "templates/licences/_identity_notice.html",
        "templates/members/_member_documents.html",
    ),
    "test_llicencies.py": (
        "apps/licences/views.py",
        "apps/licences/personal_views.py",
        "apps/licences/declare_views.py",
        "apps/licences/listing.py",
        "apps/licences/filing.py",
        "templates/licences/*",
        # ENC-133: «Afegeix una llicència» de la fitxa del soci obre el formulari del 06.
        "apps/members/views/admin_licences.py",
        "apps/members/licences.py",
        "apps/members/views/admin_member_sections.py",
        "templates/members/_licence_records.html",
    ),
    "test_devolucions_enc002.py": (
        "apps/equipment/rental_charges.py",  # ENC-180 (c)
        "apps/core/listing.py",
        "apps/payments/listings.py",
        "apps/payments/refund_views.py",
        "apps/payments/refunds.py",
        "apps/payments/payment_admin_views.py",
        "templates/payments/refund*.html",
        "templates/payments/payments.html",
    ),
    "test_anulla_pagament_a_ma_enc017.py": (
        "apps/payments/manual_corrections.py",
        "apps/payments/payment_admin_views.py",
        "templates/payments/manual_revert.html",
        "templates/payments/payments.html",
    ),
    "test_reenvia_enllac_enc032.py": (
        "apps/payments/resend.py",
        "apps/payments/resend_views.py",
        "templates/payments/resend.html",
        "templates/payments/payments.html",
    ),
    "test_carrec_desfet_enc103.py": (
        "apps/activities/charges.py",
        "apps/payments/checkout.py",
        "apps/payments/refund_views.py",
        "templates/payments/refund*.html",
        "templates/payments/_status.html",
    ),
    "test_devolucions_descarta_dx340.py": (
        "apps/payments/refund_views.py",
        "templates/payments/refund_decision.html",
        "templates/payments/_motiu_devolucio.html",
    ),
    "test_menu_avisos_dx343.py": (
        "apps/accounts/navigation.py",
        "apps/members/navigation.py",
        "templates/accounts/_admin_nav.html",
        "templates/accounts/admin_home.html",
        "templates/members/_ramillete.html",
        "templates/members/_personal_nav.html",
        "static/css/safata.css",
    ),
    "test_pagaments_llistat.py": (
        "apps/payments/payment_admin_views.py",
        "apps/payments/reviews.py",
        "templates/payments/payments.html",
        "templates/payments/review_close.html",
    ),
    # ENC-131: la fitxa d'un pagament.
    "test_fitxa_pagament_enc131.py": (
        "apps/payments/payment_detail_views.py",
        "templates/payments/receipt.html",
        "templates/payments/_attempt_status.html",
        "templates/payments/payment_detail.html",
        "templates/payments/payments.html",
    ),
    "test_mandats.py": (
        "apps/payments/admin_views.py",
        "templates/payments/mandates.html",
        "templates/payments/mandate_admin_revoke.html",
    ),
    "test_campanya_mandats.py": (
        "apps/payments/admin_views.py",
        "apps/payments/campaigns.py",
        "apps/accounts/invitations.py",
        "templates/accounts/invitation.html",
        "templates/payments/campaign.html",
    ),
    "test_remeses.py": (
        "apps/payments/remittance_views.py",
        "apps/payments/remittances.py",
        "apps/payments/sepa_xml.py",
        "templates/payments/remittance*.html",
        "templates/payments/_remittance_status.html",
    ),
    "test_retornats.py": (
        "apps/core/listing.py",
        "apps/payments/listings.py",
        "apps/payments/return_views.py",
        "apps/payments/returns.py",
        "apps/payments/bank_returns.py",
        "templates/payments/returns.html",
    ),
    "test_mandat_signatura.py": (
        "apps/payments/mandate_views.py",
        "apps/payments/forms.py",
        "templates/payments/mandate.html",
        "templates/payments/mandate_revoke.html",
    ),
    "test_metode_quota.py": (
        "apps/payments/preference_views.py",
        "apps/payments/preferences.py",
        "templates/payments/fee_method.html",
    ),
    "test_targeta_guardada.py": (
        "apps/payments/card_views.py",
        "apps/payments/cards.py",
        "apps/payments/providers/fake.py",
        "templates/payments/saved_card.html",
        "templates/payments/saved_card_remove.html",
        "templates/payments/fake_pay.html",
    ),
    "test_tresoreria.py": (
        "apps/treasury/views.py",
        "apps/treasury/admin_urls.py",
        "apps/treasury/reconciliation.py",
        "apps/treasury/settlements.py",
        "apps/treasury/balances.py",
        "apps/treasury/exports.py",
        "templates/treasury/*.html",
    ),
    "test_tresoreria_exclusions.py": (  # T-M04-14d
        "apps/treasury/views.py",
        "apps/treasury/admin_urls.py",
        "apps/treasury/reconciliation.py",
        "templates/treasury/reconciliation.html",
    ),
    "test_tresoreria_moviments_casats.py": (  # T-M04-12f
        "apps/treasury/views.py",
        "apps/treasury/admin_urls.py",
        "apps/treasury/reconciliation.py",
        "templates/treasury/reconciliation.html",
        "templates/treasury/match_movements.html",
    ),
    "test_tresoreria_entrades.py": (
        "apps/treasury/entry_views.py",
        "apps/treasury/admin_urls.py",
        "apps/treasury/settlements.py",
        "templates/treasury/*.html",
    ),
    "test_ajustos.py": (
        "apps/core/views/business_settings.py",
        "apps/core/texts.py",
        "apps/*/email_texts.py",
        "apps/core/templatetags/textos.py",
        "apps/core/views/legal_texts.py",
        "templates/core/legal_text*.html",
        "apps/members/settings.py",
        "apps/payments/returns.py",
        "apps/members/types.py",
        "apps/members/views/admin_types.py",
        "templates/core/setting*.html",
        "templates/members/membership_type*.html",
        "apps/payments/transfer_reminders.py",
    ),
    "test_dades_bloquejades.py": (
        "apps/core/locked_data.py",
        "apps/core/views/locked_data.py",
        "templates/core/locked_data_*.html",
    ),
    "test_edicio_soci_079.py": (
        "apps/members/member_edit.py",
        "apps/members/birth_date.py",
        "apps/members/views/admin.py",
        "apps/members/views/admin_member_edit.py",
        "apps/accounts/personal_reset.py",
        "templates/members/member_detail.html",
        "templates/members/member_edit.html",
        "templates/members/member_join_date.html",
        "templates/members/member_totp_reset.html",
        "templates/members/_member_edit_links.html",
        "templates/members/_join_date_history.html",
    ),
    "test_fitxa_081.py": (
        "apps/members/birth_date.py",
        "apps/members/views/admin.py",
        "apps/members/views/admin_member_edit.py",
        "apps/accounts/personal_reset.py",
        "templates/members/member_detail.html",
        "templates/members/member_totp_reset.html",
        "templates/members/_member_edit_links.html",
    ),
    "test_extracte_bancari.py": (
        "apps/core/imports/bank_statement.py",
        "apps/core/views/bank_statement.py",
        "templates/core/bank_statement.html",
    ),
    "test_enllacos_convidat.py": (
        "templates/accounts/_crea_compte.html",
        "apps/core/guest_links.py",
        "apps/core/views/guest.py",
        "templates/core/guest*.html",
    ),
    "test_monograma.py": (
        "apps/members/templatetags/monograma.py",
        "apps/members/templatetags/member_notices.py",
        "templates/core/home.html",
        "templates/members/personal_profile.html",
        "static/css/monograma.css",
    ),
    "test_naixement_035.py": (
        "apps/members/birth_date.py",
        "apps/members/views/personal.py",
        "templates/members/_birth_date_notice.html",
        "templates/members/personal_profile.html",
    ),
    "test_inici_cua_de_feina.py": (
        "apps/accounts/work_queue.py",
        "apps/members/fees.py",
        "templates/accounts/_cua_de_feina.html",
        "templates/accounts/admin_home.html",
    ),
    "test_pestanyes_fase_b.py": (
        "apps/accounts/navigation.py",
        "templates/accounts/_pestanyes_entrada.html",
        "templates/accounts/_admin_nav.html",
        "static/css/tokens.css",
    ),
    "test_menu_fase_a.py": (
        "apps/accounts/navigation.py",
        "templates/accounts/_admin_nav.html",
        "templates/accounts/admin_home.html",
        "static/css/comptes.css",
    ),
    "test_navegacio.py": (
        "apps/accounts/navigation.py",
        "static/js/menu-admin.js",
        "templates/accounts/admin_home.html",
    ),
    "test_pagines_error.py": ("templates/404.html", "templates/500.html"),
    "test_logotip.py": ("static/img/marca/*",),  # T-DX-51
    "test_disposicio.py": (  # T-DX-57; l'inici del soci, T-DX-60
        "static/css/disposicio.css",
        "templates/core/home.html",
        "templates/treasury/movements.html",
        "templates/treasury/reconciliation.html",
        "static/css/oleaje.css",
    ),
    "test_perfil_dx239.py": ("templates/members/personal_profile.html",),
    "test_vigencia_admin.py": ("templates/members/_licence_records.html",),
    "test_oleaje.py": (
        "apps/members/templatetags/member_notices.py",
        "templates/core/home.html",
        "static/css/oleaje.css",
    ),
    "test_inici_no_soci_p1123.py": (
        "apps/members/templatetags/member_notices.py",
        "templates/core/home.html",
    ),
    "test_bloc_prosa_dx243.py": ("static/css/blocs-web.css",),
    "test_entrada_admin_dx319.py": (
        "templates/accounts/login.html",
        "templates/accounts/login_totp.html",
        "templates/accounts/session_expired.html",
        "templates/website/_chrome_peu.html",
    ),
    "test_menu_public.py": ("static/css/menu-public.css", "templates/website/_menu_public.html"),
    "test_capcalera_publica_dx244.py": (
        "templates/base.html",
        "apps/members/templatetags/join_nav.py",
        "static/css/comptes.css",
    ),
    "test_mostrari_dx246.py": (
        "apps/previews/views.py",
        "apps/previews/screens/*.py",
        "templates/previews/index.html",
        "templates/_en_construccio.html",
        "templates/previews/blocs_web.html",
        "templates/previews/selector_persones.html",
    ),
    "test_projectes_dx247.py": (
        "apps/previews/screens/projectes.py",
        "templates/previews/projectes.html",
    ),
    "test_previsualitzacions_dx248.py": (
        "static/css/en-construccio.css",
        "templates/previews/avaries_material.html",
        "templates/previews/publicar_activitat.html",
    ),
    "test_formularis_publics_dx251.py": (
        "templates/members/join.html",
        "templates/website/contact.html",
        "templates/website/newsletter.html",
        "templates/website/newsletter_link.html",
    ),
    "test_previews.py": ("apps/previews/*", "templates/previews/*"),
    "test_dialeg_enc169.py": (
        "static/js/dialeg.js",
        "templates/core/_dialeg.html",
        "templates/previews/peces_llistat.html",
        "templates/core/account_roles.html",
        "static/css/ramillete.css",
    ),
    # ENC-126: «Afegeix-ne un de nou» als desplegables de catàleg.
    "test_calendari_del_club_enc170.py": (
        "apps/core/club_calendar.py",
        "apps/core/views/club_calendar.py",
        "templates/core/club_calendar.html",
    ),
    "test_sessions_repetides_enc170.py": (
        "apps/activities/series.py",
        "apps/activities/views/admin_series.py",
        "templates/activities/session_series.html",
        "templates/activities/_session_fields.html",
        "apps/activities/forms.py",
    ),
    "test_camp_de_data_enc170.py": (
        "apps/core/dates.py",
        "apps/core/views/dates.py",
        "templates/core/_camp_data.html",
        "templates/core/calendari_mes.html",
        "static/js/camp-data.js",
        "static/js/dialeg.js",
        "apps/activities/programmed.py",
        "apps/activities/forms.py",
    ),
    "test_afegeix_de_nou_enc126.py": (
        "apps/core/quick_add.py",
        "static/js/afegeix-de-nou.js",
        "static/js/dialeg.js",
        "templates/core/_afegeix_de_nou.html",
        "templates/core/afegeix_de_nou.html",
        "apps/activities/views/admin_catalogue.py",
        "apps/activities/views/admin_places.py",
        "apps/equipment/views_kinds.py",
        "apps/equipment/views_centres.py",
    ),
    "test_cerca_global_enc153.py": (
        "apps/previews/screens/cerca_global.py",
        "templates/previews/cerca_global.html",
        "templates/core/_cerca_*.html",
        "static/js/cerca-global.js",
        "static/css/cerca-global.css",
    ),
    "test_cerca_global_vista_enc153.py": (
        "apps/core/page_titles.py",
        "apps/core/views/search.py",
        "apps/*/search.py",
        "apps/accounts/navigation.py",
        "templates/core/_cerca_*.html",
        "static/js/cerca-global.js",
    ),
    "test_inici_enc154.py": (
        "apps/previews/screens/inici_admin.py",
        "templates/previews/inici_admin.html",
        "templates/core/_inici_*.html",
        "templates/core/_fes_drecera.html",
        "templates/core/_dreceres.html",
        "templates/core/_icona_viva.html",
        "static/js/dreceres.js",
        "static/js/cerca-global.js",
        "static/css/inici.css",
        "templates/accounts/admin_home.html",
        "templates/accounts/_admin_nav.html",
        "apps/accounts/shortcuts.py",
        "apps/accounts/shortcut_views.py",
        "apps/accounts/internal_address.py",
    ),
    "test_peces_llistat.py": (
        "apps/previews/screens/peces_llistat.py",
        "templates/previews/peces_llistat.html",
        "templates/core/_camp_import.html",
        "static/js/import.js",
        "templates/core/_mode_consulta.html",
    ),
    "test_wireframes_editor_web.py": ("design/wireframes/editor-web.html",),
    "test_wireframes_butlleti_baixa.py": ("design/wireframes/butlleti-baixa.html",),
    "test_vigencia.py": (
        "apps/members/templatetags/vigencia.py",
        "templates/members/_vigencia.html",
        "static/css/vigencia.css",
    ),
    # ENC-174: la memòria de la barra del soci (Retorno).
    "test_retorn_enc174.py": (
        "static/js/ramillete.js",
        "static/css/ramillete.css",
        "templates/members/_ramillete.html",
    ),
    "test_ramillete.py": (
        "static/js/ramillete.js",
        "static/css/ramillete.css",
        "templates/members/_ramillete.html",
    ),
    "test_navegacio_soci.py": (  # T-DX-59
        "static/js/ramillete.js",
        "static/css/ramillete.css",
        "templates/members/_ramillete.html",
        "apps/members/templatetags/member_nav.py",
    ),
    "test_guardades_dx252.py": (
        "templates/previews/guardades.html",
        "templates/previews/_marcador_targeta.html",
        "static/css/marcador.css",
    ),
    "test_signatures_enc168.py": (
        "templates/core/signatures.html",
        "static/css/antefirma.css",
        "static/js/antefirma.js",
    ),
    "test_social_dx254.py": ("templates/previews/social.html",),
    "test_xats_dx255.py": (
        "templates/previews/xats.html",
        "static/css/teletipo.css",
        "apps/previews/screens/xats.py",
    ),
    # ENC-165 (b): canviar qui dona les sessions
    "test_reassignar_enc165.py": (
        "templates/activities/session_reassign.html",
        "templates/core/calendari/_reassigna.html",
        "apps/activities/reassign.py",
        "apps/activities/views/reassign.py",
        "static/css/reasigna.css",
    ),
    "test_fotos_dx257.py": (
        "templates/previews/fotos.html",
        "static/css/fototeca.css",
    ),
    "test_calendari_dia_dx258.py": (
        "templates/previews/calendari_dia.html",
        "static/css/asueto.css",
        "apps/previews/screens/calendari_dia.py",
    ),
    "test_factures_dx259.py": (
        "templates/previews/factures.html",
        "static/css/emisor.css",
        "apps/previews/screens/factures.py",
    ),
    "test_finances_ambit_dx300.py": (
        "templates/previews/finances_ambit.html",
        "static/css/gastos.css",
    ),
    "test_finances_ambit_enc166.py": (
        "templates/margins/scopes.html",
        "apps/margins/scopes.py",
        "apps/margins/scope_views.py",
        "static/css/gastos.css",
    ),
    "test_quant_triga_enc173.py": (
        "templates/dashboard/_tramits.html",
        "apps/dashboard/procedures.py",
        "apps/*/durations.py",
        "static/css/grafic.css",
    ),
    "test_pendents_antiguitat_enc166.py": (
        "templates/treasury/aging.html",
        "apps/treasury/aging.py",
        "apps/treasury/aging_views.py",
        "static/css/cartola.css",
    ),
    "test_pendents_antiguitat_dx301.py": (
        "templates/previews/pendents_antiguitat.html",
        "static/css/cartola.css",
        "apps/previews/screens/pendents_antiguitat.py",
    ),
    "test_safata_avisos_dx302.py": (
        "templates/previews/avisos_junta.html",
        "apps/previews/screens/avisos_junta.py",
        "static/css/baliza.css",
        "static/css/apoderado.css",
    ),
    "test_safata_avisos_dx336.py": (
        "templates/previews/safata_avisos.html",
        "templates/previews/safata_avisos_admin.html",
        "templates/previews/_safata_estats.html",
        "templates/previews/avisos_junta.html",
        "apps/previews/screens/safata_avisos.py",
        "apps/previews/screens/safata_avisos_admin.py",
        "apps/previews/screens/avisos_junta.py",
        "static/css/safata.css",
    ),
    # ENC-004: la safata d'avisos de debò (soci i administració) i la targeta de l'Inici.
    "test_safata_avisos_enc004.py": (
        "templates/core/avisos.html",
        "templates/core/_safata_inici.html",
        "apps/core/notices.py",
        "apps/core/views/notices.py",
        "apps/core/templatetags/avisos.py",
    ),
    "test_index_en_construccio_dx303.py": (
        "templates/previews/index.html",
        "apps/previews/views.py",
    ),
    "test_calendari_dx304.py": (
        "templates/previews/calendari.html",
        "static/css/horario.css",
        "apps/previews/screens/calendari.py",
    ),
    "test_solapas.py": (
        "static/js/solapas.js",
        "static/css/solapas.css",
        "templates/core/_solapes.html",
        "templates/base.html",
    ),
    "test_errata.py": (
        "templates/_errata.html",
        "static/css/errata.css",
        "static/js/errata.js",
        "templates/members/_join_form.html",
    ),
    "test_pas_a_simpatitzant_073.py": (
        "apps/members/member_requests.py",
        "apps/members/views/personal_requests.py",
        "apps/members/views/admin_requests.py",
        "templates/members/personal_change_type.html",
        "templates/members/personal_downgrade.html",
        "templates/members/request_detail.html",
        "templates/members/requests_list.html",
        "templates/members/_requests_table.html",
    ),
    "test_canvi_tipus_suplement_dx221.py": (
        "apps/members/member_requests.py",
        "apps/members/views/personal_requests.py",
        "templates/members/personal_change_type.html",
    ),
    "test_politiques_079.py": (
        "apps/members/policies.py",
        "apps/members/views/personal_policies.py",
        "templates/members/accept_policies.html",
        "templates/members/cluber_preview.html",
        "static/js/textos-legals.js",
    ),
    "test_textos_legals_junta.py": (
        "apps/core/legal_texts/*",
        "apps/core/consents.py",
        "templates/members/_join_variable.html",
    ),
    "test_quotes_079.py": (
        "apps/members/fees.py",
        "apps/payments/returns.py",
        "apps/members/fee_rules.py",
        "apps/members/validity.py",
        "apps/members/roster.py",
        "templates/members/fees.html",
        "templates/members/_fee_state.html",
        "templates/members/_charge_status.html",
        "templates/members/personal_fees.html",
        "templates/members/personal_fee_detail.html",
    ),
    "test_rgpd_notes_22c.py": (
        "apps/core/privacy.py",
        "apps/core/views/gdpr.py",
        "apps/members/privacy.py",
        "templates/core/gdpr_notes_export.html",
        "templates/members/_member_edit_links.html",
    ),
    "test_rgpd_menor_22c.py": (
        "apps/core/erasure.py",
        "apps/core/views/gdpr.py",
        "templates/core/gdpr_in_person.html",
        "templates/core/gdpr_request_detail.html",
        "templates/members/_member_edit_links.html",
    ),
    "test_recuperacio_39b.py": (
        "apps/accounts/email_links.py",
        "apps/accounts/views.py",
        "templates/accounts/password_reset_request.html",
    ),
    "test_terminis_049.py": (
        "apps/members/instalments.py",
        "apps/members/views/personal.py",
        "apps/members/views/admin.py",
        "apps/members/urls.py",
        "apps/members/permissions.py",
        "templates/members/personal_fee_detail.html",
        "templates/members/fees.html",
        "apps/members/views/admin_member_edit.py",
        "templates/members/member_fee_instalments.html",
        "templates/members/member_fee_choose_instalments.html",
    ),
    "test_recorreguts_048.py": ("design/*",),
    "test_revisio_pantalles_045.py": (
        "templates/members/join_requests.html",
        "templates/members/member_join_date.html",
        "templates/members/personal_leave.html",
        "templates/members/personal_change_type.html",
        "templates/members/leave_create.html",
        "templates/accounts/admin_home.html",
    ),
    "test_rgpd.py": (
        "apps/core/erasure.py",
        "apps/core/privacy.py",
        "apps/core/views/gdpr.py",
        "apps/members/privacy.py",
        "apps/licences/privacy.py",
        "apps/accounts/privacy.py",
        "templates/core/gdpr_*.html",
        "templates/members/personal_erase.html",
        "templates/members/personal_profile.html",
        "apps/accounts/work_queue.py",
    ),
    "test_sessio_caducada_081.py": ("templates/accounts/session_expired.html",),
    "test_exempcio_040.py": (
        "apps/members/fees.py",
        "apps/members/validity.py",
        "apps/members/views/admin.py",
        "apps/members/views/admin_member_edit.py",
        "apps/core/charges.py",
        "templates/members/member_detail.html",
        "templates/members/member_fee_resolve.html",
        "templates/members/_charge_status.html",
    ),
    # El flux sencer «fer-se soci» (llesca 1) encadena tots els trams: es lliga als fitxers que
    # decideixen si el soci està al corrent i si el carnet val, que ja demanen la verificació
    # completa. Així el hook de fi de torn no s'allarga.
    "test_flux_fer_se_soci.py": (
        "apps/members/validity.py",
        "apps/members/cards.py",
        # P-12: el tram 4, el pagament a mà, només el cobreix aquest flux.
        "apps/treasury/entry_views.py",
        "templates/treasury/manual_payment.html",
    ),
    "test_flux_primer_euro.py": (
        "apps/payments/processing.py",
        "apps/payments/webhooks.py",
        "apps/treasury/services.py",
    ),
    "test_rebut.py": (
        "apps/payments/receipts.py",
        "templates/payments/receipt.html",
    ),
    "test_pagament_targeta.py": (
        "apps/payments/views.py",
        "apps/payments/checkout.py",
        "apps/payments/providers/fake.py",
        "templates/payments/*",
        "templates/members/personal_fee_detail.html",
    ),
    "test_pagament_bizum.py": (
        "apps/payments/views.py",
        "apps/payments/checkout.py",
        "apps/payments/providers/fake.py",
        "templates/payments/*",
    ),
    "test_pagament_transferencia.py": (
        "apps/payments/views.py",
        "apps/payments/checkout.py",
        "apps/payments/transfers.py",
        "apps/treasury/reconciliation.py",
        "templates/payments/*",
        "static/js/copia.js",
    ),
    "test_pagament_convidat.py": (
        "templates/accounts/_crea_compte.html",
        "apps/payments/views.py",
        "apps/payments/checkout.py",
        "apps/payments/attempts.py",
        "templates/payments/*",
        "templates/core/guest.html",
    ),
    # Accessibilitat del flux de mandat (T-M05a-18) a tres amplades: triga més que el pressupost.
    "test_accessibilitat_mandat.py": (
        "templates/payments/fee_method.html",
        "templates/payments/mandate*.html",
        "templates/payments/campaign.html",
    ),
    # Transferència de principi a fi per les pantalles (T-M05b-18).
    "test_principi_a_fi_transferencia.py": (
        "templates/core/bank_statement.html",
        "templates/treasury/reconciliation.html",
        "apps/treasury/reconciliation.py",
        "apps/core/imports/bank_statement.py",
    ),
    # L'auditoria d'accessibilitat recorre 31 pantalles: qualsevol plantilla la necessita. Triga
    # més que el pressupost del hook, de manera que un canvi de plantilla sempre deixa la
    # verificació completa per al CI.
    "test_accessibilitat_028.py": ("templates/*.html",),
    # Auditoria d'accessibilitat (B8) de la tresoreria i del 05b, a dues amplades: com la 028,
    # triga més que el pressupost del hook.
    "test_accessibilitat_tresoreria.py": (
        "templates/treasury/*.html",
        "templates/core/bank_statement.html",
    ),
    "test_accessibilitat_05b.py": (
        "templates/payments/payments.html",
        "templates/payments/remittance*.html",
        "templates/payments/returns.html",
        "templates/payments/charge.html",
        "templates/payments/_status.html",
        "templates/payments/_tramite.html",
        "templates/payments/receipt.html",
        "templates/members/personal_fees.html",
        "templates/members/personal_fee_detail.html",
        "templates/core/setting*.html",
    ),
    # T-RP-02b: «Sense responsable» (RN-RP-12, CA-RP-11).
    "test_sense_responsable.py": (
        "apps/core/orphans.py",
        "apps/activities/orphans.py",
        "templates/core/orphans.html",
    ),
    # T-M09A-17: el responsable d'una sol·licitud d'ajut (P-800).
    "test_responsable_ajut.py": (
        "apps/grants/views.py",
        "apps/grants/services.py",
        "templates/grants/responsible.html",
        "templates/grants/_missatges.html",
    ),
    # CF3d: l'opció buida dels desplegables («Tria…», «Cap»; mai «---------»).
    "test_opcio_buida_cf3d.py": (
        "templates/django/forms/*",
        "config/settings/base.py",
        "apps/treasury/entry_views.py",
    ),
    # P0-6a i P0-6b (T-DX-220): la safata «Per revisar» i el tancament d'un pagament a revisar.
    "test_safata_per_revisar.py": (
        "apps/accounts/work_queue.py",
        "templates/accounts/_cua_de_feina.html",
        "templates/accounts/admin_home.html",
        "apps/payments/return_views.py",
        "apps/payments/payment_admin_views.py",
        "templates/payments/review_close.html",
    ),
    # T-DX-266b (P-1006 B): targeta o Bizum en lligar una notificació sense intent.
    "test_notificacio_lligada_dx266b.py": (
        "apps/payments/reviews.py",
        "apps/payments/payment_admin_views.py",
        "templates/payments/event_review.html",
    ),
    # ENC-070a (P-378, P-1087): tancar una notificació amb una nota, i l'avís a qui porta la fila.
    "test_a_revisar_i_avisos_enc070a.py": (
        "apps/payments/reviews.py",
        "apps/payments/payment_admin_views.py",
        "apps/payments/manual_corrections.py",
        "apps/core/notices.py",
        "templates/payments/event_review.html",
        "templates/payments/payments.html",
    ),
    "test_revisio_tancada_enc112.py": (
        "apps/payments/reviews.py",
        "templates/core/home.html",
        "templates/payments/review_close.html",
    ),
    # ENC-115 (MAN-65): cap pantalla no ofereix pagar un càrrec amb un pagament «a revisar».
    "test_paga_ara_a_revisar_enc115.py": (
        "apps/payments/checkout.py",
        "apps/members/views/personal.py",
        "apps/activities/views/my_activities.py",
        "apps/licences/personal_views.py",
        "templates/activities/member_enrol.html",
        "templates/activities/my_activities.html",
        "templates/core/guest.html",
        "templates/licences/mine.html",
        "templates/members/_ramillete.html",
        "templates/members/personal_change_type.html",
        "templates/members/personal_fee_detail.html",
        "templates/members/personal_fees.html",
        "templates/payments/_status.html",
    ),
    # ENC-118 (MAN-64, P-1266, P-1267): un altre import cobrat, i un pagament a mà amb una
    # transferència anunciada.
    "test_revisions_enc118.py": (
        "apps/payments/attempts.py",
        "apps/payments/checkout.py",
        "apps/payments/email_texts.py",
        "apps/payments/reviews.py",
        "apps/payments/payment_admin_views.py",
        "apps/treasury/entry_views.py",
        "templates/payments/_status.html",
        "templates/payments/review_close.html",
        "templates/treasury/manual_payment.html",
    ),
    # ENC-071 (P-302): els dies i el text de l'avís previ del cobrament amb la targeta guardada.
    "test_avis_previ_targeta_enc071.py": (
        "apps/payments/checkout.py",
        "apps/payments/email_texts.py",
        "apps/payments/migrations/0038_saved_card_prenotice.py",
        "apps/core/migrations/0125_saved_card_notice_permission.py",
    ),
    # ENC-070b (P-310, P-229): reenviar l'alternativa des de la fitxa, i la devolució al rebut.
    "test_alternativa_i_devolucio_enc070b.py": (
        "apps/payments/resend.py",
        "apps/payments/resend_views.py",
        "apps/payments/refunds.py",
        "templates/members/member_detail.html",
        "templates/payments/receipt.html",
    ),
    # P1-2b (T-DX-220): codis interns fora del dashboard, els pagaments, les remeses i el registre.
    "test_codis_fora_p12b.py": (
        "apps/dashboard/indicators.py",
        "apps/core/views/audit.py",
        "templates/core/audit_log.html",
        "templates/payments/payments.html",
        "apps/payments/remittance_views.py",
        "apps/payments/providers/__init__.py",
    ),
    # ENC-129: cada xifra del dashboard obre el seu llistat, ja filtrat, amb el mateix nombre.
    "test_xifres_al_llistat_enc129.py": (
        "apps/dashboard/details.py",
        "apps/dashboard/indicators.py",
        "templates/dashboard/dashboard.html",
        "apps/activities/stats.py",
        "templates/activities/activity_list.html",
        "templates/grants/calendar.html",
        "templates/expenses/without_invoice.html",
    ),
    # P2 dashboard (T-DX-220): una adreça, títols sense enllaç, inscripcions per mes, saldos.
    "test_dashboard_p2.py": (
        "apps/dashboard/views.py",
        "apps/dashboard/panels.py",
        "templates/dashboard/dashboard.html",
    ),
    # P2 carril B (T-DX-220): conciliació i moviments sense codis, projectes amb insígnia.
    "test_p2_carril_b.py": (
        "templates/treasury/reconciliation.html",
        "templates/treasury/movements.html",
        "apps/treasury/views.py",
        "templates/activities/project_detail.html",
    ),
    # P1-2a (T-DX-220): ajustos sense codis i els 11 ajustos sense nom (P-992 A).
    "test_ajustos_sense_codis_992.py": (
        "apps/core/views/business_settings.py",
        "apps/core/business_settings.py",
        "apps/core/permission_catalog.py",
        "templates/core/setting_detail.html",
        "templates/core/settings_section.html",
    ),
    # P0-5 (T-DX-220): pagament amb targeta que no es confirma (P-982 A), interruptor apagat.
    "test_pagament_targeta_no_confirmada.py": (
        "apps/payments/checkout.py",
        "apps/payments/tasks.py",
        "templates/payments/_status.html",
        "templates/payments/_tramite.html",
    ),
    # T-M09A-20: accions de la sol·licitud presentada (requeriments, ingrés)
    "test_accions_sollicitud_ajut.py": (
        "apps/grants/views.py",
        "apps/grants/forms.py",
        "apps/grants/requirements.py",
        "apps/grants/income.py",
        "templates/grants/*",
    ),
    # T-M09A-20b: resolució d'una sol·licitud d'ajut (concedida amb el fitxer xifrat)
    "test_resolucio_ajut.py": (
        "apps/grants/views.py",
        "apps/grants/forms.py",
        "apps/grants/services.py",
        "apps/core/files.py",
        "templates/grants/*",
    ),
}

SECONDS = {
    SMOKE: 35,
    "test_peces_llistat.py": 20,
    "test_llistats_enc120.py": 40,
    "test_llistats_enc121.py": 40,
    "test_barra_filtres_enc120.py": 20,
    "test_llistats_enc121c.py": 40,
    "test_fitxa_seccions_enc123.py": 20,
    "test_fitxa_activitats_pagaments_enc123.py": 40,
    "test_fitxa_carrega_mes_enc123.py": 40,
    "test_dialeg_enc169.py": 20,
    "test_accessibilitat_028.py": 120,
    "test_accessibilitat_mandat.py": 120,
    "test_accessibilitat_tresoreria.py": 100,
    "test_accessibilitat_05b.py": 170,
    "test_pwa_079.py": 45,
    "test_carnet_3d.py": 40,
    "test_recorreguts_048.py": 20,
    "test_logotip.py": 130,  # tres motors (T-DX-54)
    "test_navegacio_soci.py": 50,  # cinc amplades en clar i en fosc (T-DX-59)
}
DEFAULT_SECONDS = 25


def _matches(path: str, patterns) -> bool:
    return any(fnmatch(path, pattern) for pattern in patterns)


def plan(changed, durations=None, budget=70.0):
    """Què passa el hook. Torna (proves, si la completa queda per al CI, motius).

    - Un fitxer e2e canviat es passa ell mateix.
    - Compartit o desconegut: només el conjunt mínim, i la completa queda per al CI.
    - Del mapa: les seves proves i el conjunt mínim, si el temps estimat no passa de `budget`;
      si en passa, només el conjunt mínim, i la completa queda per al CI.
    """
    durations = {**SECONDS, **(durations or {})}
    selected, reasons = {SMOKE}, []
    full = False
    for path in changed:
        if path.startswith(f"{E2E_DIR}/test_") and path.endswith(".py"):
            selected.add(path.rsplit("/", 1)[1])
            continue
        if _matches(path, SHARED):
            full = True
            reasons.append(f"compartit: {path}")
            continue
        tests = [test for test, patterns in MAP.items() if _matches(path, patterns)]
        if not tests:
            full = True
            reasons.append(f"sense prova e2e al mapa: {path}")
            continue
        selected.update(tests)
    estimate = sum(durations.get(test, DEFAULT_SECONDS) for test in selected)
    if estimate > budget:
        full = True
        reasons.append(f"selecció massa llarga: uns {estimate:.0f} s")
        selected = {SMOKE}
    return sorted(selected), full, reasons
