#!/usr/bin/python
#
# Copyright 2018 The Chromium Authors. All rights reserved.
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.
#
# Various utility fns for robosushi.

import os
from subprocess import call
import subprocess

def log(msg):
    print "[ %s ]" % msg

# Ensure that host arch and platform are set
def ensureHostInfo(cfg):
  # TODO(liberato): autodetect
  cfg['host_os'] = 'linux'
  cfg['host_arch'] = 'x64'

# Find the /absolute/path/to/my_chrome_dir/src
def ensureChromeSrc(cfg):
    if "chrome_src" in cfg:
      return
    wd = os.getcwd()
    # Walk up the tree until we find src/AUTHORS
    while wd != "/":
      if os.path.isfile(os.path.join(wd, "src", "AUTHORS")):
        cfg["chrome_src"] = os.path.join(wd, "src")
        return
      wd = os.path.dirname(wd)
    raise Exception("could not find src/AUTHORS in any parent of the wd")

# Ensure that |cfg| has "ffmpeg_home" set.
def ensureFFmpegHome(cfg):
    if "ffmpeg_home" in cfg:
      return
    cfg["ffmpeg_home"] = os.path.join(cfg["chrome_src"], "third_party", "ffmpeg")

# Find the asan directories.  Note that we don't
def ensureASANConfig(cfg):
    # Compute gn ASAN out dirnames.
    os.chdir(cfg["chrome_src"])
    local_dir = os.path.join("out", "asan")
    # ASAN dir, suitable for 'ninja -C'
    cfg['relative_asan_dir'] = local_dir
    # ASAN dir, absolute path.
    cfg['absolute_asan_dir'] = os.path.join(cfg["chrome_src"], local_dir);

# If $PATH doesn't contain chromium's LLVM, then get mad.  We don't want folks
# to accidentally use the wrong clang.
def ensurePathContainsLLVM(cfg):
    llvm_path = os.path.join(cfg["chrome_src"], "third_party",
            "llvm-build", "Release+Asserts", "bin")
    if llvm_path not in os.environ['PATH']:
      raise Exception("Please add %s to the beginning of $PATH" % llvm_path)

# Ensure that our config has basic fields filled in, and return the cfg object.
# Also do some basic sanity checks.  Important: We might be doing --setup, so
# these sanity checks should only be for things that we don't plan to fix as
# part of --setup.
def setupConfig():
    cfg = {}
    ensureHostInfo(cfg)
    ensureChromeSrc(cfg)
    ensurePathContainsLLVM(cfg)
    log("Using chrome src: %s" % cfg["chrome_src"])
    ensureFFmpegHome(cfg)
    log("Using ffmpeg home: %s" % cfg["ffmpeg_home"])
    ensureASANConfig(cfg)
    return cfg
