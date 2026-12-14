# service.py
# اصل SRP: این فایل فقط برای منطق کسب‌وکار (Business Logic) است.
# محاسبات مالیات و قوانین فاکتور اینجاست.
# اصل DIP: ما به BaseStorage وابسته‌ایم، نه به SQLite.

from decimal import Decimal, ROUND_HALF_UP
from validators import clean_text, integer, money, valid_date, vat, MAX_TOTAL


class InvoiceService:
    def __init__(self, db):
        self.db = db  # تزریق وابستگی (Dependency Injection)

    def create_invoice(self, data):
        lines = data.get("lines")
        if not isinstance(lines, list) or not 1 <= len(lines) <= 100:
            raise ValueError("حداقل یک ردیف محصول برای فاکتور لازم است.")

        issue_date = valid_date(clean_text(data.get("issue_date"), "تاریخ صدور", True, 10))
        customer = clean_text(data.get("customer"), "نام خریدار", True)
        phone = clean_text(data.get("customer_phone", ""), "شماره تماس خریدار", limit=60)
        customer_id = data.get("customer_id")
        if customer_id not in (None, ""):
            customer_id = integer(customer_id, "شناسه مشتری", 1, 2 ** 31 - 1)
            saved_customer = self.db.get_customer(customer_id)
            if not saved_customer or not saved_customer.get("active"):
                raise ValueError("مشتری انتخاب‌شده معتبر یا فعال نیست.")
        note = clean_text(data.get("note", ""), "توضیحات", limit=1000)

        cfg = self.db.get_settings()
        rate = Decimal(cfg["vat_rate"])

        normalized = []
        subtotal = 0
        for item in lines:
            if not isinstance(item, dict):
                raise ValueError("ردیف فاکتور نامعتبر است.")

            pid = integer(item.get("product_id"), "شناسه محصول", 1, 2 ** 31 - 1)
            product = self.db.get_active_product(pid)
            if not product:
                raise ValueError("یکی از محصولات حذف شده است.")

            qty = integer(item.get("quantity"), "تعداد", 1, 100_000)
            price = money(item.get("unit_price"))
            line_total = qty * price
            subtotal += line_total
            if subtotal > MAX_TOTAL:
                raise ValueError("مبلغ کل فاکتور بیش از حد مجاز است.")

            normalized.append({
                "product_id": pid, "product_name": product["name"],
                "quantity": qty, "unit_price": price, "line_total": line_total
            })

        # محاسبه مالیات با گرد کردن نیم به بالا
        tax = int((Decimal(subtotal) * rate / 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

        header = {
            "issue_date": issue_date, "customer": customer, "customer_phone": phone,
            "customer_id": customer_id,
            "note": note, "seller": cfg["seller"], "seller_phone": cfg["seller_phone"],
            "vat_rate": cfg["vat_rate"], "subtotal": subtotal, "vat_amount": tax,
            "total": subtotal + tax
        }

        iid = self.db.save_invoice(header, normalized)
        return self.db.get_invoice(iid)

    def get_bootstrap_data(self):
        return {
            "settings": self.db.get_settings(),
            "products": self.db.list_active_products(),
            "invoices": self.db.list_recent_invoices(100)
        }

    def update_settings(self, data):
        new = self.db.get_settings()
        if "vat_rate" in data: new["vat_rate"] = vat(data["vat_rate"])
        if "seller" in data: new["seller"] = clean_text(data["seller"], "نام فروشنده", True)
        if "seller_phone" in data: new["seller_phone"] = clean_text(data["seller_phone"], "شماره تماس", limit=60)
        self.db.update_settings(new)
        return new
    
    def list_customers(self, query=""):
        query = clean_text(query, "عبارت جست‌وجو", limit=100)
        return self.db.list_customers(query)

    def get_customer(self, customer_id):
        return self.db.get_customer(customer_id)

    def create_customer(self, data):
        name = clean_text(data.get("name", ""), "نام مشتری", True)
        phone = clean_text(data.get("phone", ""), "شماره تماس", limit=60)
        email = clean_text(data.get("email", ""), "ایمیل", limit=150)
        address = clean_text(data.get("address", ""), "آدرس", limit=500)
        notes = clean_text(data.get("notes", ""), "توضیحات", limit=1000)

        return self.db.create_customer({
            "name": name,
            "phone": phone,
            "email": email,
            "address": address,
            "notes": notes,
        })

    def update_customer(self, customer_id, data):
        name = clean_text(data.get("name", ""), "نام مشتری", True)
        phone = clean_text(data.get("phone", ""), "شماره تماس", limit=60)
        email = clean_text(data.get("email", ""), "ایمیل", limit=150)
        address = clean_text(data.get("address", ""), "آدرس", limit=500)
        notes = clean_text(data.get("notes", ""), "توضیحات", limit=1000)

        return self.db.update_customer(customer_id, {
            "name": name,
            "phone": phone,
            "email": email,
            "address": address,
            "notes": notes,
        })

    def deactivate_customer(self, customer_id):
        return self.db.deactivate_customer(customer_id)