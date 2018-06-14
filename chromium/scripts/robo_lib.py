#!/usr/bin/python
#
# Copyright 2018 The Chromium Authors. All rights reserved.
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.
#
# Various utility fns for robosushi.

import json
import os
from subprocess import call
import subprocess

def log(msg):
  print "[ %s ]" % msg

class RoboConfiguration:
  def __init__(self):
    """Ensure that our config has basic fields fill in, and passes some sanity
    checks too.

    Important: We might be doing --setup, so these sanity checks should only be
    for things that we don't plan for fix as part of that.
    """
    # This is the prefix that our branches start with.
    self._sushi_branch_prefix = "sushi-"
    self.EnsureHostInfo()
    self.EnsureChromeSrc()
    self.EnsurePathContainsLLVM()
    log("Using chrome src: %s" % self.chrome_src())
    self.EnsureFFmpegHome()
    log("Using ffmpeg home: %s" % self.ffmpeg_home())
    self.EnsureASANConfig()
    self.ComputeBranchName()
    log("On branch: %s" % self.branch_name())
    if self.sushi_branch_name():
      log("On sushi branch: %s" % self.sushi_branch_name())
    self.LoadFlags()

  def chrome_src(self):
    """Return /path/to/chromium/src"""
    return self._chrome_src

  def host_operating_system(self):
    """Return host type, e.g. "linux" """
    return self._host_operating_system

  def host_architecture(self):
    """Return host architecture, e.g. "x64" """
    return self._host_architecture

  def ffmpeg_home(self):
    """Return /path/to/third_party/ffmpeg"""
    return self._ffmpeg_home

  def relative_asan_directory(self):
    return self._relative_asan_directory

  def absolute_asan_directory(self):
    return os.path.join(self.chrome_src(), self.relative_asan_directory())

  def chdir_to_chrome_src(self):
    os.chdir(self.chrome_src())

  def chdir_to_ffmpeg_home(self):
    os.chdir(self.ffmpeg_home())

  def branch_name(self):
    """Return the current workspace's branch name, or None.  This might be any
    branch (e.g., "master"), not just one that we've created."""
    return self._branch_name

  def sushi_branch_name(self):
    """If the workspace is currently on a branch that we created (a "sushi
    branch"), return it.  Else return None."""
    return self._sushi_branch_name

  def sushi_branch_prefix(self):
    """Return the branch name that indicates that this is a "sushi branch"."""
    return self._sushi_branch_prefix

  def EnsureHostInfo(self):
    """Ensure that the host architecture and platform are set."""
    # TODO(liberato): autodetect
    self._host_operating_system = "linux"
    self._host_architecture = "x64"

  def EnsureChromeSrc(self):
    """Find the /absolute/path/to/my_chrome_dir/src"""
    wd = os.getcwd()
    # Walk up the tree until we find src/AUTHORS
    while wd != "/":
      if os.path.isfile(os.path.join(wd, "src", "AUTHORS")):
        self._chrome_src = os.path.join(wd, "src")
        return
      wd = os.path.dirname(wd)
    raise Exception("could not find src/AUTHORS in any parent of the wd")

  def EnsureFFmpegHome(self):
    """Ensure that |self| has "ffmpeg_home" set."""
    self._ffmpeg_home = os.path.join(self.chrome_src(), "third_party", "ffmpeg")

  def EnsureASANConfig(self):
    """Find the asan directories.  Note that we don't create them."""
    # Compute gn ASAN out dirnames.
    self.chdir_to_chrome_src();
    local_directory = os.path.join("out", "asan")
    # ASAN dir, suitable for 'ninja -C'
    self._relative_asan_directory = local_directory

  def EnsurePathContainsLLVM(self):
    """Make sure that we have chromium's LLVM in $PATH.

    We don't want folks to accidentally use the wrong clang.
    """

    llvm_path = os.path.join(self.chrome_src(), "third_party",
            "llvm-build", "Release+Asserts", "bin")
    if llvm_path not in os.environ["PATH"]:
      raise Exception("Please add %s to the beginning of $PATH" % llvm_path)

  def ComputeBranchName(self):
    """Get the current branch name and set it."""
    self.chdir_to_ffmpeg_home()
    branch_name = subprocess.Popen(["git", "rev-parse", "--abbrev-ref", "HEAD"],
          stdout=subprocess.PIPE).communicate()[0].strip()
    self.SetBranchName(branch_name)

  def SetBranchName(self, name):
    """Set our branch name, which may be a sushi branch or not."""
    self._branch_name = name
    # If this is one of our branches, then record that too.
    if name and not name.startswith(self.sushi_branch_prefix()):
      name = None
    self._sushi_branch_name = name

  def flags_filename(self):
    """Return the filename of our flags file.  Probably, this should be saved
    with a filename that depends on the branch.  We could check it in, but it's
    not useful except locally."""
    return os.path.join(self.ffmpeg_home(), ".robosushi." + self.branch_name() + ".json")

  def LoadFlags(self):
    """Read our flags back."""
    self._flags = {}
    filename = self.flags_filename()
    if os.path.exists(filename):
      with open(self.flags_filename(), "r") as f:
        json.loads(f.read())

  def SaveFlags(self):
    """Write our flags out to a file."""
    with open(self.flags_filename(), "w") as f:
      f.write(json.dumps(self._flags))

  def get_flag(self, flag):
    """Return the value of |flag|, which is scoped to the current sushi branch.
    Flag values will be retained across runs of robosushi."""
    if not flag in self._flags:
      return None
    return self._flags[flag]

  def set_flag(self, flag, value):
    """Set the |flag| to |value|, and preserve it for future runs of robosushi
    on this branch."""
    self._flags[flag] = value
    self.SaveFlags()

  def set_has_built_config_for_host(self, value):
    """Record whether or not we've successfully built and imported a config for
    the host."""
    self.set_flag("has_built_config_for_host", value)
    # If we failed to build the config for the host, then we've also failed to
    # build all configs.
    if not value:
      self.set_flag("has_built_all_configs", value)

  def has_built_config_for_host():
    """Return whether we've successfully built and imported the host config."""
    return self.get_flag("has_built_config_for_host")
    
  def set_has_built_all_configs(self, value):
    """Record whether we've successfully built all configs."""
    self.set_flag("has_built_all_configs", value)
    # If we've failed to build all configs, then clear the host config just to
    # be safe.
    self.set_flag("has_built_config_for_host", value)

  def has_built_all_configs(self):
    """Return whether we've successfully built and imported all configs."""
    return self.get_flag("has_built_all_configs")

