import time

import requests
from fastapi import Depends, FastAPI, HTTPException, Query
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from database import Base, engine, get_db
from models.customer import Customer
from services.ingestion import run_ingestion

app = FastAPI(title="Customer Pipeline Service")


def serialize_customer(customer: Customer) -> dict:
    return {
        "customer_id": customer.customer_id,
        "first_name": customer.first_name,
        "last_name": customer.last_name,
        "email": customer.email,
        "phone": customer.phone,
        "address": customer.address,
        "date_of_birth": (
            customer.date_of_birth.isoformat() if customer.date_of_birth else None
        ),
        "account_balance": (
            float(customer.account_balance)
            if customer.account_balance is not None
            else None
        ),
        "created_at": customer.created_at.isoformat() if customer.created_at else None,
    }


@app.on_event("startup")
def create_tables():
    retries = 10
    delay_seconds = 2

    for attempt in range(1, retries + 1):
        try:
            Base.metadata.create_all(bind=engine)
            return
        except OperationalError:
            if attempt == retries:
                raise
            time.sleep(delay_seconds)


@app.get("/api/health")
def health_check():
    return {"status": "healthy"}


@app.post("/api/ingest")
def ingest_customers(db: Session = Depends(get_db)):
    try:
        processed = run_ingestion(db=db, limit=10)
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail=f"Mock server error: {exc}") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {exc}") from exc

    return {"status": "success", "records_processed": processed}


@app.get("/api/customers")
def list_customers(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    total = db.query(Customer).count()
    offset = (page - 1) * limit

    customers = (
        db.query(Customer)
        .order_by(Customer.customer_id)
        .offset(offset)
        .limit(limit)
        .all()
    )

    return {
        "data": [serialize_customer(customer) for customer in customers],
        "total": total,
        "page": page,
        "limit": limit,
    }


@app.get("/api/customers/{customer_id}")
def get_customer(customer_id: str, db: Session = Depends(get_db)):
    customer = (
        db.query(Customer).filter(Customer.customer_id == customer_id).first()
    )
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")

    return serialize_customer(customer)
