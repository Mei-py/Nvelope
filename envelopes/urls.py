from django.urls import include, path

from . import allocation_views, reallocation_views, views
from .settlement import settle_deficit

urlpatterns = [
    path("bills/", include("envelopes.bill_urls")),
    path("allocate/", allocation_views.page, name="allocation"),
    path("reallocate/start/", reallocation_views.start, name="reallocation_start"),
    path("reallocate/preview/", reallocation_views.preview, name="reallocation_preview"),
    path("reallocate/confirm/", reallocation_views.confirm, name="reallocation_confirm"),
    path("allocate/draft/", allocation_views.draft, name="allocation_draft"),
    path("allocate/confirm/", allocation_views.confirm, name="allocation_confirm"),
    path("allocate/prompt/", allocation_views.prompt, name="allocation_prompt"),
    path("allocate/warnings/", allocation_views.warnings, name="allocation_warnings"),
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
