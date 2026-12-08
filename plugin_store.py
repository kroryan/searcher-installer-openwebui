"""
title: Plugin Store
author: kroryan
author_url: https://github.com/kroryan/searcher-installer-openwebui
version: 2.0.1
license: MIT
required_open_webui_version: 0.13.0
description: Adds a "Plugins" entry to the Open WebUI sidebar with a full community browser. Search openwebui.com Tools and Functions, read their code, and install, update, enable or uninstall them in one click, without opening a chat.
"""

import json
import logging
from pathlib import Path
from typing import Any, Optional

from pydantic import BaseModel, Field

log = logging.getLogger(__name__)

MARK_BEGIN = "/* plugin-store:begin */"
MARK_END = "/* plugin-store:end */"
PAGE_DIR = "plugin-store"
TRIGGER_EVENTS = {
    "system.startup.completed",
    "function.enable_started",
    "function.enabled",
    "function.updated",
    "function.valves_updated",
}
REMOVE_EVENTS = {"function.disable_started", "function.disabled", "function.deleted"}


def _static_dir() -> Optional[Path]:
    try:
        from open_webui.config import STATIC_DIR

        return Path(STATIC_DIR)
    except Exception:
        try:
            from open_webui.env import STATIC_DIR

            return Path(STATIC_DIR)
        except Exception:
            return None


def _strip_block(text: str) -> str:
    while MARK_BEGIN in text and MARK_END in text:
        a = text.index(MARK_BEGIN)
        b = text.index(MARK_END, a) + len(MARK_END)
        text = (text[:a].rstrip("\n") + "\n" + text[b:].lstrip("\n")).strip("\n") + "\n"
    return text if text.strip() else ""


class Event:
    class Valves(BaseModel):
        sidebar_label: str = Field(default="Plugins", description="Text of the sidebar entry")
        language: str = Field(
            default="en",
            description="Default language of the store page: 'en' (English) or 'es' (Spanish). Users can switch it inside the page.",
        )
        activate_functions_on_install: bool = Field(
            default=True, description="Enable Functions (pipes, filters, actions, events) right after installing them"
        )
        share_tools_with_all_users: bool = Field(
            default=False, description="Make newly installed Tools readable by every user (otherwise only you can use them)"
        )

    def __init__(self):
        self.valves = self.Valves()

    # ------------------------------------------------------------------ files
    def _settings(self, fid: str) -> dict:
        return {
            "functionId": fid,
            "label": self.valves.sidebar_label or "Plugins",
            "lang": (self.valves.language or "en").lower()[:2],
            "activateFunctions": bool(self.valves.activate_functions_on_install),
            "shareTools": bool(self.valves.share_tools_with_all_users),
        }

    def install_files(self, fid: str) -> bool:
        static = _static_dir()
        if static is None or not static.exists():
            log.warning("Plugin Store: static directory not found, sidebar entry not installed")
            return False
        settings_json = json.dumps(self._settings(fid)).replace("</", "<\\/")

        page_dir = static / PAGE_DIR
        page_dir.mkdir(parents=True, exist_ok=True)
        (page_dir / "index.html").write_text(PAGE_HTML.replace("__SETTINGS__", settings_json), encoding="utf-8")

        loader = static / "loader.js"
        current = loader.read_text(encoding="utf-8") if loader.exists() else ""
        block = f"{MARK_BEGIN}\n{LOADER_JS.replace('__SETTINGS__', settings_json)}\n{MARK_END}\n"
        new = (_strip_block(current).rstrip("\n") + "\n\n" if _strip_block(current).strip() else "") + block
        if new != current:
            loader.write_text(new, encoding="utf-8")
        return True

    def remove_files(self) -> None:
        static = _static_dir()
        if static is None:
            return
        loader = static / "loader.js"
        if loader.exists():
            current = loader.read_text(encoding="utf-8")
            if MARK_BEGIN in current:
                loader.write_text(_strip_block(current), encoding="utf-8")
        page = static / PAGE_DIR / "index.html"
        if page.exists():
            page.unlink()

    def _installed(self) -> bool:
        static = _static_dir()
        if static is None:
            return False
        loader = static / "loader.js"
        return (static / PAGE_DIR / "index.html").exists() and loader.exists() and MARK_BEGIN in loader.read_text(
            encoding="utf-8"
        )

    # ------------------------------------------------------------------ hook
    async def event(self, event: dict, __id__: str = "plugin_store", __event_name__: str = "") -> None:
        name = __event_name__ or (event or {}).get("event", "")
        subject = ((event or {}).get("subject") or {}).get("id")
        try:
            if name in REMOVE_EVENTS and subject == __id__:
                self.remove_files()
            elif name in TRIGGER_EVENTS or not self._installed():
                if name in TRIGGER_EVENTS and name.startswith("function.") and subject not in (None, __id__):
                    if self._installed():
                        return
                self.install_files(__id__)
        except Exception:
            log.exception("Plugin Store: could not update the sidebar files")


