---
name: iterate-wasm
description: Preview and iterate on iPlug2 IGraphics or WebView plugins in a browser using CMake and WebAssembly (WASM). Use for first previews, template duplication before preview, incremental UI or DSP builds, and Web Audio checks.
---

# Iterate on a plugin in the browser

## Select the plugin

Read the requested project's `CMakeLists.txt`. Resolve the name passed to `iplug_add_plugin` (often `PROJECT_NAME`), check for `WASM` and identify `UI WEBVIEW`. Use the real target name wherever the examples use `EchoLab`. If no plugin was specified, follow the active root `add_subdirectory`. REAPER extension templates have no plugin WASM preview. Use their native build workflow instead.

For an existing plugin or a simple display-label edit, skip duplication. When asked to create or rename a template for preview, follow the `new-plugin` workflow from the repo root.

- Choose `PluginTemplateIGraphics` for C++ controls or `PluginTemplateWebView` for HTML/CSS/JS. On checkouts with older names, use the corresponding `TemplateProject` or `TemplateProjectWebView` directory. Check which exists before running the command.
- Confirm the destination is unused. Substitute the requested plugin name (a C++ identifier) and manufacturer (no spaces) in `python3 duplicate.py PluginTemplateIGraphics EchoLab ExampleAudio`. The script needs `modules/iPlug2/Scripts/parse_config.py` even with an external CMake framework. Initialize the submodule if missing.
- By default the script preserves the template and leaves the repo configuration alone. A fourth positional argument selects an existing output parent outside the repo. Use `--rewrite-root` only when the user wants this repo to build and release the new plugin by default. Review changes to root CMake, versioning, editor settings and CI in that case. Check the generated `config.h` IDs.

## Build the first preview

Check CMake 3.25+, Ninja, Python 3 and Emscripten. Activate the SDK in the build shell (`source /path/to/emsdk/emsdk_env.sh` or `& 'C:\path\to\emsdk\emsdk_env.ps1'` in PowerShell). The web preset reads `EMSDK` and `EMSDK_NODE`. Use `git submodule update --init --recursive modules/iPlug2` for a missing pinned framework or pass `-DIPLUG2_DIR=<path>` at configure time for an external checkout.

Choose one build directory per source tree. Run the following from the repo root.

**Plugin selected by the root** — use the web preset and `build/web`.

```sh
cmake --preset web
cmake --build build/web --target EchoLab-wasm-dist
```

**Other template, sibling or external plugin** — configure its directory directly with a separate build tree. Replace the source path after `-S` as needed. This works without repointing the repo. The example uses a POSIX shell. In PowerShell substitute `$env:EMSDK` for `$EMSDK`.

```sh
cmake -S EchoLab -B build/web-EchoLab -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_TOOLCHAIN_FILE="$EMSDK/upstream/emscripten/cmake/Modules/Platform/Emscripten.cmake"
cmake --build build/web-EchoLab --target EchoLab-wasm-dist
```

Serve `<build-dir>/out/EchoLab/` directly. Check for `index.html`, `serve.py`, `styles/style.css`, and the plugin's bundle, UI, processor and DSP scripts in `scripts/`. WebView also stages `web/index.html`. The release script's `build-web-wasm/` is a separate copy that incremental builds won't refresh.

## Optional WebMCP preview

For local parameter automation or live layout experiments, check whether the framework supports `IPLUG2_WASM_WEBMCP`. Add `-DIPLUG2_WASM_WEBMCP=ON` to the configure command in a dedicated build directory. For example, use `cmake --preset web -B build/webmcp -DIPLUG2_WASM_WEBMCP=ON` followed by `cmake --build build/webmcp --target EchoLab-wasm-dist` for the root plugin. Keep release builds separate and leave WebMCP off for public distributions. Any script on the enabled page can drive the plugin, read or restore state and capture the editor.

- If the browser exposes plugin tools, discover their names and call the plugin's `get_status` first. Check each tool's availability. If the host supports page scripting, the development shim at `?iplugWebMCPShim=1` offers `window.__iplugWebMCPShim.list()` and `.call(fullName, input)`. Otherwise use normal browser controls.
- For IGraphics, inspect `get_ui_tree`, prefer stable control tags and try `set_control_bounds` or `set_control_style`. Use `undo` or inspect `export_layout`. Live changes disappear on reload. Apply the requested edits to the C++ layout and verify after rebuilding.
- For WebView, discover `get_webview_controls` and invoke named actions through `activate_webview_action`. For DSP tests, start audio, check `get_parameters` and use `set_parameter`. Restore temporary test state with `get_state` and `set_state` when appropriate. See the framework's `Documentation/wasm.md` for the full tool list.

## Open one live preview

Run the staged server in a persistent background session using Python 3. For the sibling example use `python3 build/web-EchoLab/out/EchoLab/serve.py --port 8080`.

Reuse an existing server only for the same distribution. If another app owns the port, choose a free one. Check that the local URL returns the expected plugin page with `Cross-Origin-Opener-Policy: same-origin` and `Cross-Origin-Embedder-Policy: require-corp`.

Use the requested browser or prefer a visible built-in browser, then a connected browser with automation. Open the host root (e.g. `http://127.0.0.1:8080/`) so the WebView editor gets its plugin bridge. Reuse the tab and server. If browser control is unavailable, verify the build and HTTP response, share the URL and provide a manual check for the change.

## Choose the smallest rebuild

After the first successful distribution build, run `cmake --build <build-dir> --target <target>` in the same build tree.

| Changes since the last successful build | Target |
| --- | --- |
| Editor C++ only, e.g. layout under `#if IPLUG_EDITOR` | `EchoLab-wasm-ui` |
| DSP only, e.g. `ProcessBlock` under `#if IPLUG_DSP` | `EchoLab-wasm-dsp-dist` |
| Only existing files listed in WebView `WEB_RESOURCES` | `EchoLab_wasm_webview_resources` |
| Shared code, both halves, parameters, configuration, other resources or uncertain scope | `EchoLab-wasm-dist` |

Both halves compile the same plugin source. The UI target writes directly to the served scripts directory. The `-wasm-ui-dist` target also depends on DSP. The WebView resource target copies changed files into `web/` without compiling C++. Reconfigure after changing source or resource lists. Use the full distribution if a partial target is unavailable or another component is stale.

## Check each change

- Capture the initial editor for visual edits. If only the host appears, check failed asset requests, isolation headers and runtime errors. Edit source files, keeping generated output disposable.
- For IGraphics, inspect `mLayoutFunc` and its resize path. Use screenshots and pointer gestures to verify canvas controls. For WebView, edit `resources/web/`, register new files in `WEB_RESOURCES` and check that editor controls still communicate with the plugin.
- Reload the same tab only after a successful build. Restore the test state, compare at the same size, exercise the changed control and check resizing. If a build fails, label the previous view as stale. If a reload looks stale, verify the served files and bypass the browser cache.
- For audio checks, inspect the initial gain, use **Start Audio** and a quiet **Tone** for effects or a note for instruments. Stop test audio afterwards. Only report audio output when actually observed.
- Leave the successful preview visible. Report the URL, changes, checks and limitations. Stop the server you started when the user is done with it.
