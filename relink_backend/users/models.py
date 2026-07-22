from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils.translation import gettext_lazy as _

from relink_backend.users.managers import UserManager


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField("Email", unique=True, db_index=True)
    full_name = models.CharField(verbose_name=_("Full Name"), blank=True, max_length=255)
    is_staff = models.BooleanField(default=False, help_text="Only staff users can access Django Admin.")

    USERNAME_FIELD = "email"

    objects = UserManager()

    def __str__(self):
        return self.email

    def save(self, *args, **kwargs):
        self.full_clean(exclude=["password"])
        self.set_password(self.password)
        super().save(*args, **kwargs)
