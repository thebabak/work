from django.contrib import admin
from .models import WorkEntry, JalaliMonthlyTarget


@admin.register(WorkEntry)
class WorkEntryAdmin(admin.ModelAdmin):
    list_display = ("work_date", "check_in", "check_out", "worked_hm", "jalali_date")
    list_filter = ("work_date",)
    search_fields = ("work_date",)


@admin.register(JalaliMonthlyTarget)
class JalaliMonthlyTargetAdmin(admin.ModelAdmin):
    list_display = ("jalali_year", "jalali_month", "target_hm", "target_minutes", "note")
    list_filter = ("jalali_year", "jalali_month")
    search_fields = ("jalali_year", "jalali_month", "note")
    ordering = ("-jalali_year", "-jalali_month")