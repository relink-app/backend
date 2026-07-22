from django.contrib import admin

from relink_backend.users.models import User


class UserAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "email",
        "full_name",
        "is_staff",
        "is_superuser",
        "is_active",
        "last_login",
    )


admin.site.register(User, UserAdmin)
