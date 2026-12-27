from django import forms
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth.forms import AuthenticationForm, UsernameField

from .throttling import check_login


class ThrottledAuthenticationForm(AuthenticationForm):
    def clean(self) -> dict:
        username = self.cleaned_data.get("username")

        if not username or not self.cleaned_data.get("password"):
            return super().clean()

        return check_login(username, self.request.META["REMOTE_ADDR"], super().clean)


class LoginForm(ThrottledAuthenticationForm):
    username = UsernameField(
        label="Логин", widget=forms.TextInput(attrs={"autofocus": True, "autocomplete": "username"})
    )

    remember_me = forms.BooleanField(
        label="Запомнить меня",
        required=False,
        help_text="Вход сохранится на 30 дней, пока вы не нажмёте «Выйти».",
    )


class AdminLoginForm(ThrottledAuthenticationForm, AdminAuthenticationForm):
    pass