# --------------------------------------------------------------------------
# Sidebar injector (appended to /static/loader.js, which Open WebUI loads on
# every page). It only shows the entry to admins while this Function is active.
# --------------------------------------------------------------------------
LOADER_JS = r"""
(() => {
  if (window.__pluginStoreLoader) return;
  window.__pluginStoreLoader = true;
  const CFG = __SETTINGS__;
  const PAGE = "/static/plugin-store/index.html";
  const ATTR = "data-plugin-store-entry";
  let allowed = null, checking = false, lastToken = null;

  const ICON = '<svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.6" stroke="currentColor" class="size-4.5" style="width:18px;height:18px"><path stroke-linecap="round" stroke-linejoin="round" d="M14.25 6.087c0-.355.186-.676.401-.959.221-.29.349-.634.349-1.003 0-1.036-1.007-1.875-2.25-1.875s-2.25.84-2.25 1.875c0 .369.128.713.349 1.003.215.283.401.604.401.959v0a.64.64 0 0 1-.657.643 48.39 48.39 0 0 1-4.163-.3c.186 1.613.293 3.25.315 4.907a.656.656 0 0 1-.658.663v0c-.355 0-.676-.186-.959-.401a1.647 1.647 0 0 0-1.003-.349c-1.036 0-1.875 1.007-1.875 2.25s.84 2.25 1.875 2.25c.369 0 .713-.128 1.003-.349.283-.215.604-.401.959-.401v0c.31 0 .555.26.532.57a48.039 48.039 0 0 1-.642 5.056c1.518.19 3.058.309 4.616.354a.64.64 0 0 0 .657-.643v0c0-.355-.186-.676-.401-.959a1.647 1.647 0 0 1-.349-1.003c0-1.035 1.008-1.875 2.25-1.875 1.243 0 2.25.84 2.25 1.875 0 .369-.128.713-.349 1.003-.215.283-.4.604-.4.959v0c0 .333.277.599.61.58a48.1 48.1 0 0 0 5.427-.63 48.05 48.05 0 0 0 .582-4.717.532.532 0 0 0-.533-.57v0c-.355 0-.676.186-.959.401-.29.221-.634.349-1.003.349-1.035 0-1.875-1.007-1.875-2.25s.84-2.25 1.875-2.25c.37 0 .713.128 1.003.349.283.215.604.401.96.401v0a.656.656 0 0 0 .658-.663 48.422 48.422 0 0 0-.37-5.36c-1.886.342-3.81.574-5.766.689a.578.578 0 0 1-.61-.58v0Z"/></svg>';

  async function checkAllowed() {
    const token = localStorage.getItem("token");
    if (!token) { allowed = false; return; }
    if (checking || (allowed !== null && token === lastToken)) return;
    checking = true; lastToken = token;
    try {
      const r = await fetch("/api/v1/functions/id/" + encodeURIComponent(CFG.functionId), {
        headers: { Authorization: "Bearer " + token },
      });
      allowed = r.ok ? !!(await r.json()).is_active : false;
    } catch (e) { allowed = false; }
    checking = false;
    schedule();
  }

  function rowOf(el, nav) {
    let row = el;
    while (row.parentElement && row.parentElement !== nav &&
           row.parentElement.querySelectorAll("a[href], #sidebar-search-button, #sidebar-new-chat-button").length <= 1) {
      row = row.parentElement;
    }
    return row;
  }

  function findLabelNode(root, text) {
    if (!text) return null;
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    let n;
    while ((n = walker.nextNode())) if (n.nodeValue.trim() === text) return n;
    return null;
  }

  function buildEntry(row, anchor) {
    const label = (anchor.textContent || "").trim();
    const clone = row.cloneNode(true);
    clone.setAttribute(ATTR, "1");
    clone.querySelectorAll("[id]").forEach(e => e.removeAttribute("id"));
    if (clone.id) clone.removeAttribute("id");
    clone.removeAttribute("aria-current");
    clone.querySelectorAll("[aria-current]").forEach(e => e.removeAttribute("aria-current"));
    const link = clone.matches("a, button") ? clone : clone.querySelector("a[href], button");
    if (link) {
      if (link.tagName === "A") link.setAttribute("href", "#plugins");
      link.setAttribute("title", CFG.label);
      link.removeAttribute("data-sveltekit-preload-data");
    }
    // drop secondary buttons (pin / context menus) cloned from the original row
    clone.querySelectorAll("button").forEach(b => { if (b !== link && !b.contains(link)) b.remove(); });
    const svg = clone.querySelector("svg");
    if (svg) {
      const tmp = document.createElement("div"); tmp.innerHTML = ICON;
      const ours = tmp.firstElementChild;
      const cls = svg.getAttribute("class"); if (cls) ours.setAttribute("class", cls);
      ours.removeAttribute("style");
      svg.replaceWith(ours);
    }
    const t = findLabelNode(clone, label);
    if (t) t.nodeValue = t.nodeValue.replace(label, CFG.label);
    else if (link) link.setAttribute("aria-label", CFG.label);
    clone.addEventListener("click", e => { e.preventDefault(); e.stopPropagation(); openStore(); }, true);
    return clone;
  }

  function inject() {
    const nav = document.getElementById("sidebar");
    const existing = document.querySelectorAll("[" + ATTR + "]");
    if (!allowed) { existing.forEach(e => e.remove()); return; }
    if (!nav) return;
    if (nav.querySelector("[" + ATTR + "]")) return;
    const anchor = nav.querySelector('a[href="/workspace"]') || nav.querySelector('a[href^="/workspace"]') ||
                   nav.querySelector('a[href="/notes"]') || nav.querySelector("#sidebar-search-button") ||
                   nav.querySelector("#sidebar-new-chat-button");
    if (!anchor) return;
    const row = rowOf(anchor, nav);
    try { row.after(buildEntry(row, anchor)); } catch (e) { console.warn("[Plugin Store]", e); }
  }

  let queued = false;
  function schedule() {
    if (queued) return;
    queued = true;
    requestAnimationFrame(() => { queued = false; inject(); });
  }

  let overlay = null;
  function closeStore() {
    if (!overlay) return;
    overlay.remove(); overlay = null;
    document.removeEventListener("keydown", onKey, true);
    if (location.hash === "#plugins") history.replaceState(null, "", location.pathname + location.search);
  }
  function onKey(e) { if (e.key === "Escape") { e.preventDefault(); closeStore(); } }
  function openStore() {
    if (overlay) return;
    overlay = document.createElement("div");
    overlay.setAttribute("data-plugin-store-overlay", "1");
    overlay.style.cssText = "position:fixed;inset:0;z-index:99999;background:rgba(0,0,0,.45);display:flex;align-items:center;justify-content:center;padding:2vh 2vw;backdrop-filter:blur(2px)";
    const box = document.createElement("div");
    box.style.cssText = "position:relative;width:min(1400px,100%);height:100%;border-radius:18px;overflow:hidden;box-shadow:0 20px 60px rgba(0,0,0,.35)";
    const frame = document.createElement("iframe");
    frame.src = PAGE + "?v=" + Date.now();
    frame.title = CFG.label;
    frame.style.cssText = "width:100%;height:100%;border:0;display:block;background:transparent";
    box.appendChild(frame);
    overlay.appendChild(box);
    overlay.addEventListener("mousedown", e => { if (e.target === overlay) closeStore(); });
    document.body.appendChild(overlay);
    document.addEventListener("keydown", onKey, true);
  }
  // Open on click no matter what the host page does with the event: one capture listener on window runs
  // before any of Open WebUI's own handlers, and the cloned row survives re-renders without losing it.
  const hit = e => e.target && e.target.closest && e.target.closest("[" + ATTR + "]");
  window.addEventListener("click", e => {
    if (!hit(e) || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey) return;
    e.preventDefault(); e.stopImmediatePropagation(); openStore();
  }, true);
  window.addEventListener("keydown", e => {
    if ((e.key === "Enter" || e.key === " ") && hit(e)) { e.preventDefault(); e.stopImmediatePropagation(); openStore(); }
  }, true);
  // Fallback: if anything still lets the link navigate to #plugins, open the store then.
  window.addEventListener("hashchange", () => { if (location.hash === "#plugins" && allowed) openStore(); });
  window.addEventListener("message", e => {
    if (e.origin !== location.origin) return;
    if (e.data && e.data.type === "plugin-store:close") closeStore();
    if (e.data && e.data.type === "plugin-store:key" && e.data.key === "Escape") closeStore();
  });

  const start = () => {
    new MutationObserver(() => { if (localStorage.getItem("token") !== lastToken) { allowed = null; checkAllowed(); } schedule(); })
      .observe(document.body, { childList: true, subtree: true });
    checkAllowed();
    if (location.hash === "#plugins") setTimeout(() => allowed && openStore(), 800);
  };
  if (document.body) start(); else document.addEventListener("DOMContentLoaded", start);
  window.pluginStore = { open: openStore, close: closeStore };
})();
"""


