(() => {
    "use strict";

    const motionPreference = window.matchMedia("(prefers-reduced-motion: reduce)");
    const scopes = document.querySelectorAll("[data-motion]");
    if (motionPreference.matches || !scopes.length || !("IntersectionObserver" in window)) {
        return;
    }

    const formatter = new Intl.NumberFormat(document.documentElement.lang || "en");
    const counts = new Map();
    const countDuration = 520;
    let countFrame = 0;
    let active = true;

    function updateCounts(now) {
        for (const [element, count] of counts) {
            const progress = Math.max(0, Math.min((now - count.start) / countDuration, 1));
            if (progress === 1) {
                element.textContent = count.finalText;
                counts.delete(element);
                continue;
            }

            const eased = 1 - (1 - progress) ** 3;
            element.textContent = formatter.format(Math.floor(count.target * eased));
        }

        countFrame = counts.size ? requestAnimationFrame(updateCounts) : 0;
    }

    const countObserver = new IntersectionObserver((entries, observer) => {
        if (!active || motionPreference.matches) return;

        for (const { target, intersectionRatio } of entries) {
            if (intersectionRatio < .35) {
                continue;
            }
            observer.unobserve(target);
            counts.set(target, {
                target: Number(target.dataset.count),
                finalText: target.textContent,
                start: performance.now()
            });
            target.textContent = formatter.format(0);
        }

        if (counts.size && !countFrame) {
            countFrame = requestAnimationFrame(updateCounts);
        }
    }, { threshold: .35 });

    function showImmediately(element) {
        revealObserver.unobserve(element);
        element.removeAttribute("data-reveal-state");
        element.style.removeProperty("--reveal-delay");
    }

    const revealObserver = new IntersectionObserver((entries, observer) => {
        if (!active || motionPreference.matches) return;

        for (const { target, isIntersecting, intersectionRatio } of entries) {
            if (isIntersecting && intersectionRatio >= .08) {
                observer.unobserve(target);
                target.dataset.revealState = "entering";
            }
        }
    }, { threshold: .08 });

    const destination = document.querySelector(":target");

    for (const scope of scopes) {
        scope.setAttribute("data-motion-active", "");

        for (const element of scope.querySelectorAll("[data-reveal]")) {
            // Keep initial content and fragment destinations visible on load.
            if (element.getBoundingClientRect().top < window.innerHeight
                || (destination && (element.contains(destination) || destination.contains(element)))) {
                continue;
            }

            const group = element.parentElement;
            if (group.hasAttribute("data-reveal-group")) {
                const position = Array.from(group.children).indexOf(element);
                element.style.setProperty("--reveal-delay", Math.min(position * 65, 195) + "ms");
            }
            element.dataset.revealState = "pending";
            revealObserver.observe(element);
        }

        for (const element of scope.querySelectorAll("[data-count]")) {
            const target = Number(element.dataset.count);
            if (Number.isSafeInteger(target) && target > 0) {
                countObserver.observe(element);
            }
        }

        scope.addEventListener("focusin", event => {
            const element = event.target.closest("[data-reveal-state]");
            if (element) {
                showImmediately(element);
            }
        });

        scope.addEventListener("animationend", event => {
            if (event.target.hasAttribute("data-reveal-state")) {
                showImmediately(event.target);
            }
        });
    }

    function stopMotion() {
        active = false;
        countObserver.disconnect();
        revealObserver.disconnect();
        cancelAnimationFrame(countFrame);

        for (const [element, { finalText }] of counts) {
            element.textContent = finalText;
        }
        counts.clear();

        for (const scope of scopes) {
            scope.removeAttribute("data-motion-active");
            scope.querySelectorAll("[data-reveal-state]").forEach(showImmediately);
        }
    }

    motionPreference.addEventListener("change", stopMotion, { once: true });
    window.addEventListener("pagehide", stopMotion, { once: true });
})();
