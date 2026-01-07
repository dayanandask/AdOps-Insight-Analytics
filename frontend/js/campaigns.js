let brandMap = {};
let editingCampaignId = null;
let canEdit = false;
let CURRENT_VIEW = "cards";

// Brand context (from Brands page)
let SELECTED_BRAND_ID = localStorage.getItem("selectedBrandId");

// -----------------------------------------------------------
// TOAST
// -----------------------------------------------------------
function toast(msg, type = "success") {
    const box = document.getElementById("toastBox");
    const div = document.createElement("div");
    div.className = `toast toast-${type}`;
    div.textContent = msg;
    box.appendChild(div);
    setTimeout(() => div.remove(), 3000);
}

// -----------------------------------------------------------
// VIEW SWITCH
// -----------------------------------------------------------
function setView(view) {
    CURRENT_VIEW = view;
    document.getElementById("campaignCards").style.display = view === "cards" ? "grid" : "none";
    document.getElementById("campaignTable").style.display = view === "table" ? "" : "none";
}

// -----------------------------------------------------------
// PAGE LOAD
// -----------------------------------------------------------
function loadCampaigns() {
    // ✅ Reset brand context ONLY on refresh
    if (performance.navigation.type === performance.navigation.TYPE_RELOAD) {
        SELECTED_BRAND_ID = null;
        localStorage.removeItem("selectedBrandId");
    }

    const token = localStorage.getItem("token");
    const role = (localStorage.getItem("role") || "").toUpperCase();

    if (!token) {
        window.location.href = "login.html";
        return;
    }

    document.getElementById("userRole").textContent = role;
    canEdit = (role === "ADMIN" || role === "MANAGER");

    if (!canEdit) {
        document.getElementById("btnAddCampaign").style.display = "none";
    }

    setView("cards"); // default view
    loadBrandDropdown(token);
    fetchCampaigns(token);
}

// -----------------------------------------------------------
// FETCH CAMPAIGNS
// -----------------------------------------------------------
async function fetchCampaigns(token) {
    const res = await fetch("/campaigns/", {
        headers: { Authorization: `Bearer ${token}` }
    });

    if (!res.ok) {
        toast("Failed to load campaigns", "error");
        return;
    }

    const data = await res.json();
    const tbody = document.getElementById("campaignTableBody");
    const cards = document.getElementById("campaignCards");

    tbody.innerHTML = "";
    cards.innerHTML = "";

    data.forEach(c => {
        // ---------- TABLE ----------
        const tr = document.createElement("tr");
        tr.dataset.brandId = c.brand_id;
        tr.dataset.platform = c.platform;

        tr.innerHTML = `
            <td>${c.id}</td>
            <td>${c.name}</td>
            <td>${brandMap[c.brand_id]}</td>
            <td>${c.platform.toUpperCase()}</td>
            <td>${c.budget}</td>
            <td>${formatDate(c.start_date)}</td>
            <td>${formatDate(c.end_date)}</td>
            <td>
                ${
                    canEdit
                        ? `<button onclick="openEditModal(${c.id})">Edit</button>
                           <button onclick="deleteCampaign(${c.id})">Delete</button>`
                        : "—"
                }
            </td>
        `;
        tbody.appendChild(tr);

        // ---------- CARD ----------
        if (!SELECTED_BRAND_ID || String(c.brand_id) === String(SELECTED_BRAND_ID)) {
            const card = document.createElement("div");
            card.className = "campaign-card";
            card.onclick = () => openCampaignDetails(c.id);

            card.dataset.brandId = c.brand_id;
            card.dataset.platform = c.platform;

            card.innerHTML = `
                <div class="card-header">
                    <h4>${c.name}</h4>
                    <span class="badge">${c.platform.toUpperCase()}</span>
                </div>

                <div class="card-footer minimal">
                    <span class="budget">₹${c.budget}</span>
                    ${
                        canEdit
                            ? `<div class="actions">
                                    <button onclick="event.stopPropagation(); openEditModal(${c.id})">Edit</button>
                                    <button onclick="event.stopPropagation(); deleteCampaign(${c.id})">Delete</button>

                            </div>`
                            : ""
                    }
                </div>
            `;


            cards.appendChild(card);
        }
    });

    // Apply brand filter only if coming from Brands page
    if (SELECTED_BRAND_ID) {
        applyFilters();
    }
}

// -----------------------------------------------------------
// FILTERS (SEARCH + BRAND + PLATFORM)
// -----------------------------------------------------------
function applyFilters() {
    const search = document.getElementById("campaignSearch").value.toLowerCase();
    const brand = document.getElementById("filterBrand").value;
    const platform = document.getElementById("filterPlatform").value;

    // Clear brand context if user selects All Brands
    if (brand === "") {
        SELECTED_BRAND_ID = null;
        localStorage.removeItem("selectedBrandId");
    }

    // Cards
    document.querySelectorAll("#campaignCards .campaign-card").forEach(card => {
        let show = true;
        if (search && !card.textContent.toLowerCase().includes(search)) show = false;
        if (brand && brand !== brandMap[card.dataset.brandId]) show = false;
        if (platform && platform !== card.dataset.platform) show = false;
        card.style.display = show ? "" : "none";
    });

    // Table
    document.querySelectorAll("#campaignTableBody tr").forEach(row => {
        let show = true;
        if (search && !row.textContent.toLowerCase().includes(search)) show = false;
        if (brand && brand !== row.children[2].textContent) show = false;
        if (platform && platform !== row.dataset.platform) show = false;
        row.style.display = show ? "" : "none";
    });

    // EMPTY STATE CHECK
    const visibleCards = [...document.querySelectorAll("#campaignCards .campaign-card")]
        .filter(card => card.style.display !== "none");

    document.getElementById("emptyState").style.display =
        visibleCards.length === 0 ? "block" : "none";

}

