from collections import defaultdict
from datetime import date, timedelta
from django.shortcuts import render, redirect
from django.views import View
from .models import WorkEntry, JalaliMonthlyTarget
from .forms import WorkEntryForm
import jdatetime


WEEKLY_TARGET_MINUTES = 44 * 60           # Fixed weekly target = 44:00
DEFAULT_MONTHLY_TARGET_MINUTES = 169 * 60 # Fallback if admin target not set


def minutes_to_hm(minutes: int) -> str:
    """
    Converts minutes to HH:MM
    Supports negative values too (e.g. -02:30)
    """
    sign = "-" if minutes < 0 else ""
    minutes = abs(minutes)
    h = minutes // 60
    m = minutes % 60
    return f"{sign}{h:02d}:{m:02d}"


class WorkEntryListCreateView(View):
    template_name = "worktracker/home.html"

    def get(self, request):
        form = WorkEntryForm()
        entries = WorkEntry.objects.all()

        current_j_week = self._current_jalali_week_total(entries)
        current_j_month = self._current_jalali_month_total(entries)

        monthly_target_minutes, monthly_target_source = self._get_current_jalali_month_target()
        remaining_j_month_minutes = monthly_target_minutes - current_j_month["minutes"]

        context = {
            "form": form,
            "entries": entries,

            # Reports
            "weekly_report": self._weekly_report(entries),              # ISO/Gregorian
            "weekly_j_report": self._weekly_jalali_report(entries),     # Jalali week (new)
            "monthly_g_report": self._monthly_g_report(entries),
            "monthly_j_report": self._monthly_j_report(entries),

            # Weekly target (fixed)
            "weekly_target_hm": minutes_to_hm(WEEKLY_TARGET_MINUTES),

            # Monthly target (dynamic from admin for current Jalali month)
            "monthly_target_hm": minutes_to_hm(monthly_target_minutes),
            "monthly_target_source": monthly_target_source,  # "admin" or "default"

            # Current totals (Jalali-based for Quick Summary)
            "current_j_week_total": current_j_week,
            "current_j_month_total": current_j_month,

            # Remaining (Jalali-based for Quick Summary)
            "remaining_week_hm": minutes_to_hm(WEEKLY_TARGET_MINUTES - current_j_week["minutes"]),
            "remaining_j_month_hm": minutes_to_hm(remaining_j_month_minutes),
        }
        return render(request, self.template_name, context)

    def post(self, request):
        form = WorkEntryForm(request.POST)
        entries = WorkEntry.objects.all()

        if form.is_valid():
            WorkEntry.objects.create(
                work_date=form.cleaned_data["work_date_gregorian"],
                check_in=form.cleaned_data["check_in"],
                check_out=form.cleaned_data["check_out"],
            )
            return redirect("worktracker:home")

        current_j_week = self._current_jalali_week_total(entries)
        current_j_month = self._current_jalali_month_total(entries)

        monthly_target_minutes, monthly_target_source = self._get_current_jalali_month_target()
        remaining_j_month_minutes = monthly_target_minutes - current_j_month["minutes"]

        context = {
            "form": form,
            "entries": entries,

            # Reports
            "weekly_report": self._weekly_report(entries),
            "weekly_j_report": self._weekly_jalali_report(entries),
            "monthly_g_report": self._monthly_g_report(entries),
            "monthly_j_report": self._monthly_j_report(entries),

            # Weekly target (fixed)
            "weekly_target_hm": minutes_to_hm(WEEKLY_TARGET_MINUTES),

            # Monthly target (dynamic from admin for current Jalali month)
            "monthly_target_hm": minutes_to_hm(monthly_target_minutes),
            "monthly_target_source": monthly_target_source,

            # Current totals (Jalali-based for Quick Summary)
            "current_j_week_total": current_j_week,
            "current_j_month_total": current_j_month,

            # Remaining
            "remaining_week_hm": minutes_to_hm(WEEKLY_TARGET_MINUTES - current_j_week["minutes"]),
            "remaining_j_month_hm": minutes_to_hm(remaining_j_month_minutes),
        }
        return render(request, self.template_name, context)

    def _get_current_jalali_month_target(self):
        """
        Returns (target_minutes, source) for current Jalali month.
        source = "admin" if found, otherwise "default"
        """
        today_j = jdatetime.date.today()
        jy, jm = today_j.year, today_j.month

        target_obj = JalaliMonthlyTarget.objects.filter(
            jalali_year=jy,
            jalali_month=jm
        ).first()

        if target_obj:
            return target_obj.target_minutes, "admin"

        return DEFAULT_MONTHLY_TARGET_MINUTES, "default"

    def _current_jalali_week_total(self, entries):
        """
        Quick Summary weekly total based on Jalali week.
        Week starts on Saturday and ends on Friday.
        """
        today_g = date.today()

        # Python weekday: Mon=0 ... Sun=6
        # Jalali week start = Saturday
        offset_to_saturday = (today_g.weekday() - 5) % 7
        week_start_g = today_g - timedelta(days=offset_to_saturday)
        week_end_g = week_start_g + timedelta(days=6)

        total_mins = 0
        for e in entries:
            if week_start_g <= e.work_date <= week_end_g:
                total_mins += e.worked_minutes

        week_start_j = jdatetime.date.fromgregorian(date=week_start_g)
        week_end_j = jdatetime.date.fromgregorian(date=week_end_g)

        return {
            "minutes": total_mins,
            "worked_hm": minutes_to_hm(total_mins),
            "start_g": week_start_g,
            "end_g": week_end_g,
            "start_j": f"{week_start_j.year:04d}-{week_start_j.month:02d}-{week_start_j.day:02d}",
            "end_j": f"{week_end_j.year:04d}-{week_end_j.month:02d}-{week_end_j.day:02d}",
        }

    def _current_jalali_month_total(self, entries):
        today_j = jdatetime.date.today()
        jy, jm = today_j.year, today_j.month

        total_mins = 0
        for e in entries:
            j = jdatetime.date.fromgregorian(date=e.work_date)
            if j.year == jy and j.month == jm:
                total_mins += e.worked_minutes

        return {
            "year": jy,
            "month": jm,
            "minutes": total_mins,
            "worked_hm": minutes_to_hm(total_mins),
        }

    def _weekly_report(self, entries):
        # ISO/Gregorian weekly report
        data = defaultdict(int)
        for e in entries:
            iso_year, iso_week, _ = e.work_date.isocalendar()
            data[(iso_year, iso_week)] += e.worked_minutes

        rows = []
        for (year, week), mins in sorted(data.items()):
            rows.append({
                "year": year,
                "week": week,
                "worked_hm": minutes_to_hm(mins),
            })
        return rows

    def _weekly_jalali_report(self, entries):
        """
        Groups by Jalali week windows (Saturday -> Friday).
        Key is week_start_g (Gregorian date of that Jalali week start).
        """
        data = defaultdict(int)

        for e in entries:
            # For each entry date, find that week's Saturday in Gregorian
            offset_to_saturday = (e.work_date.weekday() - 5) % 7
            week_start_g = e.work_date - timedelta(days=offset_to_saturday)
            data[week_start_g] += e.worked_minutes

        rows = []
        for week_start_g, mins in sorted(data.items()):
            week_end_g = week_start_g + timedelta(days=6)

            start_j = jdatetime.date.fromgregorian(date=week_start_g)
            end_j = jdatetime.date.fromgregorian(date=week_end_g)

            rows.append({
                "start_g": week_start_g,
                "end_g": week_end_g,
                "start_j": f"{start_j.year:04d}-{start_j.month:02d}-{start_j.day:02d}",
                "end_j": f"{end_j.year:04d}-{end_j.month:02d}-{end_j.day:02d}",
                "worked_hm": minutes_to_hm(mins),
            })
        return rows

    def _monthly_g_report(self, entries):
        data = defaultdict(int)
        for e in entries:
            data[(e.work_date.year, e.work_date.month)] += e.worked_minutes

        rows = []
        for (year, month), mins in sorted(data.items()):
            rows.append({
                "year": year,
                "month": month,
                "worked_hm": minutes_to_hm(mins),
            })
        return rows

    def _monthly_j_report(self, entries):
        data = defaultdict(int)
        for e in entries:
            j = jdatetime.date.fromgregorian(date=e.work_date)
            data[(j.year, j.month)] += e.worked_minutes

        rows = []
        for (year, month), mins in sorted(data.items()):
            rows.append({
                "year": year,
                "month": month,
                "worked_hm": minutes_to_hm(mins),
            })
        return rows