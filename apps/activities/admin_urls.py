"""Rutes del 02 a l'àrea d'administració: s'inclouen a `apps.accounts.admin_urls`, dins de l'espai
de noms `administration` (sessió d'administració i TOTP). Cada vista comprova el seu permís."""

from django.urls import path

from .views import admin_activities as activities
from .views import admin_catalogue as entries
from .views import admin_certification_import as certification_import
from .views import admin_certifications as certifications
from .views import admin_filings as filings
from .views import admin_places as places
from .views import admin_series as series
from .views import (
    assessment,
    attendance,
    availability,
    calendar,
    card_photos,
    custom_fields,
    desk_enrolment,
    environment,
    leave_requests,
    message,
    moving,
    outcomes,
    participant_manage,
    reassign,
    reinforcement,
    reports,
    requirement_acceptance,
    roster,
)

urlpatterns = [
    path("activitats/", activities.activities_view, name="activities"),
    path("activitats/cursos/", activities.courses_view, name="courses"),  # ENC-143
    # ENC-171 (a): quan pot cada instructor (el mateix, o AC7)
    path("activitats/disponibilitat/", availability.index_view, name="instructor_availability"),
    path(
        "activitats/disponibilitat/<int:pk>/",
        availability.person_view,
        name="instructor_availability_person",
    ),
    path(
        "activitats/disponibilitat/esborra/<int:pk>/",
        availability.remove_view,
        name="instructor_availability_remove",
    ),
    path("activitats/quadrant/", roster.roster_view, name="instructor_roster"),  # ENC-171 (b)
    # ENC-165: el calendari (AC7, tot; amb AC9, les sessions on fa classe)
    path("activitats/calendari/", calendar.week_view, name="activity_calendar"),
    path("activitats/calendari/mes/", calendar.month_view, name="activity_calendar_month"),
    path("activitats/calendari/moure/<int:pk>/", moving.move_view, name="activity_move"),
    path("activitats/calendari/dia/", calendar.day_view, name="activity_calendar_day"),
    path(
        "activitats/calendari/reassigna/<int:pk>/", reassign.reassign_view, name="session_reassign"
    ),
    path("activitats/curs/nou/", activities.activity_course_add_view, name="activity_course_add"),
    path(
        "activitats/sortida/nova/", activities.activity_outing_add_view, name="activity_outing_add"
    ),
    path("activitats/<int:pk>/", activities.activity_detail_view, name="activity_detail"),
    path(
        "activitats/<int:pk>/inscripcio-presencial/persona/",
        activities.desk_person_search_view,
        name="activity_desk_person_search",
    ),
    # ENC-144: la inscripció presencial, per passos (AC5 sobre l'activitat)
    path(
        "activitats/<int:pk>/inscripcio-presencial/",
        desk_enrolment.desk_enrolment_view,
        name="activity_desk_enrolment",
    ),
    path(
        "activitats/<int:pk>/inscripcio-presencial/<slug:step>/",
        desk_enrolment.desk_enrolment_view,
        name="activity_desk_enrolment",
    ),
    path("activitats/<int:pk>/edita/", activities.activity_edit_view, name="activity_edit"),
    path(
        "activitats/<int:pk>/sessions/serie/", series.session_series_view, name="session_series"
    ),  # ENC-170
    path("activitats/llocs/", places.places_view, name="places"),
    path("activitats/llocs/nou/", places.place_add_view, name="place_add"),
    path("activitats/llocs/afegeix/", places.place_quick_add_view, name="place_quick_add"),
    path("activitats/llocs/<int:pk>/", places.place_detail_view, name="place_detail"),
    # ENC-164: amb el mateix nom, perquè el menú marqui el catàleg; `catalogue_view`, l'última
    path(
        "activitats/cataleg/dades-propies/",
        custom_fields.custom_fields_view,
        {"vista": "dades"},
        name="catalogue",
    ),
    path("activitats/cataleg/", entries.catalogue_view, name="catalogue"),
    path("activitats/cataleg/nova/", entries.entry_add_view, name="catalogue_entry_add"),
    path("activitats/cataleg/<int:pk>/", entries.entry_detail_view, name="catalogue_entry"),
    # ENC-126: «Afegeix-ne un de nou» als desplegables (AC6)
    path(
        "activitats/cataleg/afegeix/tipus/", entries.OUTING_TYPE.view, name="outing_type_quick_add"
    ),
    path("activitats/cataleg/afegeix/subtipus/", entries.SUBTYPE.view, name="subtype_quick_add"),
    path("activitats/cataleg/afegeix/projecte/", entries.PROJECT.view, name="project_quick_add"),
    path("activitats/cataleg/afegeix/nivell/", entries.LEVEL.view, name="level_quick_add"),
    # ENC-076 (P-1136 C; AC31): les baixes que els socis demanen fora de termini.
    # Dues pestanyes amb el mateix nom de ruta, com «Altes pendents» (`apps/members/admin_urls.py`).
    path(
        "activitats/baixes/historial/",
        leave_requests.leave_history_view,
        {"vista": "historial"},
        name="leave_requests",
    ),
    path("activitats/baixes/", leave_requests.leave_requests_view, name="leave_requests"),
    # T-M02-44b: homologacions a la federació (AC25 i AC26).
    path("homologacions/", filings.filings_view, name="filings"),
    path("homologacions/csv/", filings.filings_csv_view, name="filings_csv"),
    path("homologacions/demana/", filings.filing_request_view, name="filing_request"),
    # T-M02-52b (AC29): les titulacions d'una persona, des de la fitxa del soci.
    path(
        "titulacions/persona/<int:person_id>/",
        certifications.person_certifications_view,
        name="person_certifications",
    ),
    # T-M02-31 (AC29 amb «Sí»): importació de titulacions des de Cluber.
    path(
        "titulacions/importacio-cluber/",
        certification_import.certification_import_view,
        name="certification_import",
    ),
    path(
        "titulacions/importacio-cluber/<int:pk>/desfes/",
        certification_import.certification_import_undo_view,
        name="certification_import_undo",
    ),
    # T-M02-45b: «Titulacions i llicències per tramitar» (primera estrella; AC26).
    path("homologacions/curs/", filings.course_filings_view, name="course_filings"),
    path("homologacions/<int:pk>/", filings.filing_detail_view, name="filing_detail"),
    path("homologacions/<int:pk>/tramitada/", filings.filing_filed_view, name="filing_filed"),
    path("homologacions/<int:pk>/feta/", filings.filing_done_view, name="filing_done"),
    path("homologacions/<int:pk>/rebutja/", filings.filing_reject_view, name="filing_reject"),
    # T-M02-42b: la foto del carnet en nom de la persona (AC25; només amb VC-56 encès).
    path(
        "homologacions/titulacions/<int:pk>/foto/",
        card_photos.admin_photo_view,
        name="certification_photo",
    ),
    # T-M02-16b: passar llista des del mòbil i incidències (AC9 per objecte)
    path("activitats/llista/", attendance.sessions_view, name="attendance_sessions"),
    path("activitats/<int:pk>/llista/", attendance.roll_view, name="attendance_roll"),
    path(
        "activitats/<int:pk>/llista/<int:session_pk>/",
        attendance.roll_view,
        name="attendance_roll_session",
    ),
    # T-M02-17b: full d'avaluació d'una pràctica (AC10a, només qui hi fa classe)
    path(
        "activitats/<int:pk>/avaluacio/<int:session_pk>/",
        assessment.sheet_view,
        name="assessment_sheet",
    ),
    # T-M02-19b: resultats del curs (AC12) i certificat (AC13)
    path("activitats/<int:pk>/resultats/", outcomes.outcomes_view, name="course_outcomes"),
    path(
        "activitats/<int:pk>/certificat/<int:enrolment_pk>/",
        outcomes.certificate_view,
        name="course_certificate",
    ),
    # T-M02-24b: informes operatius (AC20; els participants, AC8; l'instructor, només les seves)
    path("activitats/informes/", reports.occupancy_view, name="activity_reports"),
    path(
        "activitats/<int:pk>/participants/",
        reports.participants_view,
        name="activity_participants",
    ),
    path("activitats/<int:pk>/horari/", reports.schedule_view, name="activity_schedule"),
    # R18-03 (P-1114): la fitxa resumida d'un participant, en un diàleg de la llista (AC8 + P4)
    path(
        "activitats/<int:pk>/participants/<int:enrolment_pk>/fitxa/",
        reports.participant_card_view,
        name="activity_participant_card",
    ),
    # R18-08 (P-1104; RN-M02-65; AC30): acceptar, amb motiu, els requisits que falten a una fila
    path(
        "activitats/<int:pk>/participants/<int:enrolment_pk>/accepta-requisits/",
        requirement_acceptance.accept_view,
        name="activity_accept_requirements",
    ),
    # ENC-005 (a) i (c): llista d'espera, plaça oferta d'un convidat i cancel·lar en nom seu
    path(
        "activitats/<int:pk>/participants/<int:enrolment_pk>/gestiona/",
        participant_manage.manage_view,
        name="activity_participant_manage",
    ),
    # T-M02-20b: resultats ambientals d'una sortida i fitxa de projecte (AC14)
    path(
        "activitats/<int:pk>/medi-ambient/",
        environment.results_view,
        name="activity_environment",
    ),
    # T-M02-20 (P-41): fotos d'una sortida de medi ambient, darrere de l'interruptor
    path(
        "activitats/<int:pk>/medi-ambient/fotos/",
        environment.photo_upload_view,
        name="activity_environment_photo",
    ),
    # ENC-146 (RN-M02-68): el fil de comentaris amb fitxers. Publicar porta el nom de la pestanya:
    # si un fitxer no val, la torna a ensenyar, i el menú l'ha de continuar marcant
    path(
        "activitats/<int:pk>/medi-ambient/comentaris/<uuid:submission>/",
        environment.comment_publish_view,
        name="activity_environment",
    ),
    path(
        "activitats/<int:pk>/medi-ambient/comentaris/<int:comment_id>/retira/",
        environment.comment_withdraw_view,
        name="activity_environment",
    ),
    path(  # ENC-078 (P-1133 C)
        "activitats/<int:pk>/medi-ambient/adjunts/<int:document_id>/retira/",
        environment.attachment_withdraw_view,
        name="activity_environment",
    ),
    # T-M02-61 (P-880 B): el selector de l'autor de la foto
    path(
        "activitats/<int:pk>/medi-ambient/fotos/autor/",
        environment.author_search_view,
        name="activity_environment_photo_author_search",
    ),
    path(
        "activitats/<int:pk>/medi-ambient/fotos/<int:photo_id>/retira/",
        environment.photo_retire_view,
        name="activity_environment_photo_retire",
    ),
    path(  # ENC-024 (P-1050 B): les persones que surten a una foto amb menors
        "activitats/<int:pk>/medi-ambient/fotos/<int:photo_id>/persones/",
        environment.photo_people_view,
        name="activity_environment_photo_people",
    ),
    path(  # T-M02-58 (P-845): l'autor ha autoritzat el text nou
        "activitats/<int:pk>/medi-ambient/fotos/<int:photo_id>/permis-web/",
        environment.photo_reauthorise_view,
        name="activity_environment_photo_reauthorise",
    ),
    path(
        "activitats/projectes/<int:pk>/",
        environment.project_view,
        name="environmental_project",
    ),
    # ENC-147: les pestanyes de «Medi ambient», amb el mateix nom de ruta, com les de les baixes; la
    # de resultats, l'última, perquè és la que surt sense `vista`
    path(
        "medi-ambient/projectes/",
        environment.projects_view,
        {"vista": "projectes"},
        name="environment_overview",
    ),
    path(
        "medi-ambient/documents/",
        environment.documents_view,
        {"vista": "documents"},
        name="environment_overview",
    ),
    # T-M02-64 (P-545): els resultats ambientals de totes les sortides, per consultar (AC14)
    path("medi-ambient/", environment.overview_view, name="environment_overview"),
    # P-545 (RN-M02-60): el responsable del departament hi puja els documents de recerca (AC14)
    path(
        "medi-ambient/documents/nou/",
        environment.research_document_upload_view,
        name="research_document_upload",
    ),
    path(
        "medi-ambient/documents/<int:document_id>/projecte/",
        environment.research_document_project_view,
        name="research_document_project",
    ),  # ENC-181 (P-1373)
    # T-M02-18b: classes de reforç (proposta AC10b, decisió AC11)
    path("activitats/reforc/", reinforcement.courses_view, name="reinforcements"),  # ENC-143
    path("activitats/<int:pk>/reforc/", reinforcement.list_view, name="reinforcement_list"),
    path(
        "activitats/<int:pk>/reforc/proposa/<int:enrolment_pk>/",
        reinforcement.propose_view,
        name="reinforcement_propose",
    ),
    # T-M02-21c: missatge de l'organitzador als inscrits (AC15)
    path("activitats/<int:pk>/missatge/", message.message_view, name="activity_message"),
]
