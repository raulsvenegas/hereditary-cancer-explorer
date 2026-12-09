
(() => {

    "use strict";

    function initialise() {

        if (document.body.classList.contains("hce-home")) return;

        const nav = document.getElementById("hce-global-nav");

        if (!nav) return;

        const globalLinks = Array.from(
            nav.querySelectorAll("a[href]")
        );

        const headers = document.querySelectorAll(
            "body > header, body > main > header"
        );

        const titles = {
            "/science": "Gene Profile",
            "/genome": "Genome Explorer",
            "/protein": "Protein Domain Viewer",
            "/molecular": "3D Molecular Explorer",
            "/coordinates": "Protein Coordinate Mapper",
            "/cancer": "Cancer & Disease Explorer",
            "/classification": "Classification Explorer",
            "/literature": "Literature Explorer"
        };

        headers.forEach(header => {

            const title = header.querySelector("h1");

            if (
                title
                && title.children.length === 0
                && title.textContent.trim() === "Hereditary Cancer Explorer"
                && titles[location.pathname]
            ) {
                title.textContent = titles[location.pathname];
            }

            header.querySelectorAll("a[href]").forEach(link => {

                if (
                    link.hidden
                    || link.closest("h1")
                    || link.target === "_blank"
                    || link.hasAttribute("download")
                    || /return|back|previous|selected/i.test(link.textContent)
                ) return;

                const destination = new URL(link.href);

                if (
                    destination.origin !== location.origin
                    || destination.hash
                ) return;

                const duplicate = globalLinks.find(item => {

                    const target = new URL(item.href);

                    if (
                        target.origin !== destination.origin
                        || target.pathname !== destination.pathname
                    ) return false;

                    // Preserve contextual scientific links unless
                    // the main navigation already contains that context.

                    for (const [key, value] of destination.searchParams) {

                        if (
                            target.searchParams.getAll(key).length !== 1
                            || target.searchParams.get(key) !== value
                        ) return false;
                    }

                    return true;
                });

                if (!duplicate) return;

                for (const sibling of [
                    link.nextSibling,
                    link.previousSibling
                ]) {

                    if (
                        sibling
                        && sibling.nodeType === Node.TEXT_NODE
                        && /^\s*[|??]\s*$/.test(sibling.textContent)
                    ) {
                        sibling.remove();
                        break;
                    }
                }

                link.classList.add("hce-duplicate-link");
                link.hidden = true;
            });
        });



    }

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded", initialise, {once: true}
        );

    } else {

        initialise();
    }

})();


/* HCE FINAL COLOUR DETAILS 121.4 */

(() => {

    "use strict";

    function refineScientificInterface() {

        const page = location.pathname;


        // Remove misleading external-link arrows
        // from internal gene chips only.

        if (page === "/cancer" || page === "/diseases") {

            document.querySelectorAll(
                "a.chip, .chip a, a.gene-chip, a.gene-link"
            ).forEach(link => {

                const destination = new URL(link.href);

                if (destination.origin !== location.origin) {
                    return;
                }

                if (!["/science", "/search", "/genome", "/diseases"]
                    .includes(destination.pathname)) {
                    return;
                }

                const walker = document.createTreeWalker(
                    link,
                    NodeFilter.SHOW_TEXT
                );

                let node;

                while ((node = walker.nextNode())) {

                    node.textContent = node.textContent
                        .replace(/\s*\u2197\uFE0F?\s*$/, "");

                }

                const after = getComputedStyle(
                    link, "::after"
                ).content;

                if (after.includes("\u2197")) {

                    link.classList.add("hce-internal-chip");

                }

            });

        }


        // Match the exon legend to the updated exon colour.
        // Do not modify clinical variant markers.

        if (page === "/genome") {

            document.querySelectorAll(".legend *")
                .forEach(element => {

                    const colour = getComputedStyle(
                        element
                    ).backgroundColor;

                    if (
                        colour === "rgb(8, 127, 131)"
                        && element.textContent.trim() === ""
                    ) {

                        element.classList.add(
                            "hce-exon-legend"
                        );

                    }

                });

        }


        // Recolour only the structural coverage panel.
        // The 3Dmol confidence scale is not modified.

        if (page === "/molecular") {

            const descriptions = Array.from(
                document.querySelectorAll("p")
            );

            const coverageDescription = descriptions.find(
                element => element.textContent.trim()
                    .startsWith("Selected model coverage:")
            );

            if (coverageDescription) {

                const panel = coverageDescription.closest(
                    ".panel, .card, section"
                );

                if (panel) {

                    const graphics = panel.querySelectorAll("svg");

                    if (
                        graphics.length === 1
                        && !panel.querySelector("canvas, #viewer")
                    ) {

                        graphics[0].querySelectorAll("rect")
                            .forEach(rect => {

                                const fill = getComputedStyle(rect).fill;

                                if (fill === "rgb(8, 127, 131)") {

                                    rect.classList.add(
                                        "hce-coverage-fill"
                                    );

                                }

                            });

                    }

                }

            }

        }

    }

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            refineScientificInterface,
            {once: true}
        );

    } else {

        refineScientificInterface();

    }

})();




