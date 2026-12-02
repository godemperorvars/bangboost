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
    const menu = document.getElementById("dropdownMenu");
    if (menu) menu.style.display = 'none';   // the whole account menu (settings + log out) starts closed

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

        if (location.pathname.endsWith("settings.html")) location.replace("index.html");
    }
}
isLoggedin();

function logout() {
    sessionStorage.clear();
    console.log("Logged out");
    location.reload();
}

function showDropdown() {
    const userOptions = document.getElementById("dropdownMenu");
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

function hideForgot() {
    const form = document.getElementById("popup-forgot");
    if (form) form.style.display = 'none';
}

function closePopup() {
    hideAgentList();
    hideForgot();   // safe on pages that have no agent list (e.g. index.html)
    document.getElementById("popup-overlay").style.display = 'none';
    document.getElementById("popup-login").style.display = 'none';
    document.getElementById("popup-signup").style.display = 'none';
}

function agentCheckboxes() {
    return document.querySelectorAll('#popup-agentList input[type="checkbox"]');
}

// ===== NEW: guest roster, kept on this device only (never sent to the database) =====
const GUEST_ROSTER_KEY = "guest_roster";

function getGuestRoster() {
    try {
        const raw = localStorage.getItem(GUEST_ROSTER_KEY);
        const list = raw ? JSON.parse(raw) : [];
        return Array.isArray(list) ? list.filter((n) => typeof n === "string") : [];
    } catch (e) {
        return [];   // storage blocked or corrupted: act like nothing was saved
    }
}

function setGuestRoster(names) {
    try {
        localStorage.setItem(GUEST_ROSTER_KEY, JSON.stringify(names));
        return true;
    } catch (e) {
        return false;
    }
}

// Level/mindscape found by a HoYoLAB import, held here until the user presses Save
let importedDetails = {};

const AGENTS = [["Alexandrina Sebastiane", "S", "Electric", "Support"], ["Anby Demara", "A", "Electric", "Stun"], ["Anton Ivanov", "A", "Electric", "Attack"], ["Ben Bigger", "A", "Fire", "Defense"], ["Billy Kid", "A", "Physical", "Attack"], ["Corin Wickes", "A", "Physical", "Attack"], ["Ellen Joe", "S", "Ice", "Attack"], ["Grace Howard", "S", "Electric", "Anomaly"], ["Koleda Belobog", "S", "Fire", "Stun"], ["Luciana de Montefio", "A", "Fire", "Support"], ["Nekomiya Mana", "S", "Physical", "Attack"], ["Nicole Demara", "A", "Ether", "Support"], ["Piper Wheel", "A", "Physical", "Anomaly"], ["Soldier 11", "S", "Fire", "Attack"], ["Soukaku", "A", "Ice", "Support"], ["Von Lycaon", "S", "Ice", "Stun"], ["Zhu Yuan", "S", "Ether", "Attack"], ["Qingyi", "S", "Electric", "Stun"], ["Jane Doe", "S", "Physical", "Anomaly"], ["Seth Lowell", "A", "Electric", "Defense"], ["Caesar King", "S", "Physical", "Defense"], ["Burnice White", "S", "Fire", "Anomaly"], ["Tsukishiro Yanagi", "S", "Electric", "Anomaly"], ["Lighter", "S", "Fire", "Stun"], ["Asaba Harumasa", "S", "Electric", "Attack"], ["Hoshimi Miyabi", "S", "Frost", "Anomaly"], ["Astra Yao", "S", "Ether", "Support"], ["Evelyn Chevalier", "S", "Fire", "Attack"], ["Pulchra Fellini", "A", "Physical", "Stun"], ["Soldier 0 - Anby", "S", "Electric", "Attack"], ["Trigger", "S", "Electric", "Stun"], ["Vivian Banshee", "S", "Ether", "Anomaly"], ["Hugo Vlad", "S", "Ice", "Attack"], ["Pan Yinhu", "A", "Physical", "Defense"], ["Yixuan", "S", "Auric Ink", "Rupture"], ["Ju Fufu", "S", "Fire", "Stun"], ["Ukinami Yuzuha", "S", "Physical", "Support"], ["Alice Thymefield", "S", "Physical", "Anomaly"], ["Seed", "S", "Electric", "Attack"], ["Orphie Magnusson & Magus", "S", "Fire", "Attack"], ["Komano Manato", "A", "Fire", "Rupture"], ["Lucia Elowen", "S", "Ether", "Support"], ["Yidhari Murphy", "S", "Ice", "Rupture"], ["Dialyn", "S", "Physical", "Stun"], ["Banyue", "S", "Fire", "Rupture"], ["Ye Shunguang", "S", "Honed Edge", "Attack"], ["Zhao", "S", "Ice", "Defense"], ["Sunna", "S", "Physical", "Support"], ["Aria", "S", "Ether", "Anomaly"], ["Nangong Yu", "S", "Ether", "Stun"], ["Cissia", "S", "Electric", "Attack"], ["Promeia", "S", "Ice", "Anomaly"], ["Starlight - Billy Kid", "S", "Physical", "Rupture"], ["Pyrois", "I", "Ether", "Attack"], ["Velina Airgid", "S", "Wind", "Anomaly"], ["Norma Hollowell", "S", "Fire", "Stun"], ["Remielle Dan", "S", "Lumiflux", "Anomaly"], ["Sigrid de L'Azur", "S", "Ice", "Attack"], ["Claret Flint", "S", "Electric", "Armorer"], ["Roxy Ifrita Pryce", "S", "Wind", "Stun"], ["Phoenix Reffaella", "S", "Fire", "Anomaly"], ["Severian Lowell", "S", "Wind", "Attack"]];

const ELEMENT_COLORS = {
    "Physical": "#f2c94c",
    "Fire": "#ff6a3d",
    "Ice": "#7fdcff",
    "Electric": "#4ea8ff",
    "Ether": "#ff6fc0",
    "Frost": "#a8ecff",
    "Auric Ink": "#d4af37",
    "Honed Edge": "#d9d9d9",
    "Wind": "#5be0a8",
    "Lumiflux": "#b98cff",
};

const RARITY_COLORS = { "S": "#f2b632", "A": "#a56bff", "I": "#9a9a9a" };

function agentSlug(name) {
    return name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
}

function agentInitials(name) {
    return name.split(/\s+/).filter((w) => /[A-Za-z0-9]/.test(w)).slice(0, 2)
        .map((w) => w.replace(/[^A-Za-z0-9]/g, "").charAt(0).toUpperCase()).join("");
}

function agentImageSources(name) {
    const wiki = name.replace(/ /g, "_");
    return [
        `./img/agents/${agentSlug(name)}.png`,
        `https://zenless-zone-zero.fandom.com/wiki/Special:FilePath/Agent_${encodeURIComponent(wiki)}_Icon.png`,
    ];
}

function buildAgentCard(agent, index) {
    const [name, rarity, attribute, specialty] = agent;

    const label = document.createElement("label");
    label.className = "agent-card";
    label.dataset.name = name.toLowerCase();
    label.title = `${name} - ${attribute} ${specialty}`;

    const input = document.createElement("input");
    input.type = "checkbox";
    input.id = `a${index + 1}`;
    input.name = `a${index + 1}`;
    input.value = name;
    input.addEventListener("change", updateAgentCount);

    const frame = document.createElement("div");
    frame.className = "agent-frame";

    const portrait = document.createElement("div");
    portrait.className = "agent-portrait";

    const initials = document.createElement("span");
    initials.className = "agent-initials";
    initials.textContent = agentInitials(name);
    portrait.appendChild(initials);

    const sources = agentImageSources(name);
    const img = document.createElement("img");
    img.alt = name;
    img.loading = "lazy";
    img.referrerPolicy = "no-referrer";
    let tried = 0;
    img.addEventListener("load", () => { initials.style.display = "none"; });
    img.addEventListener("error", () => {
        tried += 1;
        if (tried < sources.length) {
            img.src = sources[tried];
        } else {
            console.warn("No image found for", name, "- expected", sources[0]);
            img.remove();
        }
    });
    img.src = sources[0];
    portrait.appendChild(img);

    const rarityTag = document.createElement("span");
    rarityTag.className = "agent-rarity";
    rarityTag.textContent = rarity === "I" ? "I" : rarity;
    rarityTag.style.backgroundColor = RARITY_COLORS[rarity] || RARITY_COLORS.A;
    portrait.appendChild(rarityTag);

    const attrTag = document.createElement("span");
    attrTag.className = "agent-attr";
    attrTag.textContent = attribute;
    attrTag.style.backgroundColor = ELEMENT_COLORS[attribute] || "#cccccc";
    portrait.appendChild(attrTag);

    const check = document.createElement("span");
    check.className = "agent-check";
    check.innerHTML = '<i class="material-icons">check</i>';
    portrait.appendChild(check);

    const meta = document.createElement("div");
    meta.className = "agent-meta";
    const nameEl = document.createElement("span");
    nameEl.className = "agent-name";
    nameEl.textContent = name;
    meta.appendChild(nameEl);

    frame.appendChild(portrait);
    frame.appendChild(meta);
    label.appendChild(input);
    label.appendChild(frame);
    return label;
}

function renderAgentGrid() {
    const grid = document.getElementById("agentGrid");
    if (!grid) return;
    grid.innerHTML = "";
    AGENTS.forEach((agent, i) => grid.appendChild(buildAgentCard(agent, i)));
    updateAgentCount();
}

function updateAgentCount() {
    const el = document.getElementById("agentCount");
    if (!el) return;
    const n = Array.from(agentCheckboxes()).filter((cb) => cb.checked).length;
    el.textContent = `${n} / ${AGENTS.length} selected`;
}

function filterAgents() {
    const box = document.getElementById("agentSearch");
    const q = box ? box.value.trim().toLowerCase() : "";
    let shown = 0;
    document.querySelectorAll("#agentGrid .agent-card").forEach((card) => {
        const match = !q || card.dataset.name.includes(q);
        card.hidden = !match;
        if (match) shown += 1;
    });
    const empty = document.getElementById("agentGridEmpty");
    if (empty) empty.style.display = shown === 0 ? "block" : "none";
}

function selectAllAgents() {
    document.querySelectorAll("#agentGrid .agent-card:not([hidden]) input").forEach((cb) => { cb.checked = true; });
    updateAgentCount();
}

function clearAllAgents() {
    agentCheckboxes().forEach((cb) => { cb.checked = false; });
    updateAgentCount();
}

async function openAgentList() {
    const form = document.getElementById("popup-agentList");
    if (!form) return;

    const loggedIn = !!sessionStorage.getItem("access_token");

    document.getElementById("popup-overlay").style.display = 'flex';
    document.getElementById("popup-login").style.display = 'none';
    document.getElementById("popup-signup").style.display = 'none';
    hideForgot();
    form.style.display = 'flex';

    document.getElementById("al-update").value = "Save list";
    document.getElementById("agentlist-message").textContent = "";
    document.getElementById("agentSearch").value = "";

    const hint = document.getElementById("agentlist-hint");
    if (hint) {
        hint.textContent = loggedIn
            ? ""
            : "Saved on this device only. Log in to keep your roster on every device.";
    }

    // Always start from the SAVED roster, so ticks that were never saved can't carry over
    importedDetails = {};
    agentCheckboxes().forEach((cb) => { cb.checked = false; });
    filterAgents();
    updateAgentCount();

    if (!loggedIn) {
        const saved = new Set(getGuestRoster());
        agentCheckboxes().forEach((cb) => { cb.checked = saved.has(cb.value); });
        updateAgentCount();
        return;
    }

    // logged in: tick the agents they saved before
    try {
        const data = await apiFetch("/roster");
        if (!data) return;
        const owned = new Set(data.agents);
        agentCheckboxes().forEach((cb) => { cb.checked = owned.has(cb.value); });
        updateAgentCount();
    } catch (err) {
        showMessage("agentlist-message", err.message);
    }
}

renderAgentGrid();


async function updateList(event) {
    event.preventDefault();

    const agents = [...new Set(
        Array.from(agentCheckboxes()).filter((cb) => cb.checked).map((cb) => cb.value)
    )];
    const none = agents.length === 0;   // nothing ticked = the chatbot assumes every agent

    // guests: keep the roster on this device only (nothing is sent to the server)
    if (!sessionStorage.getItem("access_token")) {
        if (setGuestRoster(agents)) {
            showMessage("agentlist-message", none
                ? "Saved. No agents selected, so I'll assume you own them all."
                : `Saved ${agents.length} agents on this device.`);
        } else {
            showMessage("agentlist-message", "Couldn't save on this device. Is browser storage blocked?");
        }
        return;
    }

    // logged in: save to the account (plus level/mindscape if they came from a HoYoLAB import)
    const details = {};
    agents.forEach((n) => { if (importedDetails[n]) details[n] = importedDetails[n]; });

    const btn = document.getElementById("al-update");
    btn.disabled = true;
    try {
        const data = await apiFetch("/roster", {
            method: "PUT",
            body: JSON.stringify({ agents, details }),
        });
        if (data) {
            importedDetails = {};
            showMessage("agentlist-message", none
                ? "Saved. No agents selected, so I'll assume you own them all."
                : `Saved ${data.saved} agents.`);
        }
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
    hideAgentList();
    hideForgot();
}

function openLogin() {
    document.getElementById("popup-overlay").style.display = 'flex';

    document.getElementById("popup-login").style.display = 'inline';
    document.getElementById("popup-signup").style.display = 'none';
    hideAgentList();
    hideForgot();
}

function openForgot(event) {
    if (event) event.preventDefault();   // the link is href="#"
    document.getElementById("popup-overlay").style.display = 'flex';
    document.getElementById("popup-login").style.display = 'none';
    document.getElementById("popup-signup").style.display = 'none';
    hideAgentList();
    document.getElementById("popup-forgot").style.display = 'inline';
    document.getElementById("forgot-message").textContent = "";
    document.getElementById("f-email").value = document.getElementById("l-email").value;   // carry over what they typed
}

async function forgotPassword(event) {
    event.preventDefault();
    const email = document.getElementById("f-email").value.trim();

    setLoading("f-submit", true, "Sending...", "Send reset link");
    showMessage("forgot-message", "Sending...");
    try {
        const data = await postJSON("/password/forgot", { email });
        showMessage("forgot-message", data.message);
    } catch (err) {
        showMessage("forgot-message", err.message);
    } finally {
        setLoading("f-submit", false, "", "Send reset link");
    }
}

function setLoading(buttonId, isLoading, loadingText, normalText) {
    const btn = document.getElementById(buttonId);
    btn.disabled = isLoading;          // also blocks double-submits
    btn.value = isLoading ? loadingText : normalText;
}

function validatePassword(password) {
    const problems = [];
    if (password.length < 8) {
        problems.push("Password must be at least 8 characters.");
    }
    if (!/\p{L}/u.test(password) || !/\d/.test(password)) {
        problems.push("Password must have at least 1 letter and 1 number.");
    }
    return problems;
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

    const problems = passwordProblems(password);
    if (problems.length > 0) {
        showMessage("signup-message", problems.join(" "));
        return;   // stop here: the backend is never called
    }

    setLoading("s-submit", true, "Signing up...", "Sign Up");
    showMessage("signup-message", "Creating your account...");

    try {
        const data = await postJSON("/signup", { email, username, password });
        if (data.logged_in) {
            sessionStorage.setItem("access_token", data.access_token);
            sessionStorage.setItem("refresh_token", data.refresh_token);
            sessionStorage.setItem("current_user", data.username || username);
            isLoggedin();
            loadHistory();   // refresh the chat for the new account
            showMessage("signup-message", "");
            closePopup();
        } else {
            showMessage("signup-message", data.message);
        }
    } catch (err) {
        showMessage("signup-message", err.message);
    } finally {
        setLoading("s-submit", false, "", "Sign Up");
    }
}

async function login(event) {
    event.preventDefault();

    const email = document.getElementById("l-email").value;
    const password = document.getElementById("l-password").value;

    setLoading("l-submit", true, "Logging in...", "Log in");
    showMessage("login-message", "Logging in, please wait...");

    try {
        const data = await postJSON("/login", { email, password });
        sessionStorage.setItem("access_token", data.access_token);
        sessionStorage.setItem("refresh_token", data.refresh_token);
        sessionStorage.setItem("current_user", data.username || data.email.split("@")[0]);
        isLoggedin();    // swap the buttons for the account button
        loadHistory();   // refresh the chat: swap the guest conversation for the account's saved one
        showMessage("login-message", "");
        closePopup();
    } catch (err) {
        showMessage("login-message", err.message);
    } finally {
        setLoading("l-submit", false, "", "Log in");
    }
}

// ===== Settings page: show account details, edit them =====
async function loadSettings() {
    const un = document.getElementById("user-un");
    if (!un || !sessionStorage.getItem("access_token")) return;   // not the settings page
    un.textContent = sessionStorage.getItem("current_user") || "Loading...";   // instant, then confirmed by the server
    try {
        const me = await apiFetch("/me");
        if (!me) return;
        un.textContent = me.username;
        document.getElementById("user-email").textContent = me.email;
        document.getElementById("user-pw").textContent = "\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022";
    } catch (err) {
        un.textContent = err.message;
    }
}

// One settings box = one request. Shows the result in the box's own message line.
async function submitSetting({ button, message, path, method = "PUT", body, onDone }) {
    const btn = document.getElementById(button);
    btn.disabled = true;
    showMessage(message, "Saving...");
    try {
        const data = await apiFetch(path, { method, body: JSON.stringify(body) });
        if (!data) return;
        showMessage(message, data.message || "Saved.");
        if (onDone) onDone(data);
    } catch (err) {
        showMessage(message, err.message);
    } finally {
        btn.disabled = false;
    }
}

function clearFields(ids) {
    ids.forEach((id) => { document.getElementById(id).value = ""; });
}

function updateUsername(event) {
    event.preventDefault();
    return submitSetting({
        button: "u-submit", message: "u-message", path: "/account/username",
        body: {
            username: document.getElementById("u-username").value.trim(),
            current_password: document.getElementById("u-password").value,
        },
        onDone: (data) => {
            sessionStorage.setItem("current_user", data.username);
            isLoggedin();
            loadSettings();
            clearFields(["u-username", "u-password"]);
        },
    });
}

function updateEmail(event) {
    event.preventDefault();
    return submitSetting({
        button: "e-submit", message: "e-message", path: "/account/email",
        body: {
            email: document.getElementById("e-email").value.trim(),
            current_password: document.getElementById("e-password").value,
        },
        onDone: () => {
            loadSettings();
            clearFields(["e-email", "e-password"]);
        },
    });
}

function updatePassword(event) {
    event.preventDefault();
    const oldPw = document.getElementById("p-old").value;
    const newPw = document.getElementById("p-new").value;
    const confirmPw = document.getElementById("p-confirm").value;
    if (newPw !== confirmPw) {
        showMessage("p-message", "New passwords do not match.");
        return;
    }
    return submitSetting({
        button: "p-submit", message: "p-message", path: "/account/password",
        body: { current_password: oldPw, new_password: newPw },
        onDone: () => clearFields(["p-old", "p-new", "p-confirm"]),
    });
}

async function clearHistory() {
    if (!confirm("Delete your whole chat history? This can't be undone.")) return;
    await submitSetting({
        button: "clear-btn", message: "clear-message",
        path: "/chat/history", method: "DELETE",
    });
}

// Calls a backend route; sends the login token only when there is one
async function apiFetch(path, options = {}) {
    const token = sessionStorage.getItem("access_token");
    const headers = { "Content-Type": "application/json" };
    if (token) headers.Authorization = `Bearer ${token}`;

    const res = await fetch(`${API_URL}${path}`, { ...options, headers });
    if (res.status === 401 && token) {   // expired or invalid login
        logout();
        return null;
    }
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
        throw new Error(data.detail || "Something went wrong");
    }
    return data;
}

// Bot replies are Markdown. marked turns it into HTML, DOMPurify strips anything unsafe
// (scripts, event handlers), so AI text still can't inject code into the page.
function setMessageText(p, role, text) {
    if (role !== "user" && window.marked && window.DOMPurify) {
        p.innerHTML = DOMPurify.sanitize(marked.parse(text, { breaks: true }));
    } else {
        p.textContent = text;   // user text and fallback: always plain text
    }
}

function addMessage(role, text) {
    const history = document.getElementById("history");
    const p = document.createElement("div");
    p.className = role === "user" ? "msg_user" : "msg_bot";
    setMessageText(p, role, text);
    history.appendChild(p);
    history.scrollTop = history.scrollHeight;
    return p;
}

const GREETING = "Hi! Ask me for a team recommendation. Until you save a roster with the AGENTS button, I'll assume you own every agent.";

let guestHistory = [];   // a guest's conversation: kept in memory only, never saved

async function loadHistory() {
    const history = document.getElementById("history");
    if (!history) return;                       // not on the chat page
    history.innerHTML = "";                     // remove the placeholder / previous messages
    guestHistory = [];

    if (!sessionStorage.getItem("access_token")) {
        addMessage("assistant", GREETING);
        return;
    }
    try {
        const msgs = await apiFetch("/chat/history");
        if (!msgs) return;
        if (msgs.length === 0) {
            addMessage("assistant", GREETING);
        } else {
            msgs.forEach((m) => addMessage(m.role, m.content));
        }
    } catch (err) {
        addMessage("assistant", err.message);
    }
}

async function sendMsg(event) {
    event.preventDefault();

    const input = document.getElementById("msgBox");
    const sendBtn = document.getElementById("send");
    const question = input.value.trim();
    if (!question) return;

    const loggedIn = !!sessionStorage.getItem("access_token");

    addMessage("user", question);
    input.value = "";
    sendBtn.disabled = true;
    const pending = addMessage("assistant", "Thinking...");

    try {
        const payload = { question };
        if (!loggedIn) {
            payload.history = guestHistory.slice(-10);   // the server stores nothing for guests
            payload.roster = getGuestRoster();           // the SAVED roster, not whatever is ticked now
        }

        const data = await apiFetch("/chat", {
            method: "POST",
            body: JSON.stringify(payload),
        });

        if (data) {
            setMessageText(pending, "assistant", data.answer);
            if (!loggedIn) {
                guestHistory.push(
                    { role: "user", content: question },
                    { role: "assistant", content: data.answer }
                );
            }
        } else {
            pending.textContent = "";
        }
    } catch (err) {
        pending.textContent = err.message;
    } finally {
        sendBtn.disabled = false;
        input.focus();
    }
}

// Import is a PREVIEW: it ticks the boxes but saves nothing until "Save list" is pressed
async function importFromHoyolab() {
    if (!sessionStorage.getItem("access_token")) {
        openLogin();                       // importing needs an account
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
            importedDetails = data.details;
            const owned = new Set(data.agents);
            agentCheckboxes().forEach((cb) => { cb.checked = owned.has(cb.value); });
            updateAgentCount();

            let msg = `Found ${data.imported} agents. Press "Save list" to keep them.`;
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
loadSettings();