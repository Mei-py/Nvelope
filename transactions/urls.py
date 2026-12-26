from django.urls import path

from . import views
from .page import operations

urlpatterns = [
    path("", operations, name="transactions"),
    path("expense/", views.expense, name="expense"),
    path("expense/preview/", views.expense_preview, name="expense_preview"),
    path("expense/income/", views.expense_income, name="expense_income"),
]