/* HCE ORIGINAL MOTION ENGINE 123.2 */
/* HCE PREMIUM MOTION 124.4.5 */

(() => {

    "use strict";

    function initialisePremiumMotion() {

        // Preserve the original homepage.

        if (
            location.pathname === "/"
            || document.body.classList.contains("hce-home")
        ) return;

        const preference = window.matchMedia(
            "(prefers-reduced-motion: reduce)"
        );

        if (
            preference.matches
            || !("IntersectionObserver" in window)
            || !Element.prototype.animate
        ) return;


        const settings = {

            counter: 1200,

            card: 600,

            title: 650,

            table: 500,

            row: 450,

            stagger: 90,

            rowStagger: 70,

            easing: "cubic-bezier(.22,.75,.25,1)"

        };


        const activeAnimations = new Map();

        const activeCounters = new Map();

        const animated = new WeakSet();

        const observers = [];

        let counterFrame = 0;

        const destination = document.querySelector(":target");


        const protectedSelector = [

            "svg",

            "canvas",

            "iframe",

            "#viewer",

            "#network",

            ".js-plotly-plot",

            ".plotly-graph-div",

            ".molecular-viewer",

            ".genome-viewer"

        ].join(",");


        function protectedElement(element) {

            return Boolean(

                element.closest("#hce-global-nav")

                || element.closest(".hce-explorer-navigation")

                || element.closest("[data-motion]")

                || element.closest(".reveal")

                || element.closest(protectedSelector)

                || element.querySelector(protectedSelector)

            );

        }


        // ==================================
        // 1. SHARED ENTRANCE EFFECT
        // ==================================

        function animate(element, frames, duration, delay = 0) {

            if (

                preference.matches

                || animated.has(element)

                || element.contains(document.activeElement)

                || (

                    destination

                    && (

                        element.contains(destination)

                        || destination.contains(element)

                    )

                )

            ) return;

            animated.add(element);

            const animation = element.animate(

                frames,

                {

                    duration,

                    delay,

                    easing: settings.easing,

                    fill: "backwards"

                }

            );

            activeAnimations.set(element, animation);

            function cleanup() {

                activeAnimations.delete(element);

            }

            animation.addEventListener(
                "finish", cleanup, {once: true}
            );

            animation.addEventListener(
                "cancel", cleanup, {once: true}
            );

        }


        // ==================================
        // 2. PAGE TITLE REVEAL
        // ==================================

        const title = Array.from(
            document.querySelectorAll("h1")
        ).find(element => !protectedElement(element));

        if (title) {

            animate(

                title,

                [

                    {

                        opacity: 0,

                        translate: "0 14px",

                        clipPath: "inset(0 0 100% 0)"

                    },

                    {

                        opacity: 1,

                        translate: "0 0",

                        clipPath: "inset(0)"

                    }

                ],

                settings.title

            );

        }


        // ==================================
        // 3. CARD ENTRANCES
        // ==================================

        const metricSelector = [

            ".metric",

            ".stat",

            ".stat-card",

            ".stat-box",

            ".kpi"

        ].join(",");

        const cardSelector = metricSelector
            + ", .panel, .card, .publication";

        const cards = Array.from(

            document.querySelectorAll(cardSelector)

        ).filter(card => (

            !protectedElement(card)

            && !card.querySelector(cardSelector)

            && !card.querySelector("table")

        ));

        const cardObserver = new IntersectionObserver(

            entries => {

                let index = 0;

                entries.forEach(entry => {

                    if (!entry.isIntersecting) return;

                    cardObserver.unobserve(entry.target);

                    animate(

                        entry.target,

                        [

                            {

                                opacity: .05,

                                translate: "0 18px"

                            },

                            {

                                opacity: 1,

                                translate: "0 0"

                            }

                        ],

                        settings.card,

                        Math.min(
                            index++ * settings.stagger,
                            360
                        )

                    );

                });

            },

            {threshold: 0}

        );

        observers.push(cardObserver);

        cards.forEach(card => cardObserver.observe(card));


        // ==================================
        // 4. STATISTICAL COUNTERS
        // ==================================

        const safeLabel = /^(?:(?:total|public|private|reference|validated|matching|matched|mapped|available|unique|canonical|clinical|scientific|reviewed|exact|alternative|selected|supporting|associated|linked|curated|distinct|research|study|structural|genomic|protein|evidence|grouped|hgvs|uniprot|ensembl|alphafold)\s+)*(?:genes?|transcripts?|exons?|proteins?|residues?|variants?|models?|features?|annotations?|records?|references?|sources?|mappings?|assessments?|publications?|submissions?|diseases?|contexts?|cross[- ]references?|disease identifiers?)(?:\s+count)?$/i;


        function finishCounter(element, item) {

            element.textContent = item.original;

            activeCounters.delete(element);

        }


        function updateCounters(now) {

            for (const [element, item] of activeCounters) {

                const progress = Math.min(

                    1,

                    Math.max(
                        0,
                        (now - item.start) / settings.counter
                    )

                );

                const eased = 1 - (1 - progress) ** 3;

                const number = Math.floor(
                    item.target * eased
                );

                item.visible.textContent = item.original.includes(",")
                    ? number.toLocaleString("en-US")
                    : String(number);

                if (progress >= 1) {

                    finishCounter(element, item);

                }

            }

            counterFrame = activeCounters.size
                ? requestAnimationFrame(updateCounters)
                : 0;

        }


        function startCounter(element, delay) {

            const original = element.textContent;

            const target = Number(
                original.trim().replace(/,/g, "")
            );

            const visible = document.createElement("span");

            visible.setAttribute("aria-hidden", "true");

            visible.textContent = "0";

            const accessible = document.createElement("span");

            accessible.className = "hce-counter-accessible";

            accessible.textContent = original;

            element.replaceChildren(visible, accessible);

            activeCounters.set(element, {

                original,

                target,

                visible,

                start: performance.now() + delay

            });

            if (!counterFrame) {

                counterFrame = requestAnimationFrame(updateCounters);

            }

        }


        const countObserver = new IntersectionObserver(

            entries => {

                let index = 0;

                entries.forEach(entry => {

                    if (!entry.isIntersecting) return;

                    countObserver.unobserve(entry.target);

                    if (preference.matches) return;

                    startCounter(

                        entry.target,

                        Math.min(index++ * 100, 400)

                    );

                });

            },

            {threshold: .35}

        );

        observers.push(countObserver);


        // Disease Network already has its own counters.

        if (!document.getElementById("network")) {

            document.querySelectorAll(metricSelector)
                .forEach(card => {

                    if (

                        protectedElement(card)

                        || card.querySelector(metricSelector)

                        || card.matches("[data-count]")

                        || card.querySelector("[data-count]")

                    ) return;

                    const value = card.querySelector(

                        "strong, .metric-number, .stat-value, "

                        + ".metric-value, .stat-number, .value"

                    );

                    if (!value || value.children.length) return;

                    const original = value.textContent.trim();

                    if (

                        !/^(?:\d+|\d{1,3}(?:,\d{3})+)$/
                            .test(original)

                    ) return;

                    const label = card.textContent

                        .replace(original, "")

                        .replace(/\(\d[\d,]*\s+shown\)/gi, "")

                        .replace(/\s+/g, " ")

                        .trim()

                        .replace(/:$/, "")

                        .trim();

                    
const scienceMetric = Boolean(
    card.closest(".hce-gene-profile")
    && [
        "ClinVar records",
        "UniProt proteins",
        "ClinGen curations",
        "GenCC submissions",
        "OMIM mappings",
        "Study references"
    ].includes(label)
);



const genomeMetric = Boolean(

    card.closest(".hce-genome")

    && /^(Transcripts\b|Selected exons\b|Translation length\b|Study HGVS references\b)/i.test(label)

);

if (
    !safeLabel.test(label)
    && !scienceMetric
    && !genomeMetric
) return;




                    const target = Number(
                        original.replace(/,/g, "")
                    );

                    if (

                        !Number.isSafeInteger(target)

                        || target <= 0

                    ) return;

                    countObserver.observe(value);

                });

        }


        // ==================================
        // 5. SCIENTIFIC TABLE ENTRANCES
        // ==================================

        const tableObserver = new IntersectionObserver(

            entries => {

                entries.forEach(entry => {

                    if (!entry.isIntersecting) return;

                    tableObserver.unobserve(entry.target);

                    animate(

                        entry.target,

                        [

                            {opacity: .15},

                            {opacity: 1}

                        ],

                        settings.table

                    );

                });

            },

            {threshold: 0}

        );

        observers.push(tableObserver);


        // ==================================
        // 6. STAGGERED TABLE ROWS
        // ==================================

        const rowObserver = new IntersectionObserver(

            entries => {

                let index = 0;

                entries.forEach(entry => {

                    if (!entry.isIntersecting) return;

                    rowObserver.unobserve(entry.target);

                    animate(

                        entry.target,

                        [

                            {

                                opacity: .10,

                                translate: "-10px 0"

                            },

                            {

                                opacity: 1,

                                translate: "0 0"

                            }

                        ],

                        settings.row,

                        120 + Math.min(

                            index++ * settings.rowStagger,

                            350

                        )

                    );

                });

            },

            {threshold: 0}

        );

        observers.push(rowObserver);


        document.querySelectorAll("table")
            .forEach(table => {

                if (

                    protectedElement(table)

                    || table.closest("form")

                    || table.parentElement.closest("table")

                ) return;

                tableObserver.observe(table);

                // Animate only the first six data rows.
                // Large scientific tables remain fully usable.

                Array.from(

                    table.querySelectorAll("tbody > tr")

                ).slice(0, 6).forEach(row => {

                    if (!protectedElement(row)) {

                        rowObserver.observe(row);

                    }

                });

            });


        // ==================================
        // 7. ACCESSIBILITY AND CLEANUP
        // ==================================

        document.addEventListener("focusin", event => {

            for (
                const [element, animation]
                of activeAnimations
            ) {

                if (element.contains(event.target)) {

                    animation.cancel();

                }

            }

        });


        function stopMotion() {

            observers.forEach(observer => observer.disconnect());

            activeAnimations.forEach(animation => animation.cancel());

            activeAnimations.clear();

            cancelAnimationFrame(counterFrame);

            counterFrame = 0;

            for (const [element, item] of activeCounters) {

                finishCounter(element, item);

            }

        }

        preference.addEventListener(
            "change", stopMotion, {once: true}
        );

        window.addEventListener(
            "pagehide", stopMotion, {once: true}
        );

    }


    if (document.readyState === "loading") {

        document.addEventListener(

            "DOMContentLoaded",

            initialisePremiumMotion,

            {once: true}

        );

    } else {

        initialisePremiumMotion();

    }

})();



