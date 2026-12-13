---
name: iterate-wasm
description: Build and preview an iPlug2 plugin in a browser using the CMake WebAssembly (WASM) target. Use for renaming TemplateProject before a first preview, interactive UI edits, resize and control checks, or Web Audio tests.
---

# Iterate on an iPlug2 plugin in a browser

## Rename the template when requested

For a first-time project rename, follow the repository's `new-plugin` workflow. Skip this step for an existing plugin, a preview alone or a display-label edit. The script keeps the original template and redirects repository files to the new copy.

1. Get the plugin name (a valid C++ identifier) and manufacturer (no spaces). Check that the destination is unused and the root CMake project still selects `TemplateProject`.
2. From the repository root, check for `modules/iPlug2/Scripts/parse_config.py`. The duplicator imports it even when CMake uses an external framework. Initialize the submodule as described below if needed.
3. Run `python3 duplicate.py TemplateProject EchoLab ExampleAudio` with the requested names. Review the generated plugin's `config.h`, including its IDs, and changes to root CMake, workflows and editor settings.
4. Reconfigure with `cmake --preset web`. For this example build `EchoLab-wasm-dist` and serve `build/web/out/EchoLab/serve.py`. If a template preview is running, switch to the new distribution and verify the new name in the editor.

## Build the preview

Work from the repository root. Follow `add_subdirectory` to the requested plugin and use its `iplug_add_plugin` target name in place of `TemplateProject` below. Check that its formats include WASM. If several plugins match, resolve which one the user means before editing.

Use the configured `IPLUG2_DIR` or initialize the pinned framework with `git submodule update --init --recursive modules/iPlug2` if missing. For an external checkout pass `-DIPLUG2_DIR=<path>` at configure time.

Check CMake 3.25+, Ninja, Python 3 and Emscripten. Activate the installed SDK in the build shell (`source /path/to/emsdk/emsdk_env.sh` or `& 'C:\path\to\emsdk\emsdk_env.ps1'` in PowerShell). The preset reads `EMSDK` and `EMSDK_NODE`. Repeat activation for fresh shells as needed.

```sh
cmake --preset web
cmake --build --preset web --target TemplateProject-wasm-dist
```

Check for `index.html`, `serve.py`, `styles/style.css` and the plugin's `-bundle.js`, `-processor.js` and `-dsp.js` under `build/web/out/TemplateProject/` (JS files in `scripts/`). The Makefile workflow stages a separate `build-web-wasm/` tree. See the CMake job in `.github/workflows/build-wasm.yml`.

## Open one live preview

Run the staged server in a persistent background session using the available Python 3 executable. It serves the distribution with the isolation headers for SharedArrayBuffer.

```sh
python3 build/web/out/TemplateProject/serve.py --port 8080
```

Reuse an existing server for the same distribution. If another app owns the port, choose a free one. Check that the local URL returns the expected plugin page with `Cross-Origin-Opener-Policy: same-origin` and `Cross-Origin-Embedder-Policy: require-corp`.

Use the browser the user requested. Otherwise prefer a visible built-in browser, then a connected browser with automation support. Reuse a matching tab or open the server URL (for example, `http://127.0.0.1:8080/`). Keep the tab and server for subsequent edits.

If browser control is unavailable, continue with the build and HTTP checks. Share the verified local URL and a short manual check for the requested change. State which visual, interaction or audio checks remain unverified.

## Choose the smallest rebuild

Start with a complete `-wasm-dist` preview. For subsequent edits, run `cmake --build --preset web --target <target>` using the plugin name in place of `TemplateProject`.

| Changes since the last successful build | Target |
| --- | --- |
| Editor C++ only, e.g. layout under `#if IPLUG_EDITOR` | `TemplateProject-wasm-ui` |
| DSP only, e.g. `ProcessBlock` under `#if IPLUG_DSP` | `TemplateProject-wasm-dsp-dist` |
| Both halves, shared code, parameter definitions, configuration, resources, or uncertain scope | `TemplateProject-wasm-dist` |

Both halves compile the same plugin source, so even a guarded edit can trigger both compiles in a full build. The UI target writes straight into the served scripts directory. Avoid `-wasm-ui-dist` for editor-only C++ changes because it also depends on the DSP distribution. The DSP distribution stages the worklet and processor without building the editor. If the other half is missing or stale, rebuild the full distribution.

## Edit, rebuild and check

- For a visual change, capture the starting view. Use screenshots and pointer gestures for IGraphics canvas controls, and accessible labels for HTML host controls. Wait for the plugin editor itself to render. If only the host appears, check failed asset requests, isolation headers and runtime errors before editing layout code.
- Edit plugin sources and resources. For this template, layout lives in `mLayoutFunc` in the plugin .cpp. Check both initial placement and the resize path. Generated files under `build/web` are disposable.
- After each change, rebuild using the table above. Reconfigure for changes to build inputs such as resource lists. Reload the same tab only after success, restore the test state and compare at the same size. If assets appear stale, check the served files and retry with browser cache bypassed or a fresh local port.
- Exercise the changed control and verify visible feedback. For example, drag TemplateProject's Gain slider, resize the editor and check its position and value. For audio tests, use the host's **Start Audio** button and a quiet **Tone** for effects or a note for instruments. TemplateProject starts at 0% gain. Stop test audio afterwards. Distinguish observed audio output from a moving slider or an enabled audio context.
- If a rebuild fails, keep the previous view open and label it as stale. After a successful reload, confirm the requested change in the editor. TemplateProject also displays a build timestamp for changes that recompile its editor source.
- Leave the latest successful preview visible for further iteration. Report the URL, change, checks and any limitations. Stop the server you started when the user is done with it.
