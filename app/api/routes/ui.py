from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter(tags=["ui"])

_AUTH_UI_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Blushby — Login & Sign Up</title>
  <style>
    :root {
      --bg: #fff5f7;
      --card: #ffffff;
      --text: #1f1722;
      --muted: #6e5c6b;
      --border: #f0d9e1;
      --accent: #e11d74;
      --accent-hover: #be185d;
      --soft: #fdf2f6;
      --ok-bg: #ecfdf5;
      --ok-text: #065f46;
      --err-bg: #fef2f2;
      --err-text: #991b1b;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: radial-gradient(circle at top right, #ffe4ee, var(--bg) 55%);
      color: var(--text);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 24px 16px;
    }
    .card {
      width: 100%;
      max-width: 440px;
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 20px;
      padding: 28px;
      box-shadow: 0 20px 45px rgba(225, 29, 116, 0.08);
    }
    .brand {
      text-align: center;
      margin-bottom: 20px;
    }
    .brand h1 {
      margin: 0;
      font-size: 26px;
      letter-spacing: -0.02em;
      color: var(--accent);
    }
    .brand p {
      margin: 4px 0 0;
      font-size: 13px;
      color: var(--muted);
    }
    .tabs {
      display: grid;
      grid-template-columns: 1fr 1fr;
      background: var(--soft);
      padding: 4px;
      border-radius: 12px;
      margin-bottom: 20px;
      gap: 4px;
    }
    .tab-btn {
      border: 0;
      background: transparent;
      padding: 10px;
      border-radius: 9px;
      font-weight: 600;
      font-size: 14px;
      color: var(--muted);
      cursor: pointer;
      transition: 0.15s ease;
    }
    .tab-btn.active {
      background: #fff;
      color: var(--accent);
      box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
    }
    form {
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    .row {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
    }
    label {
      display: flex;
      flex-direction: column;
      gap: 5px;
      font-size: 12px;
      font-weight: 600;
      color: var(--muted);
    }
    input, select {
      width: 100%;
      padding: 10px 12px;
      border: 1px solid var(--border);
      border-radius: 10px;
      font-size: 14px;
      color: var(--text);
      background: #fff;
      outline: none;
    }
    input:focus, select:focus {
      border-color: var(--accent);
      box-shadow: 0 0 0 3px rgba(225, 29, 116, 0.12);
    }
    .primary-btn {
      margin-top: 6px;
      border: 0;
      border-radius: 12px;
      padding: 12px;
      background: var(--accent);
      color: #fff;
      font-size: 15px;
      font-weight: 600;
      cursor: pointer;
      transition: background 0.15s ease;
    }
    .primary-btn:hover { background: var(--accent-hover); }
    .primary-btn:disabled { opacity: 0.6; cursor: not-allowed; }
    .secondary-btn {
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 10px 14px;
      background: #fff;
      color: var(--text);
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
    }
    .status {
      margin-top: 14px;
      padding: 11px 13px;
      border-radius: 10px;
      font-size: 13px;
      line-height: 1.4;
      display: none;
      word-break: break-word;
    }
    .status.ok { display: block; background: var(--ok-bg); color: var(--ok-text); }
    .status.err { display: block; background: var(--err-bg); color: var(--err-text); }
    .hidden { display: none !important; }
    .profile-box {
      background: var(--soft);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 16px;
      font-size: 14px;
      line-height: 1.6;
    }
    .profile-box h2 { margin: 0 0 8px; font-size: 18px; }
    .profile-actions {
      display: flex;
      gap: 10px;
      margin-top: 14px;
    }
  </style>
</head>
<body>
  <main class="card">
    <div class="brand">
      <h1>Blushby</h1>
      <p>Auth &amp; Profile Preview</p>
    </div>

    <div id="auth-view">
      <div class="tabs">
        <button type="button" class="tab-btn active" id="tab-login" onclick="switchTab('login')">Login</button>
        <button type="button" class="tab-btn" id="tab-signup" onclick="switchTab('signup')">Sign Up</button>
      </div>

      <form id="login-form" onsubmit="handleLogin(event)">
        <label>
          Email
          <input type="email" id="login-email" placeholder="you@example.com" required />
        </label>
        <label>
          Password
          <input type="password" id="login-password" placeholder="••••••••" required />
        </label>
        <button type="submit" class="primary-btn" id="login-submit">Login</button>
      </form>

      <form id="signup-form" class="hidden" onsubmit="handleSignup(event)">
        <label>
          Email
          <input type="email" id="su-email" placeholder="you@example.com" required />
        </label>
        <label>
          Password (min 8 chars)
          <input type="password" id="su-password" minlength="8" placeholder="At least 8 characters" required />
        </label>
        <div class="row">
          <label>
            Username
            <input type="text" id="su-username" minlength="3" maxlength="50" placeholder="trishala" required />
          </label>
          <label>
            Full Name
            <input type="text" id="su-fullname" maxlength="120" placeholder="Optional" />
          </label>
        </div>
        <div class="row">
          <label>
            Gender
            <select id="su-gender" required>
              <option value="female">Female</option>
              <option value="male">Male</option>
              <option value="other">Other</option>
            </select>
          </label>
          <label>
            Age
            <input type="number" id="su-age" min="13" max="120" value="22" required />
          </label>
        </div>
        <div class="row">
          <label>
            Country
            <input type="text" id="su-country" maxlength="64" placeholder="India" />
          </label>
          <label>
            Looking For
            <select id="su-pref-gender">
              <option value="any">Any</option>
              <option value="male">Male</option>
              <option value="female">Female</option>
            </select>
          </label>
        </div>
        <button type="submit" class="primary-btn" id="signup-submit">Create Account</button>
      </form>
    </div>

    <div id="profile-view" class="hidden">
      <div class="profile-box" id="profile-details"></div>
      <div class="profile-actions">
        <button type="button" class="secondary-btn" onclick="loadMe()">Refresh Profile</button>
        <button type="button" class="secondary-btn" onclick="logout()">Logout</button>
        <button type="button" class="secondary-btn" style="color:#991b1b;border-color:#fecaca;" onclick="deleteAccount()">Delete Account</button>
      </div>
    </div>

    <div id="status-box" class="status"></div>
  </main>

  <script>
    const TOKEN_KEY = "blushby_access_token";

    function showStatus(msg, isError = false) {
      const box = document.getElementById("status-box");
      box.textContent = msg;
      box.className = "status " + (isError ? "err" : "ok");
    }

    function clearStatus() {
      const box = document.getElementById("status-box");
      box.className = "status";
      box.textContent = "";
    }

    function switchTab(tab) {
      clearStatus();
      const isLogin = tab === "login";
      document.getElementById("tab-login").classList.toggle("active", isLogin);
      document.getElementById("tab-signup").classList.toggle("active", !isLogin);
      document.getElementById("login-form").classList.toggle("hidden", !isLogin);
      document.getElementById("signup-form").classList.toggle("hidden", isLogin);
    }

    function renderProfile(user) {
      document.getElementById("auth-view").classList.add("hidden");
      document.getElementById("profile-view").classList.remove("hidden");
      document.getElementById("profile-details").innerHTML = `
        <h2>Welcome, ${escapeHtml(user.full_name || user.username)}</h2>
        <div><strong>Username:</strong> @${escapeHtml(user.username)}</div>
        <div><strong>Email:</strong> ${escapeHtml(user.email || "-")}</div>
        <div><strong>Gender / Age:</strong> ${escapeHtml(user.gender)} · ${user.age}</div>
        <div><strong>Country:</strong> ${escapeHtml(user.country || "-")}</div>
        <div><strong>Preferred:</strong> ${escapeHtml(user.preferred_gender || "any")}</div>
      `;
    }

    function escapeHtml(str) {
      return String(str).replace(/[&<>"']/g, (c) => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
      }[c]));
    }

    async function extractError(res) {
      try {
        const data = await res.json();
        if (typeof data.detail === "string") return data.detail;
        if (Array.isArray(data.detail)) return data.detail.map(d => d.msg).join(", ");
        return JSON.stringify(data);
      } catch {
        return `Request failed (${res.status})`;
      }
    }

    async function handleLogin(e) {
      e.preventDefault();
      clearStatus();
      const btn = document.getElementById("login-submit");
      btn.disabled = true;
      try {
        const res = await fetch("/api/v1/auth/login", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            email: document.getElementById("login-email").value.trim(),
            password: document.getElementById("login-password").value
          })
        });
        if (!res.ok) {
          showStatus(await extractError(res), true);
          return;
        }
        const data = await res.json();
        if (data.access_token) {
          localStorage.setItem(TOKEN_KEY, data.access_token);
        }
        if (data.user) {
          renderProfile(data.user);
          showStatus("Logged in successfully!");
        } else {
          showStatus("Logged in, but onboarding profile is not created yet.");
        }
      } catch (err) {
        showStatus("Network error: " + err.message, true);
      } finally {
        btn.disabled = false;
      }
    }

    async function handleSignup(e) {
      e.preventDefault();
      clearStatus();
      const btn = document.getElementById("signup-submit");
      btn.disabled = true;
      try {
        const fullName = document.getElementById("su-fullname").value.trim();
        const country = document.getElementById("su-country").value.trim();
        const res = await fetch("/api/v1/auth/signup", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            email: document.getElementById("su-email").value.trim(),
            password: document.getElementById("su-password").value,
            username: document.getElementById("su-username").value.trim(),
            full_name: fullName || null,
            gender: document.getElementById("su-gender").value,
            age: Number(document.getElementById("su-age").value),
            country: country || null,
            preferred_gender: document.getElementById("su-pref-gender").value
          })
        });
        if (!res.ok) {
          showStatus(await extractError(res), true);
          return;
        }
        const data = await res.json();
        if (data.access_token) {
          localStorage.setItem(TOKEN_KEY, data.access_token);
          renderProfile(data.user);
          showStatus("Account created & logged in!");
        } else if (data.email_confirmation_required) {
          switchTab("login");
          showStatus("Account created! Please confirm your email, then log in.");
        }
      } catch (err) {
        showStatus("Network error: " + err.message, true);
      } finally {
        btn.disabled = false;
      }
    }

    async function loadMe() {
      const token = localStorage.getItem(TOKEN_KEY);
      if (!token) return;
      try {
        const res = await fetch("/api/v1/users/me", {
          headers: { Authorization: "Bearer " + token }
        });
        if (!res.ok) {
          if (res.status === 401) localStorage.removeItem(TOKEN_KEY);
          return;
        }
        const user = await res.json();
        renderProfile(user);
      } catch {}
    }

    function logout() {
      localStorage.removeItem(TOKEN_KEY);
      document.getElementById("profile-view").classList.add("hidden");
      document.getElementById("auth-view").classList.remove("hidden");
      showStatus("Logged out.");
    }

    async function deleteAccount() {
      const token = localStorage.getItem(TOKEN_KEY);
      if (!token) return;
      if (!window.confirm("Are you sure you want to permanently delete your account?")) {
        return;
      }
      clearStatus();
      try {
        const res = await fetch("/api/v1/users/me", {
          method: "DELETE",
          headers: { Authorization: "Bearer " + token }
        });
        if (!res.ok) {
          showStatus(await extractError(res), true);
          return;
        }
        localStorage.removeItem(TOKEN_KEY);
        document.getElementById("profile-view").classList.add("hidden");
        document.getElementById("auth-view").classList.remove("hidden");
        showStatus("Account deleted permanently.");
      } catch (err) {
        showStatus("Network error: " + err.message, true);
      }
    }

    loadMe();
  </script>
