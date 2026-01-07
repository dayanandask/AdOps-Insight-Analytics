async function loadUploadPage() {
    console.log("CSV Upload Page Loaded");
    const token = localStorage.getItem("token");
    const role = localStorage.getItem("role");

    if (!token) {
        window.location.href = "login.html";
        return;
    }

    document.getElementById("userRole").textContent = role.toUpperCase();

    loadCampaignDropdown(token);
}

async function loadCampaignDropdown(token) {
    try {
        const res = await fetch("/campaigns/", {
            headers: { "Authorization": `Bearer ${token}` }
        });

        if (!res.ok) {
            console.error("❗ Failed to fetch campaigns — HTTP", res.status);
            return;
        }

        // Read raw response
        const raw = await res.text();
        console.log("RAW Campaign Response:", raw);

        // Try parse JSON
        let data = null;
        try {
            data = JSON.parse(raw);
        } catch (err) {
            console.error("❗ JSON parse failed:", err);
            return;
        }

        console.log("Parsed Campaign Data:", data);

        // Determine whether data is array or object
        let campaigns = [];

        if (Array.isArray(data)) {
            campaigns = data;
        }
        else if (data.campaigns && Array.isArray(data.campaigns)) {
            campaigns = data.campaigns;
        }
        else {
            console.error("❗ Unexpected API response format");
            return;
        }

        if (!campaigns.length) {
            console.warn("⚠ No campaigns available");
            return;
        }

        const dropdown = document.getElementById("campaignSelect");
        dropdown.innerHTML = "";

        campaigns.forEach(c => {
            let opt = document.createElement("option");
            opt.value = c.id;
            opt.textContent = `${c.name} — ${c.platform}`;
            dropdown.appendChild(opt);
        });

        console.log("✔ Campaign dropdown populated");

    } catch (error) {
        console.error("❗ loadCampaignDropdown error:", error);
    }
}


async function uploadCSV() {
    const token = localStorage.getItem("token");
    const csvFile = document.getElementById("csvFileInput").files[0];
    const campaign_id = document.getElementById("campaignSelect").value;
    const platform = document.getElementById("platformSelect").value;
    const statusBox = document.getElementById("uploadStatus");

    if (!csvFile) {
        alert("Please select a CSV file first");
        return;
    }

    let formData = new FormData();
    formData.append("file", csvFile);
    formData.append("campaign_id", campaign_id);
    formData.append("platform", platform);

    const res = await fetch("/ad_data/upload_csv/", {
        method: "POST",
        headers: { "Authorization": `Bearer ${token}` },
        body: formData
    });

    if (res.ok) {
        statusBox.textContent = "✔ Upload Successful!";
        statusBox.style.color = "green";
    } else {
        statusBox.textContent = "❌ Upload Failed";
        statusBox.style.color = "red";
    }
}

// -----------------------------------------------------------
// DRAG & DROP CSV
// -----------------------------------------------------------
const dropZone = document.getElementById("dropZone");
const fileInput = document.getElementById("csvFileInput");
const fileNameBox = document.getElementById("fileName");

dropZone.addEventListener("click", () => fileInput.click());

dropZone.addEventListener("dragover", e => {
    e.preventDefault();
    dropZone.classList.add("dragover");
});

dropZone.addEventListener("dragleave", () => {
    dropZone.classList.remove("dragover");
});

dropZone.addEventListener("drop", e => {
    e.preventDefault();
    dropZone.classList.remove("dragover");

    const file = e.dataTransfer.files[0];
    if (file && file.name.endsWith(".csv")) {
        fileInput.files = e.dataTransfer.files;
        fileNameBox.textContent = `📄 ${file.name}`;
    } else {
        alert("Please upload a valid CSV file");
    }
});

fileInput.addEventListener("change", () => {
    if (fileInput.files.length) {
        fileNameBox.textContent = `📄 ${fileInput.files[0].name}`;
    }
});


function logout() {
    localStorage.removeItem("token");
    localStorage.removeItem("role");
    localStorage.removeItem("role_id");
    window.location.href = "login.html";
}
