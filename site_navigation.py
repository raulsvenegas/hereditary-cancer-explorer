
"""Shared navigation for Hereditary Cancer Explorer."""

import re

from html import escape
from urllib.parse import urlencode

from flask import current_app, g, request

from cancer_navigation import build_cancer_tabs


# ==========================================
# 1. NAVIGATION CATALOGUE
# ==========================================

PUBLIC_LINKS = [('Home', '/'), ('Gene Profile', '/science'), ('Genome', '/genome'), ('Proteins', '/protein'), ('Coordinate Mapper', '/coordinates'), ('Molecular 3D', '/molecular'), ('Cancer & Disease', '/cancer'), ('Literature', '/literature'), ('Original Research', '/research')]

STUDY_LINKS = [('Study Dashboard', '/study/research'), ('Study Variants', '/study/molecular'), ('Classification', '/classification'), ('Study Literature', '/study/literature')]

SUPPORT_LINKS = [
    ("About", "/about"),
    ("Help", "/help"),
    ("Contact", "/contact"),
    ("API", "/api")
]

GENE_ROUTES = {'/cancer', '/coordinates', '/diseases', '/genome', '/literature', '/molecular', '/protein', '/science', '/study/literature'}

PROTEIN_ROUTES = {
    "/protein",
    "/coordinates",
    "/molecular"
}


# ==========================================
# 2. PRESERVE PUBLIC REFERENCE CONTEXT
# ==========================================

def get_context():
    from navigation_context import selected_context
    selected = selected_context()
    if selected is not None:
        return selected


    gene = request.args.get(
        "gene", ""
    ).strip().upper()

    accession = request.args.get(
        "accession", ""
    ).strip().upper()

    if not re.fullmatch(
        r"[A-Z0-9][A-Z0-9-]{0,39}",
        gene
    ):
        gene = ""

    if not re.fullmatch(
        r"[A-Z0-9]{6,10}",
        accession
    ):
        accession = ""

    return gene, accession


def build_link(label, path, gene, accession):

    params = {}

    if path == "/cancer" and request.path == "/diseases":
        params.update(getattr(g, "explorer_context", {}).get("cancer.explorer", {}))
    elif gene and path in GENE_ROUTES:
        params["gene"] = gene

    if gene and accession and path in PROTEIN_ROUTES:

        params["accession"] = accession

    from navigation_context import navigation_params
    params.update(navigation_params(path))

    # Global Cancer navigation opens the general explorer.
    # Contextual disease links retain their own parameters.
    if path == "/cancer":
        params.clear()

    href = request.script_root + path

    if params:

        href += "?" + urlencode(params)

    active = request.path == path or (
        path == "/cancer" and request.path == "/diseases"
    )

    css_class = (
        "hce-link hce-active"
        if active else "hce-link"
    )

    aria = (
        ' aria-current="page"'
        if active else ""
    )

    return (
        f'<a class="{css_class}" '
        f'href="{escape(href, quote=True)}"'
        f'{aria}>'
        f'{escape(label)}</a>'
    )


# ==========================================
# 3. SHARED NAVIGATION DESIGN
# ==========================================

