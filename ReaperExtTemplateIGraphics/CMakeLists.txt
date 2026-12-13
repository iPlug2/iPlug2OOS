cmake_minimum_required(VERSION 3.25)
project(ReaperExtTemplateIGraphics VERSION 1.0.0)

# REAPER Extensions are macOS and Windows only (no iOS, no Emscripten)
if(IOS OR CMAKE_SYSTEM_NAME STREQUAL "Emscripten")
  message(STATUS "ReaperExtTemplateIGraphics is not supported on ${CMAKE_SYSTEM_NAME}. Skipping.")
  return()
endif()

if(NOT DEFINED IPLUG2_DIR)
  set(IPLUG2_DIR "${CMAKE_CURRENT_SOURCE_DIR}/../modules/iPlug2" CACHE PATH "iPlug2 root directory")
endif()

# Include iPlug2 CMake configuration
include(${IPLUG2_DIR}/iPlug2.cmake)
find_package(iPlug2 REQUIRED)

# REAPER extensions are not plugins, so they do not go through iplug_add_plugin()
include(${IPLUG2_CMAKE_DIR}/ReaperExt.cmake)

# Standard plugin setup
set(PROJECT_DIR ${CMAKE_CURRENT_SOURCE_DIR})
set(PLUG_RESOURCES_DIR ${PROJECT_DIR}/resources)

# The font is compiled in (roboto.cpp) rather than loaded from disk, because an
# extension is a bare .dll/.dylib with no bundle to keep resources in.
set(SOURCE_FILES
  ReaperExtTemplateIGraphics.cpp
  ReaperExtTemplateIGraphics.h
  resources/resource.h
  resources/roboto.cpp
  resources/roboto.hpp
)

# Add Windows resources
if(WIN32)
  list(APPEND SOURCE_FILES ${PLUG_RESOURCES_DIR}/main.rc)
endif()

# Build as a shared library (MODULE for dynamic loading)
add_library(${PROJECT_NAME} MODULE ${SOURCE_FILES})

# Base configuration, with the IGraphics UI
iplug_add_target(${PROJECT_NAME} PUBLIC
  INCLUDE ${PROJECT_DIR} ${PROJECT_DIR}/resources
  LINK ${IGRAPHICS_LIB}
)

# Names the binary reaper_<project>, restricts exported symbols, and deploys to
# REAPER's UserPlugins directory when IPLUG_DEPLOY_PLUGINS is set.
iplug_configure_reaperext(${PROJECT_NAME} ${PROJECT_NAME})
