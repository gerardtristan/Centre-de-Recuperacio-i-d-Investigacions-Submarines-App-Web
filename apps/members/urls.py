"""Rutes públiques i de l'àrea de socis del M01. Les d'administració són a `admin_urls.py`."""

from django.urls import path

from .views import (
    personal,
    personal_card,
    personal_policies,
    personal_requests,
    public,
    public_card,
)

app_name = "members"

urlpatterns = [
    path("fer-se-soci/", public.join_view, name="join"),
    # Àrea del soci (compte personal, T-M01-16). Sessió obligatòria per defecte (RN-40).
    path("socis/perfil/", personal.profile_view, name="profile"),
    # T-M01-25 (079, A-27): els importats de Cluber accepten les polítiques a la primera entrada.
    path("socis/politiques/", personal_policies.accept_policies_view, name="accept_policies"),
    # T-M01-36: el soci declara la caducitat desconeguda d'una llicència seva (RN-M01-77).
    path(
        "socis/perfil/llicencia/<int:record_id>/",
        personal.declare_expiry_view,
        name="declare_expiry",
    ),
    # T-M01-16 (074): consentiments opcionals (Q-031) i canvi del correu d'entrada (RN-M01-79).
    path("socis/perfil/consentiment/", personal.consent_view, name="consent"),
    path("socis/perfil/correu/", personal.change_email_view, name="change_email"),
    # T-M01-35 (RN-M01-55): el soci completa la data de naixement que falta.
    path("socis/perfil/naixement/", personal.birth_date_view, name="birth_date"),
    # T-M01-22, peça mínima (074): sol·licitud d'esborrat (RN-M01-57, CA-M01-46).
    path("socis/perfil/esborrar/", personal.erase_view, name="erase"),
    # T-M01-22: «Descarrega les meves dades» (P-M01-F, passos 1 i 2; CA-M01-18).
    path("socis/perfil/dades/", personal.export_data_view, name="export_data"),
    path("socis/quotes/", personal.fees_view, name="fees"),
    path("socis/quotes/<int:fee_id>/", personal.fee_detail_view, name="fee_detail"),
    # T-M01-49 (097, P-61): triar els tres terminis. Només POST; apagat per defecte.
    path(
        "socis/quotes/<int:fee_id>/terminis/",
        personal.fee_instalments_view,
        name="fee_instalments",
    ),
    path("socis/carnet/", personal_card.card_view, name="card"),  # T-M01-19
    # 079 (RN-M01-92; RN-M01-25): carnet nou a petició del soci.
    path("socis/carnet/nou/", personal_card.card_renew_view, name="card_renew"),
    path("socis/carnet/fisic/", personal_card.card_physical_view, name="card_physical"),
    # Verificació pública del carnet (T-M01-20, P15): ruta pública declarada (RN-40).
    path("carnet/verificar/<str:token>/", public_card.card_verify_view, name="card_verify"),
    # T-M01-17: sol·licituds de canvi de tipus i de baixa (P14).
    path("socis/canvi-tipus/", personal_requests.change_type_view, name="change_type"),
    # T-M01-42 (073, RN-M01-93): el soci retira el seu pas a simpatitzant pendent. Només POST.
    path(
        "socis/canvi-tipus/retira/",
        personal_requests.change_type_withdraw_view,
        name="change_type_withdraw",
    ),
    path("socis/baixa/", personal_requests.leave_view, name="leave"),
]
