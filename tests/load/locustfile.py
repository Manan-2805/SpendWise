# tests/load/locustfile.py
"""Mixed Locust workload for verified synthetic accounts in a disposable stack."""

import os
import random
from datetime import date, timedelta
from itertools import count
from typing import Any
from uuid import uuid4

from locust import HttpUser, between, task
from locust.exception import StopUser

user_numbers = count(1)


def amount() -> str:
    cents = random.randint(500, 50_000)
    return f"{cents // 100}.{cents % 100:02d}"


class SpendWiseBaseUser(HttpUser):
    """Base class providing shared login, category loading, and utility logic."""

    abstract = True
    wait_time = between(1, 3)

    def on_start(self) -> None:
        self.categories: list[dict[str, Any]] = []
        self.transactions: list[dict[str, Any]] = []
        prefix = os.getenv("SPENDWISE_LOCUST_PREFIX", "capacity_user_")
        offset = int(os.getenv("SPENDWISE_LOCUST_FIRST_USER", "0"))
        if not self.execute_login(f"{prefix}{offset + next(user_numbers)}@example.com"):
            raise StopUser()
        self.load_categories()

    def load_categories(self) -> None:
        """Fetch categories available to the authenticated user."""
        with self.client.get("/api/v1/categories/", catch_response=True) as response:
            if response.status_code == 200:
                response.success()
                self.categories = response.json()
            else:
                response.failure(f"Category list HTTP {response.status_code}")

    def execute_login(self, email: str) -> bool:
        """Helper to login as a pre-seeded user (password: SecurePassword123!)."""
        payload = {"email": email, "password": "SecurePassword123!"}
        with self.client.post(
            "/api/v1/auth/login", json=payload, catch_response=True
        ) as response:
            if response.status_code == 200:
                response.success()
                # Cookies are automatically stored in the HTTP client session
                return True
            else:
                response.failure(f"Login HTTP {response.status_code}")
                return False


class SpendWiseStandardUser(SpendWiseBaseUser):
    """Standard transactional user creating categories and transactions."""

    weight = 3

    # --- Categories Tasks ---

    @task(3)
    def list_categories(self) -> None:
        self.client.get("/api/v1/categories/")

    @task(1)
    def create_category(self) -> None:
        types = ["income", "expense", "both"]
        cat_payload = {
            "name": f"Load {uuid4().hex[:12]}",
            "description": "Synthetic load test category",
            "icon": "food",
            "color": "#FF6B6B",
            "type": random.choice(types),
        }
        with self.client.post(
            "/api/v1/categories/", json=cat_payload, catch_response=True
        ) as response:
            if response.status_code == 201:
                response.success()
                self.categories.append(response.json())
            else:
                response.failure(f"Create category failed: {response.text}")

    # --- Transactions Tasks ---

    @task(15)
    def list_transactions(self) -> None:
        params = {
            "page": random.randint(1, 2),
            "per_page": 20,
            "sort_by": random.choice(["transaction_date", "amount"]),
            "sort_order": "desc",
        }
        self.client.get("/api/v1/transactions/", params=params)

    @task(10)
    def create_transaction(self) -> None:
        if not self.categories:
            return

        category = random.choice(self.categories)
        t_type = "expense" if category["type"] == "both" else category["type"]
        payload = {
            "amount": amount(),
            "description": "Synthetic load test purchase",
            "transaction_date": date.today().isoformat(),
            "category_id": category["id"],
            "type": t_type,
            "notes": "Load test standard transaction",
            "tags": [t_type, "load-test"],
        }

        with self.client.post(
            "/api/v1/transactions/", json=payload, catch_response=True
        ) as response:
            if response.status_code == 201:
                response.success()
                self.transactions.append(response.json())
            else:
                response.failure(f"Create transaction failed: {response.text}")

    @task(4)
    def update_transaction(self) -> None:
        if not self.transactions:
            return
        tx = random.choice(self.transactions)
        payload = {"amount": amount()}
        with self.client.patch(
            f"/api/v1/transactions/{tx['id']}",
            name="/api/v1/transactions/[id]",
            json=payload,
            catch_response=True,
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Update transaction failed: {response.text}")

    @task(2)
    def delete_transaction(self) -> None:
        if not self.transactions:
            return
        tx = self.transactions.pop(random.randint(0, len(self.transactions) - 1))
        with self.client.delete(
            f"/api/v1/transactions/{tx['id']}",
            name="/api/v1/transactions/[id]",
            catch_response=True,
        ) as response:
            if response.status_code == 204:
                response.success()
            else:
                response.failure(f"Delete transaction failed: {response.text}")


class SpendWiseReportHeavyUser(SpendWiseBaseUser):
    """Read-only user querying dashboard reports on seeded high-volume data."""

    weight = 1

    @task(10)
    def get_monthly_summary(self) -> None:
        year = date.today().year
        month = random.randint(1, 12)
        self.client.get(
            f"/api/v1/reports/monthly-summary?year={year}&month={month}",
            name="/api/v1/reports/monthly-summary",
        )

    @task(10)
    def get_category_breakdown(self) -> None:
        date_to = date.today()
        date_from = date_to - timedelta(days=90)
        self.client.get(
            f"/api/v1/reports/category-breakdown?date_from={date_from}&date_to={date_to}&type=expense",
            name="/api/v1/reports/category-breakdown",
        )

    @task(10)
    def get_balance_trend(self) -> None:
        date_to = date.today()
        date_from = date_to - timedelta(days=180)
        self.client.get(
            f"/api/v1/reports/balance-trend?date_from={date_from}&date_to={date_to}",
            name="/api/v1/reports/balance-trend",
        )

    @task(5)
    def list_transactions_historical(self) -> None:
        """Query large history list."""
        self.client.get("/api/v1/transactions/?page=1&per_page=50")

    @task(1)
    def check_health(self) -> None:
        self.client.get("/api/v1/health/live")
        self.client.get("/api/v1/health/ready")
