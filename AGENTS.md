# AGENTS.md

## iPlug2Templates

This repo keeps plugin projects separate from the iPlug2 framework. Structure:

- @modules/iPlug2 - Framework as git submodule
- PluginTemplateIGraphics - Base template for new plugins (IGraphics UI)
- PluginTemplateWebView - Plugin template with a WebView UI (HTML/CSS/JS), CMake only
- ReaperExtTemplateIGraphics - REAPER extension (not a plugin) with an IGraphics UI, CMake only, macOS/Windows
- ReaperExtTemplateWebView - REAPER extension (not a plugin) with a WebView UI, CMake only, macOS/Windows
- duplicate.py - Script to create new projects by duplicating a template

## Workflow

To create a new plugin, duplicate @PluginTemplateIGraphics using the `new-plugin` skill or:

```bash
./duplicate.py PluginTemplateIGraphics [PluginName] [ManufacturerName]
```

Substitute another template for `PluginTemplateIGraphics` to start from a WebView UI or a REAPER
extension. Run `./duplicate.py` with no arguments to be prompted instead.

All projects build with CMake (see the `build-cmake` skill); there are no checked-in Xcode or
Visual Studio projects.

Pass a fourth argument to create the project outside this repo; the iPlug2 path in its
`CMakeLists.txt` is rewritten to suit. By default nothing outside the new
project is modified — pass `--rewrite-root` to also repoint this repo's `bump_version.py`,
`CMakeLists.txt`, `.vscode/` and `.github/` at it, which is what you want when the repo is
becoming your plugin's repo rather than gaining another project alongside the templates.
`--rewrite-root` only applies to the plugin templates: the root's workflows and
`bump_version.py` run a project's `scripts/makedist-*`, which the REAPER extension templates
don't have.

After duplication, optionally commit:
```bash
git add [PluginName]/* .vscode/* .github/* bump_version.py
git commit -m "created [PluginName] based on PluginTemplateIGraphics"
```

## Additional Context

- iPlug2 framework: @modules/iPlug2/AGENTS.md
- Project structure: @modules/iPlug2/Documentation/structure.md
