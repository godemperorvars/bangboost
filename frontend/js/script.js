// ===== NEW: backend address (change to your Render URL when deployed) =====
const API_URL = "https://bangboost.onrender.com";

// ===== NEW: helpers =====
function showMessage(id, text) {
    const el = document.getElementById(id);
    el.textContent = text;
    el.style.display = 'inline';
}

async function postJSON(path, body) {
    const res = await fetch(`${API_URL}${path}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
        throw new Error(data.detail || "Something went wrong");
    }
    return data;
}

// ===== YOUR EXISTING CODE (unchanged) =====
function isLoggedin() {
    document.getElementById("logout").style.display = 'none';

    const display_LoggedIn = document.getElementById("user-container");
    const display_LoggedOut = document.getElementById("btn-container");
    const display_Username = document.getElementById("currUser");
    const username = sessionStorage.getItem("current_user");
    
    if (username != null) {
        display_Username.innerHTML = `<i class="material-icons">person</i> <span id="currUserName"></span> <i id="dropdownIcon" class="material-icons">arrow_drop_down</i>`;
        document.getElementById("currUserName").textContent = username;
        display_LoggedOut.style.display = 'none';
        display_LoggedIn.style.display = 'inherit';
    }
    else {
        display_Username.textContent = '';
        display_LoggedOut.style.display = 'inherit';
        display_LoggedIn.style.display = 'none';
    }
}
isLoggedin();

function logout() {
    sessionStorage.clear();
    console.log("Logged out");
    location.reload();
}

function showDropdown() {
    const userOptions = document.getElementById("logout");
    const dropdownIcon = document.getElementById("dropdownIcon");

    if (userOptions.style.display === 'none') {
        userOptions.style.display = 'inherit';
        dropdownIcon.innerText = 'arrow_drop_up';
    }
    else {
        userOptions.style.display = 'none';
        dropdownIcon.innerText = 'arrow_drop_down';
    }
}

function togglePasswordDisplay(field, self) {
    event.preventDefault(); // Prevents page refresh on click
    
    let fieldObj = document.getElementById(field);
    let selfObj = document.getElementById(self);
    
    fieldObj.type = fieldObj.type === 'password' ? 'text' : 'password';
    selfObj.textContent = fieldObj.type === 'password' ? 'Show' : 'Hide';
}

function closePopup() {
    document.getElementById("popup-overlay").style.display = 'none';
    document.getElementById("popup-login").style.display = 'none';
    document.getElementById("popup-signup").style.display = 'none';
    document.getElementById("popup-agentList").style.display = 'none';
}

function openSignup() {
    document.getElementById("popup-overlay").style.display = 'flex';
    
    document.getElementById("popup-login").style.display = 'none';
    document.getElementById("popup-signup").style.display = 'inline';
    document.getElementById("popup-agentList").style.display = 'none';
    
    console.log(overlay.style.display);
}

function openLogin() {
    document.getElementById("popup-overlay").style.display = 'flex';
    
    document.getElementById("popup-login").style.display = 'inline';
    document.getElementById("popup-signup").style.display = 'none';
    document.getElementById("popup-agentList").style.display = 'none';
    
    console.log('login opened');
}

function openAgentList() {
    document.getElementById("popup-overlay").style.display = 'flex';
    
    document.getElementById("popup-login").style.display = 'none';
    document.getElementById("popup-signup").style.display = 'none';
    document.getElementById("popup-agentList").style.display = 'inline';
    
    console.log('agent list opened');
}

async function signup(event) {
    event.preventDefault(); // stop the form from reloading the page

    document.getElementById("pw-warning").style.display = 'none';

    const email = document.getElementById("s-email").value;
    const username = document.getElementById("s-username").value;
    const password = document.getElementById("s-password").value;
    const confirm = document.getElementById("s-password-confirm").value;

    if (password !== confirm) {
        document.getElementById("pw-warning").style.display = 'inline';
        return;
    }

    try {
        const data = await postJSON("/signup", { email, username, password });
        if (data.logged_in) {
            sessionStorage.setItem("access_token", data.access_token);
            sessionStorage.setItem("refresh_token", data.refresh_token);
            sessionStorage.setItem("current_user", data.username || username);
            isLoggedin();
            closePopup();
        } else {
            showMessage("signup-message", data.message);
        }
    } catch (err) {
        showMessage("signup-message", err.message);
    }
}

async function login(event) {
    event.preventDefault();

    const email = document.getElementById("l-email").value;
    const password = document.getElementById("l-password").value;

    try {
        const data = await postJSON("/login", { email, password });
        sessionStorage.setItem("access_token", data.access_token);
        sessionStorage.setItem("refresh_token", data.refresh_token);
        sessionStorage.setItem("current_user", data.username || data.email.split("@")[0]);
        isLoggedin();   // swap the buttons for the account button
        closePopup();
    } catch (err) {
        showMessage("login-message", err.message);
    }
}

async function sendMsg(event) {
    event.preventDefault();
}

async function updateList(event) {
    event.preventDefault();
}