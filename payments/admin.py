from django.contrib import admin

from .models import PaymentSchedule


@admin.register(PaymentSchedule)
class PaymentScheduleAdmin(admin.ModelAdmin):
    list_display = (
        "company_name",
        "amount",
        "advance_amount",
        "due_date",
        "status",
        "paid_at",
    )
    list_filter = ("status", "due_date", "work_posted_date")
    search_fields = ("company_name", "description")
    date_hierarchy = "due_date"
