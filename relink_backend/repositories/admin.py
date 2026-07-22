from django.contrib import admin

from relink_backend.repositories.models import Repository


class RepositoryAdmin(admin.ModelAdmin):
    list_display = (
        "project",
        "platform",
    )
    list_filter = (
        "project",
        "platform",
    )


admin.site.register(Repository, RepositoryAdmin)