# --------------------------------------------------------------------------
# Store page, served from /static/plugin-store/index.html (same origin, so it
# uses the signed-in admin's session to call Open WebUI's own API).
# --------------------------------------------------------------------------
PAGE_HTML = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Plugin Store</title>
<style>
:root{--bg:#ffffff;--bg2:#f7f7f8;--bg3:#efeff1;--fg:#141414;--mut:#6b6b73;--bd:#e4e4e7;--acc:#2563eb;--accfg:#fff;--ok:#15803d;--warn:#b45309;--err:#b91c1c;--code:#0f1117;--codefg:#e3e6ee;--shadow:0 1px 2px rgba(0,0,0,.05)}
html.dark{--bg:#171717;--bg2:#1f1f1f;--bg3:#262626;--fg:#ececec;--mut:#9b9ba3;--bd:#2e2e2e;--acc:#3b82f6;--accfg:#fff;--ok:#4ade80;--warn:#fbbf24;--err:#f87171;--code:#0b0b0d;--codefg:#d7dae0;--shadow:none}
*{box-sizing:border-box}
html,body{margin:0;height:100%;background:var(--bg);color:var(--fg);font:14px/1.45 ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
button,input,select{font:inherit;color:inherit}
.app{display:flex;flex-direction:column;height:100%}
header{display:flex;align-items:center;gap:12px;padding:14px 18px;border-bottom:1px solid var(--bd)}
header h1{font-size:17px;margin:0;font-weight:600;display:flex;align-items:center;gap:8px}
header .sp{flex:1}
.iconbtn{border:0;background:transparent;border-radius:10px;padding:6px 8px;cursor:pointer;color:var(--mut)}
.iconbtn:hover{background:var(--bg3);color:var(--fg)}
.tabs{display:flex;gap:4px;padding:10px 18px 0;border-bottom:1px solid var(--bd)}
.tab{border:0;background:transparent;padding:8px 12px;border-bottom:2px solid transparent;cursor:pointer;color:var(--mut);font-weight:500}
.tab.on{color:var(--fg);border-bottom-color:var(--acc)}
.tab .count{font-size:11px;background:var(--bg3);border-radius:99px;padding:1px 7px;margin-left:4px}
.bar{display:flex;gap:8px;flex-wrap:wrap;align-items:center;padding:12px 18px}
.search{flex:1;min-width:200px;display:flex;align-items:center;gap:8px;background:var(--bg2);border:1px solid var(--bd);border-radius:12px;padding:0 10px}
.search input{flex:1;border:0;background:transparent;outline:0;padding:8px 0}
select,.inp{background:var(--bg2);border:1px solid var(--bd);border-radius:10px;padding:7px 9px}
.btn{border:1px solid var(--bd);background:var(--bg2);border-radius:10px;padding:6px 12px;cursor:pointer;font-size:13px;white-space:nowrap}
.btn:hover{background:var(--bg3)}
.btn.pri{background:var(--acc);border-color:var(--acc);color:var(--accfg)}
.btn.pri:hover{filter:brightness(1.08)}
.btn.ok{color:var(--ok);border-color:color-mix(in srgb,var(--ok) 45%,var(--bd))}
.btn.danger{color:var(--err)}
.btn:disabled{opacity:.55;cursor:default}
main{flex:1;overflow:auto;padding:0 18px 18px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:12px}
.card{background:var(--bg2);border:1px solid var(--bd);border-radius:14px;padding:13px;display:flex;flex-direction:column;gap:7px;min-width:0;box-shadow:var(--shadow)}
.card .t{font-weight:600;font-size:15px;word-break:break-word;cursor:pointer}
.card .t:hover{text-decoration:underline}
.meta{color:var(--mut);font-size:12px;display:flex;gap:10px;flex-wrap:wrap}
.desc{font-size:13px;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden;word-break:break-word;color:var(--fg);opacity:.9}
.tags{display:flex;gap:5px;flex-wrap:wrap}
.tag{font-size:11px;padding:1px 8px;border-radius:99px;border:1px solid var(--bd);color:var(--mut);max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.tag.in{border-color:var(--ok);color:var(--ok)}
.tag.up{border-color:var(--warn);color:var(--warn)}
.tag.off{border-style:dashed}
.acts{display:flex;gap:6px;flex-wrap:wrap;margin-top:auto;padding-top:4px}
.state{color:var(--mut);padding:40px 4px;text-align:center}
.pager{display:flex;gap:10px;justify-content:center;align-items:center;margin-top:14px;color:var(--mut);font-size:13px}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{text-align:left;padding:9px 8px;border-bottom:1px solid var(--bd);vertical-align:middle}
th{color:var(--mut);font-weight:500;font-size:12px}
td code{font-size:12px;color:var(--mut)}
.switch{position:relative;width:34px;height:20px;border-radius:99px;background:var(--bg3);border:1px solid var(--bd);cursor:pointer;display:inline-block;vertical-align:middle}
.switch::after{content:"";position:absolute;top:2px;left:2px;width:14px;height:14px;border-radius:99px;background:var(--mut);transition:.15s}
.switch.on{background:var(--acc);border-color:var(--acc)}
.switch.on::after{left:16px;background:#fff}
.switch.dis{opacity:.4;cursor:default}
.modal{position:fixed;inset:0;background:rgba(0,0,0,.45);display:flex;align-items:center;justify-content:center;padding:20px;z-index:10}
.dlg{background:var(--bg);border:1px solid var(--bd);border-radius:16px;width:min(980px,100%);max-height:100%;display:flex;flex-direction:column;overflow:hidden}
.dlg.small{width:min(520px,100%)}
.dlg header{padding:12px 16px}
.dlg .body{padding:14px 16px;overflow:auto}
.dlg .foot{display:flex;gap:8px;justify-content:flex-end;padding:12px 16px;border-top:1px solid var(--bd)}
pre{background:var(--code);color:var(--codefg);padding:12px;border-radius:12px;overflow:auto;font:12px/1.5 ui-monospace,Consolas,monospace;margin:0;white-space:pre;max-height:60vh}
.md{white-space:pre-wrap;word-break:break-word;font-size:13px;background:var(--bg2);border:1px solid var(--bd);border-radius:12px;padding:12px;max-height:40vh;overflow:auto}
.warnbox{font-size:12px;color:var(--warn);border:1px solid color-mix(in srgb,var(--warn) 40%,var(--bd));background:color-mix(in srgb,var(--warn) 8%,transparent);border-radius:10px;padding:8px 10px}
.toasts{position:fixed;bottom:16px;right:16px;display:flex;flex-direction:column;gap:8px;z-index:20;max-width:min(440px,calc(100% - 32px))}
.toast{background:var(--bg);border:1px solid var(--bd);border-left:4px solid var(--acc);border-radius:10px;padding:10px 12px;box-shadow:0 6px 24px rgba(0,0,0,.18);font-size:13px;white-space:pre-wrap;word-break:break-word}
.toast.ok{border-left-color:var(--ok)} .toast.err{border-left-color:var(--err)}
.spin{display:inline-block;width:12px;height:12px;border:2px solid currentColor;border-right-color:transparent;border-radius:99px;animation:sp .7s linear infinite;vertical-align:-2px}
@keyframes sp{to{transform:rotate(360deg)}}
.muted{color:var(--mut)}
a{color:var(--acc)}
.lang{width:auto}
</style></head>
<body><div class="app">
<header>
  <h1><svg xmlns="http://www.w3.org/2000/svg" width="26" height="26" viewBox="0 0 512 512"> <defs> <linearGradient id="psbg" x1="0" y1="0" x2="1" y2="1"> <stop offset="0" stop-color="#1e293b"/> <stop offset="1" stop-color="#0b1220"/> </linearGradient> <linearGradient id="pspiece" x1="0" y1="0" x2="1" y2="1"> <stop offset="0" stop-color="#60a5fa"/> <stop offset="1" stop-color="#2563eb"/> </linearGradient> <linearGradient id="pslens" x1="0" y1="0" x2="1" y2="1"> <stop offset="0" stop-color="#ffffff" stop-opacity=".95"/> <stop offset="1" stop-color="#dbeafe" stop-opacity=".85"/> </linearGradient> </defs> <rect width="26" height="26" rx="112" fill="url(#psbg)"/> <path fill="url(#pspiece)" d="M118 150h70a34 34 0 1 1 68 0h70v70a34 34 0 1 0 0 68v70h-70a34 34 0 1 1-68 0h-70v-70a34 34 0 1 0 0-68z"/> <circle cx="330" cy="316" r="70" fill="url(#pslens)" stroke="#0b1220" stroke-width="18"/> <circle cx="330" cy="316" r="70" fill="none" stroke="#f8fafc" stroke-width="10"/> <path d="M380 368l58 58" stroke="#0b1220" stroke-width="44" stroke-linecap="round"/> <path d="M380 368l58 58" stroke="#f8fafc" stroke-width="26" stroke-linecap="round"/> <path d="M330 282v56m-24-22l24 24 24-24" fill="none" stroke="#2563eb" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/> </svg><span data-i="title"></span></h1>
  <span class="muted" style="font-size:12px" data-i="subtitle"></span>
  <span class="sp"></span>
  <select id="lang" class="lang" title="Language"><option value="en">English</option><option value="es">Español</option></select>
  <button class="iconbtn" id="close" title="Close (Esc)">✕</button>
</header>
<nav class="tabs">
  <button class="tab" data-tab="tool"><span data-i="tabTools"></span></button>
  <button class="tab" data-tab="function"><span data-i="tabFunctions"></span></button>
  <button class="tab" data-tab="installed"><span data-i="tabInstalled"></span><span class="count" id="instCount">0</span></button>
</nav>
<div class="bar" id="browseBar">
  <div class="search"><span class="muted">🔍</span><input id="q" autocomplete="off"></div>
  <select id="sort"></select>
  <button class="btn pri" id="go" data-i="search"></button>
</div>
<div class="bar" id="instBar" style="display:none">
  <div class="search"><span class="muted">🔍</span><input id="qi" autocomplete="off"></div>
  <button class="btn" id="checkUpd" data-i="checkUpdates"></button>
</div>
<main id="main"></main>
</div>
<div class="toasts" id="toasts"></div>
<script>
const CFG = __SETTINGS__;
const COMMUNITY = "https://api.openwebui.com/api/v1/posts";
const SITE = "https://openwebui.com/posts/";
const T = {
  en: {
    title: "Plugin Store", subtitle: "Community Tools & Functions from openwebui.com",
    tabTools: "Tools", tabFunctions: "Functions", tabInstalled: "Installed",
    search: "Search", searchPh: "Search the community…", filterPh: "Filter installed plugins…",
    sortDownloads: "Most downloaded", sortTop: "Top rated", sortRecent: "Newest", sortRelevance: "Best match",
    loading: "Loading…", noResults: "No results.", netErr: "Could not reach openwebui.com",
    page: "Page {p} of {n} · {t} results", install: "Install", update: "Update", uninstall: "Uninstall",
    details: "Details", code: "Code", installed: "Installed", updateAvail: "Update available", deps: "Dependencies",
    by: "by", confirmInstall: "Install “{name}”?", confirmUpdate: "Update “{name}” to the latest version?",
    confirmUninstall: "Uninstall “{name}”?",
    riskNote: "Community plugins run Python code on your server with full access. Only install code you trust; review it first with “Code”.",
    depsNote: "Open WebUI will pip-install these packages into its own Python environment: {deps}. This can upgrade or replace packages Open WebUI itself depends on and break it. Prefer plugins without dependencies, or back up your environment first.",
    cancel: "Cancel", ok: "Continue", close: "Close", openSite: "Open on openwebui.com",
    installing: "Installing…", updating: "Updating…", removing: "Removing…",
    doneInstall: "“{name}” installed as {type} ({id}).", doneUpdate: "“{name}” updated.", doneRemove: "“{name}” uninstalled.",
    hintTool: "Enable it in a chat with the + button, or attach it to a model in Workspace → Models.",
    hintPipe: "It now appears in the model selector (reload the page).",
    hintFilter: "Attach it to a model in Workspace → Models, or make it Global in the Installed tab.",
    hintAction: "Attach it to a model in Workspace → Models, or make it Global in the Installed tab.",
    hintEvent: "It reacts to Open WebUI events while active.",
    error: "Error", name: "Name", type: "Type", source: "Source", active: "Active", global: "Global",
    actions: "Actions", settings: "Settings", local: "local", nothingInstalled: "No Tools or Functions installed yet.",
    checkUpdates: "Check for updates", checking: "Checking…", upToDate: "Everything from the store is up to date.", updatesFound: "{n} update(s) available.",
    notAdmin: "Only administrators can use the Plugin Store.", noSession: "You are not signed in to Open WebUI.",
    self: "This is the Plugin Store itself.", noCode: "This post has no installable code.",
    unsupported: "Only Tools and Functions can be installed.", alreadyInstalled: "Already installed as {id}.",
    reloadHint: "Reload Open WebUI to see new models or buttons.", reload: "Reload Open WebUI",
    sub_tool: "tool", sub_pipe: "pipe", sub_filter: "filter", sub_action: "action", sub_event: "event", sub_function: "function"
  },
  es: {
    title: "Tienda de Plugins", subtitle: "Tools y Functions de la comunidad de openwebui.com",
    tabTools: "Tools", tabFunctions: "Functions", tabInstalled: "Instalados",
    search: "Buscar", searchPh: "Buscar en la comunidad…", filterPh: "Filtrar plugins instalados…",
    sortDownloads: "Más descargados", sortTop: "Mejor valorados", sortRecent: "Más recientes", sortRelevance: "Más relevantes",
    loading: "Cargando…", noResults: "Sin resultados.", netErr: "No se pudo contactar con openwebui.com",
    page: "Página {p} de {n} · {t} resultados", install: "Instalar", update: "Actualizar", uninstall: "Desinstalar",
    details: "Detalles", code: "Código", installed: "Instalado", updateAvail: "Actualización disponible", deps: "Dependencias",
    by: "por", confirmInstall: "¿Instalar «{name}»?", confirmUpdate: "¿Actualizar «{name}» a la última versión?",
    confirmUninstall: "¿Desinstalar «{name}»?",
    riskNote: "Los plugins de la comunidad ejecutan código Python en tu servidor con acceso total. Instala solo código de confianza; revísalo antes con «Código».",
    depsNote: "Open WebUI instalará con pip estos paquetes en su propio entorno de Python: {deps}. Esto puede actualizar o sustituir paquetes de los que depende Open WebUI y romperlo. Mejor elige plugins sin dependencias, o haz antes una copia de tu entorno.",
    cancel: "Cancelar", ok: "Continuar", close: "Cerrar", openSite: "Abrir en openwebui.com",
    installing: "Instalando…", updating: "Actualizando…", removing: "Eliminando…",
    doneInstall: "«{name}» instalado como {type} ({id}).", doneUpdate: "«{name}» actualizado.", doneRemove: "«{name}» desinstalado.",
    hintTool: "Actívalo en un chat con el botón +, o asígnalo a un modelo en Espacio de trabajo → Modelos.",
    hintPipe: "Ya aparece en el selector de modelos (recarga la página).",
    hintFilter: "Asígnalo a un modelo en Espacio de trabajo → Modelos, o hazlo Global en la pestaña Instalados.",
    hintAction: "Asígnalo a un modelo en Espacio de trabajo → Modelos, o hazlo Global en la pestaña Instalados.",
    hintEvent: "Reacciona a los eventos de Open WebUI mientras esté activo.",
    error: "Error", name: "Nombre", type: "Tipo", source: "Origen", active: "Activo", global: "Global",
    actions: "Acciones", settings: "Ajustes", local: "local", nothingInstalled: "Aún no hay Tools ni Functions instaladas.",
    checkUpdates: "Buscar actualizaciones", checking: "Comprobando…", upToDate: "Todo lo instalado desde la tienda está al día.", updatesFound: "{n} actualización(es) disponible(s).",
    notAdmin: "Solo los administradores pueden usar la Tienda de Plugins.", noSession: "No has iniciado sesión en Open WebUI.",
    self: "Esta es la propia Tienda de Plugins.", noCode: "Este post no tiene código instalable.",
    unsupported: "Solo se pueden instalar Tools y Functions.", alreadyInstalled: "Ya instalado como {id}.",
    reloadHint: "Recarga Open WebUI para ver los nuevos modelos o botones.", reload: "Recargar Open WebUI",
    sub_tool: "tool", sub_pipe: "pipe", sub_filter: "filter", sub_action: "action", sub_event: "event", sub_function: "function"
  }
};
let LANG = localStorage.getItem("pluginStore.lang") || (T[CFG.lang] ? CFG.lang : "en");
const t = (k, v) => { let s = (T[LANG] && T[LANG][k]) || T.en[k] || k; if (v) for (const x in v) s = s.split("{" + x + "}").join(v[x]); return s; };
const $ = s => document.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fmt = n => { n = n || 0; return n >= 1000 ? (n / 1000).toFixed(n >= 10000 ? 0 : 1) + "k" : String(n); };
const TOKEN = localStorage.getItem("token");

// ---------------------------------------------------------------- theme
function syncTheme() {
  let dark = false;
  try { dark = parent.document.documentElement.classList.contains("dark"); }
  catch (e) { dark = matchMedia("(prefers-color-scheme: dark)").matches; }
  document.documentElement.classList.toggle("dark", dark);
}
syncTheme();
try { new MutationObserver(syncTheme).observe(parent.document.documentElement, { attributes: true, attributeFilter: ["class"] }); } catch (e) {}

// ---------------------------------------------------------------- api
async function api(path, opts = {}) {
  const r = await fetch("/api/v1" + path, {
    method: opts.method || "GET",
    headers: { "Content-Type": "application/json", Authorization: "Bearer " + TOKEN },
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  let data = null;
  try { data = await r.json(); } catch (e) {}
  if (!r.ok) throw new Error((data && (data.detail || data.message)) ? (typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail)) : "HTTP " + r.status);
  return data;
}
async function community(path, params) {
  const u = new URL(COMMUNITY + path);
  if (params) for (const k in params) if (params[k] !== "" && params[k] != null) u.searchParams.set(k, params[k]);
  const r = await fetch(u);
  if (r.status === 404) return null;
  if (!r.ok) throw new Error("HTTP " + r.status);
  return r.json();
}

// ---------------------------------------------------------------- state
const S = { tab: "tool", q: "", sort: "downloads", page: 1, total: 0, items: [], installed: [], filter: "", updates: {} };
const bySlug = () => { const m = {}; for (const p of S.installed) if (p.slug) m[p.slug] = p; return m; };

function subtypeOf(code, fallback) {
  const c = String(code || "");
  if (/^\s*class\s+Pipe\b/m.test(c)) return "pipe";
  if (/^\s*class\s+Filter\b/m.test(c)) return "filter";
  if (/^\s*class\s+Action\b/m.test(c)) return "action";
  if (/^\s*class\s+Event\b/m.test(c)) return "event";
  if (/^\s*class\s+Tools\b/m.test(c)) return "tool";
  return fallback;
}
function requirementsOf(code) {
  // Same rule as Open WebUI: a "requirements:" line in the top docstring (frontmatter)
  const m = /^\s*(?:\x22{3}|\x27{3})([\s\S]*?)(?:\x22{3}|\x27{3})/.exec(String(code || ""));
  if (!m) return "";
  const line = /^\s*requirements\s*:\s*(.+)$/mi.exec(m[1]);
  if (!line) return "";
  const pkgs = line[1].split(",").map(s => s.trim()).filter(Boolean);
  const ok = pkgs.length && pkgs.every(p => /^[A-Za-z0-9][A-Za-z0-9._\-\[\],]*\s*(?:[<>=!~]=?\s*[A-Za-z0-9.*+!_\-]+\s*,?\s*)*$/.test(p) || /^(git\+|https?:)\S+$/.test(p));
  return ok ? pkgs.join(", ") : "";
}
function stripMd(s) { return String(s || "").replace(/```[\s\S]*?```/g, " ").replace(/!\[[^\]]*\]\([^)]*\)/g, " ").replace(/\[([^\]]*)\]\([^)]*\)/g, "$1").replace(/[#*_`>|\\]+/g, " ").replace(/\s+/g, " ").trim(); }
function safeId(raw) {
  let s = String(raw || "").normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/[^a-z0-9_]/g, "_").replace(/_+/g, "_").replace(/^_|_$/g, "");
  if (!s) s = "plugin";
  if (!/^[a-z]/.test(s)) s = "p_" + s;
  return s.slice(0, 60);
}

async function loadInstalled() {
  const [tools, fns] = await Promise.all([api("/tools/").catch(() => []), api("/functions/").catch(() => [])]);
  const out = [];
  for (const x of tools || []) {
    const c = (x.meta || {}).community || {};
    out.push({ kind: "tool", id: x.id, name: x.name, type: "tool", active: true, global: false, slug: c.slug || null, updated: c.updated_at || null, desc: (x.meta || {}).description || "" });
  }
  for (const x of fns || []) {
    const c = (x.meta || {}).community || {};
    out.push({ kind: "function", id: x.id, name: x.name, type: x.type, active: !!x.is_active, global: !!x.is_global, slug: c.slug || null, updated: c.updated_at || null, desc: (x.meta || {}).description || "" });
  }
  S.installed = out;
  $("#instCount").textContent = out.length;
}

// ---------------------------------------------------------------- ui helpers
function toast(msg, kind = "") {
  const el = document.createElement("div");
  el.className = "toast " + kind; el.textContent = msg;
  $("#toasts").appendChild(el);
  setTimeout(() => el.remove(), kind === "err" ? 12000 : 6000);
}
function dialog({ title, html, buttons, wide }) {
  return new Promise(resolve => {
    const m = document.createElement("div"); m.className = "modal";
    m.innerHTML = '<div class="dlg ' + (wide ? "" : "small") + '"><header><h1 style="font-size:15px;margin:0;flex:1">' + esc(title) + '</h1><button class="iconbtn" data-x>✕</button></header><div class="body">' + html + '</div><div class="foot"></div></div>';
    const foot = m.querySelector(".foot");
    const done = v => { m.remove(); document.removeEventListener("keydown", key, true); resolve(v); };
    for (const b of buttons) {
      const el = document.createElement("button");
      el.className = "btn " + (b.cls || ""); el.textContent = b.label;
      el.onclick = () => done(b.value); foot.appendChild(el);
    }
    m.querySelector("[data-x]").onclick = () => done(null);
    m.addEventListener("mousedown", e => { if (e.target === m) done(null); });
    const key = e => { if (e.key === "Escape") { e.stopPropagation(); done(null); } };
    document.addEventListener("keydown", key, true);
    document.body.appendChild(m);
    const p = foot.querySelector(".pri"); if (p) p.focus();
  });
}

function applyI18n() {
  document.documentElement.lang = LANG;
  document.querySelectorAll("[data-i]").forEach(e => e.textContent = t(e.dataset.i));
  $("#q").placeholder = t("searchPh"); $("#qi").placeholder = t("filterPh");
  const cur = S.sort;
  $("#sort").innerHTML = [["", "sortRelevance"], ["downloads", "sortDownloads"], ["top", "sortTop"], ["recent", "sortRecent"]]
    .map(([v, k]) => '<option value="' + v + '">' + esc(t(k)) + "</option>").join("");
  $("#sort").value = cur;
  $("#lang").value = LANG;
}

// ---------------------------------------------------------------- browse
async function browse() {
  $("#main").innerHTML = '<div class="state"><span class="spin"></span> ' + esc(t("loading")) + "</div>";
  try {
    const d = await community("/search", { query: S.q, type: S.tab, page: S.page, sort: S.sort });
    S.items = (d && d.items) || []; S.total = (d && d.total) || 0;
    renderBrowse();
  } catch (e) {
    $("#main").innerHTML = '<div class="state">❌ ' + esc(t("netErr")) + " (" + esc(e.message) + ")</div>";
  }
}

function renderBrowse() {
  const inst = bySlug();
  if (!S.items.length) { $("#main").innerHTML = '<div class="state">' + esc(t("noResults")) + "</div>"; return; }
  const grid = document.createElement("div"); grid.className = "grid";
  for (const it of S.items) {
    const data = (it.data || {})[it.type] || {};
    const meta = data.meta || {}, man = meta.manifest || {};
    const sub = subtypeOf(data.content, it.type);
    const deps = requirementsOf(data.content);
    const have = inst[it.slug];
    const hasUpd = have && have.updated && it.updatedAt && it.updatedAt > have.updated;
    const isSelf = have && have.id === CFG.functionId;
    const c = document.createElement("div"); c.className = "card";
    c.innerHTML =
      '<div class="t">' + esc(it.title) + "</div>" +
      '<div class="meta"><span>👤 ' + esc((it.user || {}).username || man.author || "?") + "</span><span>⬇ " + fmt(it.downloads) + "</span><span>👍 " + fmt(it.upvotes) + "</span>" + (man.version ? "<span>v" + esc(man.version) + "</span>" : "") + "</div>" +
      '<div class="tags"><span class="tag">' + esc(t("sub_" + sub)) + "</span>" +
        (have ? '<span class="tag in">✔ ' + esc(t("installed")) + "</span>" : "") +
        (hasUpd ? '<span class="tag up">↑ ' + esc(t("updateAvail")) + "</span>" : "") +
        (deps ? '<span class="tag up" title="' + esc(t("depsNote", { deps })) + '">📦 ' + esc(deps) + "</span>" : "") + "</div>" +
      '<div class="desc">' + esc(meta.description || stripMd(it.content).slice(0, 260)) + "</div>" +
      '<div class="acts"></div>';
    c.querySelector(".t").onclick = () => showDetails(it);
    const acts = c.querySelector(".acts");
    acts.appendChild(button(t("details"), "", () => showDetails(it)));
    if (have) {
      if (!isSelf) acts.appendChild(button(t("update"), hasUpd ? "pri" : "ok", () => doInstall(it.slug, true)));
      if (!isSelf) acts.appendChild(button(t("uninstall"), "danger", () => doUninstall(have)));
    } else if (data.content) {
      acts.appendChild(button(t("install"), "pri", () => doInstall(it.slug, false)));
    }
    grid.appendChild(c);
  }
  const pages = Math.max(1, Math.ceil(S.total / 20));
  const pager = document.createElement("div"); pager.className = "pager";
  const prev = button("◀", "", () => { S.page--; browse(); }); prev.disabled = S.page <= 1;
  const next = button("▶", "", () => { S.page++; browse(); }); next.disabled = S.page >= pages;
  const info = document.createElement("span"); info.textContent = t("page", { p: S.page, n: pages, t: S.total });
  pager.append(prev, info, next);
  $("#main").innerHTML = ""; $("#main").append(grid, pager);
}

function button(label, cls, fn) {
  const b = document.createElement("button"); b.className = "btn " + (cls || ""); b.textContent = label;
  b.onclick = async e => { e.stopPropagation(); if (b.disabled) return; await fn(b); };
  return b;
}

async function showDetails(it) {
  const data = (it.data || {})[it.type] || {};
  const deps = requirementsOf(data.content);
  const html =
    '<div class="meta" style="margin-bottom:10px"><span>👤 ' + esc((it.user || {}).username || "?") + "</span><span>⬇ " + fmt(it.downloads) + "</span><span>👍 " + fmt(it.upvotes) + '</span><span><a href="' + SITE + encodeURIComponent(it.slug) + '" target="_blank" rel="noopener">' + esc(t("openSite")) + "</a></span></div>" +
    (deps ? '<div class="warnbox" style="margin-bottom:10px">' + esc(t("depsNote", { deps })) + "</div>" : "") +
    '<div class="md" style="margin-bottom:12px">' + esc(String(it.content || "").trim() || ((data.meta || {}).description || "")) + "</div>" +
    "<pre>" + esc(data.content || t("noCode")) + "</pre>";
  const have = bySlug()[it.slug];
  const btns = [{ label: t("close"), value: null }];
  if (!have && data.content) btns.push({ label: t("install"), value: "install", cls: "pri" });
  if (have && have.id !== CFG.functionId) btns.push({ label: t("update"), value: "update", cls: "ok" });
  const v = await dialog({ title: it.title, html, buttons: btns, wide: true });
  if (v === "install") doInstall(it.slug, false);
  if (v === "update") doInstall(it.slug, true);
}

// ---------------------------------------------------------------- actions
async function doInstall(slug, update) {
  let post;
  try { post = await community("/" + encodeURIComponent(slug)); }
  catch (e) { toast(t("netErr") + ": " + e.message, "err"); return; }
  if (!post) { toast(t("noResults"), "err"); return; }
  const kind = post.type;
  if (kind !== "tool" && kind !== "function") { toast(t("unsupported"), "err"); return; }
  const data = (post.data || {})[kind] || {};
  if (!data.content) { toast(t("noCode"), "err"); return; }
  const name = data.name || post.title || slug;
  const deps = requirementsOf(data.content);

  await loadInstalled();
  const have = bySlug()[post.slug];
  if (have && !update) { toast(t("alreadyInstalled", { id: have.id })); return; }
  if (have && have.id === CFG.functionId) { toast(t("self")); return; }
  if (!have) update = false;

  const ok = await dialog({
    title: t(update ? "confirmUpdate" : "confirmInstall", { name }),
    html: '<div class="warnbox">' + esc(t("riskNote")) + "</div>" + (deps ? '<div class="warnbox" style="margin-top:8px;color:var(--err);border-color:color-mix(in srgb,var(--err) 40%,var(--bd))">📦 ' + esc(t("depsNote", { deps })) + "</div>" : ""),
    buttons: [{ label: t("cancel"), value: false }, { label: t(update ? "update" : "install"), value: true, cls: "pri" }],
  });
  if (!ok) return;

  let id;
  if (update) id = have.id;
  else {
    const taken = new Set(S.installed.map(p => p.id));
    id = safeId(data.id || post.slug);
    if (taken.has(id) || id === CFG.functionId) {
      const base = (id + "_" + String(post.slug).split("_").pop()).slice(0, 60);
      id = base; let n = 2;
      while (taken.has(id)) id = base + "_" + n++;
    }
  }
  const community_ = { slug: post.slug, post_id: post.id, author: (post.user || {}).username || null, updated_at: post.updatedAt || null, source: "openwebui.com" };
  const meta = { description: (data.meta || {}).description || post.title || "", manifest: {}, community: community_ };
  const body = { id, name, content: data.content, meta };
  if (kind === "tool" && !update && CFG.shareTools) body.access_grants = [{ principal_type: "user", principal_id: "*", permission: "read" }];

  const busy = toastBusy(t(update ? "updating" : "installing") + " " + name);
  try {
    let res;
    if (kind === "tool") res = await api(update ? "/tools/id/" + encodeURIComponent(id) + "/update" : "/tools/create", { method: "POST", body });
    else {
      res = await api(update ? "/functions/id/" + encodeURIComponent(id) + "/update" : "/functions/create", { method: "POST", body });
      if (!update && CFG.activateFunctions && res && !res.is_active) res = await api("/functions/id/" + encodeURIComponent(id) + "/toggle", { method: "POST" });
    }
    busy.remove();
    const sub = kind === "tool" ? "tool" : ((res && res.type) || subtypeOf(data.content, "function"));
    const hint = { tool: "hintTool", pipe: "hintPipe", filter: "hintFilter", action: "hintAction", event: "hintEvent" }[sub];
    toast((update ? t("doneUpdate", { name }) : t("doneInstall", { name, type: sub, id })) + (hint ? "\n" + t(hint) : ""), "ok");
  } catch (e) {
    busy.remove();
    toast(t("error") + " — " + name + ":\n" + e.message, "err");
  }
  await loadInstalled();
  render(false);
}

async function doUninstall(p) {
  if (p.id === CFG.functionId) { toast(t("self")); return; }
  const ok = await dialog({
    title: t("confirmUninstall", { name: p.name }), html: '<p class="muted"><code>' + esc(p.id) + "</code> · " + esc(p.type) + "</p>",
    buttons: [{ label: t("cancel"), value: false }, { label: t("uninstall"), value: true, cls: "pri" }],
  });
  if (!ok) return;
  const busy = toastBusy(t("removing") + " " + p.name);
  try {
    await api((p.kind === "tool" ? "/tools/id/" : "/functions/id/") + encodeURIComponent(p.id) + "/delete", { method: "DELETE" });
    busy.remove(); toast(t("doneRemove", { name: p.name }), "ok");
  } catch (e) { busy.remove(); toast(t("error") + ": " + e.message, "err"); }
  await loadInstalled();
  render(false);
}

async function toggle(p, what) {
  if (p.id === CFG.functionId) { toast(t("self")); return; }
  try {
    await api("/functions/id/" + encodeURIComponent(p.id) + (what === "global" ? "/toggle/global" : "/toggle"), { method: "POST" });
  } catch (e) { toast(t("error") + ": " + e.message, "err"); }
  await loadInstalled();
  render(false);
}

function toastBusy(msg) {
  const el = document.createElement("div"); el.className = "toast";
  el.innerHTML = '<span class="spin"></span> ' + esc(msg);
  $("#toasts").appendChild(el); return el;
}

// ---------------------------------------------------------------- installed
async function checkUpdates() {
  const b = $("#checkUpd"); b.disabled = true; b.textContent = t("checking");
  const fromStore = S.installed.filter(p => p.slug);
  let n = 0;
  await Promise.all(fromStore.map(async p => {
    try { const post = await community("/" + encodeURIComponent(p.slug)); if (post && p.updated && post.updatedAt > p.updated) { S.updates[p.id] = true; n++; } else delete S.updates[p.id]; } catch (e) {}
  }));
  b.disabled = false; b.textContent = t("checkUpdates");
  toast(n ? t("updatesFound", { n }) : t("upToDate"), n ? "" : "ok");
  renderInstalled();
}

function renderInstalled() {
  const f = S.filter.toLowerCase();
  const rows = S.installed.filter(p => !f || (p.name + " " + p.id + " " + p.type + " " + (p.slug || "")).toLowerCase().includes(f))
    .sort((a, b) => (a.kind + a.type + a.name).localeCompare(b.kind + b.type + b.name));
  if (!rows.length) { $("#main").innerHTML = '<div class="state">' + esc(t(S.installed.length ? "noResults" : "nothingInstalled")) + "</div>"; return; }
  const tbl = document.createElement("table");
  tbl.innerHTML = "<thead><tr><th>" + esc(t("name")) + "</th><th>" + esc(t("type")) + "</th><th>" + esc(t("source")) + "</th><th>" + esc(t("active")) + "</th><th>" + esc(t("global")) + "</th><th>" + esc(t("actions")) + "</th></tr></thead><tbody></tbody>";
  const tb = tbl.querySelector("tbody");
  for (const p of rows) {
    const tr = document.createElement("tr");
    const isSelf = p.id === CFG.functionId;
    const src = p.slug ? '<a href="' + SITE + encodeURIComponent(p.slug) + '" target="_blank" rel="noopener">openwebui.com</a>' : '<span class="muted">' + esc(t("local")) + "</span>";
    tr.innerHTML = "<td><div>" + esc(p.name) + (S.updates[p.id] ? ' <span class="tag up">↑ ' + esc(t("updateAvail")) + "</span>" : "") + (isSelf ? ' <span class="tag">' + esc(t("self")) + "</span>" : "") + "</div><code>" + esc(p.id) + "</code></td>" +
      "<td>" + esc(t("sub_" + p.type)) + "</td><td>" + src + "</td><td></td><td></td><td></td>";
    const tds = tr.querySelectorAll("td");
    if (p.kind === "function") {
      const sw = document.createElement("span"); sw.className = "switch" + (p.active ? " on" : "") + (isSelf ? " dis" : "");
      if (!isSelf) sw.onclick = () => toggle(p, "active");
      tds[3].appendChild(sw);
      if (p.type === "filter" || p.type === "action") {
        const g = document.createElement("span"); g.className = "switch" + (p.global ? " on" : "");
        g.onclick = () => toggle(p, "global"); tds[4].appendChild(g);
      } else tds[4].innerHTML = '<span class="muted">—</span>';
    } else { tds[3].innerHTML = '<span class="muted">—</span>'; tds[4].innerHTML = '<span class="muted">—</span>'; }
    const acts = document.createElement("div"); acts.className = "acts"; acts.style.paddingTop = "0";
    const settingsUrl = p.kind === "tool" ? "/workspace/tools/edit?id=" + encodeURIComponent(p.id) : "/admin/functions/edit?id=" + encodeURIComponent(p.id);
    acts.appendChild(button(t("settings"), "", () => { try { parent.location.href = settingsUrl; } catch (e) { window.open(settingsUrl, "_blank"); } }));
    if (p.slug && !isSelf) acts.appendChild(button(t("update"), S.updates[p.id] ? "pri" : "ok", () => doInstall(p.slug, true)));
    if (!isSelf) acts.appendChild(button(t("uninstall"), "danger", () => doUninstall(p)));
    tds[5].appendChild(acts);
    tb.appendChild(tr);
  }
  const wrap = document.createElement("div");
  const hint = document.createElement("p"); hint.className = "muted"; hint.style.fontSize = "12px";
  hint.textContent = t("reloadHint") + " ";
  const rl = document.createElement("a"); rl.href = "#"; rl.textContent = t("reload");
  rl.onclick = e => { e.preventDefault(); try { parent.location.reload(); } catch (x) { location.reload(); } };
  hint.appendChild(rl);
  wrap.append(tbl, hint);
  $("#main").innerHTML = ""; $("#main").appendChild(wrap);
}

// ---------------------------------------------------------------- routing
function render(refetch = true) {
  document.querySelectorAll(".tab").forEach(b => b.classList.toggle("on", b.dataset.tab === S.tab));
  $("#browseBar").style.display = S.tab === "installed" ? "none" : "";
  $("#instBar").style.display = S.tab === "installed" ? "" : "none";
  if (S.tab === "installed") renderInstalled();
  else if (refetch) browse();
  else renderBrowse();
}

document.querySelectorAll(".tab").forEach(b => b.onclick = () => { S.tab = b.dataset.tab; S.page = 1; render(true); });
$("#go").onclick = () => { S.q = $("#q").value.trim(); S.page = 1; if (S.q && S.sort === "downloads") { S.sort = ""; $("#sort").value = ""; } render(true); };
$("#q").addEventListener("keydown", e => { if (e.key === "Enter") $("#go").click(); });
$("#sort").onchange = () => { S.sort = $("#sort").value; S.page = 1; render(true); };
$("#qi").addEventListener("input", () => { S.filter = $("#qi").value; renderInstalled(); });
$("#checkUpd").onclick = checkUpdates;
$("#lang").onchange = () => { LANG = $("#lang").value; localStorage.setItem("pluginStore.lang", LANG); applyI18n(); render(false); };
$("#close").onclick = () => { if (parent !== window) parent.postMessage({ type: "plugin-store:close" }, location.origin); else history.back(); };
document.addEventListener("keydown", e => { if (e.key === "Escape" && !document.querySelector(".modal") && parent !== window) parent.postMessage({ type: "plugin-store:close" }, location.origin); });

(async function init() {
  applyI18n();
  if (!TOKEN) { $("#main").innerHTML = '<div class="state">' + esc(t("noSession")) + "</div>"; return; }
  try {
    const me = await api("/auths/");
    if (!me || me.role !== "admin") { $("#main").innerHTML = '<div class="state">' + esc(t("notAdmin")) + "</div>"; return; }
  } catch (e) { $("#main").innerHTML = '<div class="state">' + esc(t("noSession")) + "</div>"; return; }
  await loadInstalled();
  render(true);
  $("#q").focus();
})();
</script>
</body></html>
"""
