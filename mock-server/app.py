import json
from pathlib import Path

from flask import Flask, jsonify, request

app = Flask(__name__)

DATA_FILE = Path(__file__).resolve().parent / "data" / "customers.json"


def load_customers() -> list[dict]:
    with DATA_FILE.open("r", encoding="utf-8") as file:
        customers = json.load(file)
    return sorted(customers, key=lambda item: item["customer_id"])


@app.get("/api/health")
def health_check():
    return jsonify({"status": "healthy"}), 200


@app.get("/api/customers")
def list_customers():
    try:
        page = int(request.args.get("page", 1))
        limit = int(request.args.get("limit", 10))
    except ValueError:
        return jsonify({"error": "page and limit must be integers"}), 400

    if page < 1 or limit < 1:
        return jsonify({"error": "page and limit must be positive integers"}), 400

    customers = load_customers()
    total = len(customers)
    start = (page - 1) * limit
    end = start + limit

    return (
        jsonify(
            {
                "data": customers[start:end],
                "total": total,
                "page": page,
                "limit": limit,
            }
        ),
        200,
    )


@app.get("/api/customers/<customer_id>")
def get_customer(customer_id: str):
    customer = next(
        (item for item in load_customers() if item["customer_id"] == customer_id),
        None,
    )
    if customer is None:
        return jsonify({"error": "Customer not found"}), 404
    return jsonify(customer), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)

