from django.db import models
from django.conf import settings
from membership.enums import MembershipStatus, PenaltyStatus
from core.models import TimeStampedModel

class Membership(TimeStampedModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="membership",
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=50,
        blank=False
    )

    status = models.CharField(
        max_length=20,
        choices=MembershipStatus.choices,
        default=MembershipStatus.PENDING,
    )

    transaction_id = models.CharField(
        max_length=100,
        blank=True,
    )

    payment_screenshot = models.ImageField(
        upload_to="membership/",
    )

    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="verified_memberships",
    )

    verified_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    def __str__(self):
        return f"{self.user.email} - {self.status}"

class Penalty(TimeStampedModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="penalties",
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
    )

    reason = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=PenaltyStatus.choices,
        default=PenaltyStatus.UNPAID,
    )

    def __str__(self):
        return f"{self.user.email} - {self.amount}"