#!/usr/bin/python3

# Python shell script for Duplicating IPlug Projects
# Oli Larkin 2012-2019
# License: WTFPL http://sam.zoy.org/wtfpl/COPYING
# Modified from this script by Bibha Tripathi http://code.activestate.com/recipes/435904-sedawk-python-script-to-rename-subdirectories-of-a/
# Author accepts no responsibilty for wiping your hd

# NOTES:
# requires Python3
# not designed to be fool proof- think carefully about what you choose for a project name
# best to stick to standard characters in your project names - avoid spaces, numbers and dots
# windows users need to install python and set it up so you can run it from the command line
# see http://www.voidspace.org.uk/python/articles/command_line.shtml
# this involves adding the python folder e.g. C:\Python27\ to your %PATH% environment variable

# USAGE:
# duplicate.py [inputprojectname] [outputprojectname] [manufacturername] (outputpath)
# Run with no arguments to be prompted for each of them.
#
# By default only the duplicated project is touched. Pass --rewrite-root (or answer yes to
# the prompt) to also point this repo's root files - bump_version.py, CMakeLists.txt,
# .vscode/ and .github/ - at the new project.

# TODO:
# - indentation of directory structure
# - variable manufacturer name


from __future__ import generators

import argparse, fileinput, glob, string, sys, os, re, uuid, pprint, random, base64, binascii, struct
from shutil import copy, copytree, ignore_patterns, rmtree
from os.path import join

scriptpath = os.path.dirname(os.path.realpath(__file__))

sys.path.insert(0, scriptpath + '/modules/iPlug2/Scripts/')

from parse_config import parse_config, set_uniqueid

VERSION = "1.0"

# binary files that we don't want to do find and replace inside
FILTERED_FILE_EXTENSIONS = [".ico",".icns", ".pdf", ".png", ".zip", ".exe", ".wav", ".aif", ".data", ".wasm", "mkcert"]
FILTERED_FILE_NAMES = [".DS_Store", "duplicate.py"]
# additionally skipped when rewriting the repo root: these describe the templates, which still
# exist after duplicating. Rewriting them renames the templates the docs are talking about.
# The rewrite is a substring replace, so other projects whose names contain the one being
# replaced (TemplateProjectWebView contains TemplateProject) are protected from it, see
# protected_names().
ROOT_FILTERED_FILE_NAMES = FILTERED_FILE_NAMES + ["AGENTS.md", "CLAUDE.md", "README.md"]
# where iPlug2 lives, and how a template's CMakeLists.txt spells it, relative to the project dir
IPLUG2_FOLDER = os.path.join(scriptpath, "modules", "iPlug2")
CMAKE_IPLUG2_DIR = "${CMAKE_CURRENT_SOURCE_DIR}/../modules/iPlug2"
# how a template's scripts spell it: the shell scripts run from the project dir, the python
# scripts from scripts/
SCRIPTS_IPLUG2_DIR_FROM_SCRIPTS = "../../modules/iPlug2"
SCRIPTS_IPLUG2_DIR_FROM_PROJECT = "../modules/iPlug2"
# files that we don't want to duplicate
DONT_COPY = (".vs", "*.exe", "*.dmg", "*.pkg", "*.mpkg", "*.svn", "*.ncb", "*.suo", "*sdf", "ipch", "*.layout", "*.depend", ".DS_Store", "xcuserdata", "*.aps", "build", "build-*")

SUBFOLDERS_TO_SEARCH = [
"projects",
"config",
"resources",
"installer",
"scripts",
"manual",
"xcschemes",
"xcshareddata",
"xcuserdata",
"en-osx.lproj",
"project.xcworkspace",
"Images.xcassets",
"build-web-wasm",
"web"
]

def randomFourChar(chars=string.ascii_letters + string.digits):
  return ''.join(random.choice(chars) for _ in range(4))

def checkdirname(name, searchproject):
  "check if directory name matches with the given pattern"
  print("")
  if name == searchproject:
    return True
  else:
    return False

def replacestrs(filename, s, r, protected=()):
  "replace s with r, leaving alone any of the protected strings that contain s"
  files = glob.glob(filename)
  protected = [p for p in protected if s in p and p != s]

  for line in fileinput.input(files,inplace=1):
    for i, p in enumerate(protected):
      line = line.replace(p, "\0PROTECTED" + str(i) + "\0")
    line = line.replace(s, r)
    for i, p in enumerate(protected):
      line = line.replace("\0PROTECTED" + str(i) + "\0", p)
    sys.stdout.write(line)

