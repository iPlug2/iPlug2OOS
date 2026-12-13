#! /bin/bash

# Builds a universal (arm64 + x86_64) Release with CMake and the Xcode generator, then strips,
# optionally code-signs and notarizes, and packages it as a .pkg installer in a .dmg, or a zip.
#
# usage: makedist-mac.sh [full/demo] [installer/zip] [pretty]
#
# requires: cmake (3.25+), Xcode, python3; pandoc and typst for the installer docs and manual
# optional: xcpretty https://github.com/xcpretty/xcpretty (pass 'pretty' to enable)

BASEDIR=$(dirname $0)

# Check for 'pretty' argument anywhere in args
USE_XCPRETTY=0
for arg in "$@"; do
  if [ "$arg" == "pretty" ]; then
    USE_XCPRETTY=1
  fi
done

cd $BASEDIR/..

if [ -d build-mac ]; then
  sudo rm -f -R build-mac
fi

#---------------------------------------------------------------------------------------------------------
#variables

IPLUG2_ROOT=../modules/iPlug2
SCRIPTS=$IPLUG2_ROOT/Scripts

# CODESIGN disabled by default. 
CODESIGN=0

# macOS codesigning/notarization
NOTARIZE_BUNDLE_ID=com.AcmeInc.PluginTemplateIGraphics
NOTARIZE_BUNDLE_ID_DEMO=com.AcmeInc.PluginTemplateIGraphics.DEMO
APP_SPECIFIC_ID=TODO
APP_SPECIFIC_PWD=TODO

# AAX/PACE wraptool codesigning
ILOK_ID=TODO
ILOK_PWD=TODO
WRAP_GUID=TODO

DEMO=0
if [ "$1" == "demo" ]; then
  DEMO=1
fi

BUILD_INSTALLER=1
if [ "$2" == "zip" ]; then
  BUILD_INSTALLER=0
fi

