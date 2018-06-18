#!/usr/bin/python
#
# Copyright 2018 The Chromium Authors. All rights reserved.
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.
#
# Set up everything for the roll.
#
# --setup: set up the host to do a roll.  Idempotent, but probably doesn't need
#          to be run more than once in a while.
# --test:  configure ffmpeg for the host machine, and try running media unit
#          tests and the ffmpeg regression tests.
# --build: build ffmpeg configs for all platforms, then generate gn config.
# --all:   do everything.  Right now, this is the same as "--test --build".

import getopt
import os
import sys

import robo_branch
from robo_lib import log
import robo_lib
import robo_build
import robo_setup

def main(argv):
  robo_configuration = robo_lib.RoboConfiguration()
  robo_configuration.chdir_to_ffmpeg_home();

  parsed, remaining = getopt.getopt(argv, "",
          ["setup", "test", "build", "branch", "auto-merge"])

  for opt, arg in parsed:
    if opt == "--setup":
      robo_setup.InstallPrereqs(robo_configuration)
      robo_setup.EnsureToolchains(robo_configuration)
      robo_setup.EnsureASANDirWorks(robo_configuration)
    elif opt == "--test":
      robo_build.BuildAndImportFFmpegConfigForHostIfNeeded(robo_configuration)
      robo_build.RunTests(robo_configuration)
    elif opt == "--build":
      # Unconditionally build all the configs and import them.
      robo_build.BuildAndImportAllFFmpegConfigs(robo_configuration)
    elif opt == "--branch":
      # Useful if you want to do something besides a merge.
      # --branch; cherry pick / fix / commit; --verify
      robo_branch.CreateAndCheckoutDatedSushiBranch(robo_configuration)
    elif opt == "--auto-merge":
      # Start a branch (if needed), merge (if needed), and try to verify it.
      # TODO: should we verify that the working directory is clean?
      robo_branch.CreateAndCheckoutDatedSushiBranchIfNeeded(robo_configuration)
      robo_branch.MergeUpstreamToSushiBranchIfNeeded(robo_configuration)
      # TODO: push merge commit to origin?  i'm not sure that we want to add
      # more commits on top of it, though i suppose we could always push just
      # the merge at any time by sha1.
      VerifyCurrentBranch(robo_configuration)
      robo_build.BuildAndImportAllFFmpegConfigsIfNeeded(robo_configuration)
      # TODO: handle autorename.  i think that means we need to write a commit
      # of the build configs too.  otherwise, i don't see how we handle deleted
      # ones.  However, we shouldn't do this if we're also going to create a
      # patches file.  It would be nice if it were all at once.  then again,
      # maybe we just add commits, and the user has to 'git cl upload' it before
      # doing anything else.
      #
      # They will get squashed together anyway, though the cl message will need
      # to be edited manually, i suppose.
      #
      # Then again, we could also just keep adding files, and the user can do
      # a 'git commit' whenever they like.  if the whole process completes, then
      # there will be a merge commit followed by one commit with the new gn
      # config, patches, etc.  that's pretty much what we want.  doing multiple
      # commits as we go seems safer, since the user can squash them.
      # robo_branch.AddAndCommit("GN Configuration")
      robo_branch.CheckMerge(robo_configuration)
      robo_branch.WritePatchesReadme(robo_configuration)
      # robo_branch.AddAndCommit("Chromium patches file")
      robo_build.RunTests(robo_configuration)
    else:
      raise Exception("Unknown option '%s'" % opt);

if __name__ == "__main__":
  main(sys.argv[1:])
