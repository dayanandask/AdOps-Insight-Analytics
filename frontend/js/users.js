// users.js — FINAL with Admin-only User Creation (NON-BREAKING)

// --------------------------------------------------
// ROLE MAPS (keep as-is)
// --------------------------------------------------
const ROLE_NAME_TO_ID = {
  "admin": 1,
  "manager": 2,
  "analyst": 3,
  "executive": 4
};

const ROLE_ID_TO_NAME = Object.fromEntries(
  Object.entries(ROLE_NAME_TO_ID).map(([k, v]) => [String(v), k])
);

// --------------------------------------------------
// CURRENT USER ID HELPER
// --------------------------------------------------
function getCurrentUserId() {
    const id = localStorage.getItem("user_id");
    if (id) return parseInt(id, 10);

    const token = localStorage.getItem("token");
    if (!token) return null;

    try {
        const payload = JSON.parse(atob(token.split(".")[1]));
        return payload.sub ? parseInt(payload.sub, 10) : null;
    } catch {
        return null;
    }
}

// --------------------------------------------------
// PAGE LOAD
// --------------------------------------------------
function loadUsersPage() {
    console.log("➡ loadUsersPage started");

    const token = localStorage.getItem("token");
    const role = (localStorage.getItem("role") || "").toLowerCase();

    if (!token) {
        window.location.href = "login.html";
        return;
    }

    const userRoleEl = document.getElementById("userRole");
    if (userRoleEl) userRoleEl.textContent = role.toUpperCase();

    // 🔐 Admin-only Add User button
    const addBtn = document.getElementById("addUserBtn");
    if (addBtn && role !== "admin") {
        addBtn.style.display = "none";
    }

    fetchUsers(token);
}

// --------------------------------------------------
// FETCH USERS
// --------------------------------------------------
async function fetchUsers(token) {
    try {
        const res = await fetch("/users/", {
            headers: { "Authorization": `Bearer ${token}` }
        });

        const data = await res.json();
        const users = Array.isArray(data) ? data : data.users || [];

        const tbody = document.getElementById("usersTableBody");
        tbody.innerHTML = "";

        // ✅ FIX: define admin flag HERE
        const isAdminLocal =
            (localStorage.getItem("role") || "").toLowerCase() === "admin";

        const currentUserId = getCurrentUserId();

        users.forEach(u => {
            const id = u.id;
            const username = u.username;
            const email = u.email;
            const roleId = u.role_id;
            const roleName = ROLE_ID_TO_NAME[String(roleId)] || "N/A";

            const isSelf = currentUserId === id;

            // Role dropdown (existing feature RESTORED)
            const roleOptions = Object.keys(ROLE_NAME_TO_ID).map(r => {
                const selected = r === roleName ? "selected" : "";
                return `<option value="${r}" ${selected}>${r.toUpperCase()}</option>`;
            }).join("");

            const assignRoleHTML = isAdminLocal
                ? `<select id="roleSelect_${id}" class="role-select">${roleOptions}</select>`
                : `<span class="small-muted">—</span>`;

            // Action buttons (Save + Delete safely)
            let actionHTML = `<span class="small-muted">No permission</span>`;

            if (isAdminLocal && !isSelf) {
                actionHTML = `
                    <button class="save-btn" onclick="saveUserRole(${id})">Save</button>
                    <button class="delete-btn" onclick="deleteUser(${id}, '${username}')">Delete</button>
                `;
            } else if (isSelf) {
                actionHTML = `<span class="small-muted">You</span>`;
            }

            tbody.innerHTML += `
                <tr>
                    <td>${id}</td>
                    <td>
                        <strong>${username}</strong>
                        <div class="small-muted">${email}</div>
                    </td>
                    <td>${roleName}</td>
                    <td>${assignRoleHTML}</td>
                    <td>${actionHTML}</td>
                </tr>
            `;
        });

    } catch (err) {
        console.error(err);
        toast("Failed to load users", "error");
    }
}

