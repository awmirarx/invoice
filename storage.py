# storage.py
# اصل DIP (Dependency Inversion): این کلاس یک "قرارداد" یا "قالب" برای دیتابیسه.
# سرویس ما به این کلاس وابسته میشه، نه به SQLite. اگه فردا بخوایم MySQL بذاریم، فقط فایل sqlite عوض میشه.

class BaseStorage:
    """کلاس پدر برای دیتابیس‌ها"""

    def get_settings(self):
        raise NotImplementedError("باید در کلاس فرزند پیاده‌سازی شود")

    def update_settings(self, values):
        raise NotImplementedError("باید در کلاس فرزند پیاده‌سازی شود")

    def list_active_products(self):
        raise NotImplementedError("باید در کلاس فرزند پیاده‌سازی شود")

    def get_active_product(self, pid):
        raise NotImplementedError("باید در کلاس فرزند پیاده‌سازی شود")

    def create_product(self, name, price):
        raise NotImplementedError("باید در کلاس فرزند پیاده‌سازی شود")

    def update_product(self, pid, name, price):
        raise NotImplementedError("باید در کلاس فرزند پیاده‌سازی شود")

    def deactivate_product(self, pid):
        raise NotImplementedError("باید در کلاس فرزند پیاده‌سازی شود")

    def list_recent_invoices(self, limit=100):
        raise NotImplementedError("باید در کلاس فرزند پیاده‌سازی شود")

    def get_invoice(self, iid):
        raise NotImplementedError("باید در کلاس فرزند پیاده‌سازی شود")

    def save_invoice(self, header, lines):
        raise NotImplementedError("باید در کلاس فرزند پیاده‌سازی شود")
    def list_customers(self, query="", limit=500, offset=0):
        raise NotImplementedError

    def get_customer(self, customer_id):
        raise NotImplementedError

    def create_customer(self, data):
        raise NotImplementedError

    def update_customer(self, customer_id, data):
        raise NotImplementedError

    def deactivate_customer(self, customer_id):
        raise NotImplementedError