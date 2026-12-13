# ReaperExtTemplate readme

A **REAPER extension** with an **IGraphics UI**, rather than an audio plugin. It loads into REAPER
itself, registers actions, and opens a dockable window whose UI is drawn with IGraphics controls.
For an HTML/CSS/JS UI, start from the WebView REAPER extension template in iPlug2OOS instead.

macOS and Windows only. Build with CMake:

```bash
cmake -B build -G Ninja -DCMAKE_BUILD_TYPE=Debug
cmake --build build
```

`IPLUG_DEPLOY_PLUGINS` defaults to `ON`, so the build copies
`reaper_ReaperExtTemplate.dylib`/`.dll` into REAPER's `UserPlugins` directory.
Restart REAPER and look under Extensions.
