from django.urls import path

from . import views
from .settlement import settle_deficit

urlpatterns = [
    path("<int:envelope_id>/settle/", settle_deficit, name="settle_deficit"),
    path("", views.overview, name="envelopes"),
    path("create/", views.save, name="envelope_create"),
    path("archive/", views.archive, name="envelope_archive"),
    path("archive/<int:pk>/", views.details, {"archived": True}, name="envelope_archived_details"),
    path(
        "archive/<int:pk>/history/",
        views.history,
        {"archived": True},
        name="envelope_archived_history",
    ),
    path("<int:pk>/lifecycle/", views.lifecycle, name="envelope_lifecycle"),
    path("<int:pk>/", views.details, name="envelope_details"),
    path("<int:pk>/history/", views.history, name="envelope_history"),
    path("<int:pk>/subcategories/", views.add_subcategory, name="envelope_add_child"),
    path("<int:pk>/edit/", views.save, name="envelope_edit"),
    path("<int:pk>/type-preview/", views.save, {"preview": True}, name="envelope_type_preview"),
    path("<int:pk>/favorite/", views.favorite, name="envelope_favorite"),
]