NAV_CSS = """
<style id="hce-navigation-style">

#hce-global-nav {

    display: block !important;
    position: relative !important;

    box-sizing: border-box;
    width: 100%;

    margin: 0 !important;
    padding: 18px 5%;

    background: #103747 !important;
    color: white;

    font-family: Arial, sans-serif;

    border: none;
    border-bottom: 3px solid #087f83;

    box-shadow: none;
    text-align: left;
    line-height: 1.5;
}

#hce-global-nav * {

    box-sizing: border-box;
}

#hce-global-nav .hce-top {

    display: flex !important;

    align-items: center;
    justify-content: space-between;

    flex-wrap: wrap;

    gap: 12px;

    margin: 0 0 18px 0;
    padding: 0;

    width: 100%;
}

#hce-global-nav a.hce-brand {

    display: inline-block !important;

    background: transparent !important;
    color: white !important;

    font-size: 21px;
    font-weight: bold;

    text-decoration: none !important;

    border: none !important;
    box-shadow: none !important;

    margin: 0 !important;
    padding: 0 !important;

    width: auto;
}

#hce-global-nav a.hce-brand:hover {

    color: #93d9d7 !important;
}

#hce-global-nav .hce-mode {

    display: inline-block;

    background: rgba(255,255,255,0.10);

    color: white;

    border: 1px solid rgba(255,255,255,0.20);

    padding: 6px 12px;

    border-radius: 20px;

    font-size: 12px;
    font-weight: normal;
}

#hce-global-nav .hce-links {

    display: flex !important;

    flex-wrap: wrap;

    align-items: center;
    justify-content: flex-start;

    width: 100%;

    gap: 6px;
}

#hce-global-nav a.hce-link {

    display: inline-block !important;

    background: transparent !important;
    color: #e0f1f3 !important;

    border: none !important;
    box-shadow: none !important;

    text-decoration: none !important;

    padding: 9px 12px !important;
    margin: 0 !important;

    border-radius: 6px;

    font-size: 14px;
    font-weight: normal;

    width: auto;
    min-width: 0;

    cursor: pointer;

    transition:
        background-color 0.18s ease,
        color 0.18s ease,
        transform 0.18s ease;
}

#hce-global-nav a.hce-link:hover,
#hce-global-nav a.hce-link:focus-visible {

    background: rgba(255,255,255,0.12) !important;

    color: white !important;

    transform: translateY(-1px);
}

#hce-global-nav a.hce-active,
#hce-global-nav a.hce-active:hover {

    background: #087f83 !important;

    color: white !important;

    font-weight: bold;

    transform: none;
}

#hce-global-nav a:focus-visible {

    outline: 2px solid #93d9d7 !important;

    outline-offset: 3px;
}

#hce-global-nav .hce-secondary {

    margin-top: 12px;
    padding-top: 10px;

    border-top: 1px solid rgba(255,255,255,0.15);
}

#hce-global-nav .hce-label {

    color: #93d9d7;

    font-size: 12px;
    font-weight: bold;

    padding: 8px;
}

#hce-global-nav .hce-context {

    color: #b4d7dc;

    font-size: 13px;

    margin-top: 12px;
}


/* ==========================================
   RESPONSIVE NAVIGATION
   ========================================== */

@media (max-width: 700px) {

    #hce-global-nav {

        padding: 15px;
    }

    #hce-global-nav a.hce-brand {

        font-size: 18px;
    }

    #hce-global-nav a.hce-link {

        font-size: 13px;

        padding: 8px !important;
    }

    #hce-global-nav .hce-top {

        gap: 10px;
    }
}


/* ==========================================
   REDUCED MOTION ACCESSIBILITY
   ========================================== */

@media (prefers-reduced-motion: reduce) {

    #hce-global-nav a.hce-link {

        transition: none !important;

        transform: none !important;
    }
}

</style>
"""


# ==========================================
# 4. BUILD GLOBAL NAVIGATION
# ==========================================

