from django.urls import path
from .views import WorkEntryListCreateView

app_name = "worktracker"

urlpatterns = [
    path("", WorkEntryListCreateView.as_view(), name="home"),
]