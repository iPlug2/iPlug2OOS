# iPlug2Templates

[![Build Wasm](https://github.com/iPlug2/iPlug2Templates/actions/workflows/build-wasm.yml/badge.svg)](https://github.com/iPlug2/iPlug2Templates/actions/workflows/build-wasm.yml)

Templates for starting [iPlug2](https://github.com/iPlug2/iPlug2) projects. The framework is a git submodule at `modules/iPlug2`, kept separate from your project ("out of source"), so its version is pinned in version control, the projects build in CI/CD in the cloud, and the framework itself never has to be modified. The repo is set up for "containerized development" using [VSCode](https://code.visualstudio.com/docs/devcontainers/containers) and [github codespaces](https://github.com/features/codespaces). It can be the basis for a "monorepo" to hold multiple plugin projects.

## Templates

| Template | What it is |
| --- | --- |
| `TemplateProject` | Audio plug-in (VST3, CLAP, AU, AAX, standalone app, Web) with an IGraphics UI |
| `TemplateProjectWebView` | Audio plug-in with a WebView UI (HTML/CSS/JS) |

Create a project by duplicating one:

```bash
./duplicate.py TemplateProject MyPlugin MyCompany
```

Run `./duplicate.py` with no arguments to be prompted instead. Pass a folder as a fourth argument to create the project outside this repo, and `--rewrite-root` to point this repo's `CMakeLists.txt`, `bump_version.py`, `.vscode/` and `.github/` at the new project when the repo is becoming your plug-in's repo. That works for the plug-in templates; the REAPER extension templates have no release scripts for the repo's workflows to run.

All projects build with CMake only, using the presets in `CMakePresets.json` (see the `build-cmake` skill); there are no checked-in Xcode or Visual Studio projects. To work in an IDE, generate one with the Xcode or Visual Studio generator, or open the repo in VS Code with CMake Tools.

https://github.com/iPlug2/iPlug2/wiki/Out-of-source-builds

The iPlug2 submodule lives at `modules/iPlug2`. If you cloned the repo before it moved there from `iPlug2/`, run this after pulling:

```bash
git submodule sync && git submodule update --init
```

`git submodule sync` copies the new path and URL from `.gitmodules` into your local git config, and `git submodule update --init` then checks the submodule out at `modules/iPlug2`. You can then delete the old top-level `iPlug2/` folder.

`.claude/skills` is a symlink to `.agents/skills`. On Windows, enable symlinks (Developer Mode, then `git config core.symlinks true`) before cloning, or Claude Code won't find the project skills.

## Containerized development

Containerized development is documented [here](https://docs.google.com/document/d/e/2PACX-1vT6lYZ3vtYKWAty2g6DL994IO0_pfyGctDdKfPxF6MZwOgFWENfLuVtBW9J0-KzLsfPSKKN055UnAmj/pub)

## CMake

The projects build on macOS, iOS, Windows, Linux and the web, using the presets in `CMakePresets.json` (`cmake --list-presets`). The root `CMakeLists.txt` decides which project the presets build.

### Local WebMCP previews

With the Emscripten SDK active, build a separate preview for browser agents. Substitute the current root plugin name if you have changed it.

```sh
cmake --preset web -B build/webmcp -DIPLUG2_WASM_WEBMCP=ON
cmake --build build/webmcp --target TemplateProject-wasm-dist
python3 build/webmcp/out/TemplateProject/serve.py --port 8080
```

Open [the local preview](http://127.0.0.1:8080/) and discover the plugin's `get_status` tool. Start audio to enable parameter and state operations. See [iterate-wasm](.agents/skills/iterate-wasm/SKILL.md) for standalone WebView builds, incremental rebuilds and the browser fallback. Keep the option off for public distributions.

To run the browser checks, serve the unmodified IGraphics and WebView templates with WebMCP enabled and a separate default IGraphics build with it disabled. Install the tested Playwright version and run the checks with the three URLs in that order.

```sh
npm install --prefix Tests --no-save --package-lock=false playwright@1.62.1
npx --prefix Tests playwright install chromium
node Tests/webmcp.cjs http://127.0.0.1:8080/ http://127.0.0.1:8081/ http://127.0.0.1:8082/
```

The test enables `--enable-blink-features=WebMCP` and needs a browser with `document.modelContext.getTools` and `executeTool`. Set `PLAYWRIGHT_CHANNEL=msedge` or `chrome` to use an installed browser.

### Linux

Linux builds (standalone app, VST3 and CLAP) are CMake-only. The REAPER extension templates don't build on Linux. On Ubuntu/Debian:

```bash
sudo apt-get install -y \
  build-essential cmake ninja-build pkg-config \
  libfreetype-dev libfontconfig-dev \
  libx11-dev libx11-xcb-dev libxcb1-dev libxi-dev libxext-dev libxrender-dev \
  libxrandr-dev libxfixes-dev libxcursor-dev \
  libgl-dev libgtk-3-dev \
  libasound2-dev libjack-jackd2-dev libpulse-dev libwebkit2gtk-4.1-dev

(cd modules/iPlug2/Dependencies/IPlug && ./download-iplug-sdks.sh)

cmake --preset linux-ninja
cmake --build --preset linux-ninja
```

Binaries are written to `build/linux-ninja/out/`; the VST3 and CLAP are symlinked into `~/.vst3` and `~/.clap` (disable with `-DIPLUG_DEPLOY_PLUGINS=OFF`). CMake 3.25 or later is required.

Each plug-in template's `scripts/makedist-linux.sh` builds a release and packages it as a `.tar.gz` in its `build-linux/out/`; the Release Native workflow runs the one for the project the repo releases (`TemplateProject` until `duplicate.py --rewrite-root` repoints it) and attaches the archive to the GitHub release.