// -----------------------------------------------------------
// BRAND DROPDOWNS
// -----------------------------------------------------------
async function loadBrandDropdown(token) {
    const res = await fetch("/brands/", {
        headers: { Authorization: `Bearer ${token}` }
    });

    const data = await res.json();

    const filterBrand = document.getElementById("filterBrand");
    const brandSelect = document.getElementById("brandSelect");
    const editBrandSelect = document.getElementById("editBrandSelect");

    filterBrand.innerHTML = `<option value="">All Brands</option>`;
    brandSelect.innerHTML = "";
    editBrandSelect.innerHTML = "";

    data.brands.forEach(b => {
        brandMap[b.id] = b.name;
        filterBrand.appendChild(new Option(b.name, b.name));
        brandSelect.appendChild(new Option(b.name, b.id));
        editBrandSelect.appendChild(new Option(b.name, b.id));
    });
}

// -----------------------------------------------------------
// MODALS — ADD
// -----------------------------------------------------------
function showAddModal() {
    if (!canEdit) {
        toast("Permission denied", "error");
        return;
    }
    document.getElementById("campaignModal").style.display = "flex";

}

function closeAddModal() {
    document.getElementById("campaignModal").style.display = "none";
}

// -----------------------------------------------------------
// CREATE CAMPAIGN
// -----------------------------------------------------------
async function submitCampaign() {
    const token = localStorage.getItem("token");

    const payload = {
        name: campName.value,
        brand_id: parseInt(brandSelect.value),
        platform: platformSelect.value,
        budget: parseFloat(campBudget.value),
        start_date: campStart.value,
        end_date: campEnd.value
    };

    const res = await fetch("/campaigns/", {
        method: "POST",
        headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json"
        },
        body: JSON.stringify(payload)
    });

    if (res.ok) {
        toast("Campaign created");
        closeAddModal();
        loadCampaigns();
    } else {
        toast("Failed to create campaign", "error");
    }
}

// -----------------------------------------------------------
// EDIT CAMPAIGN
// -----------------------------------------------------------
function openEditModal(id) {
    if (!canEdit) {
        toast("Permission denied", "error");
        return;
    }

    editingCampaignId = id;
    const token = localStorage.getItem("token");

    fetch(`/campaigns/${id}`, {
        headers: { Authorization: `Bearer ${token}` }
    })
    .then(res => res.json())
    .then(data => {
        editCampName.value = data.name;
        editCampBudget.value = data.budget;
        editCampStart.value = formatDate(data.start_date);
        editCampEnd.value = formatDate(data.end_date);
        editPlatformSelect.value = data.platform;
        editBrandSelect.value = data.brand_id;

        editCampaignModal.style.display = "flex";

    });
}

function closeEditModal() {
    editCampaignModal.style.display = "none";
}

async function saveCampaignEdit() {
    const token = localStorage.getItem("token");

    const payload = {
        name: editCampName.value,
        brand_id: parseInt(editBrandSelect.value),
        platform: editPlatformSelect.value,
        budget: parseFloat(editCampBudget.value),
        start_date: editCampStart.value,
        end_date: editCampEnd.value
    };

    const res = await fetch(`/campaigns/${editingCampaignId}`, {
        method: "PUT",
        headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json"
        },
        body: JSON.stringify(payload)
    });

    if (res.ok) {
        toast("Campaign updated");
        closeEditModal();
        loadCampaigns();
    } else {
        toast("Failed to update campaign", "error");
    }
}

// -----------------------------------------------------------
// DELETE
// -----------------------------------------------------------
async function deleteCampaign(id) {
    if (!confirm("Delete this campaign?")) return;

    await fetch(`/campaigns/${id}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${localStorage.getItem("token")}` }
    });

    toast("Campaign deleted");
    loadCampaigns();
}

// -----------------------------------------------------------
// HELPERS
// -----------------------------------------------------------
function formatDate(d) {
    return d ? d.split("T")[0] : "-";
}

// -----------------------------------------------------------
// LOGOUT
// -----------------------------------------------------------
function logout() {
    localStorage.clear();
    window.location.href = "login.html";
}


// -----------------------------------------------------------
// CAMPAIGN DETAILS (SLIDE-OVER)
// -----------------------------------------------------------
function openCampaignDetails(id) {
    const token = localStorage.getItem("token");

    fetch(`/campaigns/${id}`, {
        headers: { Authorization: `Bearer ${token}` }
    })
    .then(res => res.json())
    .then(c => {
        document.getElementById("d_name").textContent = c.name;
        document.getElementById("d_brand").textContent = brandMap[c.brand_id];
        document.getElementById("d_platform").textContent = c.platform.toUpperCase();
        document.getElementById("d_budget").textContent = c.budget;
        document.getElementById("d_start").textContent = formatDate(c.start_date);
        document.getElementById("d_end").textContent = formatDate(c.end_date);
        document.getElementById("d_created").textContent = formatDate(c.created_at);

        document.getElementById("campaignDetailsPanel").classList.add("open");
    });
}

function closeCampaignDetails() {
    document.getElementById("campaignDetailsPanel").classList.remove("open");
}

