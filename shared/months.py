from calendar import monthrange
from datetime import date, timedelta

from django.http import Http404, HttpRequest
from django.utils.formats import date_format


def parse_month(value: str | None, today: date) -> date:
    if value is None:
        return today.replace(day=1)
    first = date.fromisoformat(f"{value}-01")
    if first.isoformat()[:7] != value:
        raise ValueError
    return first


def selected_month(request: HttpRequest, today: date) -> date:
    try:
        return parse_month(request.GET.get("month"), today)
    except ValueError:
        raise Http404 from None


def month_navigation(first: date) -> dict[str, str | None]:
    last = first.replace(day=monthrange(first.year, first.month)[1])
    day = timedelta(days=1)
    return {
        "month": first.isoformat()[:7],
        "month_label": date_format(first, "F Y").capitalize(),
        "previous_month": (first - day).isoformat()[:7] if first > date.min else None,
        "next_month": (last + day).isoformat()[:7] if last < date.max else None,
    }
