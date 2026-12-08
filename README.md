<p align="center">
  <img src="assets/icon.png" width="128" height="128" alt="Plugin Store icon">
</p>

<h1 align="center">Plugin Store for Open WebUI</h1>

<p align="center">
  Browse, install, update and remove community <b>Tools</b> and <b>Functions</b> from
  <a href="https://openwebui.com">openwebui.com</a>, right from the Open WebUI sidebar.<br>
  No chat, no copy-pasting code, no manual imports.
</p>

<p align="center">
  <img alt="Open WebUI" src="https://img.shields.io/badge/Open%20WebUI-%E2%89%A5%200.13-2563eb">
  <img alt="Type" src="https://img.shields.io/badge/type-Function%20(event)-0b1220">
  <img alt="License" src="https://img.shields.io/badge/license-MIT-16a34a">
</p>

<p align="center">
  <img src="docs/screenshots/store-browse.png" alt="Plugin Store: browsing community tools" width="900">
</p>

---

## Features

- **Sidebar entry.** A new **Plugins** item appears between *Workspace* and *Folders*. It works with the expanded and the collapsed sidebar.
- **Community browser.** Search every Tool and Function published on openwebui.com. Sort by most downloaded, top rated, newest or best match, with pagination.
- **Rich cards.** Each card shows the author, downloads, votes, version, type (tool, pipe, filter, action, event) and pip dependencies.
- **Read before you install.** *Details* shows the full description and the complete source code.
- **One-click install.** Tools and Functions are created through Open WebUI's own API, so they are validated and loaded exactly like a manual import. Functions are enabled automatically (optional).
- **Updates.** Plugins installed from the store remember where they came from. *Check for updates* compares them with openwebui.com, and *Update* reinstalls the latest version.
- **Installed tab.** See every Tool and Function, whether or not it came from the store. You can enable or disable them, make filters and actions **Global**, open their settings, update them or uninstall them.
- **Safety prompts.** Every install asks for confirmation, warns that plugins run Python code on your server, and flags plugins that will pip-install packages.
- **Theme and language.** Follows Open WebUI's light/dark theme. **English by default**, with Spanish available in the language selector.
- **Admins only.** The entry and the page are shown only to administrators, and only while the Function is enabled.

## Screenshots

| Sidebar | Plugin details and source |
|---|---|
| <img src="docs/screenshots/sidebar.png" width="240" alt="Plugins entry in the sidebar"> | <img src="docs/screenshots/store-details.png" width="600" alt="Details dialog with source code"> |

**Installed plugins:** enable/disable, make global, update, uninstall.

<img src="docs/screenshots/store-installed.png" width="900" alt="Installed tab">

## Installation

1. Download [`plugin_store.py`](plugin_store.py), or copy its contents.
2. In Open WebUI, go to **Admin Panel → Functions** and click **+ (New Function)**. Paste the code, or use **Import** with the file.
3. Save it, then **turn on the toggle** next to *Plugin Store*.
4. **Reload the page** (F5). A **Plugins** entry now appears in the sidebar under *Workspace*.

That's it. The Function sets itself up again every time Open WebUI starts, so the entry survives restarts.

> Requires Open WebUI **0.13 or newer** (it uses the `event` Function type).

## Usage

1. Click **Plugins** in the sidebar.
2. Choose the **Tools** or **Functions** tab, then search or sort.
3. Click **Details** to read the description and source, then **Install** and confirm.
4. Use it:
   - **Tools:** enable them in a chat with the **+** button, or attach them to a model in *Workspace → Models*.
   - **Pipes:** they appear as new models in the model selector (reload the page).
   - **Filters and Actions:** attach them to a model, or switch on **Global** in the *Installed* tab.
5. Press **Esc**, click outside, or click **✕** to close the store.

## Settings (Valves)

Open **Admin Panel → Functions → Plugin Store → ⚙️**:

| Valve | Default | Description |
|---|---|---|
| `sidebar_label` | `Plugins` | Text of the sidebar entry |
| `language` | `en` | Default page language (`en` or `es`). Users can switch it inside the page. |
| `activate_functions_on_install` | `true` | Enable Functions right after installing them |
| `share_tools_with_all_users` | `false` | Make newly installed Tools readable by every user |

## How it works

Open WebUI plugins run on the server and cannot add UI on their own, so the Plugin Store uses two supported extension points:

1. **Event Function.** Open WebUI calls the Function's `event()` handler on `system.startup.completed` and when the Function is enabled or updated. The handler writes the store page to `static/plugin-store/index.html`. It also appends a small, clearly marked block to `static/loader.js`, a script Open WebUI loads on every page and that is meant for customization.
2. **Sidebar injector.** That block checks that you are an admin and that the Function is enabled. It then clones the *Workspace* sidebar row so the new entry matches your theme exactly, and opens the store in an overlay.

The store page runs on the same origin as Open WebUI and uses your current session. It reads the public openwebui.com community API, and installs plugins through Open WebUI's regular endpoints (`/api/v1/tools/create`, `/api/v1/functions/create`, and so on). The server's normal validation and dependency handling apply.

Disabling or deleting the Function removes the files. Open WebUI also resets `loader.js` on every start, so nothing is left behind.

## Security

Community plugins are **arbitrary Python code that runs on your server** with the same permissions as Open WebUI. The store never installs anything without your confirmation. Still:

- Read the code (**Details**) before installing anything you don't know.
- Be careful with plugins that declare **dependencies (📦)**. Open WebUI pip-installs them into its own environment, which can upgrade or replace packages Open WebUI depends on and break it. Prefer plugins without dependencies, or back up your environment (or use Docker) first.
- Only administrators can use the store.

## Uninstall

Disable or delete *Plugin Store* in **Admin Panel → Functions** and reload the page. Plugins you installed with it stay installed. Remove them from the *Installed* tab first, or from *Workspace → Tools* and *Admin Panel → Functions*.

## License

[MIT](LICENSE). Not affiliated with Open WebUI. Community plugins belong to their respective authors and keep their own licenses.
