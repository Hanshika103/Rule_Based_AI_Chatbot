/**
 * chat.js — NeuralChat Frontend Logic
 * Handles API calls, message rendering, and UI interactions.
 */

"use strict";

// ─── State ───────────────────────────────────────────────────────────────────
const API_BASE = window.location.origin;
let isTyping = false;

// ─── DOM Refs ─────────────────────────────────────────────────────────────────
const messagesArea    = document.getElementById("messagesArea");
const userInput       = document.getElementById("userInput");
const sendBtn         = document.getElementById("sendBtn");
const typingIndicator = document.getElementById("typingIndicator");
const statusDot       = document.getElementById("statusDot");
const statusText      = document.getElementById("statusText");
const capabilityList  = document.getElementById("capabilityList");

// ─── Initialization ───────────────────────────────────────────────────────────
window.addEventListener("DOMContentLoaded", () => {
  showWelcome();
  checkHealth();
  loadIntents();
  setupInput();
});

function showWelcome() {
  messagesArea.innerHTML = `
    <div class="welcome-banner">
      <div class="welcome-icon">🤖</div>
      <h2>Hi, I'm NeuralChat!</h2>
      <p>I'm a rule-based AI assistant. Ask me anything — jokes, time, math, motivation, and more. Use the quick prompts below or type your own message!</p>
    </div>
  `;
}

async function checkHealth() {
  try {
    const res = await fetch(`${API_BASE}/api/health`);
    if (res.ok) {
      setStatus("online", "Online");
    } else {
      setStatus("error", "Error");
    }
  } catch {
    setStatus("error", "Offline");
  }
}

async function loadIntents() {
  try {
    const res = await fetch(`${API_BASE}/api/intents`);
    const data = await res.json();
    capabilityList.innerHTML = "";
    (data.intents || []).forEach(tag => {
      const el = document.createElement("div");
      el.className = "capability-tag";
      el.textContent = "# " + tag.replace(/_/g, " ");
      capabilityList.appendChild(el);
    });
  } catch {/* ignore */}
}

// ─── Input Setup ─────────────────────────────────────────────────────────────
function setupInput() {
  userInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  });

  // Auto-resize textarea
  userInput.addEventListener("input", () => {
    userInput.style.height = "auto";
    userInput.style.height = Math.min(userInput.scrollHeight, 120) + "px";
  });
}