VERSION=`echo | grep PLUG_VERSION_HEX config.h`
VERSION=${VERSION//\#define PLUG_VERSION_HEX }
VERSION=${VERSION//\'}
MAJOR_VERSION=$(($VERSION & 0xFFFF0000))
MAJOR_VERSION=$(($MAJOR_VERSION >> 16))
MINOR_VERSION=$(($VERSION & 0x0000FF00))
MINOR_VERSION=$(($MINOR_VERSION >> 8))
BUG_FIX=$(($VERSION & 0x000000FF))

FULL_VERSION=$MAJOR_VERSION"."$MINOR_VERSION"."$BUG_FIX

PLUGIN_NAME=`echo | grep BUNDLE_NAME config.h`
PLUGIN_NAME=${PLUGIN_NAME//\#define BUNDLE_NAME }
PLUGIN_NAME=${PLUGIN_NAME//\"}

ARCHIVE_NAME=$PLUGIN_NAME-v$FULL_VERSION-mac

if [ $DEMO == 1 ]; then
  ARCHIVE_NAME=$ARCHIVE_NAME-demo
fi

# TODO: use get_archive_name script
# if [ $DEMO == 1 ]; then
#   ARCHIVE_NAME=`python3 ${SCRIPTS}/get_archive_name.py ${PLUGIN_NAME} mac demo`
# else
#   ARCHIVE_NAME=`python3 ${SCRIPTS}/get_archive_name.py ${PLUGIN_NAME} mac full`
# fi

# CMake build tree and where the Xcode generator puts the Release products
CMAKE_BUILD_DIR=build-mac/cmake
PRODUCTS=$CMAKE_BUILD_DIR/out/Release

VST2=$PRODUCTS/$PLUGIN_NAME.vst
VST3=$PRODUCTS/$PLUGIN_NAME.vst3
CLAP=$PRODUCTS/$PLUGIN_NAME.clap
AU=$PRODUCTS/$PLUGIN_NAME.component
APP=$PRODUCTS/$PLUGIN_NAME.app
AAX=$PRODUCTS/$PLUGIN_NAME.aaxplugin
AAX_FINAL="/Library/Application Support/Avid/Audio/Plug-Ins/$PLUGIN_NAME.aaxplugin"

PKG="build-mac/installer/$PLUGIN_NAME Installer.pkg"
PKG_US="build-mac/installer/$PLUGIN_NAME Installer.unsigned.pkg"

# The name on your "Developer ID Application/Installer" certificates, e.g. "Acme Inc (ABCDE12345)"
CERT_ID=TODO
DEV_ID_APP_STR="Developer ID Application: ${CERT_ID}"
DEV_ID_INST_STR="Developer ID Installer: ${CERT_ID}"

echo $VST2
echo $VST3
echo $AU
echo $APP
echo $AAX

if [ $DEMO == 1 ]; then
 echo "making $PLUGIN_NAME version $FULL_VERSION DEMO mac distribution..."
#   cp "resources/img/AboutBox_Demo.png" "resources/img/AboutBox.png"
else
 echo "making $PLUGIN_NAME version $FULL_VERSION mac distribution..."
#   cp "resources/img/AboutBox_Registered.png" "resources/img/AboutBox.png"
fi

#---------------------------------------------------------------------------------------------------------
# build with CMake. Change the targets to build other formats; the Xcode generator puts the
# products in $PRODUCTS. Debug info is generated so that dSYMs can be archived below.

TARGETS="$PLUGIN_NAME-app $PLUGIN_NAME-vst3 $PLUGIN_NAME-clap $PLUGIN_NAME-au"

if [ $DEMO == 1 ]; then
  DEMO_DEF=ON
else
  DEMO_DEF=OFF
fi

cmake -S . -B $CMAKE_BUILD_DIR -G Xcode \
  -DCMAKE_OSX_ARCHITECTURES="arm64;x86_64" \
  -DCMAKE_XCODE_ATTRIBUTE_DEBUG_INFORMATION_FORMAT=dwarf-with-dsym \
  -DCMAKE_XCODE_ATTRIBUTE_GCC_GENERATE_DEBUGGING_SYMBOLS=YES \
  -DIPLUG_DEPLOY_PLUGINS=OFF \
  -DDEMO_VERSION=$DEMO_DEF
if [ "$?" -ne "0" ]; then
  echo "ERROR: configure failed, aborting"
  exit 1
fi

if [ "$USE_XCPRETTY" -eq "1" ]; then
  cmake --build $CMAKE_BUILD_DIR --config Release --target $TARGETS | tee build-mac.log | xcpretty
  BUILD_STATUS=${PIPESTATUS[0]}
  if [ "$BUILD_STATUS" -ne "0" ]; then
    echo "ERROR: build failed, aborting"
    echo ""
    cat build-mac.log
    exit 1
  fi
  rm build-mac.log
else
  cmake --build $CMAKE_BUILD_DIR --config Release --target $TARGETS
  if [ "$?" -ne "0" ]; then
    echo "ERROR: build failed, aborting"
    exit 1
  fi
fi

#---------------------------------------------------------------------------------------------------------
# dSYMs, before the binaries are stripped. Xcode normally writes them next to the products; make
# any that are missing with dsymutil.

mkdir -p build-mac/dSYMs

for BUNDLE in "$APP" "$AU" "$VST2" "$VST3" "$CLAP" "$AAX"; do
  if [ -d "$BUNDLE" ]; then
    BUNDLE_NAME=$(basename "$BUNDLE")
    if [ -d "$BUNDLE.dSYM" ]; then
      cp -R "$BUNDLE.dSYM" build-mac/dSYMs/
    else
      dsymutil "$BUNDLE/Contents/MacOS/$PLUGIN_NAME" -o "build-mac/dSYMs/$BUNDLE_NAME.dSYM"
    fi
  fi
done

#---------------------------------------------------------------------------------------------------------
# set bundle icons - http://www.hamsoftengineering.com/codeSharing/SetFileIcon/SetFileIcon.html

echo "setting icons"
echo ""

if [ -d $AU ]; then
  ./$SCRIPTS/SetFileIcon -image resources/$PLUGIN_NAME.icns -file $AU
fi

if [ -d $VST2 ]; then
  ./$SCRIPTS/SetFileIcon -image resources/$PLUGIN_NAME.icns -file $VST2
fi

if [ -d $VST3 ]; then
  ./$SCRIPTS/SetFileIcon -image resources/$PLUGIN_NAME.icns -file $VST3
fi

if [ -d $CLAP ]; then
  ./$SCRIPTS/SetFileIcon -image resources/$PLUGIN_NAME.icns -file $CLAP
fi

if [ -d "${AAX}" ]; then
  ./$SCRIPTS/SetFileIcon -image resources/$PLUGIN_NAME.icns -file "${AAX}"
fi

#---------------------------------------------------------------------------------------------------------
#strip symbols from binaries

echo "stripping binaries"
echo ""

if [ -d $APP ]; then
  strip -x $APP/Contents/MacOS/$PLUGIN_NAME
fi

if [ -d $AU ]; then
  strip -x $AU/Contents/MacOS/$PLUGIN_NAME
fi

if [ -d $VST2 ]; then
  strip -x $VST2/Contents/MacOS/$PLUGIN_NAME
fi

if [ -d $VST3 ]; then
  strip -x $VST3/Contents/MacOS/$PLUGIN_NAME
fi

if [ -d "${AAX}" ]; then
  strip -x "${AAX}/Contents/MacOS/$PLUGIN_NAME"
fi

if [ -d $CLAP ]; then
  strip -x $CLAP/Contents/MacOS/$PLUGIN_NAME
fi

if [ $CODESIGN == 1 ]; then
  #---------------------------------------------------------------------------------------------------------
  # code sign AAX binary with wraptool

  # echo "copying AAX ${PLUGIN_NAME} from 3PDev to main AAX folder"
  # sudo cp -p -R "${AAX}" "${AAX_FINAL}"
  # mkdir "${AAX_FINAL}/Contents/Factory Presets/"
  
  # echo "code sign AAX binary"
  # /Applications/PACEAntiPiracy/Eden/Fusion/Current/bin/wraptool sign --verbose --account $ILOK_ID --password $ILOK_PWD --wcguid $WRAP_GUID --signid "${DEV_ID_APP_STR}" --in "${AAX_FINAL}" --out "${AAX_FINAL}"

  #---------------------------------------------------------------------------------------------------------

  #---------------------------------------------------------------------------------------------------------
  echo "code-sign binaries"
  echo ""

  codesign --force -s "${DEV_ID_APP_STR}" -v $APP --deep --strict --options=runtime #hardened runtime for app
  xattr -cr $AU 
  codesign --force -s "${DEV_ID_APP_STR}" -v $AU --deep --strict
  # xattr -cr $VST2 
  # codesign --force -s "${DEV_ID_APP_STR}" -v $VST2 --deep --strict
  xattr -cr $VST3 
  codesign --force -s "${DEV_ID_APP_STR}" -v $VST3 --deep --strict
  #---------------------------------------------------------------------------------------------------------
fi

if [ $BUILD_INSTALLER == 1 ]; then
  #---------------------------------------------------------------------------------------------------------
  # installer

  sudo rm -R -f build-mac/$PLUGIN_NAME-*.dmg

  echo "building installer"
  echo ""

  PRODUCTS="$PRODUCTS" ./scripts/makeinstaller-mac.sh $FULL_VERSION

  if [ $CODESIGN == 1 ]; then
    echo "code-sign installer for Gatekeeper on macOS 10.8+"
    echo ""
    mv "${PKG}" "${PKG_US}"
    productsign --sign "${DEV_ID_INST_STR}" "${PKG_US}" "${PKG}"
    rm -R -f "${PKG_US}"
  fi

  #set installer icon
  ./$SCRIPTS/SetFileIcon -image resources/$PLUGIN_NAME.icns -file "${PKG}"

  #---------------------------------------------------------------------------------------------------------
  # make dmg, can use dmgcanvas http://www.araelium.com/dmgcanvas/ to make a nice dmg, fallback to hdiutil
  echo "building dmg"
  echo ""

  if [ -d installer/$PLUGIN_NAME.dmgCanvas ]; then
    dmgcanvas installer/$PLUGIN_NAME.dmgCanvas build-mac/$ARCHIVE_NAME.dmg
  else
    cp installer/changelog.txt build-mac/installer/
    cp installer/known-issues.txt build-mac/installer/
    cp "build-mac/manual/$PLUGIN_NAME manual.pdf" build-mac/installer/
    hdiutil create build-mac/$ARCHIVE_NAME.dmg -format UDZO -srcfolder build-mac/installer/ -ov -anyowners -volname $PLUGIN_NAME
  fi

  sudo rm -R -f build-mac/installer/

  if [ $CODESIGN == 1 ]; then
    #---------------------------------------------------------------------------------------------------------
    #notarize dmg
    echo "notarizing"
    echo ""
    # you need to create an app-specific id/password https://support.apple.com/en-us/HT204397
    # arg 1 Set to the dmg path
    # arg 2 Set to a bundle ID (doesn't have to match your )
    # arg 3 Set to the app specific Apple ID username/email
    # arg 4 Set to the app specific Apple password  
    PWD=`pwd`

    if [ $DEMO == 1 ]; then
      ./$SCRIPTS/notarise.sh "${PWD}/build-mac" "${PWD}/build-mac/${ARCHIVE_NAME}.dmg" $NOTARIZE_BUNDLE_ID_DEMO $APP_SPECIFIC_ID $APP_SPECIFIC_PWD
    else
      ./$SCRIPTS/notarise.sh "${PWD}/build-mac" "${PWD}/build-mac/${ARCHIVE_NAME}.dmg" $NOTARIZE_BUNDLE_ID $APP_SPECIFIC_ID $APP_SPECIFIC_PWD
    fi

    if [ "${PIPESTATUS[0]}" -ne "0" ]; then
      echo "ERROR: notarize script failed, aborting"
      exit 1
    fi

  fi
else
  #---------------------------------------------------------------------------------------------------------
  # zip

  if [ -d build-mac/zip ]; then
    rm -R build-mac/zip
  fi

  mkdir -p build-mac/zip

  if [ -d $APP ]; then
    cp -R $APP build-mac/zip/$PLUGIN_NAME.app
  fi

  if [ -d $AU ]; then
    cp -R $AU build-mac/zip/$PLUGIN_NAME.component
  fi

  if [ -d $VST2 ]; then
    cp -R $VST2 build-mac/zip/$PLUGIN_NAME.vst
  fi

  if [ -d $VST3 ]; then
    cp -R $VST3 build-mac/zip/$PLUGIN_NAME.vst3
  fi

  if [ -d $CLAP ]; then
    cp -R $CLAP build-mac/zip/$PLUGIN_NAME.clap
  fi

  if [ -d "${AAX}" ]; then
    cp -R "${AAX}" build-mac/zip/$PLUGIN_NAME.aaxplugin
  fi

  echo "zipping binaries..."
  echo ""
  ditto -c -k build-mac/zip build-mac/$ARCHIVE_NAME.zip
  rm -R build-mac/zip
fi

#---------------------------------------------------------------------------------------------------------
# dSYMs
echo "packaging dSYMs"
echo ""
(cd build-mac/dSYMs && zip -r ../$ARCHIVE_NAME-dSYMs.zip .)

#---------------------------------------------------------------------------------------------------------
# auval
sudo rm -R -f build-mac/*-auval.zip

echo "packaging auval script"
echo ""
zip -j ./build-mac/$ARCHIVE_NAME-auval.zip ./config.h ./../modules/iPlug2/Scripts/validate_audiounit.sh

#---------------------------------------------------------------------------------------------------------

# prepare out folder for CI

echo "preparing output folder"
echo ""
mkdir -p ./build-mac/out
if [ -f ./build-mac/$ARCHIVE_NAME.dmg ]; then
  mv ./build-mac/$ARCHIVE_NAME.dmg ./build-mac/out
fi
mv ./build-mac/*.zip ./build-mac/out

#---------------------------------------------------------------------------------------------------------

#if [ $DEMO == 1 ]
#then
#  git checkout installer/PluginTemplateIGraphics.iss
#  git checkout installer/PluginTemplateIGraphics.pkgproj
#  git checkout resources/img/AboutBox.png
#fi

echo "done!"
echo ""