// --------------------------------------------------
// SAVE USER ROLE (unchanged)
// --------------------------------------------------
async function saveUserRole(userId) {
    const token = localStorage.getItem("token");
    if (!token) return toast("Authentication required", "error");

    const select = document.getElementById(`roleSelect_${userId}`);
    const roleId = ROLE_NAME_TO_ID[select.value];

    if (getCurrentUserId() === userId) {
        return toast("You cannot change your own role", "error");
    }

    const btn = document.getElementById(`saveBtn_${userId}`);
    if (btn) { btn.disabled = true; btn.textContent = "Saving..."; }

    try {
        const res = await fetch(`/users/${userId}/role?role_id=${roleId}`, {
            method: "PUT",
            headers: { "Authorization": `Bearer ${token}` }
        });

        const payload = await res.json().catch(() => ({}));

        if (res.ok) {
            toast(payload.message || "Role updated", "success");
            setTimeout(loadUsersPage, 300);
        } else {
            toast(payload.detail || "Role update failed", "error");
        }
    } catch {
        toast("Network error", "error");
    } finally {
        if (btn) { btn.disabled = false; btn.textContent = "Save"; }
    }
}

// --------------------------------------------------
// ADD USER MODAL HANDLERS (NEW)
// --------------------------------------------------
function openAddUserModal() {
    document.getElementById("addUserModal").style.display = "flex";
}

function closeAddUserModal() {
    document.getElementById("addUserModal").style.display = "none";
}

// --------------------------------------------------
// REGISTER NEW USER (Admin only, uses existing endpoint)
// --------------------------------------------------
async function registerUser() {
    const token = localStorage.getItem("token");

    const username = regUsername.value.trim();
    const email = regEmail.value.trim();
    const password = regPassword.value;
    const roleName = regRole.value.toLowerCase();

    if (!username || !email || !password || !roleName) {
        toast("All fields are required", "error");
        return;
    }

    const role_id = ROLE_NAME_TO_ID[roleName];
    if (!role_id) {
        toast("Invalid role selected", "error");
        return;
    }

    const payload = {
        username,
        email,
        password,
        role_id   // ✅ THIS is the fix
    };

    try {
        const res = await fetch("/users/register", {
            method: "POST",
            headers: {
                "Authorization": `Bearer ${token}`,
                "Content-Type": "application/json"
            },
            body: JSON.stringify(payload)
        });

        const data = await res.json().catch(() => ({}));

        if (res.ok) {
            toast("User created successfully", "success");
            closeAddUserModal();
            loadUsersPage();
        } else {
            toast(data.detail || "Failed to create user", "error");
        }
    } catch (err) {
        console.error(err);
        toast("Network error while creating user", "error");
    }
}


// Delete User
async function deleteUser(userId, username) {
    const token = localStorage.getItem("token");
    if (!token) {
        toast("Authentication required", "error");
        return;
    }

    const confirmDelete = confirm(
        `Are you sure you want to deactivate user "${username}"?\n\nThis user will not be able to log in again.`
    );

    if (!confirmDelete) return;

    try {
        const res = await fetch(`/users/${userId}`, {
            method: "DELETE",
            headers: {
                "Authorization": `Bearer ${token}`
            }
        });

        const data = await res.json().catch(() => ({}));

        if (res.ok) {
            toast(data.message || "User deactivated", "success");
            loadUsersPage(); // refresh list
        } else {
            toast(data.detail || "Failed to delete user", "error");
        }

    } catch (err) {
        console.error(err);
        toast("Network error while deleting user", "error");
    }
}




// --------------------------------------------------
// HELPERS
// --------------------------------------------------
function escapeHtml(str) {
    return String(str || "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

function toast(msg, type = "success") {
    const box = document.getElementById("toastBox");
    if (!box) return alert(msg);

    const div = document.createElement("div");
    div.className = `toast toast-${type}`;
    if (type === "error") div.classList.add("toast-error");
    div.textContent = msg;
    box.appendChild(div);
    setTimeout(() => div.remove(), 3000);
}

// --------------------------------------------------
// LOGOUT
// --------------------------------------------------
function logout() {
    localStorage.clear();
    window.location.href = "login.html";
}
