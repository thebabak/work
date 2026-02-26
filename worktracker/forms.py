from django import forms
from datetime import date
import jdatetime


class WorkEntryForm(forms.Form):
    CAL_CHOICES = (
        ("g", "Gregorian (میلادی)"),
        ("j", "Jalali (شمسی)"),
    )

    calendar_type = forms.ChoiceField(choices=CAL_CHOICES, initial="g")
    date_input = forms.CharField(
        label="Date",
        help_text="Format: YYYY-MM-DD (for both Gregorian and Jalali)"
    )
    check_in = forms.TimeField(
        input_formats=["%H:%M"],
        widget=forms.TimeInput(format="%H:%M", attrs={"type": "time"})
    )
    check_out = forms.TimeField(
        input_formats=["%H:%M"],
        widget=forms.TimeInput(format="%H:%M", attrs={"type": "time"})
    )

    def clean(self):
        cleaned = super().clean()
        cal = cleaned.get("calendar_type")
        date_str = cleaned.get("date_input")

        if not date_str:
            return cleaned

        try:
            y, m, d = map(int, date_str.split("-"))
            if cal == "g":
                g_date = date(y, m, d)
            else:
                j_date = jdatetime.date(y, m, d)
                g_date = j_date.togregorian()

            cleaned["work_date_gregorian"] = g_date
        except Exception:
            raise forms.ValidationError("Invalid date format. Use YYYY-MM-DD")

        return cleaned