def replacestrsChop(filename, s, r):
  files = glob.glob(filename)

  for line in fileinput.input(files,inplace=1):
    if(line.startswith(s)):
      line = r + "\n"
    sys.stdout.write(line)

def fourCharHex(fourcc):
  return ''.join('%02X' % b for b in bytearray(fourcc.encode('ascii')))

def vst3ProcessorGUID(mfrid, uniqueid):
  "hex string of the default VST3_PROCESSOR_UID, see IPlug_include_in_plug_src.h"
  return "F2AEE70D00DE4F4E" + fourCharHex(mfrid) + fourCharHex(uniqueid)

def reaperVST3ID(guid):
  "the integer REAPER stores alongside a VST3 class ID: 31-bit FNV-1a hash of the GUID in COM byte order"
  b = bytearray(binascii.unhexlify(guid))
  com = b[3::-1] + b[5:3:-1] + b[7:5:-1] + b[8:]
  h = 0x811c9dc5
  for c in com:
    h = ((h ^ c) * 0x01000193) & 0xffffffff
  return h & 0x7fffffff

def fixreaperproject(filename, projectname, guid):
  "point the VST3 FX for projectname in a REAPER project at the class ID guid"
  vstline = re.compile(br'^(\s*<VST "VST3[^"]*" ' + re.escape(projectname.encode('ascii')) + br'\.vst3 \d+ "[^"]*" )\d+\{[0-9A-Fa-f]{32}\}')
  newid = reaperVST3ID(guid)
  # the FX state starts with the same ID (little endian) and a 2 byte magic number, which is exactly 8 base64 chars
  statestart = base64.b64encode(struct.pack("<I", newid) + b"\xee\x5e")
  found = False
  fixstate = False

  with open(filename, 'rb') as f:
    lines = f.readlines()

  for i, line in enumerate(lines):
    if fixstate:
      fixstate = False
      stripped = line.lstrip()
      indent = line[:len(line) - len(stripped)]
      if len(stripped) >= 8 and base64.b64decode(stripped[:8])[4:] == b"\xee\x5e":
        lines[i] = indent + statestart + stripped[8:]
    elif vstline.match(line):
      lines[i] = vstline.sub(lambda m: m.group(1) + str(newid).encode('ascii') + b"{" + guid.encode('ascii') + b"}", line)
      found = True
      fixstate = True

  if found:
    with open(filename, 'wb') as f:
      f.writelines(lines)

  return found

def dirwalk(dir, searchproject, replaceproject, searchman, replaceman, filterednames=FILTERED_FILE_NAMES, protected=()):
  for f in os.listdir(dir):
    fullpath = os.path.join(dir, f)

    if os.path.isdir(fullpath) and not os.path.islink(fullpath):
      if checkdirname(f, searchproject + "-macOS.xcodeproj"):
        os.rename(fullpath, os.path.join(dir, replaceproject + "-macOS.xcodeproj"))
        fullpath = os.path.join(dir, replaceproject + "-macOS.xcodeproj")

        print("recursing in macOS xcode project directory: ")
        for x in dirwalk(fullpath, searchproject, replaceproject, searchman, replaceman, filterednames, protected):
          yield x
      elif checkdirname(f, searchproject + "-iOS.xcodeproj"):
        os.rename(fullpath, os.path.join(dir, replaceproject + "-iOS.xcodeproj"))
        fullpath = os.path.join(dir, replaceproject + "-iOS.xcodeproj")

        print("recursing in iOS xcode project directory: ")
        for x in dirwalk(fullpath, searchproject, replaceproject, searchman, replaceman, filterednames, protected):
          yield x
      elif checkdirname(f, searchproject + ".xcworkspace"):
        os.rename(fullpath, os.path.join(dir, replaceproject + ".xcworkspace"))
        fullpath = os.path.join(dir, replaceproject + ".xcworkspace")

        print("recursing in main xcode workspace directory: ")
        for x in dirwalk(fullpath, searchproject, replaceproject, searchman, replaceman, filterednames, protected):
          yield x
      elif checkdirname(f, searchproject + "-iOS.appiconset"):
        os.rename(fullpath, os.path.join(dir, replaceproject + "-iOS.appiconset"))
        fullpath = os.path.join(dir, replaceproject + "-iOS.appiconset")

        print("recursing in -iOS.appiconset directory: ")
      elif checkdirname(f, searchproject + "-macOS.appiconset"):
        os.rename(fullpath, os.path.join(dir, replaceproject + "-macOS.appiconset"))
        fullpath = os.path.join(dir, replaceproject + "-macOS.appiconset")

        print("recursing in -macOS.appiconset directory: ")
        for x in dirwalk(fullpath, searchproject, replaceproject, searchman, replaceman, filterednames, protected):
          yield x
      elif (f in SUBFOLDERS_TO_SEARCH):
        print('recursing in ' + f + ' directory: ')
        for x in dirwalk(fullpath, searchproject, replaceproject, searchman, replaceman, filterednames, protected):
          yield x

    if os.path.isfile(fullpath):
      filename = os.path.basename(fullpath)
      newfilename = filename.replace(searchproject, replaceproject)
      base, extension = os.path.splitext(filename)

      if (not(extension in FILTERED_FILE_EXTENSIONS) and not(filename in filterednames)):

        print("Replacing project name strings in file " + filename)
        replacestrs(fullpath, searchproject, replaceproject, protected)

        print("Replacing captitalized project name strings in file " + filename)
        replacestrs(fullpath, searchproject.upper(), replaceproject.upper(), [p.upper() for p in protected])

        print("Replacing manufacturer name strings in file " + filename)
        replacestrs(fullpath, searchman, replaceman)

      else:
        print("NOT replacing name strings in file " + filename)

      if filename != newfilename:
        print("Renaming file " + filename + " to " + newfilename)
        os.rename(fullpath, os.path.join(dir, newfilename))

      yield f, fullpath
    else:
      yield f, fullpath

