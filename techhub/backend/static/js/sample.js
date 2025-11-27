function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let cookie of cookies) {
            cookie = cookie.trim();
            if (cookie.startsWith(name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}
async function loginUser(event) {
    if (event) event.preventDefault();
    const username = document.querySelector("#username").value.trim();
    const password = document.querySelector("#password").value.trim();
    const errorBox = document.querySelector("#error-box");
    const loginBtn = document.querySelector("#login-btn");
    errorBox.innerText = "";
    errorBox.style.display = "none";
    if (!username || !password) {
        errorBox.innerText = !username && !password
            ? "Please enter your username and password."
            : !username
            ? "Please enter your username."
            : "Please enter your password.";
        errorBox.style.display = "block";
        return;
    }
    loginBtn.disabled = true;
    loginBtn.innerText = "Logging in...";
    try {
        const token = typeof csrfToken !== 'undefined' ? csrfToken : getCookie('csrftoken');
        const loginUrl = typeof ajaxLoginUrl !== 'undefined' ? ajaxLoginUrl : '/ajax/login/';
        const response = await fetch(loginUrl, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": token
            },
            body: JSON.stringify({ username, password })
        });
        const result = await response.json();
        if (result.success) {
            window.location.href = result.redirect_url;
        } else {
            errorBox.innerText = result.error || "Invalid login credentials.";
            errorBox.style.display = "block";
        }
    } catch (error) {
        errorBox.innerText = "Something went wrong. Please try again.";
        errorBox.style.display = "block";
        console.error("Login error:", error);
    } finally {
        loginBtn.disabled = false;
        loginBtn.innerText = "Login";
    }
}
window.loginUser = loginUser;
function togglePassword() {
    const passwordInput = document.getElementById("password");
    const eyeIcon = document.getElementById("eye-icon");
    const parentSpan = eyeIcon.parentElement;
    const openIcon = parentSpan.dataset.eyeOpen || eyeIconOpen;
    const closedIcon = parentSpan.dataset.eyeClosed || eyeIconClosed;
    if (passwordInput.type === "password") {
        passwordInput.type = "text";
        eyeIcon.src = openIcon;
        eyeIcon.alt = "Hide Password";
    } else {
        passwordInput.type = "password";
        eyeIcon.src = closedIcon;
        eyeIcon.alt = "Show Password";
    }
}
document.addEventListener("DOMContentLoaded", () => {
    const usernameInput = document.getElementById("username");
    const passwordInput = document.getElementById("password");
    [usernameInput, passwordInput].forEach(input =>
        input.addEventListener("keydown", (event) => {
            if (event.key === "Enter") {
                event.preventDefault();
                loginUser(event);
            }
        })
    );
});