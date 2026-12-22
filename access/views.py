from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.contrib.messages.views import SuccessMessageMixin
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.urls import reverse_lazy
from django.utils.timezone import now
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .forms import LoginForm

SECTIONS = {
    "home": "Главная",
    "accounts": "Счета",
    "envelopes": "Конверты",
    "transactions": "Операции",
    "planning": "Планирование",
    "savings": "Накопления",
    "analytics": "Аналитика",
    "settings": "Настройки",
}


class SignInView(LoginView):
    template_name = "access/login.html"
    authentication_form = LoginForm

    def form_valid(self, form: LoginForm) -> HttpResponse:
        response = super().form_valid(form)
        expiry = now() + timedelta(days=30) if form.cleaned_data["remember_me"] else 0
        self.request.session.set_expiry(expiry)
        return response


class ChangePasswordView(SuccessMessageMixin, PasswordChangeView):
    template_name = "access/password_change.html"
    success_url = reverse_lazy("index")
    success_message = "Пароль изменён."


@never_cache
@login_required
@require_safe
def index(request: HttpRequest, section: str = "home") -> HttpResponse:
    return render(
        request,
        "access/index.html",
        {"section": section, "title": SECTIONS[section], "sections": SECTIONS},
    )


@never_cache
@login_required
@require_safe
def profile_fragment(request: HttpRequest) -> HttpResponse:
    return render(request, "access/profile_fragment.html")
