const BRIDGE_BASE = "http://127.0.0.1:48621";
const DEFAULT_SETTINGS = {
  afterSendAction: "cloak" // "cloak" | "close" | "pause"
};

async function getSettings() {
  const stored = await chrome.storage.local.get(DEFAULT_SETTINGS);
  return { ...DEFAULT_SETTINGS, ...stored };
}

async function bridgeFetch(path, options = {}) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 2500);
  try {
    const resp = await fetch(`${BRIDGE_BASE}${path}`, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...(options.headers || {})
      },
      signal: controller.signal
    });
    const data = await resp.json().catch(() => ({}));
    return { ok: resp.ok, status: resp.status, data };
  } catch (err) {
    return { ok: false, error: err?.message || "Bridge unreachable" };
  } finally {
    clearTimeout(timeout);
  }
}

function parseYouTubeUrl(rawUrl) {
  if (!rawUrl) return null;
  try {
    const u = new URL(rawUrl);
    if (!u.hostname.includes("youtube.com") && !u.hostname.includes("youtu.be")) {
      return null;
    }
    let videoId = u.searchParams.get("v");
    if (!videoId && u.pathname.startsWith("/shorts/")) {
      videoId = u.pathname.split("/shorts/")[1]?.split("/")[0];
    } else if (!videoId && u.pathname.startsWith("/live/")) {
      videoId = u.pathname.split("/live/")[1]?.split("/")[0];
    } else if (!videoId && u.hostname === "youtu.be") {
      videoId = u.pathname.slice(1).split("/")[0];
    }
    if (!videoId) return null;
    const tParam = u.searchParams.get("t");
    let startTime = 0;
    if (tParam) {
      startTime = parseInt(tParam, 10) || 0;
    }
    return { videoId, startTime };
  } catch {
    return null;
  }
}

async function extractTabVideoInfo(tab) {
  const parsed = parseYouTubeUrl(tab?.url);
  if (!parsed) return null;

  try {
    const info = await chrome.tabs.sendMessage(tab.id, { type: "GET_VIDEO_INFO" });
    if (info && info.videoId) {
      return info;
    }
  } catch {
    // Content script may not be attached on a pre-existing tab; fall back to scripting API.
  }

  try {
    const results = await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      func: () => {
        const video = document.querySelector("video.html5-main-video") || document.querySelector("video");
        return {
          time: video ? Math.floor(video.currentTime || 0) : 0,
          title: document.title.replace(/ - YouTube$/, "")
        };
      }
    });
    const res = results?.[0]?.result || {};
    return {
      url: tab.url,
      videoId: parsed.videoId,
      time: res.time ?? parsed.startTime ?? 0,
      title: res.title || tab.title?.replace(/ - YouTube$/, "") || "YouTube Video"
    };
  } catch {
    return {
      url: tab.url,
      videoId: parsed.videoId,
      time: parsed.startTime || 0,
      title: tab.title?.replace(/ - YouTube$/, "") || "YouTube Video"
    };
  }
}

async function applyAfterSendAction(tabId, action) {
  if (action === "close") {
    try {
      await chrome.tabs.remove(tabId);
      return;
    } catch {
      // Fall back to cloak if closing the only tab fails
    }
  }

  try {
    await chrome.tabs.sendMessage(tabId, {
      type: action === "pause" ? "PAUSE_ONLY" : "PAUSE_AND_CLOAK"
    });
  } catch {
    await chrome.scripting.executeScript({
      target: { tabId },
      func: () => {
        const v = document.querySelector("video");
        if (v) v.pause();
      }
    }).catch(() => {});
  }
}

async function handleSendToGhost(explicitTab) {
  const tab = explicitTab || (await chrome.tabs.query({ active: true, currentWindow: true }))[0];
  if (!tab) return { ok: false, error: "No active tab found" };

  const info = await extractTabVideoInfo(tab);
  if (!info) {
    return { ok: false, error: "Open a YouTube video tab first" };
  }

  const res = await bridgeFetch("/play", {
    method: "POST",
    body: JSON.stringify({
      url: info.url,
      videoId: info.videoId,
      time: info.time || 0,
      title: info.title || "",
      show: true
    })
  });

  if (!res.ok) {
    return {
      ok: false,
      error: "Ghost Desktop App is not running. Start Stream Society first."
    };
  }

  const settings = await getSettings();
  await applyAfterSendAction(tab.id, settings.afterSendAction);
  return { ok: true, data: res.data };
}

async function handleBossToggle() {
  // Toggle desktop player hide if running, and cloak active YouTube tab in Chrome too.
  await bridgeFetch("/control", {
    method: "POST",
    body: JSON.stringify({ action: "toggle_hide" })
  });

  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (tab?.id && tab.url?.includes("youtube.com")) {
    chrome.tabs.sendMessage(tab.id, { type: "TOGGLE_CHROME_BOSS" }).catch(() => {});
  }
}

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  (async () => {
    if (msg?.type === "SEND_TO_GHOST") {
      sendResponse(await handleSendToGhost(sender.tab || null));
    } else if (msg?.type === "GET_BRIDGE_STATUS") {
      sendResponse(await bridgeFetch("/status", { method: "GET" }));
    } else if (msg?.type === "BRIDGE_CONTROL") {
      sendResponse(
        await bridgeFetch("/control", {
          method: "POST",
          body: JSON.stringify(msg.payload || {})
        })
      );
    } else if (msg?.type === "TRIGGER_CHROME_ACTION") {
      const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
      if (!tab?.id) {
        sendResponse({ ok: false, error: "No active tab" });
        return;
      }
      try {
        const res = await chrome.tabs.sendMessage(tab.id, { type: msg.action });
        sendResponse({ ok: true, res });
      } catch (e) {
        sendResponse({ ok: false, error: "Open a YouTube tab to use Chrome stealth mode" });
      }
    }
  })();
  return true;
});

chrome.commands.onCommand.addListener((command) => {
  if (command === "send-to-ghost") {
    handleSendToGhost();
  } else if (command === "boss-hide") {
    handleBossToggle();
  }
});
