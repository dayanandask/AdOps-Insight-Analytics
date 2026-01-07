function loadDashboard() {
    console.log("➡ loadDashboard STARTED");

    const token = localStorage.getItem("token");
    const role = localStorage.getItem("role");

    if (!token) {
        window.location.href = "login.html";
        return;
    }

    document.getElementById("userRole").textContent = role ? role.toUpperCase() : "NO ROLE";

    setWelcomeMessage();

    handleAdminShortcut();

    fetchDashboardSummary(token);

    
}

function setWelcomeMessage() {
    const role = (localStorage.getItem("role") || "").toLowerCase();
    const el = document.getElementById("roleMessage");

    let msg = "Here’s a quick overview of your ad operations.";

    if (role === "admin") {
        msg = "You have full access to campaigns, reports, and user management.";
    } else if (role === "manager") {
        msg = "You can manage brands, campaigns, and review performance reports.";
    } else if (role === "analyst") {
        msg = "You have read-only access to dashboards and reports.";
    } else if (role === "executive") {
        msg = "You can view high-level performance across brands and campaigns.";
    }

    el.textContent = msg;
}


async function fetchDashboardSummary(token) {
    try {
        const res = await fetch("/dashboard/summary", {
            headers: { "Authorization": `Bearer ${token}` }
        });

        if (!res.ok) throw new Error("Failed to fetch dashboard data");

        const data = await res.json();
        const totals = data.system_totals;

        document.getElementById("kpiClicks").textContent = totals.total_clicks;
        document.getElementById("kpiSpend").textContent = "$" + totals.total_spend.toLocaleString();
        document.getElementById("kpiCampaigns").textContent = data.budget_summary.length;
        document.getElementById("kpiBrands").textContent =
            new Set(data.budget_summary.map(x => x.brand_id)).size;

        renderQuickInsights({
            total_brands: new Set(data.budget_summary.map(x => x.brand_id)).size,
            total_campaigns: data.budget_summary.length,
            total_spend: totals.total_spend,
            total_clicks: totals.total_clicks
        });

    } catch (err) {
        console.error("Error:", err);
    }
}


function renderQuickInsights(stats) {
    const ul = document.getElementById("quickInsights");
    if (!ul) return;

    ul.innerHTML = `
        <li>Avg spend per campaign: $${(stats.total_spend / stats.total_campaigns).toFixed(1)}</li>
        <li>Avg clicks per campaign: ${Math.round(stats.total_clicks / stats.total_campaigns)}</li>
        <li>Campaigns per brand: ${(stats.total_campaigns / stats.total_brands).toFixed(1)}</li>
        <li>Data aggregated across all platforms</li>
    `;
}


function handleAdminShortcut() {
    const role = (localStorage.getItem("role") || "").toLowerCase();
    const el = document.getElementById("usersShortcut");
    if (el && role !== "admin") el.style.display = "none";

}



function logout() {
    localStorage.removeItem("token");
    localStorage.removeItem("role");
    localStorage.removeItem("role_id");
    window.location.href = "login.html";
}
