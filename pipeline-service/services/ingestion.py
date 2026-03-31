import os
from datetime import date, datetime
from decimal import Decimal

import requests
from sqlalchemy.orm import Session

from models.customer import Customer

MOCK_SERVER_URL = os.getenv("MOCK_SERVER_URL", "http://localhost:5000")


def fetch_customer_page(page: int, limit: int) -> dict:
    response = requests.get(
        f"{MOCK_SERVER_URL}/api/customers",
        params={"page": page, "limit": limit},
        timeout=10,
    )
    response.raise_for_status()
    return response.json()


def _fetch_all_customers_plain(limit: int = 10) -> list[dict]:
    all_customers: list[dict] = []
    page = 1

    while True:
        payload = fetch_customer_page(page=page, limit=limit)
        batch = payload.get("data", [])
        total = payload.get("total", 0)

        if not batch:
            break

        all_customers.extend(batch)

        if len(all_customers) >= total:
            break

        page += 1

    return all_customers


def fetch_all_customers(limit: int = 10) -> list[dict]:
    try:
        import dlt

        @dlt.resource(name="customers")
        def customer_resource():
            page = 1
            while True:
                payload = fetch_customer_page(page=page, limit=limit)
                batch = payload.get("data", [])
                total = payload.get("total", 0)

                if not batch:
                    break

                for customer in batch:
                    yield customer

                if page * limit >= total:
                    break

                page += 1

        return list(customer_resource())
    except Exception:
        return _fetch_all_customers_plain(limit=limit)


def parse_date(value: str | None) -> date | None:
    if not value:
        return None
    return datetime.strptime(value, "%Y-%m-%d").date()


def parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value)


def normalize_customer(raw_customer: dict) -> dict:
    return {
        "customer_id": raw_customer["customer_id"],
        "first_name": raw_customer["first_name"],
        "last_name": raw_customer["last_name"],
        "email": raw_customer["email"],
        "phone": raw_customer.get("phone"),
        "address": raw_customer.get("address"),
        "date_of_birth": parse_date(raw_customer.get("date_of_birth")),
        "account_balance": (
            Decimal(str(raw_customer["account_balance"]))
            if raw_customer.get("account_balance") is not None
            else None
        ),
        "created_at": parse_datetime(raw_customer.get("created_at")),
    }


def upsert_customers(db: Session, customers: list[dict]) -> int:
    processed = 0
    session_cache: dict[str, Customer] = {}

    try:
        for raw_customer in customers:
            customer_data = normalize_customer(raw_customer)
            customer_id = customer_data["customer_id"]

            customer = session_cache.get(customer_id)
            if customer is None:
                customer = db.get(Customer, customer_id)
                if customer is None:
                    customer = Customer(customer_id=customer_id)
                    db.add(customer)
                session_cache[customer_id] = customer

            for field_name, value in customer_data.items():
                setattr(customer, field_name, value)

            processed += 1
        db.commit()
    except Exception:
        db.rollback()
        raise

    return processed


def run_ingestion(db: Session, limit: int = 10) -> int:
    customers = fetch_all_customers(limit=limit)
    return upsert_customers(db, customers)
