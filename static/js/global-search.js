

(() => {

    "use strict";

    const button = document.getElementById(
        "hce-search-open"
    );

    if (!button) return;

    const dialog = document.createElement("dialog");

    dialog.id = "hce-search-dialog";

    dialog.setAttribute(
        "aria-labelledby",
        "hce-search-title"
    );

    // Static markup only. Database results use textContent.

    dialog.innerHTML = `
        <div class="hce-search-head">
            <h2 id="hce-search-title">
                Search scientific references
            </h2>
            <button type="button"
                    id="hce-search-close"
                    aria-label="Close search">
                &times;
            </button>
        </div>

        <input id="hce-search-input"
               type="search"
               maxlength="100"
               autocomplete="off"
               spellcheck="false"
               aria-label="Search public references"
               placeholder="Gene, protein, transcript or disease...">

        <div id="hce-search-status"
             role="status"
             aria-live="polite">
            Enter at least 2 characters.
        </div>

        <div id="hce-search-results"></div>

        <footer>
            Public reference catalogue
            &middot; Arrow keys to navigate
            &middot; Esc to close
        </footer>
    `;

    document.body.appendChild(dialog);

    const input = dialog.querySelector(
        "#hce-search-input"
    );

    const status = dialog.querySelector(
        "#hce-search-status"
    );

    const results = dialog.querySelector(
        "#hce-search-results"
    );

    let timer;

    let controller;

    let generation = 0;


    function clearSearch() {

        generation++;

        clearTimeout(timer);

        if (controller) controller.abort();

        input.value = "";

        results.replaceChildren();

        status.textContent =
            "Enter at least 2 characters.";

    }


    function openSearch() {

        if (dialog.open) return;

        clearSearch();

        dialog.showModal();

        input.focus();

    }


    button.addEventListener("click", openSearch);

    dialog.querySelector("#hce-search-close")
        .addEventListener("click", () => dialog.close());

    dialog.addEventListener("close", () => {

        clearSearch();

        button.focus();

    });

    document.addEventListener("keydown", event => {

        if (
            (event.ctrlKey || event.metaKey)
            && event.key.toLowerCase() === "k"
        ) {

            event.preventDefault();

            openSearch();

        }

    });


    function renderResults(items) {

        results.replaceChildren();

        status.textContent = items.length
            ? `${items.length} matching references`
            : "No matching public references.";

        items.forEach(item => {

            const destination = new URL(
                item.href,
                location.href
            );

            if (destination.origin !== location.origin) {
                return;
            }

            const link = document.createElement("a");

            link.className = "hce-search-result";

            link.href = destination.href;

            const body = document.createElement("div");

            const title = document.createElement("strong");

            title.textContent = item.label;

            const description = document.createElement("small");

            description.textContent = item.description;

            body.append(title, description);

            const kind = document.createElement("span");

            kind.className = "hce-search-kind";

            kind.textContent = item.kind;

            const arrow = document.createElement("span");

            arrow.textContent = "\u203A";

            arrow.setAttribute("aria-hidden", "true");

            link.append(body, kind, arrow);

            results.appendChild(link);

        });

    }


    input.addEventListener("input", () => {

        clearTimeout(timer);

        if (controller) controller.abort();

        const current = ++generation;

        const query = input.value.trim();

        results.replaceChildren();

        if (query.length < 2) {

            status.textContent =
                "Enter at least 2 characters.";

            return;

        }

        status.textContent = "Searching references...";

        timer = setTimeout(async () => {

            controller = new AbortController();

            try {

                const url = new URL(
                    button.dataset.searchUrl,
                    location.href
                );

                url.searchParams.set("q", query);

                const response = await fetch(url, {

                    signal: controller.signal,

                    cache: "no-store",

                    credentials: "same-origin"

                });

                if (!response.ok) {
                    throw new Error("Search unavailable");
                }

                const data = await response.json();

                if (
                    current === generation
                    && dialog.open
                ) {

                    renderResults(data.results);

                }

            } catch (error) {

                if (
                    error.name !== "AbortError"
                    && current === generation
                ) {

                    status.textContent =
                        "Search unavailable. Please try again.";

                }

            }

        }, 180);

    });


    // Keyboard navigation without changing scientific selections.

    dialog.addEventListener("keydown", event => {

        const links = Array.from(
            results.querySelectorAll("a")
        );

        if (!links.length) return;

        const current = links.indexOf(
            document.activeElement
        );

        if (event.key === "ArrowDown") {

            event.preventDefault();

            links[
                Math.min(current + 1, links.length - 1)
            ].focus();

        } else if (event.key === "ArrowUp") {

            event.preventDefault();

            if (current <= 0) {

                input.focus();

            } else {

                links[current - 1].focus();

            }

        } else if (
            event.key === "Enter"
            && document.activeElement === input
        ) {

            event.preventDefault();

            links[0].click();

        }

    });

})();


/* HCE HOMEPAGE SEARCH 124.2.6 */