/* HCE RESULT TRANSITIONS 123.4 */

(() => {

    "use strict";

    function initialiseResultTransitions() {

        if (
            document.body.classList.contains("hce-home")
            || location.pathname === "/"
        ) return;

        const supportedRoutes = new Set([

            "/science",
            "/genome",
            "/protein",
            "/coordinates",
            "/molecular",
            "/cancer",
            "/diseases",
            "/classification",
            "/literature",
            "/study/molecular"

        ]);

        if (!supportedRoutes.has(location.pathname)) return;

        if (document.getElementById("hce-update-status")) return;


        // Create a non-blocking status indicator.

        const status = document.createElement("div");

        status.id = "hce-update-status";

        status.hidden = true;

        status.setAttribute("role", "status");

        status.setAttribute("aria-live", "polite");


        const label = document.createElement("span");

        label.textContent = "Updating results...";


        const track = document.createElement("div");

        track.className = "hce-update-track";

        track.setAttribute("aria-hidden", "true");


        const bar = document.createElement("div");

        bar.className = "hce-update-bar";


        track.appendChild(bar);

        status.append(label, track);

        document.body.appendChild(status);


        let showTimer = null;

        let resetTimer = null;


        function reset() {

            clearTimeout(showTimer);

            clearTimeout(resetTimer);

            showTimer = null;

            resetTimer = null;

            status.hidden = true;

        }


        function beginUpdate() {

            reset();

            // Avoid flashing on fast requests.

            showTimer = setTimeout(() => {

                status.hidden = false;

            }, 150);

            // Recover if navigation is interrupted.

            resetTimer = setTimeout(reset, 8000);

        }


        function supportedForm(form) {

            if (!(form instanceof HTMLFormElement)) {

                return false;

            }

            if (
                form.target
                && form.target !== "_self"
            ) return false;

            const action = new URL(
                form.action,
                document.baseURI
            );

            if (action.origin !== location.origin) {

                return false;

            }

            if (!supportedRoutes.has(action.pathname)) {

                return false;

            }

            const method = form.method.toLowerCase();

            return (

                method === "get"

                || (

                    method === "post"

                    && action.pathname === "/study/molecular"

                )

            );

        }


        // Standard form submissions.
        // Never intercept or delay the actual request.

        window.addEventListener("submit", event => {

            if (event.defaultPrevented) return;

            if (!supportedForm(event.target)) return;

            beginUpdate();

        });


        // Existing inline automatic form submissions.
        // form.submit() does not dispatch a submit event.

        document.addEventListener("change", event => {

            const control = event.target;

            if (!(control instanceof HTMLSelectElement)) return;

            if (!supportedForm(control.form)) return;

            const handler = control.getAttribute("onchange") || "";

            if (!/this\.form\.submit\s*\(/.test(handler)) return;

            beginUpdate();

        }, true);


        // Restore the correct state when using Back/Forward.

        window.addEventListener("pagehide", reset);

        window.addEventListener("pageshow", reset);

    }


    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            initialiseResultTransitions,
            {once: true}
        );

    } else {

        initialiseResultTransitions();

    }

})();


