async function loadBrandDashboardPage() {
    console.log("Brand dashboard loaded")
    const token = localStorage.getItem("token");
    const role = localStorage.getItem("role");

    if (!token) {
        window.location.href = "login.html";
        return;
    }

    document.getElementById("userRole").textContent = role.toUpperCase();

    loadBrandDropdown(token);
}

async function loadBrandDropdown(token) {
    const res = await fetch("/brands/", {
        headers: { "Authorization": `Bearer ${token}` }
    });
    
    const data = await res.json();
    console.log("brand list:", data);

    const dropdown = document.getElementById("brandSelect");
    dropdown.innerHTML = "";

    data.brands.forEach(b => {
        let opt = document.createElement("option");
        opt.value = b.id;
        opt.textContent = b.name;
        dropdown.appendChild(opt);
    });

    // Auto load first brand
    if (data.brands.length > 0) {
        dropdown.value = data.brands[0].id;
        loadBrandMetrics();
    }
}

async function loadBrandMetrics() {
    const token = localStorage.getItem("token");
    const brandId = document.getElementById("brandSelect").value;

    const res = await fetch(`/dashboard/brand/${brandId}`, {
        headers: { "Authorization": `Bearer ${token}` }
    });

    const data = await res.json();
    console.log("Brand metrics:", data);

    document.getElementById("brandTitle").textContent = data.brand_name;

    document.getElementById("bImp").textContent = data.total_impressions;
    document.getElementById("bClicks").textContent = data.total_clicks;
    document.getElementById("bSpend").textContent = data.total_spend;
    document.getElementById("bConv").textContent = data.total_conversions;
    document.getElementById("bCtr").textContent = data.ctr_percent;
    document.getElementById("bCpc").textContent = data.cpc;
    document.getElementById("bRoi").textContent = data.roi_percent;
}

function logout() {
    localStorage.removeItem("token");
    localStorage.removeItem("role");
    window.location.href = "login.html";
}
