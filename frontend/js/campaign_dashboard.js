console.log("campaign_dashboard.js loaded");

async function loadCampaignDashboardPage() {
    const token = localStorage.getItem("token");
    const role = localStorage.getItem("role");

    if (!token) {
        window.location.href = "login.html";
        return;
    }

    document.getElementById("userRole").textContent = (role || "").toUpperCase();

    await loadCampaignDropdown(token);
}

async function loadCampaignDropdown(token) {
    try {
        const res = await fetch("/campaigns/", {
            headers: { "Authorization": `Bearer ${token}` }
        });

        if (!res.ok) {
            console.error("Failed to load campaigns. Status:", res.status);
            return;
        }

        const raw = await res.text();
        let data;
        try {
            data = JSON.parse(raw);
        } catch (e) {
            console.error("Failed to parse campaigns JSON", e, raw);
            return;
        }

        // handle array or {campaigns:[...]}
        let campaigns = [];
        if (Array.isArray(data)) {
            campaigns = data;
        } else if (data.campaigns && Array.isArray(data.campaigns)) {
            campaigns = data.campaigns;
        } else {
            console.error("Unexpected campaigns response format", data);
            return;
        }

        const dropdown = document.getElementById("campaignSelect");
        dropdown.innerHTML = "";

        campaigns.forEach(c => {
            const opt = document.createElement("option");
            opt.value = c.id;
            opt.textContent = c.name;
            dropdown.appendChild(opt);
        });

        if (campaigns.length > 0) {
            dropdown.value = campaigns[0].id;
            await loadCampaignMetrics();
        }
    } catch (err) {
        console.error("Error loading campaigns:", err);
    }
}

async function loadCampaignMetrics() {
    const token = localStorage.getItem("token");
    const campaignId = document.getElementById("campaignSelect").value;

    if (!campaignId) return;

    try {
        const res = await fetch(`/dashboard/campaign/${campaignId}`, {
            headers: { "Authorization": `Bearer ${token}` }
        });

        if (!res.ok) {
            console.warn(`No analytics exist for Campaign ID ${campaignId}`);

            document.getElementById("campaignTitle").textContent = "(no data)";
            document.getElementById("campaignBrand").textContent = "";

            document.getElementById("cImp").textContent = "-";
            document.getElementById("cClicks").textContent = "-";
            document.getElementById("cSpend").textContent = "-";
            document.getElementById("cConv").textContent = "-";
            document.getElementById("cCtr").textContent = "-";
            document.getElementById("cCpc").textContent = "-";
            document.getElementById("cRoi").textContent = "-";

            document.getElementById("platformCards").innerHTML = "<p>No platform data exists for this campaign.</p>";
            renderClicksChart([]); // clear chart
            return;
        }


        const data = await res.json();
        console.log("Campaign metrics:", data);

        // Header info
        document.getElementById("campaignTitle").textContent = data.campaign_name;
        document.getElementById("campaignBrand").textContent = `Brand: ${data.brand_name}`;

        const breakdown = data.platform_breakdown || [];

        // Aggregate totals
        let totalImp = 0;
        let totalClicks = 0;
        let totalConv = 0;
        let totalSpend = 0;
        let roiSum = 0;
        let roiWeight = 0;

        breakdown.forEach(p => {
            totalImp += p.total_impressions || 0;
            totalClicks += p.total_clicks || 0;
            totalConv += p.total_conversions || 0;
            totalSpend += p.total_spend || 0;

            // weight ROI by spend
            if (p.total_spend) {
                roiSum += (p.roi_percent || 0) * p.total_spend;
                roiWeight += p.total_spend;
            }
        });

        const overallCtr = totalImp > 0 ? (totalClicks / totalImp * 100) : 0;
        const overallCpc = totalClicks > 0 ? (totalSpend / totalClicks) : 0;
        const overallRoi = roiWeight > 0 ? (roiSum / roiWeight) : 0;

        // Fill overall KPI cards
        document.getElementById("cImp").textContent = totalImp || 0;
        document.getElementById("cClicks").textContent = totalClicks || 0;
        document.getElementById("cSpend").textContent = totalSpend.toFixed(2);
        document.getElementById("cConv").textContent = totalConv || 0;
        document.getElementById("cCtr").textContent = overallCtr ? overallCtr.toFixed(2) : "0.00";
        document.getElementById("cCpc").textContent = overallCpc ? overallCpc.toFixed(2) : "0.00";
        document.getElementById("cRoi").textContent = overallRoi ? overallRoi.toFixed(2) : "0.00";

        // Build platform cards
        renderPlatformCards(breakdown);

        // Draw chart
        renderClicksChart(breakdown);

    } catch (err) {
        console.error("Error loading campaign metrics:", err);
    }
}

