
import re

from html.parser import HTMLParser
from urllib.parse import urlsplit, parse_qsl

from flask import g, request


PUBLIC_ROUTES = {
    "/science",
    "/genome",
    "/protein",
    "/coordinates",
    "/molecular"
}

ROUTE_KEYS = {
    "/science": {"gene"},
    "/genome": {"gene", "transcript"},
    "/protein": {"gene", "accession", "feature_type"},
    "/coordinates": {
        "gene", "accession", "transcript",
        "local_transcript", "protein", "position"
    },
    "/molecular": {
        "gene", "accession", "model", "position",
        "origin_protein", "origin_position"
    }
}

PATTERNS = {
    "gene": r"[A-Z0-9][A-Z0-9-]{0,39}",
    "accession": r"[A-Z0-9]{6,10}",
    "transcript": r"ENST\d+(?:\.\d+)?",
    "local_transcript": r"ENST\d+(?:\.\d+)?",
    "protein": r"ENSP\d+(?:\.\d+)?",
    "origin_protein": r"ENSP\d+(?:\.\d+)?",
    "position": r"[1-9]\d{0,6}",
    "origin_position": r"[1-9]\d{0,6}",
    "model": r"AF-[A-Z0-9]{6,10}-F[1-9]\d*",
    "feature_type": r"[A-Za-z0-9_ -]{1,60}"
}


def valid(key, value):

    return bool(
        key in PATTERNS
        and re.fullmatch(
            PATTERNS[key],
            str(value or "")
        )
    )


def same_reference(first, second):

    if not first or not second:
        return False

    if "." in first and "." in second:
        return first == second

    return first.split(".")[0] == second.split(".")[0]


class ReferencePageParser(HTMLParser):

    def __init__(self, route, root=""):

        super().__init__(convert_charrefs=True)

        self.route = route
        self.root = root

        self.in_form = False
        self.select = None
        self.option = None
        self.anchor = None

        self.fields = {}
        self.links = []


    def save_field(self, name, value):

        if valid(name, value):

            self.fields.setdefault(
                name, set()
            ).add(value)


    def handle_starttag(self, tag, attrs):

        attrs = dict(attrs)

        if tag == "form":

            action = urlsplit(
                attrs.get("action") or ""
            )

            self.in_form = (
                attrs.get("method", "get").lower() == "get"
                and not action.scheme
                and not action.netloc
                and action.path in {
                    "",
                    self.route,
                    self.root + self.route
                }
            )

        elif tag == "select" and self.in_form:

            name = attrs.get("name", "")

            if (
                name in PATTERNS
                and "disabled" not in attrs
                and "multiple" not in attrs
            ):

                self.select = {
                    "name": name,
                    "options": []
                }

        elif tag == "option" and self.select is not None:

            self.option = {
                "value": attrs.get("value"),
                "selected": "selected" in attrs,
                "disabled": "disabled" in attrs,
                "text": ""
            }

        elif tag == "input" and self.in_form:

            name = attrs.get("name", "")

            if (
                name == "position"
                and "disabled" not in attrs
            ):

                self.save_field(
                    name,
                    attrs.get("value", "")
                )

        elif tag == "a" and attrs.get("href"):

            self.anchor = {
                "href": attrs["href"],
                "text": ""
            }


    def handle_data(self, data):

        if self.option is not None:
            self.option["text"] += data

        if self.anchor is not None:
            self.anchor["text"] += data


    def handle_endtag(self, tag):

        if tag == "option" and self.option is not None:

            if self.select is not None:

                self.select["options"].append(
                    self.option
                )

            self.option = None

        elif tag == "select" and self.select is not None:

            options = self.select["options"]

            selected = [
                option for option in options
                if option["selected"]
            ]

            if not selected and options:
                selected = options[:1]

            if len(selected) == 1:

                option = selected[0]

                if not option["disabled"]:

                    value = option["value"]

                    if value is None:
                        value = option["text"].strip()

                    self.save_field(
                        self.select["name"],
                        value
                    )

            self.select = None
            self.option = None

        elif tag == "form":

            self.in_form = False

        elif tag == "a" and self.anchor is not None:

            self.links.append(self.anchor)

            self.anchor = None


    def selected_fields(self):

        return {
            key: next(iter(values))
            for key, values in self.fields.items()
            if len(values) == 1
        }


