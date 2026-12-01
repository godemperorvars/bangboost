// ===== NEW: backend address (change to your Render URL when deployed) =====
const API_URL = ["localhost", "127.0.0.1"].includes(location.hostname)
    ? "http://127.0.0.1:8000"
    : "https://bangboost.onrender.com";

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

function hideAgentList() {
    const form = document.getElementById("popup-agentList");
    if (form) form.style.display = 'none';
}

function closePopup() {
    hideAgentList();
    document.getElementById("popup-overlay").style.display = 'none';
    document.getElementById("popup-login").style.display = 'none';
    document.getElementById("popup-signup").style.display = 'none';
    document.getElementById("popup-agentList").style.display = 'none';
}

function agentCheckboxes() {
    return document.querySelectorAll('#popup-agentList input[type="checkbox"]');
}

async function openAgentList() {
    const form = document.getElementById("popup-agentList");
    if (!form) return;

    const loggedIn = !!sessionStorage.getItem("access_token");

    document.getElementById("popup-overlay").style.display = 'flex';
    document.getElementById("popup-login").style.display = 'none';
    document.getElementById("popup-signup").style.display = 'none';
    form.style.display = 'block';

    // guests: the save button becomes a login prompt
    document.getElementById("al-update").value =
        loggedIn ? "Save list" : "Log in to save roster";
    document.getElementById("agentlist-message").textContent = "";

    if (!loggedIn) return;

    // logged in: tick the agents they saved before
    try {
        const data = await apiFetch("/roster");
        if (!data) return;
        const owned = new Set(data.agents);
        agentCheckboxes().forEach((cb) => { cb.checked = owned.has(cb.value); });
    } catch (err) {
        showMessage("agentlist-message", err.message);
    }
}


async function updateList(event) {
    event.preventDefault();
    console.log("breakpoint 1");
    // guests: the button reads "Log in to save roster", so open the login form
    if (!sessionStorage.getItem("access_token")) {
        openLogin();
        return;
    }
    console.log("breakpoint 2");
    const agents = [...new Set(
        Array.from(agentCheckboxes()).filter((cb) => cb.checked).map((cb) => cb.value)
    )];
    if (agents.length === 0) {
        showMessage("agentlist-message", "Pick at least one agent.");
        return;
    }

    const btn = document.getElementById("al-update");
    btn.disabled = true;
    try {
        const data = await apiFetch("/roster", {
            method: "PUT",
            body: JSON.stringify({ agents }),
        });
        if (data) showMessage("agentlist-message", `Saved ${data.saved} agents.`);
    } catch (err) {
        showMessage("agentlist-message", err.message);
    } finally {
        btn.disabled = false;
    }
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

// Calls a backend route with the logged-in user's token
async function apiFetch(path, options = {}) {
    const res = await fetch(`${API_URL}${path}`, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${sessionStorage.getItem("access_token")}`,
        },
    });
    if (res.status === 401) {   // expired or invalid login
        logout();
        return null;
    }
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
        throw new Error(data.detail || "Something went wrong");
    }
    return data;
}

// textContent (not innerHTML), so AI text can never inject HTML into the page
function addMessage(role, text) {
    const history = document.getElementById("history");
    const p = document.createElement("p");
    p.className = role === "user" ? "msg_user" : "msg_bot";
    p.textContent = text;
    history.appendChild(p);
    history.scrollTop = history.scrollHeight;
    return p;
}

async function loadHistory() {
    const history = document.getElementById("history");
    if (!history) return;                       // not on the chat page
    history.innerHTML = "";                     // remove the placeholder test messages

    if (!sessionStorage.getItem("access_token")) {
        addMessage("assistant", "Log in to start chatting.");
        return;
    }
    try {
        const msgs = await apiFetch("/chat/history");
        if (msgs) msgs.forEach((m) => addMessage(m.role, m.content));
    } catch (err) {
        addMessage("assistant", err.message);
    }
}

async function sendMsg(event) {
    event.preventDefault();

    if (!sessionStorage.getItem("access_token")) {
        openLogin();
        return;
    }

    const input = document.getElementById("msgBox");
    const sendBtn = document.getElementById("send");
    const question = input.value.trim();
    if (!question) return;

    addMessage("user", question);
    input.value = "";
    sendBtn.disabled = true;
    const pending = addMessage("assistant", "Thinking...");

    try {
        const data = await apiFetch("/chat", {
            method: "POST",
            body: JSON.stringify({ question }),
        });
        pending.textContent = data ? data.answer : "";
    } catch (err) {
        pending.textContent = err.message;
    } finally {
        sendBtn.disabled = false;
        input.focus();
    }
}

async function importFromHoyolab() {
    if (!sessionStorage.getItem("access_token")) {
        openLogin();                       // guests need an account to save a roster
        return;
    }

    const ltuid_v2 = document.getElementById("h-ltuid").value.trim();
    const ltoken_v2 = document.getElementById("h-ltoken").value.trim();
    if (!ltuid_v2 || !ltoken_v2) {
        showMessage("agentlist-message", "Enter both cookie values.");
        return;
    }

    const btn = document.getElementById("h-import");
    btn.disabled = true;
    showMessage("agentlist-message", "Importing...");

    try {
        const data = await apiFetch("/roster/import", {
            method: "POST",
            body: JSON.stringify({ ltuid_v2, ltoken_v2 }),
        });
        if (data) {
            const owned = new Set(data.agents);
            agentCheckboxes().forEach((cb) => { cb.checked = owned.has(cb.value); });

            let msg = `Imported ${data.imported} agents.`;
            if (data.unmatched.length) {
                msg += ` Not recognised: ${data.unmatched.join(", ")}.`;
            }
            showMessage("agentlist-message", msg);
        }
    } catch (err) {
        showMessage("agentlist-message", err.message);
    } finally {
        document.getElementById("h-ltoken").value = "";   // don't leave the token sitting in the page
        btn.disabled = false;
    }
}

loadHistory();