function renderPlatformCards(breakdown) {
    const container = document.getElementById("platformCards");
    container.innerHTML = "";

    if (!breakdown.length) {
        container.innerHTML = "<p>No platform data available for this campaign.</p>";
        return;
    }

    breakdown.forEach(p => {
        const platformName = (p.platform || "").toUpperCase();
        const card = document.createElement("div");
        card.className = `platform-card platform-${p.platform}`;

        card.innerHTML = `
            <div class="platform-card-header">${platformName}</div>
            <div class="platform-card-body">
                <p><b>Impressions:</b> ${p.total_impressions}</p>
                <p><b>Clicks:</b> ${p.total_clicks}</p>
                <p><b>Conversions:</b> ${p.total_conversions}</p>
                <p><b>Spend:</b> ${p.total_spend.toFixed(2)}</p>
                <p><b>CTR %:</b> ${p.ctr_percent}</p>
                <p><b>CPC:</b> ${p.cpc}</p>
                <p><b>ROI %:</b> ${p.roi_percent}</p>
            </div>
        `;
        container.appendChild(card);
    });
}

function renderClicksChart(breakdown) {
    const canvas = document.getElementById("clicksChart");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    const width = canvas.width;
    const height = canvas.height;

    // Clear
    ctx.clearRect(0, 0, width, height);

    if (!breakdown.length) {
        ctx.fillStyle = "#555";
        ctx.font = "16px Arial";
        ctx.fillText("No data to display", 20, 40);
        return;
    }

    const labels = breakdown.map(p => (p.platform || "").toUpperCase());
    const values = breakdown.map(p => p.total_clicks || 0);
    const maxVal = Math.max(...values, 1);

    // Chart padding
    const top = 30;
    const bottom = 40;
    const left = 50;
    const right = 20;

    const chartWidth = width - left - right;
    const chartHeight = height - top - bottom;
    const barWidth = chartWidth / (values.length * 1.6); // spacing between bars

    // Axes
    ctx.strokeStyle = "#ccc";
    ctx.beginPath();
    ctx.moveTo(left, top);
    ctx.lineTo(left, top + chartHeight);
    ctx.lineTo(left + chartWidth, top + chartHeight);
    ctx.stroke();

    // Bars
    const colors = ["#2563eb", "#7c3aed", "#10b981", "#f97316", "#0ea5e9"];

    values.forEach((val, i) => {
        const x = left + (i + 0.5) * (chartWidth / values.length);
        const barHeight = (val / maxVal) * chartHeight;
        const y = top + chartHeight - barHeight;

        ctx.fillStyle = colors[i % colors.length];
        ctx.fillRect(x - barWidth / 2, y, barWidth, barHeight);

        // Value label
        ctx.fillStyle = "#111";
        ctx.font = "12px Arial";
        ctx.textAlign = "center";
        ctx.fillText(val, x, y - 6);

        // X-axis label
        ctx.fillText(labels[i], x, top + chartHeight + 18);
    });

    // Title
    ctx.fillStyle = "#111";
    ctx.font = "14px Arial";
    ctx.textAlign = "left";
    ctx.fillText("Clicks by Platform", left, top - 10);
}

function logout() {
    localStorage.removeItem("token");
    localStorage.removeItem("role");
    localStorage.removeItem("role_id");
    window.location.href = "login.html";
}
