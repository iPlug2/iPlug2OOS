# PluginTemplateIGraphics

This archive contains the PluginTemplateIGraphics standalone application, and VST3 and CLAP plug-ins for Linux.

## Installation

Copy the plug-ins to your user plug-in folders. Each `.resources` folder must stay next to the file it belongs to.

- **VST3:** copy `PluginTemplateIGraphics.vst3` to `~/.vst3/`
- **CLAP:** copy `PluginTemplateIGraphics.clap` and `PluginTemplateIGraphics.clap.resources` to `~/.clap/`
- **Standalone:** keep `PluginTemplateIGraphics` and `PluginTemplateIGraphics.resources` together in a folder of your choice, and run `./PluginTemplateIGraphics`

## Requirements

PluginTemplateIGraphics needs X11, OpenGL 3, GTK 3 and fontconfig. The standalone application can use ALSA, JACK or PulseAudio for audio, and needs the ALSA, JACK and PulseAudio client libraries to be installed.

If you experience any problems with PluginTemplateIGraphics, please contact us at:

support@acmeinc.com