def find_projects():
  """Directories next to this script that look like an iPlug2 project. Any of them can be
  duplicated, not just the templates, so projects you have already made show up too."""
  projects = []

  for f in sorted(os.listdir(scriptpath)):
    if os.path.isdir(os.path.join(scriptpath, f)) and os.path.isfile(os.path.join(scriptpath, f, "config.h")):
      projects.append(f)

  return projects

def default_project(projects):
  "a template makes a better default than whatever project happens to sort first"
  for p in projects:
    if p.startswith("TemplateProject"):
      return p

  return projects[0] if projects else ""

def prompt(question, default=""):
  suffix = " [" + default + "]: " if default else ": "

  try:
    answer = input(question + suffix).strip()
  except EOFError:
    answer = ""

  return answer if answer else default

def prompt_yes_no(question, default=False):
  answer = prompt(question + (" [y/N]" if not default else " [Y/n]"))

  if not answer:
    return default

  return answer[0].lower() == "y"

def root_project():
  """The project this repo's own files (bump_version.py, CMakeLists.txt, .github/, .vscode/) build
  and release: TemplateProject until --rewrite-root repoints them. bump_version.py names it."""
  try:
    with open(os.path.join(scriptpath, "bump_version.py"), encoding="utf-8") as f:
      match = re.search(r'^PROJECT_ROOT = "([^"]+)"', f.read(), re.M)
      if match:
        return match.group(1)
  except OSError:
    pass

  return "TemplateProject"

def can_release(projectpath):
  "whether a project has the scripts/makedist-* scripts that the root's workflows and bump_version.py run"
  return os.path.isfile(os.path.join(projectpath, "scripts", "makedist-mac.sh"))

def protected_names(project):
  "other projects in this repo whose names contain project, e.g. TemplateProjectWebView for TemplateProject"
  return [p for p in find_projects() if p != project and project in p]

def fix_scripts_iplug2_dir(outputpath, iplug2folder):
  """Point the duplicated scripts/ at iPlug2. Like CMakeLists.txt, they assume the project sits
  in this repo, so an out-of-source duplicate needs rewriting."""
  scriptsdir = os.path.join(outputpath, "scripts")

  if not os.path.isdir(scriptsdir):
    return

  fromscripts = os.path.relpath(iplug2folder, scriptsdir).replace(os.sep, "/")
  fromproject = os.path.relpath(iplug2folder, outputpath).replace(os.sep, "/")
  # ../modules/iPlug2 is the tail of ../../modules/iPlug2, so match it only on its own
  fromprojectpattern = re.compile(r'(?<!\.\./)' + re.escape(SCRIPTS_IPLUG2_DIR_FROM_PROJECT))

  for f in sorted(os.listdir(scriptsdir)):
    fullpath = os.path.join(scriptsdir, f)

    if not os.path.isfile(fullpath) or os.path.splitext(f)[1] in FILTERED_FILE_EXTENSIONS:
      continue

    with open(fullpath, encoding="utf-8", newline="") as fh:
      text = fh.read()

    newtext = text.replace(SCRIPTS_IPLUG2_DIR_FROM_SCRIPTS, fromscripts)
    newtext = fromprojectpattern.sub(lambda m: fromproject, newtext)

    if newtext != text:
      print("Pointing scripts/" + f + " at iPlug2")
      with open(fullpath, "w", encoding="utf-8", newline="") as fh:
        fh.write(newtext)

