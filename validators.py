# validators.py
# اصل SRP (Single Responsibility): این فایل فقط برای اعتبارسنجی داده‌هاست.
# هیچ کد مربوط به دیتابیس یا وب‌سرور نباید اینجا باشه.

from datetime import date
from decimal import Decimal, InvalidOperation

MAX_TOTAL = 9000000000000000

def money(value):
    try:
        n = Decimal(str(value))
        # چک می‌کنیم عدد منفی یا اعشاری نباشه
        if not n.is_finite() or n < 0 or n > 10**12 or n != int(n):
            raise ValueError()
        return int(n)
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("مبلغ باید عدد صحیح نامنفی به تومان باشد.")

def vat(value):
    try:
        n = Decimal(str(value))
        # نرخ مالیات بین 0 تا 100 و حداکثر 2 رقم اعشار
        if not n.is_finite() or not 0 <= n <= 100 or n.as_tuple().exponent < -2:
            raise ValueError()
        return str(n.quantize(Decimal(".01")))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("نرخ ارزش افزوده باید بین صفر تا صد باشد.")

def integer(value, label, lo, hi):
    # برای جلوگیری از باگ تبدیل اعشار به صحیح (مثل 2.9 که تبدیل به 2 میشه)
    try:
        n = Decimal(str(value))
    except (InvalidOperation, TypeError):
        raise ValueError(f"{label} باید عدد صحیح باشد.")
    if not n.is_finite() or n != int(n) or not lo <= n <= hi:
        raise ValueError(f"{label} باید بین {lo} تا {hi} باشد.")
    return int(n)

def clean_text(value, label, required=False, limit=180):
    if not isinstance(value, str):
        raise ValueError(f"{label} معتبر نیست.")
    value = value.strip()
    if required and not value:
        raise ValueError(f"{label} باید وارد شود.")
    if len(value) > limit:
        raise ValueError(f"{label} باید حداکثر {limit} نویسه باشد.")
    return value

def valid_date(issue_date):
    try:
        date.fromisoformat(issue_date)
        return issue_date
    except ValueError:
        raise ValueError("تاریخ صدور معتبر نیست (مثال: 2024-01-01).")