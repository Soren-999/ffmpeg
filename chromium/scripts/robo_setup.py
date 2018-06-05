#!/usr/bin/python
#
# Copyright 2018 The Chromium Authors. All rights reserved.
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.
#
# Set up everything for the roll.

import os
from subprocess import call
import subprocess
from robo_lib import log
from robo_lib import setupConfig

def installUbuntuPackage(cfg, package):
  """ Install |package| if we haven't done so yet.
  """
  flag = "installed_ubuntu_package_%s" % package
  if flag in cfg:
      log("Package %s is already installed" % package)
      return

  log("Installing package %s" % package)
  if call(["sudo", "apt-get", "install", package]):
    raise Exception("Could not install %s" % package)

  cfg[flag] = "true";
  # TODO: write |cfg| somewhere so we remember this for next time.

def installPrereqs(cfg):
    """ Install prereqs needed to build ffmpeg.
    """
    os.chdir(cfg["chrome_src"])

    # Check out data for ffmpeg regression tests.
    mediaDir = os.path.join("media", "test", "data", "internal")
    if not os.path.exists(mediaDir):
      log("Checking out media internal test data")
      if call(["git", "clone", "https://chrome-internal.googlesource.com/chrome/data/media", mediaDir]):
        raise Exception("Could not check out chrome media internal test data %s" % mediaDir)

    host_os = cfg["host_os"]
    if host_os == "linux":
      installUbuntuPackage(cfg, "yasm")
      installUbuntuPackage(cfg, "gcc-aarch64-linux-gnu")
    else:
      raise Exception("I don't know how to install deps for host os %s" % host_os)

def ensureASANDirWorks(cfg):
    """ Create the asan out dir and config for ninja builds.
    """

    dirname = cfg['absolute_asan_dir']
    if os.path.exists(dirname):
      return

    # Dir doesn't exist, so make it and generate the gn files.  Note that we
    # have no idea what state the ffmpeg config is, but that's okay.  gn will
    # re-build it when we run ninja later (after importing the ffmpeg config)
    # if it's changed.

    log("Creating asan build dir %s" % dirname)
    os.mkdir(dirname)

    # TODO(liberato): ffmpeg_branding Chrome vs ChromeOS.  also add arch
    # flags, etc.  Step 28.iii, and elsewhere.
    opts = ('is_debug=false', 'is_clang=true', 'proprietary_codecs=true',
            'media_use_libvpx=true', 'media_use_ffmpeg=true',
            'ffmpeg_branding="Chrome"',
            'use_goma=true', 'is_asan=true', 'dcheck_always_on=true',
            'enable_mse_mpeg2ts_stream_parser=true',
            'enable_hevc_demuxing=true')
    print opts
    with open(os.path.join(dirname, 'args.gn'), 'w') as f:
      for opt in opts:
        print opt
        f.write("%s\n" % opt)

    # Ask gn to generate build files.
    log("Running gn on %s" % dirname)
    if call(["gn", "gen", local_dir]):
      raise Exception("Unable to gn gen %s" % local_host)
