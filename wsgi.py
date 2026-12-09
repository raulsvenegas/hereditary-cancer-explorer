"""Public production entry point for Hereditary Cancer Explorer."""

import os

from flask import abort, jsonify, request

# The cloud deployment never enables study mode.

os.environ["HCE_PUBLIC_DEPLOYMENT"] = "1"

required = (
    "HCE_DB_HOST",
    "HCE_DB_USER",
    "HCE_DB_PASSWORD",
    "HCE_DB_NAME"
)

missing = [
    name for name in required
    if not os.environ.get(name)
]

if missing:

    raise RuntimeError(
        "Missing production configuration: "
        + ", ".join(missing)
    )

from app import app
from db import fetch_rows

app.config.update(
    STUDY_MODE=False,
    STUDY_PASSWORD=None,
    DB_PASSWORD=os.environ["HCE_DB_PASSWORD"],
    DEBUG=False,
    TESTING=False
)


@app.before_request
def protect_public_deployment():

    if (
        request.path.startswith("/study/")
        or request.path in (
            "/study",
            "/classification",
            "/variant",
            "/variant-image"
        )
    ):
        abort(404)


@app.get("/healthz")
def production_health():

    try:

        result = fetch_rows(
            app.config["DB_PASSWORD"],
            "SELECT COUNT(*) AS total FROM genes"
        )

        if not result or result[0]["total"] == 0:
            return jsonify(status="not_ready"), 503

        return jsonify(status="ok"), 200

    except Exception:

        return jsonify(status="not_ready"), 503
