"""Rutes del 03 a l'àrea d'administració (T-M03-19, T-M03-22, R18-06 i ENC-006): s'inclouen a
`apps.accounts.admin_urls`, dins de l'espai de noms `administration`."""

from django.urls import path

from . import (
    views,
    views_assignments,
    views_centres,
    views_imports,
    views_inventory,
    views_kinds,
    views_lists,
    views_rentals,
    views_reviews,
    views_typical,
)

urlpatterns = [
    path("material/inventari/", views_inventory.inventory_view, name="equipment_inventory"),
    path("material/inventari/carrega/", views_imports.load_view, name="equipment_load"),
    path(
        "material/inventari/carrega/confirma/",
        views_imports.confirm_view,
        name="equipment_load_confirm",
    ),
    path(
        "material/inventari/carrega/plantilla/",
        views_imports.template_view,
        name="equipment_load_template",
    ),
    path(
        "material/inventari/carrega/<int:batch_id>/desfes/",
        views_imports.undo_view,
        name="equipment_load_undo",
    ),  # T-M03-17
    path("material/tipus/", views_kinds.types_view, name="equipment_types"),  # ENC-039
    path("material/tipus/afegeix/", views_kinds.TYPE.view, name="equipment_type_quick_add"),
    path("material/tipus/<int:type_id>/", views_kinds.type_view, name="equipment_type"),
    path("material/inventari/<int:item_id>/", views_inventory.item_view, name="equipment_item"),
    path(
        "material/assignacions/",
        views_assignments.assignments_view,
        name="equipment_assignments",
    ),
    path(
        "material/assignacions/<int:activity_id>/",
        views_assignments.activity_assignments_view,
        name="equipment_activity_assignments",
    ),
    path(
        "material/assignacions/<int:activity_id>/treu/<int:pk>/",
        views_assignments.assignment_cancel_view,
        name="equipment_assignment_cancel",
    ),  # ENC-116 (MAN-67)
    path(
        "material/assignacions/<int:activity_id>/lloguer/",
        views_rentals.rental_list_view,
        name="equipment_rental_list",
    ),
    path("material/revisions/", views_reviews.reviews_view, name="equipment_reviews"),
    path(
        "material/revisions/<int:review_id>/",
        views_reviews.review_view,
        name="equipment_review",
    ),
    path("material/informes/", views.reports_view, name="equipment_reports"),
    path(
        "material/informes/activitat/<int:activity_id>/",
        views.activity_cost_view,
        name="equipment_activity_cost",
    ),
    path("material/cost-d-us/", views.usage_rates_view, name="equipment_usage_rates"),
    path("material/centres/", views_centres.centres_view, name="equipment_centres"),  # ENC-022 (a)
    path(
        "material/centres/afegeix/",
        views_centres.CENTRE.view,
        name="equipment_centre_quick_add",
    ),
    path(
        "material/centres/<int:centre_id>/",
        views_centres.centre_view,
        name="equipment_centre",
    ),
    # ENC-148: el llistat i cada llista es diuen igual perquè el menú marqui la mateixa entrada.
    path("material/llistes/", views_lists.lists_view, name="equipment_typical"),
    path("material/llistes/<int:list_id>/", views_lists.list_view, name="equipment_typical"),
    path(  # les adreces d'abans: les dues es diuen igual
        "material/material-tipic/",
        views_lists.old_address_view,
        name="equipment_typical_owner",
    ),
    path(
        "material/material-tipic/<str:owner>/<int:owner_id>/",
        views_lists.old_address_view,
        name="equipment_typical_owner",
    ),
    path(
        "material/material-tipic-activitat/<int:pk>/",
        views_typical.activity_typical_view,
        name="equipment_activity_typical",
    ),  # ENC-036
    path(
        "material/centres/preu-base/",
        views.centre_prices_view,
        name="equipment_centre_prices",
    ),
]
