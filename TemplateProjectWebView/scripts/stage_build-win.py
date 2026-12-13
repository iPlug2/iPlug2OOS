#!/usr/bin/env python3

# Collects the outputs of the x64 and ARM64EC CMake builds (build-win/x64, build-win/ARM64EC)
# into build-win/, under the names the Inno Setup script (installer/*.iss) and makezip-win.py
# expect:
#
#   build-win/<name>_x64.exe, <name>_ARM64EC.exe
#   build-win/<name>.vst3                       one bundle with both x86_64-win and arm64ec-win
#   build-win/<name>_x64.clap, <name>_ARM64EC.clap
#   build-win/pdbs/<name>-<format>_<arch>.pdb
#
# usage: stage_build-win.py

import os, shutil, stat, sys

scriptpath = os.path.dirname(os.path.realpath(__file__))
projectpath = os.path.abspath(os.path.join(scriptpath, os.pardir))

IPLUG2_ROOT = "../../modules/iPlug2"

sys.path.insert(0, os.path.join(scriptpath, IPLUG2_ROOT + '/Scripts'))

from parse_config import parse_config

# (suffix used in the staged file names, CMake build directory under build-win)
ARCHS = [("x64", "x64"), ("ARM64EC", "ARM64EC")]

def remove_tree(path):
  """shutil.rmtree, but also deleting the read-only files a .vst3 bundle has (desktop.ini, PlugIn.ico)."""
  def make_writable_and_retry(func, p, exc):
    os.chmod(p, stat.S_IWRITE)
    func(p)

  if sys.version_info >= (3, 12):
    shutil.rmtree(path, onexc=make_writable_and_retry)
  else:
    shutil.rmtree(path, onerror=make_writable_and_retry)

def copy_file(src, dst):
  print("copying " + src + " to " + dst)
  shutil.copy2(src, dst)

def main():
  name = parse_config(projectpath)['BUNDLE_NAME']
  stage = os.path.join(projectpath, "build-win")
  pdbs = os.path.join(stage, "pdbs")

  vst3 = os.path.join(stage, name + ".vst3")

  for path in [vst3, pdbs]:
    if os.path.exists(path):
      remove_tree(path)

  os.makedirs(pdbs)

  for suffix, builddir in ARCHS:
    out = os.path.join(stage, builddir, "out")

    if not os.path.isdir(out):
      print("error: " + out + " not found - build " + builddir + " first")
      sys.exit(1)

    copy_file(os.path.join(out, name + ".exe"), os.path.join(stage, name + "_" + suffix + ".exe"))
    copy_file(os.path.join(out, name + ".clap"), os.path.join(stage, name + "_" + suffix + ".clap"))

    # Merge the bundles: each build has its own Contents/<arch>-win folder, plus the same
    # Contents/Resources, desktop.ini and PlugIn.ico, which are read-only, so those are taken
    # from the first build only. PDBs are kept out of the bundle.
    src = os.path.join(out, name + ".vst3")
    ignore = shutil.ignore_patterns("*.pdb", "*.lib", "*.exp", "*.ilk")

    if not os.path.exists(vst3):
      shutil.copytree(src, vst3, ignore=ignore)
    else:
      for item in os.listdir(os.path.join(src, "Contents")):
        dst = os.path.join(vst3, "Contents", item)
        if not os.path.exists(dst):
          shutil.copytree(os.path.join(src, "Contents", item), dst, ignore=ignore)

    for root, dirs, files in os.walk(out):
      for f in files:
        if f.endswith(".pdb"):
          base = os.path.splitext(f)[0]
          copy_file(os.path.join(root, f), os.path.join(pdbs, base + "_" + suffix + ".pdb"))

  print("staged " + name + " in " + stage)

if __name__ == '__main__':
  main()
