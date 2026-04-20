import os

import requests
from flask import Blueprint, Response, jsonify, request

from app.rabbitmq_client import publish_billing_message

gateway_bp = Blueprint("gateway", __name__)


def _inventory_url(path):
    base = os.getenv("INVENTORY_API_URL", "http://127.0.0.1:8080")
    return f"{base}{path}"


def _proxy_inventory(path):
    try:
        resp = requests.request(
            method=request.method,
            url=_inventory_url(path),
            params=request.args,
            json=request.get_json(silent=True),
            timeout=10,
        )
    except requests.RequestException as exc:
        return jsonify({"error": f"inventory service unavailable: {exc}"}), 503

    headers = {
        key: value
        for key, value in resp.headers.items()
        if key.lower() not in {"content-length", "connection", "transfer-encoding"}
    }
    return Response(resp.content, status=resp.status_code, headers=headers)


@gateway_bp.route("/api/movies", methods=["GET", "POST", "DELETE"])
def movies():
    return _proxy_inventory("/api/movies")


@gateway_bp.route("/api/movies/<int:movie_id>", methods=["GET", "PUT", "DELETE"])
def movie_by_id(movie_id):
    return _proxy_inventory(f"/api/movies/{movie_id}")


@gateway_bp.post("/api/billing")
def post_billing():
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"error": "invalid or missing JSON body"}), 400

    required_fields = {"user_id", "number_of_items", "total_amount"}
    missing = [field for field in required_fields if field not in payload]
    if missing:
        return jsonify({"error": f"missing fields: {', '.join(missing)}"}), 400

    try:
        publish_billing_message(payload)
    except Exception as exc:
        return jsonify({"error": f"failed to publish message: {exc}"}), 503

    return jsonify({"message": "Message posted"}), 200
