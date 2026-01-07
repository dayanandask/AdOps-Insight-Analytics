let canEdit = false;

function toast(msg, type="success") {
    const box = document.getElementById("toastBox");
    const div = document.createElement("div");
    div.className = `toast toast-${type}`;
    div.textContent = msg;
    box.appendChild(div);
    setTimeout(() => div.remove(), 3000);
}

function loadBrands() {
    const token = localStorage.getItem("token");
    const role = (localStorage.getItem("role") || "").toUpperCase();

    if (!token) {
        window.location.href = "login.html";
        return;
    }

    document.getElementById("userRole").textContent = role;
    canEdit = (role === "ADMIN" || role === "MANAGER");

    document.getElementById("btnAddBrand").style.display = canEdit ? "" : "none";
    fetchBrands(token);
}

async function fetchBrands(token) {
    const res = await fetch("/brands/", {
        headers: { Authorization: `Bearer ${token}` }
    });

    if (!res.ok) {
        toast("Failed to load brands", "error");
        return;
    }

    const data = await res.json();
    const grid = document.getElementById("brandGrid");
    grid.innerHTML = "";

    data.brands.forEach(brand => {
        const card = document.createElement("div");
        card.className = "brand-card";

        card.onclick = () => {
            localStorage.setItem("selectedBrandId", brand.id);
            localStorage.setItem("selectedBrandName", brand.name);
            window.location.href = "campaigns.html";
        };

        card.innerHTML = `
            <div class="brand-title">${brand.name}</div>
            <div class="brand-actions">
                ${canEdit ? `
                    <button onclick="event.stopPropagation(); editBrand(${brand.id}, '${brand.name}')">Edit</button>
                    <button onclick="event.stopPropagation(); deleteBrand(${brand.id})">Delete</button>
                ` : ""}
            </div>
        `;
        grid.appendChild(card);
    });
}

function filterBrands() {
    const val = document.getElementById("brandSearch").value.toLowerCase();
    document.querySelectorAll(".brand-card").forEach(card => {
        card.style.display = card.textContent.toLowerCase().includes(val) ? "" : "none";
    });
}

function showAddBrandModal() {
    if (!canEdit) return toast("Permission denied", "error");
    document.getElementById("brandModal").style.display = "flex";
}


function closeAddBrandModal() {
    document.getElementById("brandModal").style.display = "none";
}

async function submitBrand() {
    const name = document.getElementById("brandNameInput").value.trim();
    const token = localStorage.getItem("token");

    if (!name) return toast("Brand name required", "error");

    const res = await fetch("/brands/", {
        method: "POST",
        headers: {
            "Authorization": `Bearer ${token}`,
            "Content-Type": "application/json"
        },
        body: JSON.stringify({ name })
    });

    if (res.ok) {
        toast("Brand created");
        closeAddBrandModal();
        fetchBrands(token);
    } else {
        toast("Failed to create brand", "error");
    }
}

function editBrand(id, name) {
    const newName = prompt("Edit brand name:", name);
    if (!newName) return;

    fetch(`/brands/${id}`, {
        method: "PUT",
        headers: {
            "Authorization": `Bearer ${localStorage.getItem("token")}`,
            "Content-Type": "application/json"
        },
        body: JSON.stringify({ name: newName })
    }).then(() => loadBrands());
}

function deleteBrand(id) {
    if (!confirm("Delete brand?")) return;

    fetch(`/brands/${id}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${localStorage.getItem("token")}` }
    }).then(() => loadBrands());
}

function logout() {
    localStorage.clear();
    window.location.href = "login.html";
}
