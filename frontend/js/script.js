// ===== NEW: backend address (change to your Render URL when deployed) =====
const API_URL = "http://127.0.0.1:8000";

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
}

function openSignup() {
    document.getElementById("popup-overlay").style.display = 'flex';
    
    document.getElementById("popup-login").style.display = 'none';
    document.getElementById("popup-signup").style.display = 'inline';
    
    console.log(overlay.style.display);
}

function openLogin() {
    document.getElementById("popup-overlay").style.display = 'flex';
    
    document.getElementById("popup-login").style.display = 'inline';
    document.getElementById("popup-signup").style.display = 'none';
    
    console.log('login opened');
}

// ===== signup(): your comments kept, new code added where "add code here" was =====
async function signup() {
    // Check if passwords match
    // if () {
    //     document.getElementById("pw-warning").style.display = 'inline';
    //     return
    // }

    document.getElementById("pw-warning").style.display = 'none';

    // NEW: read the form values (rename ids to match your HTML)
    const email = document.getElementById("signup-email").value;
    const username = document.getElementById("signup-username").value;
    const password = document.getElementById("signup-password").value;
    const confirm = document.getElementById("signup-confirm").value;

    // NEW: password match check
    if (password !== confirm) {
        document.getElementById("pw-warning").style.display = 'inline';
        return;
    }

    // NEW: send to backend
    try {
        const data = await postJSON("/signup", { email, username, password });
        showMessage("signup-message", data.message);
    } catch (err) {
        showMessage("signup-message", err.message);
    }
}

// ===== NEW: login() =====
async function login() {
    const email = document.getElementById("login-email").value;
    const password = document.getElementById("login-password").value;

    try {
        const data = await postJSON("/login", { email, password });
        sessionStorage.setItem("access_token", data.access_token);
        sessionStorage.setItem("refresh_token", data.refresh_token);
        closePopup();
    } catch (err) {
        showMessage("login-message", err.message);
    }
}