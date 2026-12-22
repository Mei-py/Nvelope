from django.contrib import admin
from django.contrib.auth.models import Group

from .forms import AdminLoginForm

admin.site.unregister(Group)
admin.site.login_form = AdminLoginForm
