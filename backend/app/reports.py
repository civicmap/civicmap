"""Raportările publice pentru hartă: GET /api/reports (T17).

View-ul din ArcGIS este privat (vezi feature_layer/README.md), deci îl citește backend-ul.
Filtrarea după status și ascunderea lui `user_id` sunt făcute de view.
"""

import uuid

import requests
from flask import Blueprint, abort, current_app, jsonify

bp = Blueprint("reports", __name__, url_prefix="/api/reports")

TIMEOUT_SECONDS = 15
OUT_FIELDS = ("GlobalID", "category", "status", "description", "created_at")


@bp.get("")
def list_public_reports():
    url = current_app.config.get("ARCGIS_VIEW_URL")
    key = current_app.config.get("ARCGIS_API_KEY")
    if not url or not key:
        abort(503, "Raportările nu sunt disponibile: lipsește configurarea ArcGIS.")
    try:
        features = _query_all(url, key)
    except (requests.RequestException, ValueError) as error:
        current_app.logger.error("Citirea view-ului ArcGIS a eșuat: %s", error)
        abort(502, "Raportările nu au putut fi citite din ArcGIS.")
    return jsonify(reports=[_report(f) for f in features if f.get("geometry")])


def _query_all(url, key):
    """Toate raportările din view; ArcGIS le dă în pagini."""
    features = []
    while True:
        # POST: cheia stă în body, nu în URL-uri care ajung în loguri.
        response = requests.post(
            f"{url.rstrip('/')}/query",
            data={
                "f": "json",
                "token": key,
                "where": "1=1",
                "outFields": ",".join(OUT_FIELDS),
                "outSR": 4326,
                "orderByFields": "OBJECTID",
                "resultOffset": len(features),
            },
            timeout=TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        body = response.json()
        # ArcGIS răspunde cu HTTP 200 și când cererea a eșuat.
        if "error" in body:
            error = body["error"]
            raise ValueError(f"[{error.get('code')}] {error.get('message')}")
        page = body.get("features", [])
        features += page
        if not page or not body.get("exceededTransferLimit"):
            return features


def _report(feature):
    attributes = feature["attributes"]
    return {
        # Aceeași formă ca report_global_id din status_history.
        "id": str(uuid.UUID(attributes["GlobalID"])),
        "category": attributes["category"],
        "status": attributes["status"],
        "description": attributes["description"],
        "created_at": attributes["created_at"],
        "longitude": feature["geometry"]["x"],
        "latitude": feature["geometry"]["y"],
    }