// ─── Send Message ─────────────────────────────────────────────────────────────
async function sendMessage() {
  const text = userInput.value.trim();
  if (!text || isTyping) return;

  // Remove welcome banner on first message
  const welcome = messagesArea.querySelector(".welcome-banner");
  if (welcome) welcome.remove();

  appendMessage("user", text);
  userInput.value = "";
  userInput.style.height = "auto";
  userInput.focus();

  showTyping(true);

  try {
    const res = await fetch(`${API_BASE}/api/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text })
    });

    const data = await res.json();

    showTyping(false);

    if (data.error) {
      appendMessage("bot", "⚠️ " + data.error, "error", 0);
    } else {
      appendMessage("bot", data.response, data.tag, data.confidence);
    }
  } catch (err) {
    showTyping(false);
    appendMessage("bot", "⚠️ Connection error. Is the server running?", "error", 0);
    setStatus("error", "Connection lost");
  }
}

// ─── Message Rendering ────────────────────────────────────────────────────────
function appendMessage(role, text, tag = "", confidence = 0) {
  const row = document.createElement("div");
  row.className = `message-row ${role}`;

  const avatar = document.createElement("div");
  avatar.className = `avatar ${role}`;
  avatar.textContent = role === "bot" ? "🤖" : "U";

  const bubbleWrap = document.createElement("div");
  bubbleWrap.className = "bubble-wrap";

  const bubble = document.createElement("div");
  bubble.className = `bubble ${role}`;
  bubble.innerHTML = formatText(text);

  const meta = document.createElement("div");
  meta.className = "msg-meta";

  const now = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  meta.textContent = now;

  if (role === "bot" && tag && tag !== "error") {
    const badge = document.createElement("span");
    badge.className = "tag-badge";
    badge.textContent = tag;
    meta.appendChild(badge);

    if (confidence > 0) {
      const conf = document.createElement("span");
      conf.style.color = confidenceColor(confidence);
      conf.textContent = `${Math.round(confidence * 100)}%`;
      meta.appendChild(conf);
    }
  }

  bubbleWrap.appendChild(bubble);
  bubbleWrap.appendChild(meta);
  row.appendChild(avatar);
  row.appendChild(bubbleWrap);
  messagesArea.appendChild(row);
  scrollToBottom();
}

function formatText(text) {
  // Bold: **text**
  text = text.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
  // Bullet points: • or -
  text = text.replace(/^[•\-] (.+)/gm, "<li>$1</li>").replace(/(<li>.*<\/li>)/s, "<ul>$1</ul>");
  // Preserve newlines
  text = text.replace(/\n/g, "<br/>");
  return text;
}

function confidenceColor(c) {
  if (c >= 0.7) return "#22c55e";
  if (c >= 0.4) return "#f59e0b";
  return "#ef4444";
}

// ─── Typing Indicator ─────────────────────────────────────────────────────────
function showTyping(show) {
  isTyping = show;
  typingIndicator.style.display = show ? "flex" : "none";
  sendBtn.disabled = show;
  if (show) scrollToBottom();
}

// ─── Utilities ────────────────────────────────────────────────────────────────
function scrollToBottom() {
  requestAnimationFrame(() => {
    messagesArea.scrollTo({ top: messagesArea.scrollHeight, behavior: "smooth" });
  });
}

function setStatus(state, label) {
  statusDot.className = `status-dot ${state}`;
  statusText.textContent = label;
}

function setInput(text) {
  const welcome = messagesArea.querySelector(".welcome-banner");
  if (welcome) welcome.remove();
  userInput.value = text;
  userInput.focus();
  userInput.dispatchEvent(new Event("input"));
}

// ─── Clear Chat ───────────────────────────────────────────────────────────────
async function clearChat() {
  try {
    await fetch(`${API_BASE}/api/history/clear`, { method: "POST" });
  } catch {/* ignore */}
  showWelcome();
  showToast("Conversation cleared.", "success");
}

// ─── Sidebar Toggle ───────────────────────────────────────────────────────────
function toggleSidebar() {
  document.getElementById("sidebar").classList.toggle("open");
}

// ─── Reload Intents ───────────────────────────────────────────────────────────
async function reloadIntents() {
  try {
    await fetch(`${API_BASE}/api/reload`, { method: "POST" });
    await loadIntents();
    showToast("Intents reloaded!", "success");
  } catch {
    showToast("Failed to reload.", "error");
  }
}

// ─── Add Intent Modal ─────────────────────────────────────────────────────────
function openAddIntent() {
  document.getElementById("modalOverlay").classList.add("open");
  document.getElementById("intentTag").focus();
}

function closeAddIntent() {
  document.getElementById("modalOverlay").classList.remove("open");
  document.getElementById("intentTag").value = "";
  document.getElementById("intentPatterns").value = "";
  document.getElementById("intentResponses").value = "";
  document.getElementById("modalError").style.display = "none";
}

function closeModal(e) {
  if (e.target === document.getElementById("modalOverlay")) closeAddIntent();
}

async function submitIntent() {
  const tag       = document.getElementById("intentTag").value.trim().replace(/\s+/g, "_").toLowerCase();
  const patterns  = document.getElementById("intentPatterns").value.trim().split("\n").map(s => s.trim()).filter(Boolean);
  const responses = document.getElementById("intentResponses").value.trim().split("\n").map(s => s.trim()).filter(Boolean);
  const errorEl   = document.getElementById("modalError");

  errorEl.style.display = "none";

  if (!tag)              { showModalError("Intent tag is required."); return; }
  if (!patterns.length)  { showModalError("At least one pattern is required."); return; }
  if (!responses.length) { showModalError("At least one response is required."); return; }

  try {
    const res = await fetch(`${API_BASE}/api/intents/add`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ tag, patterns, responses })
    });
    const data = await res.json();
    if (data.error) {
      showModalError(data.error);
    } else {
      closeAddIntent();
      await loadIntents();
      showToast(`Intent '${tag}' added! ✅`, "success");
    }
  } catch {
    showModalError("Network error. Check the server.");
  }
}

function showModalError(msg) {
  const el = document.getElementById("modalError");
  el.textContent = msg;
  el.style.display = "block";
}

// ─── Toast ────────────────────────────────────────────────────────────────────
function showToast(message, type = "info") {
  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  toast.textContent = message;
  document.body.appendChild(toast);
  setTimeout(() => {
    toast.style.opacity = "0";
    toast.style.transition = "opacity .4s";
    setTimeout(() => toast.remove(), 400);
  }, 2800);
}