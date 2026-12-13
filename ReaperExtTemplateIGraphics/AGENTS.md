# ReaperExtTemplateIGraphics

A **REAPER extension** with an **IGraphics UI**. This is not an audio plugin: it loads into REAPER
itself, calls the REAPER API, and puts up a dockable window drawn with IGraphics controls. For a
fuller example of what an extension can do (project state, offline processing), see
`../ReaperExtTemplateWebView`, which has the same structure with an HTML/CSS/JS UI.

> This file is duplicated by `../duplicate.py` along with the rest of the project, and the
> project-name string-rewrite pass runs over it — so `ReaperExtTemplateIGraphics.cpp` etc. resolve to the
> new project's filenames after duplication.

## How this differs from a plugin project

Coming from `../PluginTemplateIGraphics`, most of the plugin scaffolding is absent:

- **No `iplug::Plugin`.** The class derives from `ReaperExtBase`, via
  `ReaperExt_include_in_plug_hdr.h` / `ReaperExt_include_in_plug_src.h`.
- **No `ProcessBlock`, no realtime thread, no parameters, no presets.** State lives in plain C++
  members. `config.h` is correspondingly tiny.
- **macOS and Windows only**, and a single binary: `ReaperExt.cmake` defines both `IPLUG_EDITOR`
  and `IPLUG_DSP` to `1`.
- **No `iplug_add_plugin()`.** The target is a plain `add_library(... MODULE ...)` configured by
  `iplug_configure_reaperext()`, which names the binary `reaper_<project>` (REAPER only loads
  extensions with that prefix) and deploys it to REAPER's `UserPlugins` directory.
- **No resource bundle.** The extension is a bare `.dll`/`.dylib`, so the font is compiled in
  (`resources/roboto.cpp`) and loaded from memory. Do the same for any images you add, or load
  them from a path you control.

## Calling the REAPER API: IMPAPI

REAPER's API is handed to the extension as function pointers at load time. Import each function
you use by name in the constructor:

```cpp
IMPAPI(CountTracks);
```

**A function you forget to `IMPAPI` compiles fine and is a null pointer at runtime**, so a crash
on first use of a new REAPER call is almost always a missing `IMPAPI` line. A few
(`ShowConsoleMsg`, `Main_OnCommand`, `GetResourcePath`, the docking calls) are imported for you
by `ReaperExt_include_in_plug_src.h`.

## Registering actions

`RegisterAction(name, lambda, addToMenu, toggleStatePtr, contextMenuId, menuLabel)` puts a lambda
in REAPER's action list. Show/Hide UI and Toggle dock pass `GetWindowTogglePtr()` /
`GetDockTogglePtr()` so REAPER draws a checkmark next to the menu item.

## The UI

As in a plugin: `mMakeGraphicsFunc` creates the `IGraphics` instance and `mLayoutFunc` attaches
controls. The window is resizable, so `mLayoutFunc` runs again on every resize; the template
repositions the existing controls on those calls instead of attaching new ones. Controls call
straight into C++ (and the REAPER API) from their action functions.

Lambdas stored in `mLayoutFunc`, control action functions or `RegisterAction` outlive the
constructor, so capture `this` and local lambdas **by value**, never with `[&]`.

`OnIdle()` polls REAPER (here, the track count) and updates controls looked up by tag. `GetUI()`
is null while the window is closed, so check it.

## Files of interest

- `ReaperExtTemplateIGraphics.cpp` / `.h` — the extension class: `IMPAPI` imports, actions, layout, idle.
- `config.h` — names, window size and FPS. No formats, no channel I/O.
- `CMakeLists.txt` — `ReaperExt.cmake`, a `MODULE` library linking IGraphics, and
  `iplug_configure_reaperext()`.
- `resources/main.rc`, `resource.h`, `main.rc_mac_dlg` — the empty host dialog the IGraphics view
  is parented into. Windows uses `main.rc`; macOS uses the SWELL-generated `main.rc_mac_dlg`.
- `resources/roboto.cpp` / `.hpp` — Roboto Regular as a byte array.
- `ReaperExtTemplateIGraphics.RPP` — a scratch REAPER project for testing.