def set_plist_uniqueid(outputpath, olduniqueid, uniqueid):
  """The CMake build copies resources/*.plist as they are, so the AU subtype and bundle
  signature in them must be changed along with PLUG_UNIQUE_ID or auval rejects the AU."""
  resources = os.path.join(outputpath, "resources")

  if not os.path.isdir(resources):
    return

  for f in sorted(os.listdir(resources)):
    if f.endswith(".plist"):
      print("Setting unique ID in " + f + " to " + uniqueid)
      replacestrs(os.path.join(resources, f), "<string>" + olduniqueid + "</string>", "<string>" + uniqueid + "</string>")

def fix_cmake_iplug2_dir(outputpath, iplug2folder):
  """Point the duplicated CMakeLists.txt at iPlug2. Its default is ../modules/iPlug2, which is
  only true for a project sitting in this repo, so an out-of-source duplicate needs rewriting."""
  cmakelists = os.path.join(outputpath, "CMakeLists.txt")

  if not os.path.isfile(cmakelists):
    return

  newdir = os.path.relpath(iplug2folder, outputpath).replace(os.sep, "/")

  print("Pointing CMakeLists.txt at iPlug2 via " + newdir)
  replacestrs(cmakelists, CMAKE_IPLUG2_DIR, "${CMAKE_CURRENT_SOURCE_DIR}/" + newdir)

