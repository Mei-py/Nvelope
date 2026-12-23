from django.urls import path

from . import action_views, views

urlpatterns = [
    path("", views.overview, name="settings"),
    path("categories/create/", views.category_create, name="category_create"),
    path("categories/<int:category_id>/edit/", views.category_edit, name="category_edit"),
    path("sources/create/", views.source_create, name="source_create"),
    path("sources/<int:source_id>/edit/", views.source_edit, name="source_edit"),
    path(
        "categories/<str:category_id>/archive/",
        action_views.category_action,
        {"action": "archive"},
        name="category_archive",
    ),
    path(
        "categories/<str:category_id>/restore/",
        action_views.category_action,
        {"action": "restore"},
        name="category_restore",
    ),
    path(
        "categories/<str:category_id>/delete/",
        action_views.category_action,
        {"action": "delete"},
        name="category_delete",
    ),
    path(
        "sources/<str:source_id>/archive/",
        action_views.source_action,
        {"action": "archive"},
        name="source_archive",
    ),
    path(
        "sources/<str:source_id>/restore/",
        action_views.source_action,
        {"action": "restore"},
        name="source_restore",
    ),
]
