from datetime import datetime, timedelta
from collections import defaultdict
import sys

try:
    import jdatetime
except ImportError:
    print("کتابخانه jdatetime نصب نیست. لطفاً اجرا کنید:")
    print("pip install jdatetime")
    sys.exit(1)


class WorkTracker:
    def __init__(self):
        # هر رکورد: {gregorian_date, jalali_date, in_time, out_time, worked_minutes}
        self.records = []

    def parse_date(self, date_str: str, calendar_type: str) -> datetime.date:
        """
        calendar_type: 'g' برای میلادی, 'j' برای شمسی
        date_str format:
          - میلادی: YYYY-MM-DD
          - شمسی:   YYYY-MM-DD
        """
        y, m, d = map(int, date_str.split("-"))

        if calendar_type.lower() == "g":
            return datetime(y, m, d).date()

        elif calendar_type.lower() == "j":
            # تبدیل شمسی به میلادی
            j_date = jdatetime.date(y, m, d)
            g_date = j_date.togregorian()
            return g_date

        else:
            raise ValueError("نوع تقویم نامعتبر است. فقط 'g' یا 'j'")

    def parse_time(self, time_str: str) -> datetime.time:
        # فرمت HH:MM
        return datetime.strptime(time_str, "%H:%M").time()

    def calc_work_minutes(self, in_time_str: str, out_time_str: str) -> int:
        """
        اختلاف ساعت ورود/خروج را حساب می‌کند.
        اگر خروج از نیمه شب رد شده باشد (مثلاً 22:00 تا 06:00)، خودکار پشتیبانی می‌شود.
        """
        in_dt = datetime.strptime(in_time_str, "%H:%M")
        out_dt = datetime.strptime(out_time_str, "%H:%M")

        if out_dt < in_dt:
            out_dt += timedelta(days=1)

        delta = out_dt - in_dt
        return int(delta.total_seconds() // 60)

    def add_record(self, date_str: str, calendar_type: str, in_time_str: str, out_time_str: str):
        g_date = self.parse_date(date_str, calendar_type)
        worked_minutes = self.calc_work_minutes(in_time_str, out_time_str)

        # تاریخ شمسی متناظر
        j_date = jdatetime.date.fromgregorian(date=g_date)

        self.records.append({
            "gregorian_date": g_date,
            "jalali_date": f"{j_date.year:04d}-{j_date.month:02d}-{j_date.day:02d}",
            "in_time": in_time_str,
            "out_time": out_time_str,
            "worked_minutes": worked_minutes
        })

    def minutes_to_hm(self, minutes: int) -> str:
        h = minutes // 60
        m = minutes % 60
        return f"{h:02d}:{m:02d}"

    def show_all_records(self):
        if not self.records:
            print("هنوز رکوردی ثبت نشده.")
            return

        # مرتب‌سازی بر اساس تاریخ میلادی
        sorted_records = sorted(self.records, key=lambda r: r["gregorian_date"])

        print("\n--- لیست رکوردها ---")
        for r in sorted_records:
            print(
                f"میلادی: {r['gregorian_date']} | "
                f"شمسی: {r['jalali_date']} | "
                f"ورود: {r['in_time']} | خروج: {r['out_time']} | "
                f"کارکرد: {self.minutes_to_hm(r['worked_minutes'])}"
            )

    def weekly_report(self):
        """
        گزارش هفتگی بر اساس هفته میلادی (ISO week)
        """
        if not self.records:
            print("هنوز رکوردی ثبت نشده.")
            return

        weekly = defaultdict(int)

        for r in self.records:
            g_date = r["gregorian_date"]
            iso_year, iso_week, _ = g_date.isocalendar()
            key = (iso_year, iso_week)
            weekly[key] += r["worked_minutes"]

        print("\n--- گزارش هفتگی (میلادی / ISO Week) ---")
        for (year, week) in sorted(weekly.keys()):
            print(f"سال {year} - هفته {week}: {self.minutes_to_hm(weekly[(year, week)])}")

    def monthly_report_gregorian(self):
        """
        گزارش ماهانه بر اساس میلادی
        """
        if not self.records:
            print("هنوز رکوردی ثبت نشده.")
            return

        monthly = defaultdict(int)

        for r in self.records:
            g_date = r["gregorian_date"]
            key = (g_date.year, g_date.month)
            monthly[key] += r["worked_minutes"]

        print("\n--- گزارش ماهانه (میلادی) ---")
        for (year, month) in sorted(monthly.keys()):
            print(f"{year:04d}-{month:02d}: {self.minutes_to_hm(monthly[(year, month)])}")

    def monthly_report_jalali(self):
        """
        گزارش ماهانه بر اساس شمسی
        """
        if not self.records:
            print("هنوز رکوردی ثبت نشده.")
            return

        monthly = defaultdict(int)

        for r in self.records:
            g_date = r["gregorian_date"]
            j_date = jdatetime.date.fromgregorian(date=g_date)
            key = (j_date.year, j_date.month)
            monthly[key] += r["worked_minutes"]

        print("\n--- گزارش ماهانه (شمسی) ---")
        for (year, month) in sorted(monthly.keys()):
            print(f"{year:04d}-{month:02d}: {self.minutes_to_hm(monthly[(year, month)])}")


def print_menu():
    print("\n==============================")
    print(" برنامه محاسبه ساعات کاری")
    print("==============================")
    print("1) افزودن رکورد")
    print("2) نمایش همه رکوردها")
    print("3) گزارش هفتگی")
    print("4) گزارش ماهانه (میلادی)")
    print("5) گزارش ماهانه (شمسی)")
    print("6) خروج")
    print("==============================")


def main():
    tracker = WorkTracker()

    while True:
        print_menu()
        choice = input("انتخاب شما: ").strip()

        if choice == "1":
            try:
                print("\nنوع تاریخ را انتخاب کنید:")
                print("g = میلادی (YYYY-MM-DD)")
                print("j = شمسی   (YYYY-MM-DD)")
                cal_type = input("نوع تقویم (g/j): ").strip().lower()

                date_str = input("تاریخ: ").strip()
                in_time = input("ساعت ورود (HH:MM): ").strip()
                out_time = input("ساعت خروج (HH:MM): ").strip()

                tracker.add_record(date_str, cal_type, in_time, out_time)
                print("✅ رکورد با موفقیت ثبت شد.")

            except Exception as e:
                print(f"❌ خطا: {e}")
                print("فرمت‌ها را بررسی کنید. مثال تاریخ: 2026-02-23 | مثال ساعت: 08:30")

        elif choice == "2":
            tracker.show_all_records()

        elif choice == "3":
            tracker.weekly_report()

        elif choice == "4":
            tracker.monthly_report_gregorian()

        elif choice == "5":
            tracker.monthly_report_jalali()

        elif choice == "6":
            print("خروج از برنامه. موفق باشی 🌷")
            break

        else:
            print("گزینه نامعتبر است.")


if __name__ == "__main__":
    main()