from django.db import models

from relink_backend.projects.models import Project
from relink_backend.utils.security.utils import (
    decrypt_secret_credential,
    encrypt_secret_credential,
)


class Repository(models.Model):
    class RepositoryPlatform(models.TextChoices):
        GITHUB = "github", "GitHub"
        JIRA = "jira", "Jira"
        AZURE = "azure", "Azure"

    title = models.CharField("Title", max_length=255)
    url = models.URLField("Repository URL", max_length=200, blank=False, null=False)
    project = models.ForeignKey(
        Project,
        verbose_name="Project",
        on_delete=models.CASCADE,
        related_name="repositories",
    )
    platform = models.CharField(
        max_length=10,
        choices=RepositoryPlatform.choices,
        default=RepositoryPlatform.GITHUB,
    )
    access_email = models.EmailField("Repository Access Email", blank=True)
    access_token = models.TextField("Repository Access Token", blank=True)

    class Meta:
        verbose_name = "Repository"
        verbose_name_plural = "Repositories"

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        self.access_token = encrypt_secret_credential(self.access_token)
        super().save(*args, **kwargs)

    def get_access_token(self):
        return decrypt_secret_credential(self.access_token)
