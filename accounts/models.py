from django.db import models
from django.contrib.auth.models import AbstractUser

from accounts.enums import UserRole
from core.models import TimeStampedModel


class User(AbstractUser, TimeStampedModel):

    student_id = models.CharField(
        max_length=20,
        unique=True,
        blank=False,
        null=False,
    )

    email = models.EmailField(
        unique=True,
        blank=False,
    )

    full_name = models.CharField(
        max_length=100,
        blank=False,
    )

    role = models.CharField(
        max_length=20,
        choices=UserRole.choices,
        default=UserRole.STUDENT,
    )

    email_verified = models.BooleanField(
        default=False,
    )

    is_approved = models.BooleanField(
        default=False,
        help_text="Student must be approved by admin to login"
    )

    phone_number = models.CharField(
        max_length=15,
        unique=True,
        blank=False,
    )

    faculty = models.CharField(
    max_length=100,
    blank=False,
    null=False,
    )

    citizenship_document = models.FileField(
        upload_to="citizenship/",
        blank=False,
        null=False,
    )

    id_card_photo = models.ImageField(
        upload_to="id_card_photos/",
        blank=False,
        null=False,
    )

    def __str__(self):
        return self.username