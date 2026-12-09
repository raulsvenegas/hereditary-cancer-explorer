"""Shared tabs for the cancer and disease explorers."""

from html import escape

from flask import g, request, url_for


EXPLORER_TABS = (
    ("cancer.explorer", "Disease Overview", "Search diseases and scientific evidence"),
    (
        "disease_network.disease_network_page",
        "Interactive Network",
        "Explore gene-disease relationships",
    ),
)


def set_explorer_context(*, gene="", mondo="", source=""):
    """Map validated public selections to the filters each route supports."""
    shared = {"source": source} if source in ("ClinGen", "GenCC") else {}
    cancer_params = dict(shared)
    disease_params = dict(shared)

    if gene:
        disease_params["gene"] = gene

    if mondo:
        disease_params["disease"] = mondo

    if mondo or gene:
        cancer_params["q"] = mondo or gene

    g.explorer_context = {
        "cancer.explorer": cancer_params,
        "disease_network.disease_network_page": disease_params,
    }


def build_cancer_tabs():
    if request.endpoint not in {endpoint for endpoint, _, _ in EXPLORER_TABS}:
        return ""

    context = getattr(g, "explorer_context", {})
    tabs = []

    for endpoint, label, description in EXPLORER_TABS:
        content = (
            f'<span class="hce-tab-title">{escape(label)}</span>'
            f'<span class="hce-tab-description">{escape(description)}</span>'
        )

        if request.endpoint == endpoint:
            tabs.append(
                '<div class="hce-explorer-tab hce-explorer-tab-active" aria-current="page">'
                f'{content}</div>'
            )
        else:
            href = escape(url_for(endpoint, **context.get(endpoint, {})), quote=True)
            tabs.append(f'<a class="hce-explorer-tab" href="{href}">{content}</a>')

    return f"""
    <div class="hce-explorer-navigation">
        <nav class="hce-explorer-tabs" aria-label="Cancer and disease explorer">
            {"".join(tabs)}
        </nav>
    </div>
    """