def explicit_destination(anchor, root, route):

    href = urlsplit(anchor["href"])

    # Only existing internal, relative reference links.

    if href.scheme or href.netloc:
        return None

    if href.path != root + route:
        return None

    if href.fragment not in ("", "residue-result"):
        return None

    params = {}

    for key, value in parse_qsl(
        href.query,
        keep_blank_values=True
    ):

        if (
            key in params
            or key not in ROUTE_KEYS[route]
            or not valid(key, value)
        ):
            return None

        params[key] = value

    return params


def compatible_link(source, target, fields, params, label):

    if params.get("gene") != fields.get("gene"):
        return False

    if (
        fields.get("accession")
        and params.get("accession")
        and fields["accession"] != params["accession"]
    ):
        return False


    # Genome -> validated coordinate reference.

    if source == "/genome" and target == "/coordinates":

        selected = fields.get("transcript")

        linked = (
            params.get("local_transcript")
            or params.get("transcript")
        )

        return same_reference(selected, linked)


    # Coordinate reference -> corresponding genomic transcript.

    if source == "/coordinates" and target == "/genome":

        return (
            bool(params.get("transcript"))
            and "local transcript" in label
        )


    # Coordinate reference -> mapped canonical residue.
    # Reuse the existing link, not a calculated guess.

    if source == "/coordinates" and target == "/molecular":

        if not all(
            params.get(key)
            for key in ("accession", "model", "position")
        ):
            return False

        if (
            fields.get("protein")
            and fields.get("position")
            and params.get("origin_protein")
            and params.get("origin_position")
        ):

            return (
                same_reference(
                    fields["protein"],
                    params["origin_protein"]
                )
                and fields["position"] == params["origin_position"]
            )

        return False


    # Molecular -> original coordinate reference.

    if source == "/molecular" and target == "/coordinates":

        return (
            bool(params.get("protein"))
            and bool(params.get("position"))
            and any(
                word in label
                for word in ("return", "origin", "original")
            )
        )


    return False


def collect_context(html, source, root=""):

    parser = ReferencePageParser(source, root)

    parser.feed(html)
    parser.close()

    fields = parser.selected_fields()

    gene = fields.get("gene", "")

    if not gene:
        return {}

    targets = {}

    for target in PUBLIC_ROUTES:

        params = {"gene": gene}

        if (
            target in {"/protein", "/coordinates", "/molecular"}
            and fields.get("accession")
        ):

            params["accession"] = fields["accession"]


        # Preserve the current explorer's explicit selection.

        if target == source:

            for key in ROUTE_KEYS[target]:

                if key in fields:
                    params[key] = fields[key]


        # Reuse unique, compatible scientific reference links.

        candidates = {}

        for anchor in parser.links:

            linked = explicit_destination(
                anchor, root, target
            )

            if not linked:
                continue

            label = " ".join(
                anchor["text"].casefold().split()
            )

            if compatible_link(
                source, target, fields, linked, label
            ):

                identity = tuple(
                    sorted(linked.items())
                )

                candidates[identity] = linked

        if len(candidates) == 1:

            params.update(
                next(iter(candidates.values()))
            )

        # Multiple alternatives are deliberately not resolved
        # automatically. The original scientific links remain.

        targets[target] = params

    return {
        "gene": gene,
        "accession": fields.get("accession", ""),
        "targets": targets
    }


def prepare_navigation_context(html):

    g.hce_reference_context = {}

    # Never read private variant forms or private identifiers.

    if request.path not in PUBLIC_ROUTES:
        return

    g.hce_reference_context = collect_context(
        html,
        request.path,
        request.script_root
    )


def selected_context():

    context = getattr(
        g, "hce_reference_context", {}
    )

    if context.get("gene"):

        return (
            context["gene"],
            context.get("accession", "")
        )

    return None


def navigation_params(path):

    context = getattr(
        g, "hce_reference_context", {}
    )

    return dict(
        context.get("targets", {}).get(path, {})
    )