</body>
</html>
"""


@router.get("/ui", response_class=HTMLResponse, include_in_schema=False)
def auth_ui() -> HTMLResponse:
    """Serve a lightweight Login & Sign Up screen for testing the API."""
    return HTMLResponse(content=_AUTH_UI_HTML)


_DELETE_ACCOUNT_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Delete Account — Blushby</title>
  <style>
    :root {
      --bg: #fff5f7;
      --card: #ffffff;
      --text: #1f1722;
      --muted: #6e5c6b;
      --border: #f0d9e1;
      --danger: #dc2626;
      --danger-hover: #b91c1c;
      --soft: #fdf2f6;
      --ok-bg: #ecfdf5;
      --ok-text: #065f46;
      --err-bg: #fef2f2;
      --err-text: #991b1b;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: radial-gradient(circle at top right, #ffe4ee, var(--bg) 55%);
      color: var(--text);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 24px 16px;
    }
    .card {
      width: 100%;
      max-width: 480px;
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 20px;
      padding: 28px;
      box-shadow: 0 20px 45px rgba(225, 29, 116, 0.08);
    }
    h1 {
      margin: 0 0 6px;
      font-size: 24px;
      color: #e11d74;
    }
    p.subtitle {
      margin: 0 0 18px;
      font-size: 14px;
      color: var(--muted);
      line-height: 1.5;
    }
    .info-box {
      background: var(--soft);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 14px 16px;
      font-size: 13px;
      line-height: 1.55;
      margin-bottom: 18px;
    }
    .info-box ul {
      margin: 8px 0 0;
      padding-left: 18px;
    }
    form {
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    label {
      display: flex;
      flex-direction: column;
      gap: 5px;
      font-size: 12px;
      font-weight: 600;
      color: var(--muted);
    }
    input {
      width: 100%;
      padding: 10px 12px;
      border: 1px solid var(--border);
      border-radius: 10px;
      font-size: 14px;
      color: var(--text);
      outline: none;
    }
    input:focus {
      border-color: #e11d74;
      box-shadow: 0 0 0 3px rgba(225, 29, 116, 0.12);
    }
    .danger-btn {
      margin-top: 4px;
      border: 0;
      border-radius: 12px;
      padding: 12px;
      background: var(--danger);
      color: #fff;
      font-size: 15px;
      font-weight: 600;
      cursor: pointer;
    }
    .danger-btn:hover { background: var(--danger-hover); }
    .danger-btn:disabled { opacity: 0.6; cursor: not-allowed; }
    .status {
      margin-top: 14px;
      padding: 11px 13px;
      border-radius: 10px;
      font-size: 13px;
      line-height: 1.45;
      display: none;
      word-break: break-word;
    }
    .status.ok { display: block; background: var(--ok-bg); color: var(--ok-text); }
    .status.err { display: block; background: var(--err-bg); color: var(--err-text); }
  </style>
</head>
<body>
  <main class="card">
    <h1>Delete Your Blushby Account</h1>
    <p class="subtitle">
      Request permanent deletion of your Blushby account and associated personal data.
    </p>

    <div class="info-box">
      <strong>What will be permanently deleted:</strong>
      <ul>
        <li>Your profile details (name, username, email, gender, age, country)</li>
        <li>Your matching preferences and saved filters</li>
        <li>Your registered devices and push notification tokens</li>
        <li>Your authentication credentials</li>
      </ul>
    </div>

    <form id="delete-form" onsubmit="handleDeleteAccount(event)">
      <label>
        Account Email
        <input type="email" id="del-email" placeholder="you@example.com" required />
      </label>
      <label>
        Password
        <input type="password" id="del-password" placeholder="Enter your password" required />
      </label>
      <button type="submit" class="danger-btn" id="del-submit">
        Permanently Delete Account
      </button>
    </form>

    <div id="status-box" class="status"></div>
  </main>

  <script>
    function showStatus(msg, isError = false) {
      const box = document.getElementById("status-box");
      box.textContent = msg;
      box.className = "status " + (isError ? "err" : "ok");
    }

    async function extractError(res) {
      try {
        const data = await res.json();
        if (typeof data.detail === "string") return data.detail;
        if (Array.isArray(data.detail)) return data.detail.map(d => d.msg).join(", ");
        return JSON.stringify(data);
      } catch {
        return `Request failed (${res.status})`;
      }
    }

    async function handleDeleteAccount(e) {
      e.preventDefault();
      if (!window.confirm("This will permanently delete your Blushby account and data. Continue?")) {
        return;
      }

      const btn = document.getElementById("del-submit");
      btn.disabled = true;
      try {
        const loginRes = await fetch("/api/v1/auth/login", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            email: document.getElementById("del-email").value.trim(),
            password: document.getElementById("del-password").value
          })
        });
        if (!loginRes.ok) {
          showStatus(await extractError(loginRes), true);
          return;
        }
        const loginData = await loginRes.json();
        if (!loginData.access_token) {
          showStatus("Could not verify your account session.", true);
          return;
        }

        const delRes = await fetch("/api/v1/users/me", {
          method: "DELETE",
          headers: { Authorization: "Bearer " + loginData.access_token }
        });
        if (!delRes.ok) {
          showStatus(await extractError(delRes), true);
          return;
        }

        document.getElementById("delete-form").reset();
        showStatus("Your Blushby account and associated data have been permanently deleted.");
      } catch (err) {
        showStatus("Network error: " + err.message, true);
      } finally {
        btn.disabled = false;
      }
    }
  </script>
</body>
</html>
"""


