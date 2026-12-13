@echo off

REM - Builds x64 and ARM64EC Release binaries with CMake and zips them (or makes an installer)
REM - requires cmake (3.25+), Visual Studio with the x64 and ARM64EC C++ tools, and python
REM - building the installer docs and manual requires pandoc and typst
REM - building installer requires innosetup 6 in "%ProgramFiles(x86)%\Inno Setup 6\iscc"
REM - AAX codesigning requires wraptool tool added to %PATH% env variable and aax.key/.crt in .\..\..\modules\iPlug2\Certificates\

REM - two arguments are demo/full and zip/installer

set DEMO_ARG="%1"
set ZIP_ARG="%2"

if [%DEMO_ARG%]==[""] goto USAGE
if [%ZIP_ARG%]==[""] goto USAGE

echo SCRIPT VARIABLES -----------------------------------------------------
echo DEMO_ARG %DEMO_ARG%
echo ZIP_ARG %ZIP_ARG%
echo END SCRIPT VARIABLES -----------------------------------------------------

if %DEMO_ARG% == "demo" (
  echo Making PluginTemplateIGraphics Windows DEMO VERSION distribution ...
  set DEMO=1
  set DEMO_DEF=ON
) else (
  echo Making PluginTemplateIGraphics Windows FULL VERSION distribution ...
  set DEMO=0
  set DEMO_DEF=OFF
)

if %ZIP_ARG% == "zip" (
  set ZIP=1
) else (
  set ZIP=0
)

cd %~dp0

echo ------------------------------------------------------------------
echo Updating version numbers ...

call python prepare_installer_docs.py win
if %ERRORLEVEL% neq 0 (
  echo ERROR: preparing installer docs failed
  exit /B 1
)
call python update_installer-win.py %DEMO%

cd ..\

echo ------------------------------------------------------------------
echo Building ...

REM - Release, with PDBs for the -pdbs.zip archive. Add -vst2/-aax to TARGETS to build them.
set TARGETS=PluginTemplateIGraphics-app PluginTemplateIGraphics-vst3 PluginTemplateIGraphics-clap
set LINK_FLAGS=/DEBUG /OPT:REF /OPT:ICF /INCREMENTAL:NO

for %%A in (x64 ARM64EC) do (
  echo Building %%A binaries...

  cmake -S . -B build-win\%%A -A %%A ^
    -DIPLUG_DEPLOY_PLUGINS=OFF ^
    -DDEMO_VERSION=%DEMO_DEF% ^
    -DCMAKE_MSVC_DEBUG_INFORMATION_FORMAT=ProgramDatabase ^
    "-DCMAKE_EXE_LINKER_FLAGS_RELEASE=%LINK_FLAGS%" ^
    "-DCMAKE_SHARED_LINKER_FLAGS_RELEASE=%LINK_FLAGS%" ^
    "-DCMAKE_MODULE_LINKER_FLAGS_RELEASE=%LINK_FLAGS%"
  if errorlevel 1 (
    echo ERROR: %%A configure failed
    exit /B 1
  )

  cmake --build build-win\%%A --config Release --parallel --target %TARGETS%
  if errorlevel 1 (
    echo ERROR: %%A build failed
    exit /B 1
  )
)

call python scripts\stage_build-win.py
if %ERRORLEVEL% neq 0 (
  echo ERROR: staging the build failed
  exit /B 1
)

REM --echo Copying AAX Presets

REM --echo ------------------------------------------------------------------
REM --echo Code sign AAX binary...
REM --info at pace central, login via iLok license manager https://www.paceap.com/pace-central.html
REM --wraptool sign --verbose --account XXXXX --wcguid XXXXX --keyfile XXXXX.p12 --keypassword XXXXX --in .\build-win\aax\bin\PluginTemplateIGraphics.aaxplugin\Contents\Win32\PluginTemplateIGraphics.aaxplugin --out .\build-win\aax\bin\PluginTemplateIGraphics.aaxplugin\Contents\Win32\PluginTemplateIGraphics.aaxplugin
REM --wraptool sign --verbose --account XXXXX --wcguid XXXXX --keyfile XXXXX.p12 --keypassword XXXXX --in .\build-win\aax\bin\PluginTemplateIGraphics.aaxplugin\Contents\x64\PluginTemplateIGraphics.aaxplugin --out .\build-win\aax\bin\PluginTemplateIGraphics.aaxplugin\Contents\x64\PluginTemplateIGraphics.aaxplugin

if %ZIP% == 0 (
  REM - Make Installer (InnoSetup)

  echo ------------------------------------------------------------------
  echo Making Installer ...

  "%ProgramFiles(x86)%\Inno Setup 6\iscc" /Q ".\installer\PluginTemplateIGraphics.iss"
  if errorlevel 1 (
    echo ERROR: installer build failed
    exit /B 1
  )

  REM - Codesign Installer for Windows 8+
  REM -"C:\Program Files (x86)\Microsoft SDKs\Windows\v7.1A\Bin\signtool.exe" sign /f "XXXXX.p12" /p XXXXX /d "PluginTemplateIGraphics Installer" ".\build-win\installer\PluginTemplateIGraphics Installer.exe"

  echo Making Zip File of Installer ...
) else (
  echo Making Zip File ...
)

call python scripts\makezip-win.py %DEMO% %ZIP%
if %ERRORLEVEL% neq 0 (
  echo ERROR: making the zip failed
  exit /B 1
)

goto SUCCESS

:USAGE
echo Usage: %0 [demo/full] [zip/installer]
exit /B 1

:SUCCESS
exit /B 0
