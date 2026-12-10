from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class PaymentSchedule(models.Model):
    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Scheduled"
        PAID = "paid", "Paid"

    company_name = models.CharField(max_length=160)
    work_posted_date = models.DateField()
    due_date = models.DateField()
    description = models.TextField(blank=True)
    amount = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))]
    )
    advance_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    status = models.CharField(
        max_length=12, choices=Status.choices, default=Status.SCHEDULED, db_index=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["due_date", "company_name"]
        verbose_name = "payment schedule"
        verbose_name_plural = "payment schedules"

    def __str__(self):
        return f"{self.company_name} — ₹{self.amount}"

    @property
    def balance_due(self):
        return self.amount - (self.advance_amount or Decimal("0.00"))

    @property
    def schedule_tone(self):
        days_until_due = (self.due_date - timezone.localdate()).days
        if days_until_due < 0:
            return "overdue"
        if days_until_due <= 3:
            return "due-soon"
        return "upcoming"

    def mark_as_paid(self):
        self.status = self.Status.PAID
        self.paid_at = timezone.now()
        self.save(update_fields=["status", "paid_at"])
