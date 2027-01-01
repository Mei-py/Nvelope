from django.urls import path

from . import views
from .correction_views import transaction_detail
from .page import history_results, operations

urlpatterns = [
    path("", operations, name="transactions"),
    path("history/", history_results, name="history_results"),
    path("<int:movement_id>/", transaction_detail, name="transaction_detail"),
    path("reconciliation/", views.reconciliation, name="reconciliation"),
    path("reconciliation/preview/", views.reconciliation_preview, name="reconciliation_preview"),
    path("transfer/", views.transfer, name="transfer"),
    path("transfer/preview/", views.transfer_preview, name="transfer_preview"),
    path("income/", views.income, name="income"),
    path("income/preview/", views.income_preview, name="income_preview"),
    path("expense/", views.expense, name="expense"),
    path("expense/open/", views.expense_open, name="expense_open"),
    path("expense/preview/", views.expense_preview, name="expense_preview"),
    path("expense/income/", views.expense_income, name="expense_income"),
]
