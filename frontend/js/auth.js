async function login() {
    const email = document.getElementById("email").value;
    const password = document.getElementById("password").value;
    const errorMsg = document.getElementById("errorMsg");

    const response = await fetch("/users/login", {
        method: "POST",
        headers: {
            "Content-Type": "application/x-www-form-urlencoded"
        },
        body: `username=${encodeURIComponent(email)}&password=${encodeURIComponent(password)}`
    });

    if (response.ok) {
        const data = await response.json();
        console.log("LOGIN RESPONSE RAW:", data);

        localStorage.setItem("token", data.access_token);
        localStorage.setItem("role", data.role);
        localStorage.setItem("role_id", data.role_id);

        window.location.href = "/frontend/pages/dashboard.html";
    } else {
        errorMsg.textContent = "Invalid login, please try again.";
    }
}
