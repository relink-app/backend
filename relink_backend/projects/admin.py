from django.contrib import admin

from relink_backend.projects.models import Project, ProjectRole


class ProjectAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "created_at",
    )
    ordering = ("-created_at",)


class ProjectRoleAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "project_role",
        "project",
    )


admin.site.register(Project, ProjectAdmin)
admin.site.register(ProjectRole, ProjectRoleAdmin)
