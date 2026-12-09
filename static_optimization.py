
"""Compressed delivery of approved public static assets."""

from pathlib import Path
from hashlib import sha256
from threading import Lock
from datetime import datetime, timezone

import gzip

from flask import request


PUBLIC_ASSETS = {

    "vendor/plotly-3b6e15d45dbb7fca.min.js":
        "application/javascript",

    "vendor/3Dmol-min.js":
        "application/javascript",

    "css/hce-theme.css":
        "text/css",

    "js/hce-motion.js":
        "application/javascript",

    "js/global-search.js":
        "application/javascript",

    "css/global-search.css":
        "text/css",

    "motion.js":
        "application/javascript",

    "motion.css":
        "text/css",

    "img/hce-dna-background.svg":
        "image/svg+xml"

}

IMMUTABLE_ASSETS = {
    "vendor/plotly-3b6e15d45dbb7fca.min.js"
}


def install_static_optimization(app):

    if app.extensions.get("hce_static_optimization"):
        return

    cache = {}
    lock = Lock()

    app.extensions["hce_static_optimization"] = cache

    root = Path(app.static_folder).resolve()


    def approved_asset():

        if request.endpoint != "static":
            return None

        filename = (
            request.view_args or {}
        ).get("filename")

        return (
            filename
            if filename in PUBLIC_ASSETS
            else None
        )


    def cache_policy(filename):

        if filename in IMMUTABLE_ASSETS:
            return "public, max-age=31536000, immutable"

        return "public, max-age=0, must-revalidate"


    def compressed_asset(filename):

        path = (root / filename).resolve()

        if not path.is_relative_to(root):
            raise ValueError("Invalid asset path")

        with lock:

            stat = path.stat()

            signature = (
                stat.st_mtime_ns,
                stat.st_ctime_ns,
                stat.st_size
            )

            previous = cache.get(filename)

            if previous and previous["signature"] == signature:
                return previous

            original = path.read_bytes()

            final_stat = path.stat()

            if signature != (
                final_stat.st_mtime_ns,
                final_stat.st_ctime_ns,
                final_stat.st_size
            ):
                raise OSError("Asset changed during read")

            compressed = gzip.compress(
                original,
                compresslevel=5,
                mtime=0
            )

            entry = {
                "signature": signature,
                "body": compressed,
                "etag": sha256(compressed).hexdigest(),
                "modified": stat.st_mtime
            }

            cache[filename] = entry

            return entry


    @app.before_request
    def deliver_compressed_asset():

        if app.config.get("STUDY_MODE", False):
            return None

        filename = approved_asset()

        if not filename:
            return None

        if request.method not in ("GET", "HEAD"):
            return None

        if any(
            request.headers.get(header)
            for header in (
                "Range",
                "If-Range",
                "If-Match",
                "If-Unmodified-Since"
            )
        ):
            return None

        accepts_gzip = (
            request.accept_encodings.quality("gzip")
            or 0
        ) > 0

        if not accepts_gzip:
            return None

        try:

            entry = compressed_asset(filename)

        except (OSError, ValueError):

            # Preserve Flask's normal static file handling.
            return None

        response = app.response_class(
            entry["body"],
            mimetype=PUBLIC_ASSETS[filename]
        )

        response.headers["Content-Encoding"] = "gzip"

        response.headers["Content-Length"] = str(
            len(entry["body"])
        )

        response.headers["Cache-Control"] = (
            cache_policy(filename)
        )

        response.vary.add("Accept-Encoding")

        response.set_etag(entry["etag"])

        response.last_modified = datetime.fromtimestamp(
            entry["modified"],
            timezone.utc
        )

        response.make_conditional(request)

        return response


    @app.after_request
    def static_cache_headers(response):

        if app.config.get("STUDY_MODE", False):
            return response

        filename = approved_asset()

        if not filename:
            return response

        if response.status_code in (200, 206, 304):

            response.vary.add("Accept-Encoding")

            response.headers["Cache-Control"] = (
                cache_policy(filename)
            )

        return response
