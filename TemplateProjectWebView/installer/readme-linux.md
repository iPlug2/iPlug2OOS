# TemplateProjectWebView

This archive contains the TemplateProjectWebView standalone application, and VST3 and CLAP plug-ins for Linux.

## Installation

Copy the plug-ins to your user plug-in folders. Each `.resources` folder must stay next to the file it belongs to.

- **VST3:** copy `TemplateProjectWebView.vst3` to `~/.vst3/`
- **CLAP:** copy `TemplateProjectWebView.clap` and `TemplateProjectWebView.clap.resources` to `~/.clap/`
- **Standalone:** keep `TemplateProjectWebView` and `TemplateProjectWebView.resources` together in a folder of your choice, and run `./TemplateProjectWebView`

## Requirements

TemplateProjectWebView needs X11, OpenGL 3, GTK 3 and fontconfig. The standalone application can use ALSA, JACK or PulseAudio for audio, and needs the ALSA, JACK and PulseAudio client libraries to be installed.

If you experience any problems with TemplateProjectWebView, please contact us at:

support@acmeinc.com
