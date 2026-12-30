from django.contrib.auth.views import LogoutView
from django.urls import path

from transactions.home import home

from . import views
from .shell import SECTIONS

urlpatterns = [
    path("", home, name="index"),
    path("login/", views.SignInView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("password/change/", views.ChangePasswordView.as_view(), name="password_change"),
    path("profile/fragment/", views.profile_fragment, name="profile_fragment"),
    path("preferences/theme/", views.set_theme, name="set_theme"),
]

urlpatterns += [
    path(f"{section}/", views.index, {"section": section}, name=section)
    for section in SECTIONS
    if section not in {"home", "accounts", "envelopes", "settings", "transactions"}
]
