from datetime import date, datetime, time

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .filters import filter_schedules
from .forms import DashboardMonthFilterForm, PaymentScheduleForm, ScheduleFilterForm
from .models import PaymentSchedule


@login_required
def dashboard(request):
    today = timezone.localdate()
    all_schedules = PaymentSchedule.objects.all()
    years = {today.year}
    years.update(
        schedule_date.year
        for schedule_date in all_schedules.dates("due_date", "year")
    )
    years.update(
        paid_date.year
        for paid_date in all_schedules.filter(paid_at__isnull=False).dates(
            "paid_at", "year"
        )
    )
    filter_form = DashboardMonthFilterForm(
        request.GET or None,
        years=sorted(years, reverse=True),
        initial={"year": today.year, "month": today.month},
    )
    selected_year, selected_month = today.year, today.month
    if filter_form.is_bound and filter_form.is_valid():
        selected_year = filter_form.cleaned_data["year"]
        selected_month = filter_form.cleaned_data["month"]

    month_start = date(selected_year, selected_month, 1)
    if selected_month == 12:
        next_month_start = date(selected_year + 1, 1, 1)
    else:
        next_month_start = date(selected_year, selected_month + 1, 1)
    month_start_at = timezone.make_aware(datetime.combine(month_start, time.min))
    next_month_start_at = timezone.make_aware(
        datetime.combine(next_month_start, time.min)
    )

    scheduled = PaymentSchedule.objects.filter(status=PaymentSchedule.Status.SCHEDULED)
    upcoming = scheduled.filter(due_date__gte=today).order_by("due_date")
    this_month_scheduled = scheduled.filter(
        due_date__gte=month_start, due_date__lt=next_month_start
    )
    context = {
        "month_label": month_start.strftime("%B %Y"),
        "filter_form": filter_form,
        "scheduled_count": this_month_scheduled.count(),
        "overdue_count": this_month_scheduled.filter(due_date__lt=today).count(),
        "scheduled_total": this_month_scheduled.aggregate(total=Sum("amount"))["total"]
        or 0,
        "paid_total": PaymentSchedule.objects.filter(
            status=PaymentSchedule.Status.PAID,
            paid_at__gte=month_start_at,
            paid_at__lt=next_month_start_at,
        ).aggregate(total=Sum("amount"))["total"]
        or 0,
        "upcoming": upcoming,
    }
    return render(request, "payments/dashboard.html", context)


@login_required
def schedule_list(request):
    filter_form = ScheduleFilterForm(request.GET)
    schedules = PaymentSchedule.objects.filter(status=PaymentSchedule.Status.SCHEDULED)
    if filter_form.is_valid():
        schedules = filter_schedules(schedules, filter_form.cleaned_data)
    page_obj = Paginator(schedules, 20).get_page(request.GET.get("page"))
    return render(
        request,
        "payments/schedule_list.html",
        {
            "schedules": page_obj.object_list,
            "page_obj": page_obj,
            "filters": request.GET,
            "filter_form": filter_form,
            "page_title": "Payment schedules",
        },
    )


@login_required
def history_list(request):
    filter_form = ScheduleFilterForm(request.GET)
    history = PaymentSchedule.objects.filter(status=PaymentSchedule.Status.PAID)
    if filter_form.is_valid():
        history = filter_schedules(history, filter_form.cleaned_data)
    page_obj = Paginator(history, 20).get_page(request.GET.get("page"))
    return render(
        request,
        "payments/schedule_list.html",
        {
            "page_obj": page_obj,
            "schedules": page_obj.object_list,
            "filters": request.GET,
            "filter_form": filter_form,
            "page_title": "Payment history",
            "is_history": True,
        },
    )


@login_required
def schedule_create(request):
    if request.method == "POST":
        form = PaymentScheduleForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Your payment schedule has been saved.")
            return redirect("schedule_list")
    else:
        form = PaymentScheduleForm()
    return render(request, "payments/schedule_form.html", {"form": form})


@login_required
@require_POST
def mark_as_paid(request, pk):
    schedule = get_object_or_404(
        PaymentSchedule, pk=pk, status=PaymentSchedule.Status.SCHEDULED
    )
    schedule.mark_as_paid()
    messages.success(request, f"{schedule.company_name} moved to payment history.")
    return redirect("schedule_list")