/* HCE CHART MOTION 123.6 */

(() => {

    "use strict";

    function initialiseChartMotion() {

        // Preserve the original homepage.

        if (
            location.pathname === "/"
            || document.body.classList.contains("hce-home")
        ) return;

        const preference = window.matchMedia(
            "(prefers-reduced-motion: reduce)"
        );

        if (
            preference.matches
            || !("IntersectionObserver" in window)
        ) return;

        const animated = new WeakSet();

        const running = new Set();

        const observer = new IntersectionObserver(
            entries => {

                entries.forEach(entry => {

                    if (!entry.isIntersecting) return;

                    const chart = entry.target;

                    observer.unobserve(chart);

                    if (
                        preference.matches
                        || animated.has(chart)
                        || !chart.animate
                    ) return;

                    animated.add(chart);

                    // Animate opacity only.
                    // Never alter graph dimensions or coordinates.

                    const animation = chart.animate(
                        [
                            {opacity: .35},
                            {opacity: 1}
                        ],
                        {
                            duration: 380,
                            easing: "ease-out"
                        }
                    );

                    running.add(animation);

                    animation.addEventListener(
                        "finish",
                        () => running.delete(animation),
                        {once: true}
                    );

                    animation.addEventListener(
                        "cancel",
                        () => running.delete(animation),
                        {once: true}
                    );

                });

            },

            {threshold: .1}
        );


        function registerCharts() {

            document.querySelectorAll(
                ".js-plotly-plot, .plotly-graph-div"
            ).forEach(chart => {

                if (
                    animated.has(chart)
                    || chart.closest(
                        "#network, #viewer, .molecular-viewer"
                    )
                ) return;

                // Avoid duplicate animations.

                if (
                    chart.closest("[data-reveal]")
                    || chart.parentElement.closest(
                        ".js-plotly-plot, .plotly-graph-div"
                    )
                ) return;

                observer.observe(chart);

            });

        }

        registerCharts();

        window.addEventListener(
            "load",
            registerCharts,
            {once: true}
        );


        function stopMotion() {

            observer.disconnect();

            running.forEach(
                animation => animation.cancel()
            );

            running.clear();

        }

        preference.addEventListener(
            "change",
            stopMotion,
            {once: true}
        );

        window.addEventListener(
            "pagehide",
            stopMotion,
            {once: true}
        );

    }

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            initialiseChartMotion,
            {once: true}
        );

    } else {

        initialiseChartMotion();

    }

})();




