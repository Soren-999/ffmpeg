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

# generate configs for ffmpeg.  this also builds it as a side-effect, which
# doesn't really do much.
def configureAndBuildFFmpeg(cfg, plat, arch):
  # e.g., plat==linux, arch==ia32.
  # If arch is omitted, then we build all of them.
  log("Generating FFmpeg config and building for %s %s" % (plat, arch))
#  # Make sure that ../../out/asan is up to date (Step 28.iii)
#  # TODO: why do we care about this now?
#  ensureAsanChromiumBuildDir(cfg, plat, arch)

  log("Starting FFmpeg build for %s %s" % (plat, arch))
  os.chdir(cfg["ffmpeg_home"])
  args = [plat]
  if arch != "":
    args += [arch]
  if call(["./chromium/scripts/build_ffmpeg.py"] + args):
      raise Exception("FFmpeg build failed for %s %s" % (plat, arch))

# Import all ffmpeg configs into chromium that have been built so far.
def importFFmpegConfigsIntoChromium(cfg):
  os.chdir(cfg["ffmpeg_home"])
  log("Copying FFmpeg configs")
  if call(["./chromium/scripts/copy_config.sh"]):
      raise Exception("FFmpeg copy_config.sh failed")
  log("Generating GN config for all ffmpeg versions")
  if call(["./chromium/scripts/generate_gn.py"]):
      raise Exception("FFmpeg generate_gn.sh failed")
  # TODO: this step produces warnings like:
# WARNING: libavcodec/autorename_libavcodec_pixblockdsp.c no longer collides. DELETE ME!
  # and i'm not sure what it means.  From the doc, it seems like we should take
  # no action unless all platforms agree that there is no collision anymore.

# Build and copy all FFmpeg configs for all platforms, and build the gn files.
def buildAndImportAllFFmpegConfigs(cfg):
  host_os = cfg["host_os"]
  if host_os == "linux":
    configureAndBuildFFmpeg(cfg, "linux", "")
    configureAndBuildFFmpeg(cfg, "android", "")
    configureAndBuildFFmpeg(cfg, "win", "")
    configureAndBuildFFmpeg(cfg, "mac", "")
  else:
    raise Exception("I don't know how to build ffmpeg for host type %s" % host_os)

  importFFmpegConfigsIntoChromium(cfg)

# Build (but do not import) just the single ffmpeg version for our host.
# TODO: optimize this out if we've done it already -- it's only needed if the
# ffmpeg build config changes.  If you just change ffmpeg source files, then
# just re-build chrome and it'll rebuild the library.
def buildFFmpegConfigForHost(cfg):
  configureAndBuildFFmpeg(cfg, cfg["host_os"], cfg["host_arch"])

# Build and import just the single ffmpeg version our host uses for testing.
def buildAndImportFFmpegConfigForHost(cfg):
  buildFFmpegConfigForHost(cfg)

  # Note that this will import anything that you've built, but that's okay.
  importFFmpegConfigsIntoChromium(cfg)

# Build |target| for |plat|, |arch|.
def buildChromeTargetASAN(cfg, target, plat, arch):
  # media_unittests, linux, x64
  os.chdir(cfg["chrome_src"])
  if call(['ninja', '-j5000', '-C', cfg['relative_asan_dir'], target]):
      raise Exception("Failed to build %s" % target)

# Build |target| for |plat|, |arch| and run it.
def buildAndRunChromeTargetASAN(cfg, target, plat, arch):
  log("Building and running %s" % target)
  buildChromeTargetASAN(cfg, target, plat, arch)
  # TODO: we should be smarter about running things on android, for example.
  log("Running %s" % target)
  os.chdir(cfg["chrome_src"])
  if call([os.path.join("out", "asan", target)]):
    raise Exception("%s didn't complete successfully" % target)
  log("%s ran successfully" % target)

# Build all tests and run them.  This assumes that the ffmpeg config for the
# host is up to date.  If not, please run buildAndImportFFmpegConfigForHost.
def runTests(cfg):
  host_os = cfg["host_os"]
  host_arch = cfg['host_arch']
  buildAndRunChromeTargetASAN(cfg, 'media_unittests', host_os, host_arch)
  buildAndRunChromeTargetASAN(cfg, 'ffmpeg_regression_tests', host_os, host_arch)
#  buildAndRunChromeTargetASAN(cfg, 'chrome', host_os, host_arch)

