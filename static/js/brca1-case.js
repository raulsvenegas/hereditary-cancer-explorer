const copyCaseLink = document.getElementById("brca-copy-link");
const caseLink = document.getElementById("brca-case-link");
const copyStatus = document.getElementById("brca-copy-status");

if (copyCaseLink && caseLink && copyStatus && navigator.clipboard) {
    copyCaseLink.hidden = false;
    copyCaseLink.addEventListener("click", async () => {
        try {
            await navigator.clipboard.writeText(caseLink.href);
            copyStatus.textContent = "Link copied.";
        } catch {
            copyStatus.textContent = "Use the permanent link to share this check.";
        }
    });
}
