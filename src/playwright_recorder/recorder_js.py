"""JavaScript injected into the embedded WebView to record common interactions."""

RECORDER_JS = r"""
(() => {
  const ACTIVE = __RECORDER_ACTIVE__;
  if (window.__pwRecorderInstalled) {
    window.__pwRecorderActive = ACTIVE;
    if (window.__pwRenderRecorder) window.__pwRenderRecorder();
    return true;
  }

  window.__pwRecorderInstalled = true;
  window.__pwRecorderActive = ACTIVE;
  window.__pwRecorderControl = null;
  window.__pwRecorderEvents = [];
  window.__pwGeneratedCode = "";

  const ui = document.createElement("div");
  ui.id = "__pwRecorderUi";
  ui.style.cssText = [
    "position:fixed", "right:14px", "bottom:18px", "z-index:2147483647",
    "font:600 13px Arial,sans-serif", "color:#fff", "max-width:calc(100vw - 28px)",
    "-webkit-tap-highlight-color:transparent"
  ].join(";");

  const panel = document.createElement("div");
  panel.style.cssText = "display:flex;gap:7px;align-items:center;padding:8px;background:rgba(18,18,28,.94);border:1px solid rgba(255,255,255,.18);border-radius:14px;box-shadow:0 5px 24px rgba(0,0,0,.35);backdrop-filter:blur(8px);";

  function makeButton(label, background) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = label;
    button.style.cssText = "border:0;border-radius:9px;padding:11px 13px;color:#fff;font:700 12px Arial,sans-serif;background:" + background + ";min-height:40px;";
    return button;
  }

  const recordButton = makeButton("RECORD", "#d9364b");
  const stopButton = makeButton("UNRECORD", "#d97706");
  const resetButton = makeButton("RESET", "#45455b");
  const codeButton = makeButton("VIEW CODE", "#5145cd");
  panel.append(recordButton, stopButton, resetButton, codeButton);
  ui.appendChild(panel);

  const modal = document.createElement("div");
  modal.style.cssText = "display:none;position:fixed;inset:8px;background:#10111a;color:#fff;border:1px solid #555;border-radius:14px;padding:12px;z-index:2147483647;box-sizing:border-box;box-shadow:0 10px 40px rgba(0,0,0,.55);";
  const modalHeader = document.createElement("div");
  modalHeader.style.cssText = "display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:9px;";
  const modalTitle = document.createElement("strong");
  modalTitle.textContent = "Generated Playwright Python";
  const closeButton = makeButton("CLOSE", "#45455b");
  modalHeader.append(modalTitle, closeButton);
  const codeArea = document.createElement("textarea");
  codeArea.readOnly = true;
  codeArea.spellcheck = false;
  codeArea.style.cssText = "width:100%;height:calc(100% - 112px);box-sizing:border-box;background:#090a10;color:#d8e2ff;border:1px solid #414155;border-radius:9px;padding:10px;font:12px/1.45 monospace;resize:none;";
  const copyButton = makeButton("COPY CODE", "#5145cd");
  copyButton.style.marginTop = "9px";
  modal.append(modalHeader, codeArea, copyButton);
  ui.appendChild(modal);
  (document.body || document.documentElement).appendChild(ui);

  function render() {
    const active = !!window.__pwRecorderActive;
    recordButton.style.display = active ? "none" : "inline-block";
    stopButton.style.display = active ? "inline-block" : "none";
    resetButton.style.display = "inline-block";
    codeButton.style.display = window.__pwGeneratedCode ? "inline-block" : "none";
    recordButton.textContent = "RECORD";
    stopButton.textContent = "UNRECORD";
  }
  window.__pwRenderRecorder = render;
  window.__pwSetRecorderState = (active) => {
    window.__pwRecorderActive = !!active;
    render();
  };
  window.__pwSetGeneratedCode = (code) => {
    window.__pwGeneratedCode = String(code || "");
    codeArea.value = window.__pwGeneratedCode;
    render();
  };

  recordButton.addEventListener("click", () => {
    window.__pwRecorderControl = "record";
    window.__pwRecorderActive = true;
    render();
  });
  stopButton.addEventListener("click", () => {
    window.__pwRecorderControl = "stop";
    window.__pwRecorderActive = false;
    render();
  });
  resetButton.addEventListener("click", () => {
    window.__pwRecorderControl = "reset";
    window.__pwRecorderEvents = [];
    window.__pwRecorderActive = false;
    window.__pwGeneratedCode = "";
    codeArea.value = "";
    modal.style.display = "none";
    render();
  });
  codeButton.addEventListener("click", () => {
    codeArea.value = window.__pwGeneratedCode || "";
    modal.style.display = "block";
  });
  closeButton.addEventListener("click", () => { modal.style.display = "none"; });
  copyButton.addEventListener("click", async () => {
    const text = window.__pwGeneratedCode || "";
    if (!text) return;
    try {
      await navigator.clipboard.writeText(text);
      copyButton.textContent = "COPIED";
    } catch (error) {
      codeArea.focus();
      codeArea.select();
      const ok = document.execCommand("copy");
      copyButton.textContent = ok ? "COPIED" : "SELECT CODE";
    }
    setTimeout(() => { copyButton.textContent = "COPY CODE"; }, 1500);
  });

  function cssPath(element) {
    if (element.id) return "#" + element.id.replace(/([^a-zA-Z0-9_-])/g, "\\$1");
    const parts = [];
    let node = element;
    while (node && node.nodeType === 1 && parts.length < 5) {
      let part = node.localName;
      if (!part) break;
      let index = 1;
      let sibling = node;
      while ((sibling = sibling.previousElementSibling)) {
        if (sibling.localName === node.localName) index += 1;
      }
      part += ":nth-of-type(" + index + ")";
      parts.unshift(part);
      node = node.parentElement;
      if (node && node.id) {
        parts.unshift("#" + node.id.replace(/([^a-zA-Z0-9_-])/g, "\\$1"));
        break;
      }
    }
    return parts.join(" > ");
  }

  function locatorFor(element) {
    const testId = element.getAttribute("data-testid") || element.getAttribute("data-test-id");
    if (testId) return {kind:"testid", value:testId};
    const aria = element.getAttribute("aria-label");
    if (aria) return {kind:"label", value:aria};
    const placeholder = element.getAttribute("placeholder");
    if (placeholder) return {kind:"placeholder", value:placeholder};
    if (element.labels && element.labels.length && element.labels[0].innerText.trim()) {
      return {kind:"label", value:element.labels[0].innerText.trim()};
    }
    if (element.id) return {kind:"id", value:element.id};
    const name = element.getAttribute("name");
    if (name) return {kind:"name", tag:element.localName, value:name};
    const role = element.getAttribute("role") || (
      element.localName === "button" ? "button" :
      element.localName === "a" ? "link" :
      ((element.localName === "input" && ["button","submit","reset"].includes(element.type)) ? "button" : "")
    );
    const accessibleName = (element.innerText || element.value || "").trim().replace(/\s+/g, " ").slice(0, 100);
    if (role && accessibleName) return {kind:"role", role:role, value:accessibleName};
    return {kind:"css", value:cssPath(element)};
  }

  function addEvent(action, element, extra) {
    if (!window.__pwRecorderActive || !element || !window.__pwRecorderEvents) return;
    if (element.closest && element.closest("#__pwRecorderUi")) return;
    const event = {action:action, locator:locatorFor(element), url:location.href};
    if (extra) Object.assign(event, extra);
    window.__pwRecorderEvents.push(event);
  }

  function isSensitive(element) {
    const hint = [element.type, element.name, element.id, element.autocomplete,
      element.getAttribute("aria-label"), element.getAttribute("placeholder")].join(" ").toLowerCase();
    return element.type === "password" || /password|passcode|one.?time|otp|token|secret|cvv|cvc|card.?number/.test(hint);
  }

  const lastValues = new WeakMap();
  const timers = new WeakMap();
  function recordField(element) {
    if (!element || !window.__pwRecorderActive) return;
    const tag = element.localName;
    if (!["input", "textarea", "select"].includes(tag)) return;
    if (["hidden", "file", "submit", "button", "reset", "image"].includes(element.type)) return;
    if (["checkbox", "radio"].includes(element.type)) {
      addEvent(element.checked ? "check" : "uncheck", element);
      return;
    }
    const raw = tag === "select" ? element.value : element.value;
    const value = isSensitive(element) ? "YOUR_PASSWORD" : raw;
    if (lastValues.get(element) === value) return;
    lastValues.set(element, value);
    addEvent(tag === "select" ? "select" : "fill", element, {value:value, sensitive:isSensitive(element)});
  }

  document.addEventListener("click", (event) => {
    const target = event.target;
    if (!target || (target.closest && target.closest("#__pwRecorderUi"))) return;
    const element = target.closest && target.closest("button,a,input,[role=button],[role=link]");
    if (!element) return;
    if (["checkbox", "radio"].includes(element.type)) {
      setTimeout(() => recordField(element), 0);
    } else {
      addEvent("click", element);
    }
  }, true);

  document.addEventListener("input", (event) => {
    const element = event.target;
    if (!element || (element.closest && element.closest("#__pwRecorderUi"))) return;
    if (timers.has(element)) clearTimeout(timers.get(element));
    timers.set(element, setTimeout(() => recordField(element), 450));
  }, true);
  document.addEventListener("change", (event) => recordField(event.target), true);
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Enter") return;
    const element = event.target;
    if (!element || (element.closest && element.closest("#__pwRecorderUi"))) return;
    if (["input", "textarea"].includes(element.localName)) addEvent("press", element, {key:"Enter"});
  }, true);

  render();
  return true;
})();
"""
