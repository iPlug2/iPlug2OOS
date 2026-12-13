# PluginTemplateWebView readme

An iPlug2 **audio plug-in** (VST3, CLAP, AU, AAX, standalone app and Web) with a **WebView UI**. The editor is authored in HTML/CSS/JS under `resources/web/` (entry point `index.html`) and rendered in a platform webview; the DSP lives in `PluginTemplateWebView.cpp`. For a UI drawn in C++, start from `../PluginTemplateIGraphics` instead.

## Building

Build with CMake, from this folder:

```bash
cmake -B build -G Ninja -DCMAKE_BUILD_TYPE=Debug
cmake --build build
```

or from the repo root with the presets in `CMakePresets.json` (`cmake --list-presets`), which build the project the root `CMakeLists.txt` adds. Use `-G Xcode` or a Visual Studio generator to get an IDE project. `IPLUG_DEPLOY_PLUGINS` defaults to `ON`, so the plug-ins are copied to the system plug-in folders; pass `-DIPLUG_DEPLOY_PLUGINS=OFF` to stop that. See the `build-cmake` skill for more.

Build `Debug` while developing: that is what loads the web UI from the source tree, so edits show without a rebuild, and enables the devtools inspector.

## Distribution builds

`scripts/makedist-mac.sh`, `scripts/makedist-win.bat`, `scripts/makedist-linux.sh` and `scripts/makedist-wasm.sh` build a Release with CMake and package it (installer, zip or tarball) in `build-mac/out`, `build-win/out`, `build-linux/out` and `build-web-wasm`. Pass `demo` to build with `DEMO_VERSION=1`. Run `../bump_version.py` to update the version in `config.h`, the Info.plists and the Windows installer script.

## Distribution docs

Installer text lives in `installer/*.md` and the user manual lives in `manual/PluginTemplateWebView manual.md`. The packaging scripts use Pandoc to generate installer-compatible RTF/TXT files and a PDF manual from those Markdown sources during release builds.

## Web build social media card

When the Wasm build is published to GitHub Pages (Build Wasm workflow), `scripts/make_social_card.js` adds a social media card, so that links to the site shared on Twitter/X, Facebook, Slack, Discord etc. show a screenshot of the plug-in with a title and short description.

The script loads the built plug-in in headless Chromium, screenshots its UI, writes `social-card.png` (1200x630) to the dist folder and adds the Open Graph / Twitter Card `<meta>` tags to `index.html`. Edit `config/PluginTemplateWebView-web.json` to customise it:

| Key | Meaning | Default |
| --- | --- | --- |
| `title` | Card title | `PLUG_NAME` |
| `description` | One or two sentences shown under the title | generic text |
| `author` | Line under the title on the image (`""` to hide) | `PLUG_MFR` |
| `url` | Public URL of the site, needed if you use a custom domain | `https://<owner>.github.io/<repo>/` in CI |
| `image` | Path (relative to the project folder) of a ready-made card image to use instead of the generated one | |
| `twitterSite` | `@handle` to attribute the card to | |
| `background`, `foreground` | Colours of the generated image | `#16181d`, `#ffffff` |
| `screenshotDelayMs` | How long to let the UI draw before the screenshot | `1000` |

To try it locally after `./scripts/makedist-wasm.sh off`:

```bash
npm install --no-save --no-package-lock playwright
npx playwright install chromium
node scripts/make_social_card.js --url https://example.com/PluginTemplateWebView/
```

Card images must be absolute URLs, so the site URL has to be known at build time (`--url`, `url` in the json or `$SITE_URL`). Social sites cache cards; use their card validators / post inspectors to refresh one.
