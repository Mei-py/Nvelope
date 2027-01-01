from django.urls import path

from . import bill_views

urlpatterns = [
    path("", bill_views.catalogue, name="bill_catalogue"),
    path("manage/", bill_views.manage, name="bill_manage"),
]
