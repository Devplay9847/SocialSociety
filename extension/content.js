(() => {
  if (window.__stealthTubeLoaded) return;
  window.__stealthTubeLoaded = true;

  const SVG_NS = "http://www.w3.org/2000/svg";
  const CLOAK_ID = "stealthtube-work-cloak";
  const CAMO_STYLE_ID = "stealthtube-camo-style";
  const GHOST_BTN_ID = "stealthtube-ghost-btn";

  let originalTitle = null;
  let camoActive = false;

  function getVideoEl() {
    return document.querySelector("video.html5-main-video") || document.querySelector("video");
  }

  function extractVideoId() {
    const u = new URL(location.href);
    let id = u.searchParams.get("v");
    if (!id && u.pathname.startsWith("/shorts/")) {
      id = u.pathname.split("/shorts/")[1]?.split("/")[0];
    } else if (!id && u.pathname.startsWith("/live/")) {
      id = u.pathname.split("/live/")[1]?.split("/")[0];
    }
    return id || null;
  }

  function getVideoInfo() {
    const videoId = extractVideoId();
    if (!videoId) return null;
    const video = getVideoEl();
    return {
      url: location.href,
      videoId,
      time: video ? Math.floor(video.currentTime || 0) : 0,
      paused: video ? video.paused : true,
      title: document.title.replace(/ - YouTube$/, "")
    };
  }

  function pauseVideo(muteToo = false) {
    const video = getVideoEl();
    if (video) {
      video.pause();
      if (muteToo) video.muted = true;
    }
  }

  function buildCloakOverlay() {
    const overlay = document.createElement("div");
    overlay.id = CLOAK_ID;
    Object.assign(overlay.style, {
      position: "fixed",
      inset: "0",
      zIndex: "2147483647",
      background: "#f8fafc",
      color: "#1e293b",
      fontFamily: "Segoe UI, system-ui, -apple-system, sans-serif",
      display: "flex",
      flexDirection: "column",
      overflow: "auto"
    });

    const header = document.createElement("div");
    Object.assign(header.style, {
      background: "#ffffff",
      borderBottom: "1px solid #e2e8f0",
      padding: "12px 24px",
      display: "flex",
      alignItems: "center",
      justifyContent: "space-between"
    });

    const titleWrap = document.createElement("div");
    const hTitle = document.createElement("div");
    hTitle.textContent = "Service Architecture & Sprint Notes";
    Object.assign(hTitle.style, { fontWeight: "600", fontSize: "15px", color: "#0f172a" });
    const hSub = document.createElement("div");
    hSub.textContent = "Internal Workspace • Last synced just now";
    Object.assign(hSub.style, { fontSize: "12px", color: "#64748b", marginTop: "2px" });
    titleWrap.appendChild(hTitle);
    titleWrap.appendChild(hSub);

    const btnWrap = document.createElement("div");
    Object.assign(btnWrap.style, { display: "flex", gap: "8px" });

    const restoreBtn = document.createElement("button");
    restoreBtn.textContent = "Restore Tab";
    Object.assign(restoreBtn.style, {
      border: "1px solid #cbd5e1",
      background: "#ffffff",
      color: "#334155",
      borderRadius: "6px",
      padding: "6px 12px",
      fontSize: "12px",
      cursor: "pointer"
    });
    restoreBtn.addEventListener("click", removeCloak);
    btnWrap.appendChild(restoreBtn);

    header.appendChild(titleWrap);
    header.appendChild(btnWrap);

    const body = document.createElement("div");
    Object.assign(body.style, {
      maxWidth: "820px",
      width: "100%",
      margin: "28px auto",
      padding: "0 24px",
      lineHeight: "1.65",
      fontSize: "14px"
    });

    const sections = [
      {
        heading: "1. Core Sync & Gateway Notes",
        lines: [
          "• Verified local health-check latency stays under 15ms across worker nodes.",
          "• Connection pooling handles burst retries with exponential backoff (base 250ms).",
          "• Pending review: confirm schema migration backward compatibility before release."
        ]
      },
      {
        heading: "2. Checklist",
        lines: [
          "[x] Audit timeout thresholds on downstream endpoints",
          "[x] Standardize structured JSON telemetry keys",
          "[ ] Finalize weekly summary notes and deployment checklist"
        ]
      },
      {
        heading: "3. Sample Configuration Block",
        code:
          "service:\n  mode: production\n  keepalive_ms: 5000\n  retry_budget: 3\n  telemetry: enabled\n"
      }
    ];

    for (const sec of sections) {
      const card = document.createElement("div");
      Object.assign(card.style, {
        background: "#ffffff",
        border: "1px solid #e2e8f0",
        borderRadius: "8px",
        padding: "16px 20px",
        marginBottom: "16px"
      });
      const sh = document.createElement("div");
      sh.textContent = sec.heading;
      Object.assign(sh.style, { fontWeight: "600", marginBottom: "8px", color: "#0f172a" });
      card.appendChild(sh);

      if (sec.lines) {
        for (const line of sec.lines) {
          const p = document.createElement("div");
          p.textContent = line;
          Object.assign(p.style, { color: "#334155", marginBottom: "4px" });
          card.appendChild(p);
        }
      }
      if (sec.code) {
        const pre = document.createElement("pre");
        pre.textContent = sec.code;
        Object.assign(pre.style, {
          background: "#f1f5f9",
          padding: "12px",
          borderRadius: "6px",
          fontFamily: "Consolas, monospace",
          fontSize: "12px",
          margin: "4px 0 0 0",
          color: "#0f172a"
        });
        card.appendChild(pre);
      }
      body.appendChild(card);
    }

    overlay.appendChild(header);
    overlay.appendChild(body);
    return overlay;
  }

  function applyCloak() {
    pauseVideo(false);
    if (document.getElementById(CLOAK_ID)) return;
    if (originalTitle === null) originalTitle = document.title;
    document.title = "Sprint Notes & API Reference";
    document.documentElement.appendChild(buildCloakOverlay());
  }

  function removeCloak() {
    const el = document.getElementById(CLOAK_ID);
    if (el) el.remove();
    if (originalTitle !== null) {
      document.title = originalTitle;
      originalTitle = null;
    }
  }

  function toggleCloak() {
    if (document.getElementById(CLOAK_ID)) {
      removeCloak();
      return false;
    }
    applyCloak();
    return true;
  }

  function setCamouflage(enable) {
    camoActive = enable;
    const existing = document.getElementById(CAMO_STYLE_ID);
    if (!enable) {
      if (existing) existing.remove();
      return false;
    }
    if (existing) return true;

    const style = document.createElement("style");
    style.id = CAMO_STYLE_ID;
    style.textContent = `
      ytd-masthead, #masthead-container, #secondary, #comments, #related,
      ytd-watch-next-secondary-results-renderer, #chips-wrapper,
      .ytp-chrome-top, .ytp-watermark, .ytp-pause-overlay {
        display: none !important;
      }
      html, body, ytd-app, #page-manager, ytd-watch-flexy {
        background: #ffffff !important;
        color: #1e293b !important;
      }
      #columns, #primary, #primary-inner {
        max-width: 720px !important;
        margin: 12px auto !important;
      }
      #player, #player-container-outer, #player-container-inner {
        max-width: 340px !important;
        max-height: 192px !important;
        opacity: 0.35 !important;
        filter: grayscale(40%) !important;
        transition: opacity 0.2s ease, filter 0.2s ease !important;
        border-radius: 6px !important;
        overflow: hidden !important;
      }
      #player #movie_player, #player .html5-video-player, #player .html5-video-container {
        width: 100% !important;
        height: 100% !important;
      }
      #player video.html5-main-video {
        width: 100% !important;
        height: 100% !important;
        left: 0 !important;
        top: 0 !important;
        object-fit: contain !important;
      }
      #player:hover, #player-container-outer:hover {
        opacity: 0.95 !important;
        filter: none !important;
      }
    `;
    document.head.appendChild(style);
    return true;
  }

  function createGhostIconSvg() {
    const svg = document.createElementNS(SVG_NS, "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("width", "20");
    svg.setAttribute("height", "20");
    svg.setAttribute("fill", "none");
    svg.setAttribute("stroke", "currentColor");
    svg.setAttribute("stroke-width", "2");
    svg.setAttribute("stroke-linecap", "round");
    svg.setAttribute("stroke-linejoin", "round");
    svg.style.display = "block";
    svg.style.margin = "auto";

    const rect = document.createElementNS(SVG_NS, "rect");
    rect.setAttribute("x", "3");
    rect.setAttribute("y", "4");
    rect.setAttribute("width", "18");
    rect.setAttribute("height", "14");
    rect.setAttribute("rx", "2");

    const inner = document.createElementNS(SVG_NS, "rect");
    inner.setAttribute("x", "12");
    inner.setAttribute("y", "11");
    inner.setAttribute("width", "7");
    inner.setAttribute("height", "5");
    inner.setAttribute("rx", "1");
    inner.setAttribute("fill", "currentColor");

    svg.appendChild(rect);
    svg.appendChild(inner);
    return svg;
  }

  function ensurePlayerButton() {
    if (!extractVideoId()) return;
    const controls = document.querySelector(".ytp-right-controls");
    if (!controls || document.getElementById(GHOST_BTN_ID)) return;

    const btn = document.createElement("button");
    btn.id = GHOST_BTN_ID;
    btn.className = "ytp-button";
    btn.title = "Send to Stream Society (Alt+G)";
    btn.setAttribute("aria-label", "Send to Stream Society");
    btn.style.display = "inline-flex";
    btn.style.alignItems = "center";
    btn.style.justifyContent = "center";
    btn.appendChild(createGhostIconSvg());

    btn.addEventListener("click", (e) => {
      e.preventDefault();
      e.stopPropagation();
      chrome.runtime.sendMessage({ type: "SEND_TO_GHOST" }, (resp) => {
        if (resp && !resp.ok && resp.error) {
          btn.title = resp.error;
        }
      });
    });

    controls.insertBefore(btn, controls.firstChild);
  }

  const observer = new MutationObserver(() => {
    ensurePlayerButton();
  });
  observer.observe(document.documentElement, { childList: true, subtree: true });
  ensurePlayerButton();

  chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
    if (msg?.type === "GET_VIDEO_INFO") {
      sendResponse(getVideoInfo());
    } else if (msg?.type === "PAUSE_ONLY") {
      pauseVideo(false);
      sendResponse({ ok: true });
    } else if (msg?.type === "PAUSE_AND_CLOAK") {
      applyCloak();
      sendResponse({ ok: true });
    } else if (msg?.type === "TOGGLE_CHROME_BOSS") {
      sendResponse({ cloaked: toggleCloak() });
    } else if (msg?.type === "TOGGLE_CHROME_CAMOUFLAGE") {
      sendResponse({ camo: setCamouflage(!camoActive) });
    }
  });
})();
