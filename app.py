# app.py
# این فایل فقط برای "سیم‌کشی" قطعات به همدیگه است (Wiring).

import argparse
from http.server import ThreadingHTTPServer
from pathlib import Path

from validators import clean_text, money
from sqlite_storage import SQLiteStorage
from service import InvoiceService
from router import Router
from http_handler import AppHandler

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "data" / "invoices.sqlite3"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    # 1. تزریق وابستگی (اصل DIP)
    db = SQLiteStorage(DB_PATH)
    service = InvoiceService(db)
    router = Router()

    # 2. تعریف توابع مسیرها
    def route_bootstrap(data, s):
        return s.get_bootstrap_data()

    def route_update_settings(data, s):
        return s.update_settings(data)

    def route_create_invoice(data, s):
        return s.create_invoice(data)

    def route_create_product(data, s):
        name = clean_text(data.get("name"), "نام محصول", True)
        price = money(data.get("price"))
        return s.db.create_product(name, price)

    def route_update_product(data, s, pid):
        name = clean_text(data.get("name"), "نام محصول", True)
        price = money(data.get("price"))
        if not s.db.update_product(pid, name, price):
            raise LookupError("محصول پیدا نشد.")
        return {"id": pid, "name": name, "price": price}

    def route_delete_product(data, s, pid):
        if not s.db.deactivate_product(pid):
            raise LookupError("محصول پیدا نشد.")
        return {"ok": True}

    def route_get_invoice(data, s, iid):
        inv = s.db.get_invoice(iid)
        if not inv: raise LookupError("فاکتور پیدا نشد.")
        return inv

    # 3. اضافه کردن مسیرها (اصل OCP)
    router.add_route("GET", "/api/bootstrap", route_bootstrap)
    router.add_route("POST", "/api/settings", route_update_settings)
    router.add_route("POST", "/api/invoices", route_create_invoice)
    router.add_route("POST", "/api/products", route_create_product)

    # مسیرهای پارامتردار
    router.add_route("PUT", "/api/products/{id}", route_update_product)
    router.add_route("DELETE", "/api/products/{id}", route_delete_product)
    router.add_route("GET", "/api/invoices/{id}", route_get_invoice)

    # 4. تزریق به وب‌سرور
    AppHandler.router = router
    AppHandler.service = service
    AppHandler.static_root = ROOT / "static"

    # 5. اجرا
    print(f"Invoice demo: http://127.0.0.1:{args.port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", args.port), AppHandler).serve_forever()


if __name__ == "__main__":
    main()