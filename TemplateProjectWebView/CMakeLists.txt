cmake_minimum_required(VERSION 3.25)
project(TemplateProjectWebView VERSION 1.0.0)

if(NOT DEFINED IPLUG2_DIR)
  set(IPLUG2_DIR "${CMAKE_CURRENT_SOURCE_DIR}/../modules/iPlug2" CACHE PATH "iPlug2 root directory")
endif()

include(${IPLUG2_DIR}/iPlug2.cmake)

find_package(iPlug2 REQUIRED)

# The scripts/makedist-* scripts pass -DDEMO_VERSION=ON for a demo build. Nothing in the
# template uses DEMO_VERSION; test it in your own code to restrict the demo.
option(DEMO_VERSION "Build the demo version" OFF)
if(DEMO_VERSION)
  set(DEMO_VERSION_VALUE 1)
else()
  set(DEMO_VERSION_VALUE 0)
endif()

iplug_add_plugin(${PROJECT_NAME}
  SOURCES
    TemplateProjectWebView.cpp
    TemplateProjectWebView.h
    resources/resource.h
  WEB_RESOURCES
    resources/web/index.html
    resources/web/script.js
    resources/web/knob-control.js
    resources/web/button-control.js
  UI WEBVIEW
  FORMATS
    MINIMAL_PLUGINS APP WASM
  DEFINES
    DEMO_VERSION=${DEMO_VERSION_VALUE}
)

# Give each format's PDB its own name. The app and the CLAP share an output directory, so with
# the default name, whichever links second overwrites the other's PDB.
if(MSVC)
  foreach(_fmt app vst2 vst3 clap aax)
    if(TARGET ${PROJECT_NAME}-${_fmt})
      set_target_properties(${PROJECT_NAME}-${_fmt} PROPERTIES PDB_NAME ${PROJECT_NAME}-${_fmt})
    endif()
  endforeach()
endif()
