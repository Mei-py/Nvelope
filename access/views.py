from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render
from django.urls import reverse_lazy
from django.utils.timezone import now
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_safe

from .forms import LoginForm
from .models import Theme, UserPreferences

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


def _saved_theme(request: HttpRequest) -> str:
    preferences = getattr(request.user, "preferences", None)
    return preferences.theme if preferences else Theme.LIGHT


class SignInView(LoginView):
    template_name = "access/login.html"
    authentication_form = LoginForm

    def form_valid(self, form: LoginForm) -> HttpResponse:
        response = super().form_valid(form)
        expiry = now() + timedelta(days=30) if form.cleaned_data["remember_me"] else 0
        self.request.session.set_expiry(expiry)
        return response


class ChangePasswordView(PasswordChangeView):
    template_name = "access/password_change.html"
    success_url = reverse_lazy("index")
    success_message = "Пароль изменён."

    def _is_ajax(self) -> bool:
        return self.request.headers.get("X-Requested-With") == "XMLHttpRequest"

    def form_valid(self, form: PasswordChangeForm) -> HttpResponse:
        response = super().form_valid(form)
        if self._is_ajax():
            return JsonResponse({"message": self.success_message})
        messages.success(self.request, self.success_message)
        return response

    def form_invalid(self, form: PasswordChangeForm) -> HttpResponse:
        if self._is_ajax():
            return JsonResponse({"errors": form.errors.get_json_data()}, status=422)
        return super().form_invalid(form)

    def get_context_data(self, **kwargs: object) -> dict[str, object]:
        context = super().get_context_data(**kwargs)
        context["theme"] = _saved_theme(self.request)
        return context


@never_cache
@login_required
@require_safe
def index(request: HttpRequest, section: str = "home") -> HttpResponse:
    return render(
        request,
        "access/index.html",
        {
            "section": section,
            "title": SECTIONS[section],
            "sections": SECTIONS,
            "theme": _saved_theme(request),
            "password_form": (
                PasswordChangeForm(request.user) if section in {"home", "settings"} else None
            ),
        },
    )


@never_cache
@login_required
@require_POST
def set_theme(request: HttpRequest) -> HttpResponse:
    theme = request.POST.get("theme")
    if theme not in Theme.values:
        return HttpResponse(status=400)
    UserPreferences.objects.update_or_create(user=request.user, defaults={"theme": theme})
    return HttpResponse(status=204)


@never_cache
@login_required
@require_safe
def profile_fragment(request: HttpRequest) -> HttpResponse:
    return render(request, "access/profile_fragment.html")