@router.get("/delete-account", response_class=HTMLResponse, include_in_schema=False)
def delete_account_ui() -> HTMLResponse:
    """Serve a public Play Store-compliant account deletion page."""
    return HTMLResponse(content=_DELETE_ACCOUNT_HTML)


_LEGAL_PAGE_STYLE = """
  :root {
    --bg: #fff5f7;
    --card: #ffffff;
    --text: #1f1722;
    --muted: #5b4b58;
    --border: #f0d9e1;
    --accent: #e11d74;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: radial-gradient(circle at top right, #ffe4ee, var(--bg) 55%);
    color: var(--text);
    padding: 32px 16px;
    line-height: 1.65;
  }
  .container {
    max-width: 760px;
    margin: 0 auto;
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 20px;
    padding: 32px;
    box-shadow: 0 20px 45px rgba(225, 29, 116, 0.08);
  }
  h1 { margin: 0 0 6px; color: var(--accent); font-size: 28px; }
  .updated { margin: 0 0 24px; color: var(--muted); font-size: 13px; }
  h2 { margin: 22px 0 8px; font-size: 18px; }
  p, li { color: var(--muted); font-size: 14px; }
  ul { padding-left: 20px; }
  a { color: var(--accent); }
"""


_TERMS_HTML = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Terms of Service — Blushby</title>
  <style>{_LEGAL_PAGE_STYLE}</style>