def build_navigation():

    from global_search import build_search_button

    study_mode = bool(
        current_app.config.get("STUDY_MODE", False)
    )

    gene, accession = get_context()

    public = "".join(
        build_link(label, path, gene, accession)
        for label, path in PUBLIC_LINKS
    )

    support = "".join(
        build_link(label, path, "", "")
        for label, path in SUPPORT_LINKS
    )

    private = ""

    if study_mode:

        study_links = "".join(
            build_link(label, path, "", "")
            for label, path in STUDY_LINKS
        )

        private = f"""
        <div class="hce-links hce-private-links"
             role="group" aria-label="Private research">

            <span class="hce-label">
                PRIVATE RESEARCH
            </span>

            {study_links}

        </div>
        """

    context = ""

    if gene:

        label = escape(gene)

        if accession:
            label += " &middot; " + escape(accession)

        context = f"""
        <span class="hce-context"
              aria-label="Requested reference context">

            <svg viewBox="0 0 24 24"
                 fill="none"
                 stroke="currentColor"
                 stroke-width="1.6"
                 stroke-linecap="round"
                 aria-hidden="true">

                <path d="M4 4c12 0 4 16 16 16"/>
                <path d="M20 4C8 4 16 20 4 20"/>
                <path d="M8 5l8 8M8 11l8 8M8 19l8-8"/>

            </svg>

            <span>{label}</span>

        </span>
        """

    mode = (
        "Research study mode"
        if study_mode
        else "Public reference mode"
    )

    home = escape(
        request.script_root + "/",
        quote=True
    )

    return f"""
    <nav id="hce-global-nav"
         class="hce-compact"
         data-hce-page="{escape(request.path, quote=True)}"
         aria-label="Global navigation">

        <div class="hce-top">

            <a class="hce-brand" href="{home}">
                Hereditary Cancer Explorer
            </a>

            <div class="hce-top-meta">

                {build_search_button()}

                {context}

                <span class="hce-mode">
                    {mode}
                </span>

            </div>

        </div>

        <div class="hce-links hce-public-links">

            {public}

        </div>

        <div class="hce-secondary hce-bottom">

            {private}

            <div class="hce-links hce-support-links"
                 role="group" aria-label="Support and resources">

                {support}

            </div>

        </div>

    </nav>
    """


# ==========================================
# 5. AUTOMATIC HTML INTEGRATION
# ==========================================

def install_navigation(app):

    if app.extensions.get("hce_navigation"):

        return

    from global_search import install_global_search
    install_global_search(app)

    app.extensions["hce_navigation"] = True

    @app.after_request
    def inject_navigation(response):

        # Never modify API responses, images,
        # downloads or streamed content.


        # HCE PLOTLY CACHE 125.2.2

        if (
            request.endpoint == "static"
            and (request.view_args or {}).get("filename")
                == "vendor/plotly-3b6e15d45dbb7fca.min.js"
            and response.status_code in (200, 206, 304)
        ):

            response.headers["Cache-Control"] = (
                "public, max-age=31536000, immutable"
            )

            return response


        if response.mimetype != "text/html":

            return response

        if response.status_code not in (200, 404):

            return response

        if response.direct_passthrough:

            return response

        if response.is_streamed:

            return response

        if response.headers.get("Content-Encoding"):

            return response

        if "attachment" in response.headers.get(
            "Content-Disposition", ""
        ).lower():

            return response

        html = response.get_data(as_text=True)

        if 'id="hce-global-nav"' in html:

            return response

        body = re.search(
            r"<body\b[^>]*>",
            html,
            re.IGNORECASE
        )

        if body is None:

            return response

        from navigation_context import prepare_navigation_context
        prepare_navigation_context(html)

        navigation = build_navigation() + build_cancer_tabs()

        from flask import url_for

        theme_url = escape(
            url_for("static", filename="css/hce-theme.css"),
            quote=True
        )

        motion_url = escape(url_for("static", filename="js/hce-motion.js"), quote=True)
        from global_search import build_search_assets
        shared_css = (
            NAV_CSS
            + f'<link rel="stylesheet" href="{theme_url}?v=12485">'
            + f'<script defer src="{motion_url}?v=12485"></script>'
            + build_search_assets()
        )

        html = (
            html[:body.end()]
            + navigation
            + html[body.end():]
        )

        if re.search(
            r"</head\s*>",
            html,
            re.IGNORECASE
        ):

            html = re.sub(
                r"</head\s*>",
                lambda match: shared_css + match.group(0),
                html,
                count=1,
                flags=re.IGNORECASE
            )

        else:

            html = shared_css + html

        response.set_data(html)

        if "ETag" in response.headers:

            del response.headers["ETag"]

        if current_app.config.get("STUDY_MODE"):

            response.headers["Cache-Control"] = (
                "private, no-store, max-age=0"
            )

            response.headers["Referrer-Policy"] = (
                "no-referrer"
            )

            response.headers["X-Robots-Tag"] = (
                "noindex, nofollow"
            )

        return response

# HCE LITERATURE NAVIGATION 125.4.1.11
