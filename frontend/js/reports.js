// reports.js — FINAL (date-free, stable, clean)

// -------------------------
// Initialization
// -------------------------
async function loadReportsPage() {
    console.log("📑 Reports page loaded");

    const token = localStorage.getItem("token");
    const role = localStorage.getItem("role") || "";

    if (!token) {
        window.location.href = "login.html";
        return;
    }

    const userRoleEl = document.getElementById("userRole");
    if (userRoleEl) userRoleEl.textContent = role.toUpperCase();

    attachSelectHandlers();

    await loadBrandsForReport(token);
    await loadCampaignsForReport(token);

    updateBrandButtons();
    updateCampaignButtons();
}

// -------------------------
// Toast helper (safe fallback)
// -------------------------
function getToastFn() {
    if (typeof toast === "function") return toast;
    return (msg) => alert(msg);
}
const notify = getToastFn();

// -------------------------
// Loader helpers
// -------------------------
function showLoader() {
    const el = document.getElementById("globalLoader");
    if (el) el.style.display = "flex";
}
function hideLoader() {
    const el = document.getElementById("globalLoader");
    if (el) el.style.display = "none";
}

// -------------------------
// Button helpers
// -------------------------
function safeDisable(btn, val) {
    if (btn) btn.disabled = !!val;
}

function disableBrandButtons(disabled) {
    safeDisable(document.getElementById("brandPdfBtn"), disabled);
    safeDisable(document.getElementById("brandXlsxBtn"), disabled);
}

function disableCampaignButtons(disabled) {
    safeDisable(document.getElementById("campaignPdfBtn"), disabled);
    safeDisable(document.getElementById("campaignXlsxBtn"), disabled);
}

// -------------------------
// Select handlers
// -------------------------
function attachSelectHandlers() {
    const brandSel = document.getElementById("brandSelector");
    const campaignSel = document.getElementById("campaignSelector");

    if (brandSel) brandSel.addEventListener("change", updateBrandButtons);
    if (campaignSel) campaignSel.addEventListener("change", updateCampaignButtons);
}

function updateBrandButtons() {
    const brandId = document.getElementById("brandSelector")?.value;
    disableBrandButtons(!brandId);
}

function updateCampaignButtons() {
    const campaignId = document.getElementById("campaignSelector")?.value;
    disableCampaignButtons(!campaignId);
}

// -------------------------
// Load BRAND list
// -------------------------
async function loadBrandsForReport(token) {
    try {
        const res = await fetch("/brands/", {
            headers: { "Authorization": `Bearer ${token}` }
        });

        if (!res.ok) {
            notify("Failed to load brands", "error");
            return;
        }

        const data = await res.json();
        console.log("BRANDS:", data);

        const selector = document.getElementById("brandSelector");
        selector.innerHTML = `<option value="">-- Choose Brand --</option>`;

        (data.brands || []).forEach(b => {
            const opt = document.createElement("option");
            opt.value = b.id;
            opt.textContent = b.name;
            selector.appendChild(opt);
        });
    } catch (err) {
        console.error(err);
        notify("Network error loading brands", "error");
    }
}

// -------------------------
// Load CAMPAIGN list
// -------------------------
async function loadCampaignsForReport(token) {
    try {
        const res = await fetch("/campaigns/", {
            headers: { "Authorization": `Bearer ${token}` }
        });

        if (!res.ok) {
            notify("Failed to load campaigns", "error");
            return;
        }

        const data = await res.json();
        console.log("CAMPAIGNS:", data);

        const selector = document.getElementById("campaignSelector");
        selector.innerHTML = `<option value="">-- Choose Campaign --</option>`;

        const campaigns = data.campaigns || data;
        campaigns.forEach(c => {
            const opt = document.createElement("option");
            opt.value = c.id;
            opt.textContent = `${c.name} (${c.platform || ""})`;
            selector.appendChild(opt);
        });
    } catch (err) {
        console.error(err);
        notify("Network error loading campaigns", "error");
    }
}

// -------------------------
// Download helper
// -------------------------
async function downloadAndSave(url, filename) {
    showLoader();
    try {
        const res = await fetch(url, {
            headers: { "Authorization": `Bearer ${localStorage.getItem("token")}` }
        });

        if (!res.ok) {
            let payload = {};
            try { payload = await res.json(); } catch {}

            notify(
                payload.detail || payload.message || "No data available for report",
                "error"
            );
            return false;
        }

        const blob = await res.blob();
        const objUrl = URL.createObjectURL(blob);

        const a = document.createElement("a");
        a.href = objUrl;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();

        URL.revokeObjectURL(objUrl);
        return true;
    } catch (err) {
        console.error(err);
        notify("Network error while downloading report", "error");
        return false;
    } finally {
        hideLoader();
    }
}

// -------------------------
// Brand report
// -------------------------
async function downloadBrandReport(format) {
    const brandId = document.getElementById("brandSelector").value;
    if (!brandId) {
        notify("Select a brand first", "error");
        return;
    }

    const url = `/reports/brand/${brandId}?format=${format}`;

    disableBrandButtons(true);
    try {
        const ok = await downloadAndSave(url, `brand_${brandId}_report.${format}`);
        if (ok) notify("Brand report downloaded", "success");
    } finally {
        updateBrandButtons();
    }
}

// -------------------------
// Campaign report
// -------------------------
async function downloadCampaignReport(format) {
    const campaignId = document.getElementById("campaignSelector").value;
    if (!campaignId) {
        notify("Select a campaign first", "error");
        return;
    }

    const url = `/reports/campaign/${campaignId}?format=${format}`;

    disableCampaignButtons(true);
    try {
        const ok = await downloadAndSave(url, `campaign_${campaignId}_report.${format}`);
        if (ok) notify("Campaign report downloaded", "success");
    } finally {
        updateCampaignButtons();
    }
}

// -------------------------
// Logout
// -------------------------
function logout() {
    localStorage.removeItem("token");
    localStorage.removeItem("role");
    window.location.href = "login.html";
}
