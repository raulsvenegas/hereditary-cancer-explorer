
"""Lossless HTTP compression for public scientific responses."""

import gzip

from flask import request


COMPRESSIBLE = {
    "text/html",
    "text/plain",
    "text/css",
    "text/javascript",
    "application/javascript",
    "application/json",
    "application/xml",
    "image/svg+xml"
}

MINIMUM_SIZE = 1024
COMPRESSION_LEVEL = 5


def install_http_compression(app):

    if app.extensions.get("hce_http_compression"):
        return

    app.extensions["hce_http_compression"] = True

    from static_optimization import install_static_optimization
    install_static_optimization(app)

    @app.after_request
    def compress_public_response(response):

        if request.endpoint == "static":
            return response


        # Never compress private research responses.

        if app.config.get("STUDY_MODE", False):
            return response

        if response.headers.get("Set-Cookie"):
            return response

        if response.cache_control.no_transform:
            return response

        if response.headers.get("Content-Encoding"):
            return response

        if request.headers.get("Range"):
            return response

        if response.headers.get("Content-Range"):
            return response

        accepts_gzip = (
            request.accept_encodings.quality("gzip") or 0
        ) > 0

        # Preserve conditional request behaviour.

        if response.status_code == 304:

            response.vary.add("Accept-Encoding")

            if accepts_gzip:

                etag, weak = response.get_etag()

                if etag:
                    response.set_etag(etag, weak=True)

            return response

        if response.status_code != 200:
            return response

        if response.mimetype not in COMPRESSIBLE:
            return response

        if response.direct_passthrough or response.is_streamed:
            return response

        if response.headers.get(
            "Content-Disposition", ""
        ).lower().startswith("attachment"):
            return response

        if request.method == "HEAD":
            response.vary.add("Accept-Encoding")
            return response

        raw = response.get_data()

        if len(raw) < MINIMUM_SIZE:
            return response

        response.vary.add("Accept-Encoding")

        if not accepts_gzip:
            return response

        compressed = gzip.compress(
            raw,
            compresslevel=COMPRESSION_LEVEL,
            mtime=0
        )

        if len(compressed) >= len(raw):
            return response

        response.set_data(compressed)

        response.headers["Content-Encoding"] = "gzip"

        response.headers["Content-Length"] = str(
            len(compressed)
        )

        etag, weak = response.get_etag()

        if etag:
            response.set_etag(etag, weak=True)

        return response
