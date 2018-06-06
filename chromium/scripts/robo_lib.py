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

class RoboConfig:
  def __init__(self):
    """ Ensure that our config has basic fields fill in, and passes some sanity
    checks too.

    Important: We might be doing --setup, so these sanity checks should only be
    for things that we don't plat for fix as part of that.
    """
    self._cfg = {}
    self.ensureHostInfo()
    self.ensureChromeSrc()
    self.ensurePathContainsLLVM()
    log("Using chrome src: %s" % self.chrome_src())
    self.ensureFFmpegHome()
    log("Using ffmpeg home: %s" % self.ffmpeg_home())
    self.ensureASANConfig()

  def chrome_src(self):
    """ Return /path/to/chromium/src
    """
    return self._cfg["chrome_src"]

  def host_os(self):
    """ Return host type, e.g. "linux"
    """
    return self._cfg["host_os"]

  def host_arch(self):
    """ Return host architecture, e.g. "x64"
    """
    return self._cfg["host_arch"]

  def ffmpeg_home(self):
    """ Return /path/to/third_party/ffmpeg
    """
    return self._cfg["ffmpeg_home"]

  def relative_asan_dir(self):
    return self._cfg["relative_asan_dir"]

  def absolute_asan_dir(self):
    return self._cfg["absolute_asan_dir"]

  def to_chrome_src(self):
    os.chdir(self.chrome_src())

  def to_ffmpeg_home(self):
    os.chdir(self.ffmpeg_home())

  def ensureHostInfo(self):
    """ Ensure that the host architecture and platform are set.

    Args:
      cfg: configuration dict into which we'll set the arch / plat.
    """
    # TODO(liberato): autodetect
    self._cfg['host_os'] = 'linux'
    self._cfg['host_arch'] = 'x64'

  def ensureChromeSrc(self):
    """ Find the /absolute/path/to/my_chrome_dir/src

    Args:
      cfg: configuration dict into which we'll write "chrome_src".
    """
    wd = os.getcwd()
    # Walk up the tree until we find src/AUTHORS
    while wd != "/":
      if os.path.isfile(os.path.join(wd, "src", "AUTHORS")):
        self._cfg["chrome_src"] = os.path.join(wd, "src")
        return
      wd = os.path.dirname(wd)
    raise Exception("could not find src/AUTHORS in any parent of the wd")

  def ensureFFmpegHome(self):
    """ Ensure that |cfg| has "ffmpeg_home" set.

    Args:
      cfg: configuration dict.
    """
    self._cfg["ffmpeg_home"] = os.path.join(self.chrome_src(), "third_party",
        "ffmpeg")

  def ensureASANConfig(self):
    """ Find the asan directories.  Note that we don't create them.

    Args:
      cfg: configuration dict.
    """
    # Compute gn ASAN out dirnames.
    self.to_chrome_src();
    local_dir = os.path.join("out", "asan")
    # ASAN dir, suitable for 'ninja -C'
    self._cfg['relative_asan_dir'] = local_dir
    # ASAN dir, absolute path.
    self._cfg['absolute_asan_dir'] = os.path.join(self.chrome_src(), local_dir);

  def ensurePathContainsLLVM(self):
    """ Make sure that we have chromium's LLVM in $PATH.

    We don't want folks to accidentally use the wrong clang.
    """

    llvm_path = os.path.join(self.chrome_src(), "third_party",
            "llvm-build", "Release+Asserts", "bin")
    if llvm_path not in os.environ['PATH']:
      raise Exception("Please add %s to the beginning of $PATH" % llvm_path)

