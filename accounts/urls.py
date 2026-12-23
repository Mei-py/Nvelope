from django.urls import path

from . import edit_views, opening_views, views

urlpatterns = [
    path("", views.overview, name="accounts"),
    path("create/", views.account_create, name="account_create"),
    path("create/token/", views.account_creation_token, name="account_creation_token"),
    path("create/validate/", views.validate_account_create, name="validate_account_create"),
    path("<int:account_id>/edit/", edit_views.account_edit, name="account_edit"),
    path(
        "<int:account_id>/edit/validate/",
        edit_views.validate_account_edit,
        name="validate_account_edit",
    ),
    path("<int:account_id>/opening/", opening_views.account_opening, name="account_opening"),
]
