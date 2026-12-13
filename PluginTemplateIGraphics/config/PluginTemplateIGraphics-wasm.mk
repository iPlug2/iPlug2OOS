# IPLUG2_ROOT should point to the top level IPLUG2 folder from the project folder
# In the iPlug2OOS layout that is ../../modules/iPlug2 relative to PluginTemplateIGraphics/config
IPLUG2_ROOT = ../../modules/iPlug2

include ../../modules/iPlug2/common-wasm.mk

SRC += $(PROJECT_ROOT)/PluginTemplateIGraphics.cpp

# DSP module flags
WASM_DSP_CFLAGS +=

WASM_DSP_LDFLAGS += -O3 -s ASSERTIONS=0

# UI module flags
WASM_UI_CFLAGS += -DIGRAPHICS_NANOVG -DIGRAPHICS_GLES2

WASM_UI_LDFLAGS += -O3 -s ASSERTIONS=0

WASM_UI_LDFLAGS += $(NANOVG_LDFLAGS)
