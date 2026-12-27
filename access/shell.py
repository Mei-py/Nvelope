from django.http import HttpRequest

from .models import Theme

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


def saved_theme(request: HttpRequest) -> str:
    preferences = getattr(request.user, "preferences", None)

    return preferences.theme if preferences else Theme.LIGHT


def shell_context(request: HttpRequest, section: str) -> dict[str, object]:

    return {
        "section": section,
        "title": SECTIONS[section],
        "sections": SECTIONS,
        "theme": saved_theme(request),
    }
