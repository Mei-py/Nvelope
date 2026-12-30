from django.urls import path

from . import views

urlpatterns = [
    path("", views.overview, name="envelopes"),
    path("create/", views.save, name="envelope_create"),
    path("<int:pk>/", views.details, name="envelope_details"),
    path("<int:pk>/edit/", views.save, name="envelope_edit"),
    path("<int:pk>/type-preview/", views.save, {"preview": True}, name="envelope_type_preview"),
    path("<int:pk>/favorite/", views.favorite, name="envelope_favorite"),
]
