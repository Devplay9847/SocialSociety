const statusDot = document.getElementById("statusDot");
const statusText = document.getElementById("statusText");
const sendBtn = document.getElementById("sendBtn");
const feedback = document.getElementById("feedback");
const afterSendSelect = document.getElementById("afterSendSelect");
const remoteSection = document.getElementById("remoteSection");
const opacityRange = document.getElementById("opacityRange");
const opacityValue = document.getElementById("opacityValue");

const btnBrowse = document.getElementById("btnBrowse");
const btnAutoDim = document.getElementById("btnAutoDim");
const btnMinBadge = document.getElementById("btnMinBadge");
const btnCamo = document.getElementById("btnCamo");
const btnBossHide = document.getElementById("btnBossHide");

function showFeedback(text, kind = "") {
  feedback.textContent = text;
  feedback.className = `feedback ${kind}`.trim();
}

function sendMsg(msg) {
  return new Promise((resolve) => {
    chrome.runtime.sendMessage(msg, (resp) => resolve(resp || {}));
  });
}

function renderStatus(res) {
  if (res && res.ok && res.data) {
    const s = res.data;
    statusDot.className = "dot online";
    statusText.textContent = s.minimized_to_badge ? "In Badge" : (s.visible ? "Ghost Active" : "Hidden in Tray");
    remoteSection.classList.remove("disabled");

    const pct = Math.round((s.opacity ?? 0.85) * 100);
    opacityRange.value = pct;
    opacityValue.textContent = `${pct}%`;

    btnBrowse.classList.toggle("active", (s.view_mode || s.mode) === "browse");
    btnAutoDim.classList.toggle("active", Boolean(s.auto_dim));
    btnMinBadge.classList.toggle("active", Boolean(s.minimized_to_badge));
    btnCamo.classList.toggle("active", (s.view_mode || s.mode) === "camouflage");
    btnBossHide.classList.toggle("active", !s.visible && !s.minimized_to_badge);
  } else {
    statusDot.className = "dot offline";
    statusText.textContent = "App Offline";
    remoteSection.classList.add("disabled");
  }
}

async function refreshStatus() {
  const res = await sendMsg({ type: "GET_BRIDGE_STATUS" });
  renderStatus(res);
}

async function sendControl(payload) {
  const res = await sendMsg({ type: "BRIDGE_CONTROL", payload });
  if (res?.ok && res.data) {
    renderStatus({ ok: true, data: res.data });
  } else {
    refreshStatus();
  }
}

chrome.storage.local.get({ afterSendAction: "cloak" }, (items) => {
  afterSendSelect.value = items.afterSendAction;
});

afterSendSelect.addEventListener("change", () => {
  chrome.storage.local.set({ afterSendAction: afterSendSelect.value });
});

sendBtn.addEventListener("click", async () => {
  sendBtn.disabled = true;
  const res = await sendMsg({ type: "SEND_TO_GHOST" });
  sendBtn.disabled = false;
  if (res?.ok) {
    showFeedback("Sent to Ghost Desktop Player!", "success");
    refreshStatus();
  } else {
    showFeedback(res?.error || "Could not send video.", "error");
  }
});

let opDebounce = null;
opacityRange.addEventListener("input", () => {
  opacityValue.textContent = `${opacityRange.value}%`;
  if (opDebounce) clearTimeout(opDebounce);
  opDebounce = setTimeout(() => {
    sendControl({ action: "set_opacity", value: Number(opacityRange.value) / 100 });
  }, 40);
});

opacityRange.addEventListener("change", () => {
  sendControl({ action: "set_opacity", value: Number(opacityRange.value) / 100 });
});

document.querySelectorAll(".toggle-btn[data-action]").forEach((btn) => {
  btn.addEventListener("click", () => {
    const action = btn.dataset.action;
    sendControl({ action });
    if (action === "quit") {
      setTimeout(refreshStatus, 350);
    }
  });
});

document.querySelectorAll(".mini-btn[data-preset]").forEach((btn) => {
  btn.addEventListener("click", () => {
    sendControl({ action: "set_preset", value: btn.dataset.preset });
  });
});

document.querySelectorAll(".mini-btn[data-snap]").forEach((btn) => {
  btn.addEventListener("click", () => {
    sendControl({ action: "snap_corner", value: btn.dataset.snap });
  });
});

document.getElementById("chromeCamoBtn").addEventListener("click", async () => {
  const res = await sendMsg({ type: "TRIGGER_CHROME_ACTION", action: "TOGGLE_CHROME_CAMOUFLAGE" });
  if (!res?.ok) showFeedback(res?.error || "Open a YouTube tab first.", "error");
});

document.getElementById("chromeBossBtn").addEventListener("click", async () => {
  const res = await sendMsg({ type: "TRIGGER_CHROME_ACTION", action: "TOGGLE_CHROME_BOSS" });
  if (!res?.ok) showFeedback(res?.error || "Open a YouTube tab first.", "error");
});

refreshStatus();