</head>
<body>
  <main class="container">
    <h1>Blushby Terms of Service</h1>
    <p class="updated">Last updated: December 18, 2026</p>

    <p>
      Welcome to <strong>Blushby</strong>. By creating an account or using the Blushby mobile
      application or web services, you agree to these Terms of Service.
    </p>

    <h2>1. Eligibility</h2>
    <p>
      You must be at least 13 years old (or the minimum legal age required in your jurisdiction)
      to use Blushby. You are responsible for maintaining the confidentiality of your login
      credentials and all activity under your account.
    </p>

    <h2>2. Acceptable Use &amp; User Content</h2>
    <ul>
      <li>Be respectful and do not post or send abusive, harassing, hateful, or illegal content.</li>
      <li>Do not impersonate others, spam, scrape, or attempt unauthorized access to the service.</li>
      <li>
        You retain ownership of content you share (such as profile details, messages, photos,
        videos, and voice notes), and grant Blushby a limited license to host and deliver it to
        operate the service.
      </li>
    </ul>

    <h2>3. Purchases &amp; Digital Goods</h2>
    <p>
      Any optional in-app purchases or subscriptions offered in Blushby are processed through
      Google Play Billing (or the applicable app store) and are subject to the store&apos;s
      payment and refund policies.
    </p>

    <h2>4. Account Termination &amp; Deletion</h2>
    <p>
      We may suspend or terminate accounts that violate these terms. You may permanently delete
      your account and associated personal data at any time at
      <a href="/delete-account">https://blushby-be-1.onrender.com/delete-account</a>.
    </p>

    <h2>5. Disclaimer &amp; Limitation of Liability</h2>
    <p>
      Blushby is provided on an &ldquo;as is&rdquo; and &ldquo;as available&rdquo; basis without
      warranties of any kind, to the maximum extent permitted by applicable law.
    </p>

    <h2>6. Contact</h2>
    <p>
      For questions regarding these Terms of Service, please contact us at
      <a href="mailto:trishala13kohad@gmail.com">trishala13kohad@gmail.com</a>.
    </p>
  </main>
