# router.py
# اصل OCP: این کلاس برای توسعه باز است (میشه مسیر جدید اضافه کرد)
# ولی برای تغییر بسته است (لازم نیست کدهای داخلش رو تغییر بدیم).

class Router:
    def __init__(self):
        self.routes = {}

    def add_route(self, method, path, handler):
        self.routes[(method, path)] = handler

    def dispatch(self, method, path, data, service):
        # 1. چک کردن مسیرهای دقیق (مثل /api/products)
        if (method, path) in self.routes:
            return self.routes[(method, path)](data, service)

        # 2. چک کردن مسیرهای پارامتردار (مثل /api/products/5)
        if path.startswith("/api/products/") and method in ["PUT", "DELETE"]:
            pid = int(path.split("/")[-1])
            return self.routes[(method, "/api/products/{id}")](data, service, pid)

        if path.startswith("/api/invoices/") and method == "GET":
            iid = int(path.split("/")[-1])
            return self.routes[(method, "/api/invoices/{id}")](data, service, iid)
        
        # Customer detail, update and deactivate
        if path.startswith("/api/customers/"):
            cid = int(path.split("/")[-1])

            if method == "GET":
                return self.routes[(method, "/api/customers/{id}")](data, service, cid)

            if method == "PUT":
                return self.routes[(method, "/api/customers/{id}")](data, service, cid)

            if method == "DELETE":
                return self.routes[(method, "/api/customers/{id}")](data, service, cid)

        raise LookupError("مسیر پیدا نشد.")