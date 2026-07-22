from django.db import models

from config.settings.base import AUTH_USER_MODEL


class Project(models.Model):
    name = models.CharField("Project Name", max_length=255)
    description = models.TextField("Description")
    created_at = models.DateTimeField(auto_now_add=True)
    min_confidence_score = models.IntegerField("Minimum Confidence Score", default=0)
    active_step = models.IntegerField("Active Step", default=-1)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name


class ProjectRole(models.Model):
    class Role(models.TextChoices):
        DEVELOPER = "D"
        PROJECT_MANAGER = "PM"

    user = models.ForeignKey(AUTH_USER_MODEL, related_name="project_roles", on_delete=models.CASCADE)
    project_role = models.CharField("Project Role", max_length=10, choices=Role.choices, default=Role.DEVELOPER)
    project = models.ForeignKey("Project", related_name="roles", on_delete=models.CASCADE)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "project"],
                name="user_has_one_role",
            )
        ]