def main():
  global VERSION
  print("\nIPlug Project Duplicator v" + VERSION + " by Oli Larkin ------------------------------\n")

  projects = find_projects()

  parser = argparse.ArgumentParser(description="Duplicate an iPlug2 project. Omit any argument to be prompted for it.")
  parser.add_argument("inputprojectname", nargs="?", help="project to copy, one of: " + ", ".join(projects))
  parser.add_argument("outputprojectname", nargs="?", help="name of the new project")
  parser.add_argument("manufacturername", nargs="?", help="your company name, replaces AcmeInc")
  parser.add_argument("outputprojectpath", nargs="?", help="where to put it (default: this repo)")

  rootgroup = parser.add_mutually_exclusive_group()
  rootgroup.add_argument("--rewrite-root", dest="rewriteroot", action="store_true", default=None,
                         help="also point this repo's bump_version.py, CMakeLists.txt, .vscode/ and .github/ at the new project")
  rootgroup.add_argument("--no-rewrite-root", dest="rewriteroot", action="store_false",
                         help="leave this repo's own files alone (default when not a terminal)")

  args = parser.parse_args()

  interactive = sys.stdin.isatty()

  inputprojectname = args.inputprojectname
  outputprojectname = args.outputprojectname
  manufacturer = args.manufacturername

  if not inputprojectname:
    if not interactive:
      parser.error("inputprojectname is required when not running interactively")

    print("Projects you can duplicate: " + ", ".join(projects) + "\n")
    inputprojectname = prompt("Project to duplicate", default_project(projects))

  if not outputprojectname:
    if not interactive:
      parser.error("outputprojectname is required when not running interactively")

    outputprojectname = prompt("Name of the new project")

  if not manufacturer:
    if not interactive:
      parser.error("manufacturername is required when not running interactively")

    manufacturer = prompt("Manufacturer name", "AcmeInc")

  # remove a trailing slash if it exists
  if inputprojectname[-1:] == "/":
    inputprojectname = inputprojectname[0:-1]

  if outputprojectname[-1:] == "/":
    outputprojectname = outputprojectname[0:-1]

  if not outputprojectname:
    print("error: output project name is empty")
    sys.exit(1)

  if ' ' in inputprojectname:
    print("error: input project name has spaces")
    sys.exit(1)

  if ' ' in outputprojectname:
    print("error: output project name has spaces")
    sys.exit(1)

  if ' ' in manufacturer:
    print("error: manufacturer name has spaces")
    sys.exit(1)

  #check that the folders are OK
  if not os.path.isdir(os.path.join(scriptpath, inputprojectname)):
    print("error: input project " +  inputprojectname + " doesn't exist, check spelling/case?")
    sys.exit(1)

  outofsource = args.outputprojectpath is not None

  if outofsource:
    outputbasepath = os.path.abspath(args.outputprojectpath)
  else:
    outputbasepath = scriptpath

  if not (os.path.isdir(outputbasepath)):
    print("error: Output path does not exist")
    sys.exit(1)

  outputpath = os.path.join(outputbasepath, outputprojectname)

  if os.path.isdir(outputpath):
    print("error: output project allready exists")
    sys.exit(1)
  # rmtree(output)

  # Rewriting this repo's own files is destructive and usually unwanted, so it is opt-in.
  rewriteroot = args.rewriteroot
  rootproject = root_project()

  # The root's workflows and bump_version.py run the project's scripts/makedist-* and version
  # scripts, which the REAPER extension templates don't have.
  if rewriteroot is not False and not can_release(os.path.join(scriptpath, inputprojectname)):
    if rewriteroot:
      print("\nwarning: " + inputprojectname + " has no scripts/makedist-* scripts, which this repo's")
      print("workflows and bump_version.py run, so they can't be pointed at " + outputprojectname + ".")
      print("Leaving them pointing at " + rootproject + ".")
    rewriteroot = False

  if rewriteroot is None:
    if interactive:
      print("\nThe repo's own bump_version.py, CMakeLists.txt, .vscode/ and .github/ build and release")
      print(rootproject + ". They can be repointed at " + outputprojectname + ", which is what you want if")
      print("this repo is becoming your plugin's repo, and not what you want if you are just")
      print("adding another project alongside the templates.")
      rewriteroot = prompt_yes_no("Repoint them at " + outputprojectname + "?", False)
    else:
      rewriteroot = False

  print("copying " + inputprojectname + " folder to " + outputpath)
  copytree(os.path.join(scriptpath, inputprojectname), outputpath, ignore=ignore_patterns(*DONT_COPY))

  #replace manufacturer name strings
  for dir in dirwalk(outputpath, inputprojectname, outputprojectname, "AcmeInc", manufacturer):
    pass

  if outofsource:
    fix_cmake_iplug2_dir(outputpath, IPLUG2_FOLDER)
    fix_scripts_iplug2_dir(outputpath, IPLUG2_FOLDER)

  if rewriteroot:
    # leave references to the other templates alone, e.g. TemplateProjectWebView's CI jobs
    protected = protected_names(rootproject)

    #replace project name in root, but not in the docs describing the templates
    for dir in dirwalk(scriptpath, rootproject, outputprojectname, "AcmeInc", manufacturer, ROOT_FILTERED_FILE_NAMES, protected):
      pass

    #replace project name in github
    if os.path.isdir(scriptpath + "/.github/workflows"):
      for dir in dirwalk(scriptpath + "/.github/workflows", rootproject, outputprojectname, "AcmeInc", manufacturer, FILTERED_FILE_NAMES, protected):
        pass

    #replace project name in vscode
    if os.path.isdir(scriptpath + "/.vscode"):
      for dir in dirwalk(scriptpath + "/.vscode", rootproject, outputprojectname, "AcmeInc", manufacturer, FILTERED_FILE_NAMES, protected):
        pass
  else:
    print("\nleaving this repo's root files alone (pass --rewrite-root to change that)")

  # print("\ncopying gitignore template into project folder\n")

  # copy('gitignore_template', outputpath + "/.gitignore")

  try:
    config = parse_config(outputpath)

    # a REAPER extension has no plugin id to randomise
    if config["PLUG_UNIQUE_ID"]:
      olduniqueid = config["PLUG_UNIQUE_ID"]
      uniqueid = randomFourChar()

      # set_uniqueid() re-parses config.h into the same dict, leaving the old ID in it
      set_uniqueid(outputpath, uniqueid)
      config["PLUG_UNIQUE_ID"] = uniqueid
      set_plist_uniqueid(outputpath, olduniqueid, uniqueid)

    # the VST3 class ID is derived from PLUG_MFR_ID and PLUG_UNIQUE_ID, so the REAPER project must be updated to match
    if len(config["PLUG_MFR_ID"]) == 4:
      guid = vst3ProcessorGUID(config["PLUG_MFR_ID"], config["PLUG_UNIQUE_ID"])
      for f in os.listdir(outputpath):
        if f.lower().endswith(".rpp") and fixreaperproject(os.path.join(outputpath, f), outputprojectname, guid):
          print("Updated VST3 class ID in " + f + " to {" + guid + "}")

    pp = pprint.PrettyPrinter(indent=4)
    pp.pprint(config)

    print("\ndone - don't forget to change PLUG_MFR_ID in config.h")
  except (ValueError, KeyError) as e:
    print("\nnote: could not parse full plugin config (this is expected for REAPER extensions)")
    print("done")

if __name__ == '__main__':
  main()
