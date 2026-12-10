from django.urls import path

from . import views


urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("schedules/", views.schedule_list, name="schedule_list"),
    path("history/", views.history_list, name="history_list"),
    path("schedules/new/", views.schedule_create, name="schedule_create"),
    path("schedules/<int:pk>/mark-paid/", views.mark_as_paid, name="mark_as_paid"),
]