(() => {

    "use strict";

    if (
        !document.body.classList.contains("hce-home")
        && location.pathname !== "/"
    ) return;

    const field = document.querySelector(".search-input")
        || document.querySelector('form input[name="gene"]');

    const button = document.getElementById("hce-search-open");

    if (!(field instanceof HTMLInputElement)) return;

    if (!field.form || !button) return;

    const form = field.form;

    if (new URL(form.action).pathname !== "/science") return;

    const dialog = document.getElementById("hce-search-dialog");
    const dialogInput = document.getElementById("hce-search-input");

    if (!dialog || !dialogInput || !dialog.showModal) return;


    // Replace the old gene-only suggestions.

    const originalList = field.getAttribute("list");

    field.removeAttribute("list");

    field.placeholder = "Search genes, proteins, diseases...";

    field.setAttribute(
        "aria-controls",
        "hce-home-suggestions"
    );

    field.setAttribute("autocomplete", "off");


    // Create the autocomplete panel without changing hero layout.

    const panel = document.createElement("div");

    panel.id = "hce-home-suggestions";

    panel.hidden = true;

    panel.setAttribute("role", "region");
    panel.setAttribute("aria-label", "Public reference results");

    const status = document.createElement("div");

    status.className = "hce-home-search-status";

    status.setAttribute("role", "status");
    status.setAttribute("aria-live", "polite");

    const list = document.createElement("div");

    panel.append(status, list);

    document.body.appendChild(panel);


    let timer = null;
    let controller = null;
    let generation = 0;
    let failed = false;


    function closeSuggestions() {

        generation++;

        clearTimeout(timer);

        if (controller) controller.abort();

        panel.hidden = true;

        list.replaceChildren();

    }


    function positionPanel() {

        if (panel.hidden) return;

        const rect = field.getBoundingClientRect();

        if (
            rect.bottom < 0
            || rect.top > window.innerHeight
        ) {
            closeSuggestions();
            return;
        }

        const width = Math.min(
            Math.max(rect.width, 320),
            720,
            window.innerWidth - 24
        );

        const below = window.innerHeight - rect.bottom - 16;

        const above = rect.top - 16;

        const placeAbove = below < 180 && above > below;

        panel.style.width = width + "px";

        panel.style.left = Math.max(
            12,
            Math.min(
                rect.left,
                window.innerWidth - width - 12
            )
        ) + "px";

        panel.style.maxHeight = Math.max(
            80,
            Math.min(
                420,
                placeAbove ? above : below
            )
        ) + "px";

        panel.style.top = placeAbove
            ? "auto"
            : (rect.bottom + 8) + "px";

        panel.style.bottom = placeAbove
            ? (window.innerHeight - rect.top + 8) + "px"
            : "auto";

    }


    function render(items) {

        list.replaceChildren();

        status.textContent = items.length
            ? `${items.length} matching public references`
            : "No matching public references.";

        items.forEach(item => {

            const destination = new URL(
                item.href,
                location.href
            );

            if (destination.origin !== location.origin) return;

            const link = document.createElement("a");

            link.className = "hce-home-result";

            link.href = destination.href;

            const content = document.createElement("div");

            const name = document.createElement("strong");

            name.textContent = item.label;

            const description = document.createElement("small");

            description.textContent = item.description;

            content.append(name, description);

            const kind = document.createElement("span");

            kind.className = "hce-home-result-kind";

            kind.textContent = item.kind;

            const arrow = document.createElement("span");

            arrow.textContent = "\u203A";

            arrow.setAttribute("aria-hidden", "true");

            link.append(content, kind, arrow);

            list.appendChild(link);

        });

        positionPanel();

    }


    field.addEventListener("input", () => {

        closeSuggestions();

        failed = false;

        const query = field.value.trim();

        if (query.length < 2 || query.length > 100) return;

        const current = generation;

        status.textContent = "Searching references...";

        panel.hidden = false;

        positionPanel();

        timer = setTimeout(async () => {

            controller = new AbortController();

            try {

                const endpoint = new URL(
                    button.dataset.searchUrl,
                    location.href
                );

                endpoint.searchParams.set("q", query);

                const response = await fetch(endpoint, {

                    signal: controller.signal,

                    cache: "no-store",

                    credentials: "same-origin"

                });

                if (!response.ok) {
                    throw new Error("Search unavailable");
                }

                const data = await response.json();

                if (current !== generation) return;

                render(data.results);

            } catch (error) {

                if (
                    error.name !== "AbortError"
                    && current === generation
                ) {

                    failed = true;

                    status.textContent =
                        "Reference search unavailable.";

                    if (originalList) {
                        field.setAttribute("list", originalList);
                    }

                }

            }

        }, 180);

    });


    // Use the existing global search dialog on submission.
    // Keep the original gene search as an error fallback.

    form.addEventListener("submit", event => {

        const query = field.value.trim();

        if (query.length < 2 || failed) return;

        event.preventDefault();

        closeSuggestions();

        button.click();

        dialogInput.value = query;

        dialogInput.dispatchEvent(
            new Event("input", {bubbles: true})
        );

        dialogInput.focus();

    });


    // Keyboard navigation through the homepage suggestions.

    document.addEventListener("keydown", event => {

        if (panel.hidden) return;

        const active = document.activeElement;

        if (active !== field && !panel.contains(active)) return;

        const links = Array.from(list.querySelectorAll("a"));

        const index = links.indexOf(active);

        if (event.key === "Escape") {

            event.preventDefault();

            closeSuggestions();

            field.focus();

        } else if (event.key === "ArrowDown" && links.length) {

            event.preventDefault();

            links[Math.min(index + 1, links.length - 1)].focus();

        } else if (event.key === "ArrowUp" && links.length) {

            event.preventDefault();

            if (index <= 0) {

                field.focus();

            } else {

                links[index - 1].focus();

            }

        }

    });


    document.addEventListener("pointerdown", event => {

        if (
            !form.contains(event.target)
            && !panel.contains(event.target)
        ) {

            closeSuggestions();

        }

    });


    window.addEventListener("resize", positionPanel);

    window.addEventListener("scroll", positionPanel, {
        passive: true
    });

    window.addEventListener("pagehide", closeSuggestions);

    dialog.addEventListener("close", () => field.focus());

})();

