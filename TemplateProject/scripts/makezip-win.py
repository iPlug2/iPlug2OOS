#!/usr/bin/env python3

# Zips the Windows distribution from what stage_build-win.py collected in build-win/: either the
# binaries, or the installer plus changelog, known issues and manual. Also zips the PDBs.
# Both go in build-win/out.
#
# usage: makezip-win.py demo[0/1] zip[0/1]

import zipfile, os, sys, shutil

scriptpath = os.path.dirname(os.path.realpath(__file__))
projectpath = os.path.abspath(os.path.join(scriptpath, os.pardir))

IPLUG2_ROOT = "../../modules/iPlug2"

sys.path.insert(0, os.path.join(scriptpath, IPLUG2_ROOT + '/Scripts'))

from get_archive_name import get_archive_name
from parse_config import parse_config

def add_file(zf, path, arcname=None):
  arcname = arcname or os.path.basename(path)
  print("adding " + path + " as " + arcname)
  zf.write(path, arcname, zipfile.ZIP_DEFLATED)

def add_folder(zf, folder_path, archive_base):
  """Add a folder and its contents to a zip file, preserving structure."""
  for root, dirs, files in os.walk(folder_path):
    for f in files:
      path = os.path.join(root, f)
      add_file(zf, path, os.path.join(archive_base, os.path.relpath(path, folder_path)))

def main():
  if len(sys.argv) != 3:
    print("Usage: makezip-win.py demo[0/1] zip[0/1]")
    sys.exit(1)

  demo = int(sys.argv[1])
  zip = int(sys.argv[2])

  name = parse_config(projectpath)['BUNDLE_NAME']
  build = os.path.join(projectpath, "build-win")
  out = os.path.join(build, "out")

  if os.path.exists(out):
    shutil.rmtree(out)

  os.makedirs(out)

  zipname = get_archive_name(projectpath, "win", "demo" if demo == 1 else "full")

  with zipfile.ZipFile(os.path.join(out, zipname + ".zip"), mode="w") as zf:
    if not zip:
      installer = name + (" Demo" if demo else "") + " Installer.exe"

      add_file(zf, os.path.join(build, "installer", installer))
      add_file(zf, os.path.join(projectpath, "installer", "changelog.txt"))
      add_file(zf, os.path.join(projectpath, "installer", "known-issues.txt"))
      add_file(zf, os.path.join(build, "manual", name + " manual.pdf"))
    else:
      add_folder(zf, os.path.join(build, name + ".vst3"), name + ".vst3")

      for suffix in ["x64", "ARM64EC"]:
        for ext in [".exe", ".clap"]:
          path = os.path.join(build, name + "_" + suffix + ext)
          if os.path.exists(path):
            add_file(zf, path)

  print("wrote " + zipname)

  with zipfile.ZipFile(os.path.join(out, zipname + "-pdbs.zip"), mode="w") as zf:
    pdbs = os.path.join(build, "pdbs")
    if os.path.isdir(pdbs):
      for f in sorted(os.listdir(pdbs)):
        add_file(zf, os.path.join(pdbs, f))

  print("wrote " + zipname + "-pdbs")

if __name__ == '__main__':
  main()
