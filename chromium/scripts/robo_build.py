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

def ConfigureAndBuildFFmpeg(cfg, platform, arch):
  """Run FFmpeg's configure script, and build ffmpeg.

  Args:
    cfg: RoboConfig
    platform: platform name (e.g., "linux")
    arch: (optional) arch name (e.g., "ia32").  If omitted, then we build all
          of them for |platform|.
  """
  log("Generating FFmpeg config and building for %s %s" % (platform, arch))

  log("Starting FFmpeg build for %s %s" % (platform, arch))
  cfg.chdir_to_ffmpeg_home();
  cmd = ["./chromium/scripts/build_ffmpeg.py", platform]
  if arch != "":
    cmd.append(arch)
  if call(cmd):
      raise Exception("FFmpeg build failed for %s %s" % (platform, arch))

def ImportFFmpegConfigsIntoChromium(cfg):
  """Import all FFmpeg configs that have been built so far and build gn files.

  Args:
    cfg: RoboConfig
  """
  cfg.chdir_to_ffmpeg_home();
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

def BuildAndImportAllFFmpegConfigs(cfg):
  """Build ffmpeg for all platforms that we can, and build the gn files.

  Args:
    cfg: RoboConfig
  """
  if cfg.host_os() == "linux":
    ConfigureAndBuildFFmpeg(cfg, "linux", "")
    ConfigureAndBuildFFmpeg(cfg, "android", "")
    ConfigureAndBuildFFmpeg(cfg, "win", "")
    ConfigureAndBuildFFmpeg(cfg, "mac", "")
  else:
    raise Exception("I don't know how to build ffmpeg for host type %s" %
            cfg.host_os())

  # Now that we've built everything, import them and build the gn config.
  ImportFFmpegConfigsIntoChromium(cfg)

# Build and import just the single ffmpeg version our host uses for testing.
def BuildAndImportFFmpegConfigForHost(cfg):
  """Build and import FFmpeg for our host only.

  Build FFmpeg for our host, and create gn files for it.  This will probably
  produce autorename warnings which don't matter.

  This is useful for building local tests for the new ffmpeg.

  Args:
    cfg: RoboConfig
  """
  # TODO: optimize this out if we've done it already -- it's only needed if the
  # ffmpeg build config changes.  If you just change ffmpeg source files, then
  # just re-build chrome and it'll rebuild the library.
  ConfigureAndBuildFFmpeg(cfg, cfg.host_os(), cfg.host_arch())

  # Note that this will import anything that you've built, but that's okay.
  ImportFFmpegConfigsIntoChromium(cfg)

def BuildChromeTargetASAN(cfg, target, platform, arch):
  """Build a Chromium asan target.

  Args:
    cfg: RoboConfig
    target: chrome target to build (e.g., "media_unittests")
    platform: platform to build it for, which should probably be the host's.
    arch: arch to build it for (e.g., "x64").
  """
  cfg.chdir_to_chrome_src()
  if call(["ninja", "-j5000", "-C", cfg.relative_asan_dir(), target]):
      raise Exception("Failed to build %s" % target)

def BuildAndRunChromeTargetASAN(cfg, target, platform, arch):
  """Build and run a Chromium asan target.

  Args:
    cfg: RoboConfig
    target: chrome target to build (e.g., "media_unittests")
    platform: platform to build it for, which should probably be the host's.
    arch: arch to build it for (e.g., "x64").
  """
  log("Building and running %s" % target)
  BuildChromeTargetASAN(cfg, target, platform, arch)
  # TODO: we should be smarter about running things on android, for example.
  log("Running %s" % target)
  cfg.chdir_to_chrome_src()
  if call([os.path.join(cfg.absolute_asan_dir(), target)]):
    raise Exception("%s didn't complete successfully" % target)
  log("%s ran successfully" % target)

def RunTests(cfg):
  """Build all tests and run them locally.

  This assumes that the FFmpeg config and gn files are up to date for the host.
  If not, then please run BuildAndImportFFmpegConfigForHost first.

  Args:
    cfg: RoboConfig
  """
  host_os = cfg.host_os()
  host_arch = cfg.host_arch()
  BuildAndRunChromeTargetASAN(cfg, "media_unittests", host_os, host_arch)
  BuildAndRunChromeTargetASAN(cfg, "ffmpeg_regression_tests", host_os, host_arch)
  # chrome works, if you want to do some manual testing.
  #  BuildAndRunChromeTargetASAN(cfg, "chrome", host_os, host_arch)