</body>
</html>
"""


_PRIVACY_HTML = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Privacy Policy — Blushby</title>
  <style>{_LEGAL_PAGE_STYLE}</style>
</head>
<body>
  <main class="container">
    <h1>Blushby Privacy Policy</h1>
    <p class="updated">Last updated: December 18, 2026</p>

    <p>
      This Privacy Policy explains how <strong>Blushby</strong> collects, uses, and protects your
      information when you use our mobile application and web services.
    </p>

    <h2>1. Information We Collect</h2>
    <ul>
      <li><strong>Account &amp; Profile Info:</strong> Email address, username, full name, age, gender, and country.</li>
      <li><strong>Preferences &amp; User Content:</strong> Matching preferences, in-app messages, photos, videos, and voice notes you choose to share.</li>
      <li><strong>Device &amp; Diagnostics:</strong> Device identifiers, push notification tokens, crash logs, and diagnostics to keep the app reliable and secure.</li>
    </ul>

    <h2>2. How We Use Information</h2>
    <p>
      We use your information to authenticate your account, provide core app and matching
      functionality, deliver messages and notifications, prevent fraud, and improve app stability.
      We do not sell your personal data to third parties.
    </p>

    <h2>3. Data Deletion</h2>
    <p>
      You can permanently delete your Blushby account and associated data anytime at
      <a href="/delete-account">https://blushby-be-1.onrender.com/delete-account</a>.
    </p>

    <h2>4. Contact</h2>
    <p>
      Questions about privacy? Email us at
      <a href="mailto:trishala13kohad@gmail.com">trishala13kohad@gmail.com</a>.
    </p>
  </main>
</body>
</html>
"""


@router.get("/terms", response_class=HTMLResponse, include_in_schema=False)
def terms_of_service() -> HTMLResponse:
    """Serve a public Terms of Service webpage for Google Play."""
    return HTMLResponse(content=_TERMS_HTML)


@router.get("/privacy", response_class=HTMLResponse, include_in_schema=False)
def privacy_policy() -> HTMLResponse:
    """Serve a public Privacy Policy webpage for Google Play."""
    return HTMLResponse(content=_PRIVACY_HTML)

