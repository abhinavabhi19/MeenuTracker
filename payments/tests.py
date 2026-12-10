from datetime import datetime, time, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import PaymentScheduleForm
from .models import PaymentSchedule


class PaymentScheduleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        user_model = get_user_model()
        cls.user = user_model.objects.create_user(username="meenu", password="test-password")

    def setUp(self):
        self.client.force_login(self.user)

    def make_schedule(self, **overrides):
        today = timezone.localdate()
        values = {
            "company_name": "Rose Studio",
            "work_posted_date": today - timedelta(days=2),
            "due_date": today + timedelta(days=8),
            "description": "Spring campaign",
            "amount": Decimal("1200.00"),
        }
        values.update(overrides)
        return PaymentSchedule.objects.create(**values)

    def test_schedule_tone_uses_overdue_three_day_and_normal_ranges(self):
        today = timezone.localdate()
        overdue = self.make_schedule(due_date=today - timedelta(days=1))
        due_soon = self.make_schedule(due_date=today + timedelta(days=3))
        upcoming = self.make_schedule(due_date=today + timedelta(days=4))
        self.assertEqual(overdue.schedule_tone, "overdue")
        self.assertEqual(due_soon.schedule_tone, "due-soon")
        self.assertEqual(upcoming.schedule_tone, "upcoming")

    def test_advance_cannot_exceed_total(self):
        form = PaymentScheduleForm(
            data={
                "company_name": "Rose Studio",
                "work_posted_date": timezone.localdate(),
                "due_date": timezone.localdate(),
                "description": "",
                "amount": "100",
                "advance_amount": "101",
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn("advance_amount", form.errors)

    def test_filters_search_and_due_date(self):
        today = timezone.localdate()
        matching = self.make_schedule(due_date=today + timedelta(days=2))
        self.make_schedule(
            company_name="Other",
            due_date=today + timedelta(days=2),
            description="A different project",
        )
        response = self.client.get(
            reverse("schedule_list"),
            {"q": "spring", "due_from": today.isoformat(), "max_amount": "1500"},
        )
        self.assertEqual(list(response.context["schedules"]), [matching])

    def test_invalid_filter_values_do_not_break_schedule_page(self):
        response = self.client.get(reverse("schedule_list"), {"due_from": "not-a-date"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["filter_form"].errors)

    def test_schedule_pages_require_login(self):
        self.client.logout()
        response = self.client.get(reverse("schedule_list"))
        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('schedule_list')}",
        )

    def test_dashboard_and_login_page_render(self):
        dashboard = self.client.get(reverse("dashboard"))
        self.assertEqual(dashboard.status_code, 200)
        self.assertContains(dashboard, 'aria-label="Main navigation"')
        self.assertContains(dashboard, "mobile-nav fixed inset-x-0 bottom-0")
        self.assertContains(dashboard, 'aria-current="page"')
        self.assertContains(dashboard, 'rel="manifest"')
        self.assertContains(dashboard, 'rel="apple-touch-icon"')
        self.assertIsNotNone(finders.find("manifest.webmanifest"))
        self.assertIsNotNone(finders.find("icons/glow-ledger-180.png"))
        self.assertIsNotNone(finders.find("icons/glow-ledger-192.png"))
        self.assertIsNotNone(finders.find("icons/glow-ledger-512.png"))
        self.client.logout()
        login = self.client.get(reverse("login"))
        self.assertEqual(login.status_code, 200)
        self.assertContains(login, 'name="apple-mobile-web-app-capable" content="yes"')

    def test_dashboard_accepts_railway_host_header(self):
        response = self.client.get(
            reverse("dashboard"),
            HTTP_HOST="meenutracker.up.railway.app",
        )
        self.assertEqual(response.status_code, 200)

    def test_login_post_trusts_railway_https_origin(self):
        client = Client(enforce_csrf_checks=True)
        origin = "https://meenutracker.up.railway.app"
        login_url = reverse("login")
        response = client.get(login_url, secure=True, HTTP_HOST="meenutracker.up.railway.app")
        self.assertEqual(response.status_code, 200)
        csrf_token = client.cookies["csrftoken"].value

        response = client.post(
            login_url,
            {"username": "meenu", "password": "test-password", "csrfmiddlewaretoken": csrf_token},
            secure=True,
            HTTP_HOST="meenutracker.up.railway.app",
            HTTP_ORIGIN=origin,
        )
        self.assertRedirects(response, reverse("dashboard"))

    def test_dashboard_metrics_are_monthly_but_upcoming_remains_all_future(self):
        today = timezone.localdate()
        month_start = today.replace(day=1)
        next_month_start = (
            today.replace(year=today.year + 1, month=1, day=1)
            if today.month == 12
            else today.replace(month=today.month + 1, day=1)
        )
        self.make_schedule(
            company_name="Due today",
            due_date=today,
            amount=Decimal("1000.00"),
        )
        self.make_schedule(
            company_name="Previous month due",
            due_date=month_start - timedelta(days=1),
            amount=Decimal("900.00"),
        )
        self.make_schedule(
            company_name="Next month due",
            due_date=next_month_start,
            amount=Decimal("2500.00"),
        )
        if today.day > 1:
            self.make_schedule(
                company_name="Overdue this month",
                due_date=today - timedelta(days=1),
                amount=Decimal("500.00"),
            )

        self.make_schedule(
            company_name="Paid this month",
            status=PaymentSchedule.Status.PAID,
            paid_at=timezone.make_aware(datetime.combine(today, time(12))),
            amount=Decimal("150.00"),
        )
        self.make_schedule(
            company_name="Paid last month",
            status=PaymentSchedule.Status.PAID,
            paid_at=timezone.make_aware(
                datetime.combine(month_start - timedelta(days=1), time(12))
            ),
            amount=Decimal("750.00"),
        )

        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.context["scheduled_count"], 1 + int(today.day > 1))
        self.assertEqual(response.context["overdue_count"], int(today.day > 1))
        self.assertEqual(
            response.context["scheduled_total"],
            Decimal("1000.00") + (Decimal("500.00") if today.day > 1 else 0),
        )
        self.assertEqual(response.context["paid_total"], Decimal("150.00"))
        self.assertContains(response, "Next month due")

        selected_month_response = self.client.get(
            reverse("dashboard"),
            {"year": next_month_start.year, "month": next_month_start.month},
        )
        self.assertEqual(selected_month_response.context["scheduled_count"], 1)
        self.assertEqual(
            selected_month_response.context["scheduled_total"], Decimal("2500.00")
        )
        self.assertEqual(selected_month_response.context["paid_total"], 0)
        self.assertEqual(
            {item.company_name for item in selected_month_response.context["upcoming"]},
            {"Due today", "Next month due"},
        )

    def test_create_schedule(self):
        response = self.client.post(
            reverse("schedule_create"),
            {
                "company_name": "Petal Media",
                "work_posted_date": timezone.localdate().isoformat(),
                "due_date": (timezone.localdate() + timedelta(days=14)).isoformat(),
                "description": "Reel campaign",
                "amount": "8500.00",
                "advance_amount": "",
            },
        )
        self.assertRedirects(response, reverse("schedule_list"))
        schedule = PaymentSchedule.objects.get(company_name="Petal Media")
        self.assertEqual(schedule.balance_due, Decimal("8500.00"))

    def test_mark_as_paid_moves_schedule_to_history(self):
        schedule = self.make_schedule()
        response = self.client.post(reverse("mark_as_paid", args=[schedule.pk]))
        schedule.refresh_from_db()
        self.assertRedirects(response, reverse("schedule_list"))
        self.assertEqual(schedule.status, PaymentSchedule.Status.PAID)
        self.assertIsNotNone(schedule.paid_at)
        self.assertContains(self.client.get(reverse("history_list")), "Rose Studio")
