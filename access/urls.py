from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("login/", views.SignInView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("password/change/", views.ChangePasswordView.as_view(), name="password_change"),
    path("profile/fragment/", views.profile_fragment, name="profile_fragment"),
]

urlpatterns += [
    path(f"{section}/", views.index, {"section": section}, name=section)
    for section in views.SECTIONS
    if section != "home"
]