/* HCE CONTEXT LINK CLEANUP 124.8.3 */

(() => {

    function cleanContextLinks() {

        const navigation = document.getElementById(
            "hce-global-nav"
        );

        if (!navigation) return;

        const page = navigation.dataset.hcePage;

        const rules = {

            "/molecular": {
                "Return to original residue mapping": "/coordinates"
            },

            "/coordinates": {
                "Genome Explorer - local transcript": "/genome",
                "Protein Explorer": "/protein"
            }

        };

        if (!rules[page]) return;

        const brand = navigation.querySelector(".hce-brand");

        if (!brand) return;

        const root = new URL(brand.href).pathname.replace(/\/$/, "");

        const heading = document.querySelector("h1");
        const firstSection = document.querySelector("h2");

        if (!heading) return;

        const globalLinks = Array.from(
            navigation.querySelectorAll("a.hce-link")
        );

        const candidates = new Map();

        document.querySelectorAll("a[href]").forEach(link => {

            if (navigation.contains(link)) return;

            const inHeader = Boolean(link.closest("header"));

            const beforeHeading = Boolean(
                link.compareDocumentPosition(heading)
                & Node.DOCUMENT_POSITION_FOLLOWING
            );

            const beforeSection = Boolean(
                firstSection
                && (
                    link.compareDocumentPosition(firstSection)
                    & Node.DOCUMENT_POSITION_FOLLOWING
                )
            );

            if (
                !inHeader
                && !beforeHeading
                && !beforeSection
            ) return;

            const label = link.textContent
                .replace(/[\u2013\u2014]/g, "-")
                .replace(/\s+/g, " ")
                .trim();

            const destination = rules[page][label];

            if (!destination) return;

            const url = new URL(link.href);

            if (
                url.origin !== location.origin
                || url.pathname !== root + destination
            ) return;

            const replacement = globalLinks.find(item => {

                const target = new URL(item.href);

                return (
                    target.origin === location.origin
                    && target.pathname === url.pathname
                );

            });

            if (!replacement) return;

            if (!candidates.has(replacement)) {
                candidates.set(replacement, []);
            }

            candidates.get(replacement).push({
                link,
                url,
                label
            });

        });

        candidates.forEach((items, replacement) => {

            const destinations = new Set(
                items.map(item => item.url.href)
            );

            // Never merge conflicting scientific references.

            if (destinations.size !== 1) return;

            replacement.href = items[0].url.href;

            replacement.title = items[0].label;

            items.forEach(item => {

                item.link.style.setProperty(
                    "display", "none", "important"
                );

            });

        });

    }

    function initialise() {
        requestAnimationFrame(cleanContextLinks);
    }

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            initialise,
            {once: true}
        );

    } else {

        initialise();

    }

})();


