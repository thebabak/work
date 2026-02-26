from django.db import models
from datetime import datetime, timedelta
import jdatetime


class WorkEntry(models.Model):
    work_date = models.DateField(verbose_name="Work Date (Gregorian)")
    check_in = models.TimeField(verbose_name="Check-in")
    check_out = models.TimeField(verbose_name="Check-out")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-work_date", "-check_in"]

    def __str__(self):
        return f"{self.work_date} | {self.check_in}-{self.check_out}"

    @property
    def worked_minutes(self) -> int:
        in_dt = datetime.combine(self.work_date, self.check_in)
        out_dt = datetime.combine(self.work_date, self.check_out)
        if out_dt < in_dt:  # overnight shift support
            out_dt += timedelta(days=1)
        return int((out_dt - in_dt).total_seconds() // 60)

    @property
    def worked_hm(self) -> str:
        h = self.worked_minutes // 60
        m = self.worked_minutes % 60
        return f"{h:02d}:{m:02d}"

    @property
    def jalali_date(self) -> str:
        j = jdatetime.date.fromgregorian(date=self.work_date)
        return f"{j.year:04d}-{j.month:02d}-{j.day:02d}"


class JalaliMonthlyTarget(models.Model):
    jalali_year = models.PositiveIntegerField(verbose_name="Jalali Year")
    jalali_month = models.PositiveSmallIntegerField(verbose_name="Jalali Month")
    target_minutes = models.PositiveIntegerField(
        default=169 * 60,
        verbose_name="Target Minutes",
        help_text="Example: 169:00 = 10140 minutes"
    )
    note = models.CharField(max_length=255, blank=True, verbose_name="Note")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-jalali_year", "-jalali_month"]
        unique_together = ("jalali_year", "jalali_month")
        verbose_name = "Jalali Monthly Target"
        verbose_name_plural = "Jalali Monthly Targets"

    def __str__(self):
        return f"{self.jalali_year}-{self.jalali_month:02d} | {self.target_hm}"

    @property
    def target_hm(self) -> str:
        h = self.target_minutes // 60
        m = self.target_minutes % 60
        return f"{h:02d}:{m:02d}"