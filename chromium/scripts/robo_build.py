#!/usr/bin/python
#
# Copyright 2018 The Chromium Authors. All rights reserved.
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.
#
# Various functions to help build / test ffmpeg.

import os
from robo_lib import log
from subprocess import call
import subprocess

def configureAndBuildFFmpeg(cfg, plat, arch):
  """Run FFmpeg's configure script, and build ffmpeg.

  Args:
    cfg: configuration dict
    plat: platform name (e.g., "linux")
    arch: (optional) arch name (e.g., "ia32").  If omitted, then we build all
          of them for |plat|.
  """
  log("Generating FFmpeg config and building for %s %s" % (plat, arch))

  log("Starting FFmpeg build for %s %s" % (plat, arch))
  os.chdir(cfg["ffmpeg_home"])
  args = [plat]
  if arch != "":
    args += [arch]
  if call(["./chromium/scripts/build_ffmpeg.py"] + args):
      raise Exception("FFmpeg build failed for %s %s" % (plat, arch))

def importFFmpegConfigsIntoChromium(cfg):
  """ Import all FFmpeg configs that have been built so far and build gn files.

  Args:
    cfg: configuration dict.
  """
  os.chdir(cfg["ffmpeg_home"])
  log("Copying FFmpeg configs")
  if call(["./chromium/scripts/copy_config.sh"]):
      raise Exception("FFmpeg copy_config.sh failed")
  log("Generating GN config for all ffmpeg versions")
  if call(["./chromium/scripts/generate_gn.py"]):
      raise Exception("FFmpeg generate_gn.sh failed")
  # TODO(liberato): deal with added / removed autorename files somehow.
  # Remember that we should only do that when we're building all configs.  If
  # we're building just for our host, then we expect that some files will be
  # missing, since they might apply to other platforms.

def buildAndImportAllFFmpegConfigs(cfg):
  """ Build ffmpeg for all platforms that we can, and build the gn files.

  Args:
    cfg: configuration dict
  """
  host_os = cfg["host_os"]
  if host_os == "linux":
    configureAndBuildFFmpeg(cfg, "linux", "")
    configureAndBuildFFmpeg(cfg, "android", "")
    configureAndBuildFFmpeg(cfg, "win", "")
    configureAndBuildFFmpeg(cfg, "mac", "")
  else:
    raise Exception("I don't know how to build ffmpeg for host type %s" % host_os)

  # Now that we've built everything, import them and build the gn config.
  importFFmpegConfigsIntoChromium(cfg)

# Build and import just the single ffmpeg version our host uses for testing.
def buildAndImportFFmpegConfigForHost(cfg):
  """ Build and import FFmpeg for our host only.

  Build FFmpeg for our host, and create gn files for it.  This will probably
  produce autorename warnings which don't matter.

  This is useful for building local tests for the new ffmpeg.

  Args:
    cfg: configuration dict.
  """
  # TODO: optimize this out if we've done it already -- it's only needed if the
  # ffmpeg build config changes.  If you just change ffmpeg source files, then
  # just re-build chrome and it'll rebuild the library.
  configureAndBuildFFmpeg(cfg, cfg["host_os"], cfg["host_arch"])

  # Note that this will import anything that you've built, but that's okay.
  importFFmpegConfigsIntoChromium(cfg)

def buildChromeTargetASAN(cfg, target, plat, arch):
  """  Build a Chromium asan target.

  Args:
    cfg: configuration dict.
    target: chrome target to build (e.g., "media_unittests")
    plat: platform to build it for, which should probably be the host plat.
    arch: arch to build it for (e.g., "x64").
  """
  os.chdir(cfg["chrome_src"])
  if call(['ninja', '-j5000', '-C', cfg['relative_asan_dir'], target]):
      raise Exception("Failed to build %s" % target)

def buildAndRunChromeTargetASAN(cfg, target, plat, arch):
  """ Build and run a Chromium asan target.

  Args:
    cfg: configuration dict.
    target: chrome target to build (e.g., "media_unittests")
    plat: platform to build it for, which should probably be the host plat.
    arch: arch to build it for (e.g., "x64").
  """
  log("Building and running %s" % target)
  buildChromeTargetASAN(cfg, target, plat, arch)
  # TODO: we should be smarter about running things on android, for example.
  log("Running %s" % target)
  os.chdir(cfg["chrome_src"])
  if call([os.path.join("out", "asan", target)]):
    raise Exception("%s didn't complete successfully" % target)
  log("%s ran successfully" % target)

def runTests(cfg):
  """ Build all tests and run them locally.

  This assumes that the FFmpeg config and gn files are up to date for the host.
  If not, then please run buildAndImportFFmpegConfigForHost first.

  Args:
    cfg: configuration dict.
  """
  host_os = cfg["host_os"]
  host_arch = cfg['host_arch']
  buildAndRunChromeTargetASAN(cfg, 'media_unittests', host_os, host_arch)
  buildAndRunChromeTargetASAN(cfg, 'ffmpeg_regression_tests', host_os, host_arch)
  # chrome works, if you want to do some manual testing.
  #  buildAndRunChromeTargetASAN(cfg, 'chrome', host_os, host_arch)