/* HCE MOLECULAR PREMIUM 124.8.5 */

(() => {

    const rules = {

        "/protein": [
            [/UniProt accession$/i, "fingerprint"],
            [/Protein length$/i, "ruler"],
            [/All UniProt features$/i, "layers"],
            [/Selected functional annotations(?:\s*\(\d+ shown\))?$/i, "target"],
            [/Scientific evidence records$/i, "book"]
        ],

        "/coordinates": [
            [/Genes$/i, "dna"],
            [/Validated cross-references$/i, "shield"],
            [/Ensembl release$/i, "database"],
            [/UniProt release$/i, "layers"]
        ],

        "/molecular": [
            [/UniProt accession$/i, "fingerprint"],
            [/Validated residues$/i, "target"],
            [/Model sequence identity$/i, "shield"],
            [/Mean pLDDT$/i, "activity"]
        ]

    };

    const normalise = value =>
        value.replace(/\s+/g, " ").trim();

    function createIcon(name) {

        const icon = document.createElement("span");

        icon.className = "hce-mol-icon";
        icon.dataset.icon = name;
        icon.setAttribute("aria-hidden", "true");

        return icon;

    }

    function enhance() {

        const navigation = document.getElementById(
            "hce-global-nav"
        );

        const page = [
            "/protein", "/coordinates", "/molecular"
        ].find(path =>
            navigation?.dataset.hcePage === path
            || location.pathname.endsWith(path)
        );

        if (!page) return;

        const main = document.querySelector("main")
            || document.body;

        const blocks = Array.from(
            main.querySelectorAll("div")
        );

        rules[page].forEach(([pattern, name]) => {

            const candidates = blocks.filter(block => {

                if (block.closest(
                    "nav, header, form, table, #viewer"
                )) return false;

                if (block.querySelector(
                    "svg, canvas, iframe, form, table, input"
                )) return false;

                const text = normalise(block.textContent);
                const match = text.match(pattern);

                if (!match) return false;

                const value = text.slice(0, match.index).trim();

                return (
                    value.length > 0
                    && value.length <= 35
                    && /^[A-Za-z0-9_,.%+\s-]+$/.test(value)
                    && /\d/.test(value)
                );

            });

            if (!candidates.length) return;

            const preferred = candidates.filter(block =>
                block.matches(
                    ".metric, .stat, .stat-card, .kpi, .summary-card"
                )
            );

            const pool = preferred.length
                ? preferred : candidates;

            // Choose the smallest matching metric container.

            const card = pool.find(block =>
                !pool.some(other =>
                    other !== block && block.contains(other)
                )
            );

            if (!card || card.classList.contains(
                "hce-mol-metric"
            )) return;

            card.classList.add("hce-mol-metric");
            card.prepend(createIcon(name));

        });


        // Section headings without changing their text.

        const headings = [
            [/^Reference protein$/i, "layers"],
            [/^Validated reference catalogue$/i, "database"],
            [/^Select a protein reference$/i, "mapping"],
            [/^Reference validation$/i, "shield"],
            [/^Interactive protein architecture$/i, "layers"],
            [/Molecular structure$/i, "cube"]
        ];

        main.querySelectorAll("h2, h3").forEach(heading => {

            if (heading.closest("#viewer")) return;

            const text = normalise(heading.textContent);

            const rule = headings.find(([pattern]) =>
                pattern.test(text)
            );

            if (!rule) return;

            if (heading.classList.contains(
                "hce-mol-heading"
            )) return;

            heading.classList.add("hce-mol-heading");
            heading.prepend(createIcon(rule[1]));

        });


        // Style existing source links, preserving URLs.

        main.querySelectorAll("a[href]").forEach(link => {

            const text = normalise(link.textContent);

            if (
                text === "UniProt reference"
                || text === "AlphaFold reference"
            ) {
                link.classList.add("hce-mol-source");
            }

        });

    }

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            enhance,
            {once: true}
        );

    } else {

        enhance();

    }

})();

