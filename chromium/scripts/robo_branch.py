#!/usr/bin/python
#
# Copyright 2018 The Chromium Authors. All rights reserved.
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.
#
# Functions to facilitate a branching for merges.
#
# A "sushi branch" is a branch that we've created and manage.  We do this to
# prevent making changes to branches that we don't understand.  It's mostly as
# a sanity check that we're being used correctly.

import check_merge
from datetime import datetime
from robo_lib import log
from subprocess import call
import subprocess

def WorkingDirectoryCleanOrDie():
  """Make sure that the working directory is clean, or quit."""
  changed_files = subprocess.Popen(["git", "status", "--untracked-files=no",
          "--porcelain"],
          stdout=subprocess.PIPE).communicate()[0].strip()
  if changed_files:
    raise Exception("Working directory is not clean.")

def CreateAndCheckoutDatedSushiBranch(cfg):
  """Create a dated branch from origin/master and check it out."""
  now = datetime.now()
  branch_name=cfg.sushi_branch_prefix() + now.strftime("%Y-%m-%d-%H-%M-%S")
  log("Creating dated branch %s" % branch_name)
  WorkingDirectoryCleanOrDie()
  # Fetch the latest from origin
  if call(["git", "fetch", "origin"]):
    raise Exception("Could not fetch from origin")

  # Create the named branch
  # Note that we definitely do not want this branch to track origin/master; that
  # would eventually cause 'git cl upload' to push the merge commit, assuming
  # that the merge commit is pushed to origin/sushi-branch.  One might argue
  # that we should push the merge to origin/master, which would make this okay.
  # For now, we leave the branch untracked to make sure that the user doesn't
  # accidentally do the wrong thing.  I think that with an automatic deps roll,
  # we'll want to stage things on origin/sushi-branch.
  #
  # We don't want to push anything to origin yet, though, just to keep from
  # making a bunch of sushi branches.  We can do it later just as easily.
  if call(["git", "branch", "--no-track", branch_name, "origin/master"]):
    raise Exception("Could not create branch")

  # Check out the branch.  On failure, delete the new branch.
  if call(["git", "checkout", branch_name]):
    call(["git", "branch", "-d", branch_name])
    raise Exception("Could not checkout branch")

  cfg.SetBranchName(branch_name)

def CreateAndCheckoutDatedSushiBranchIfNeeded(cfg):
  """Create a dated branch from origin/master if we're not already on one."""
  if cfg.sushi_branch_name():
    log("Already on sushi branch %s" % cfg.sushi_branch_name())
    return

  CreateAndCheckoutDatedSushiBranch(cfg)

def MergeUpstreamToSushiBranch(cfg):
  log("Merging upstream/master to local branch")
  if not cfg.sushi_branch_name():
    raise Exception("Refusing to do a merge on a branch I didn't create")
  WorkingDirectoryCleanOrDie()
  if call(["git", "fetch", "upstream"]):
    raise Exception("Could not fetch from upstream")
  if call(["git", "merge", "upstream/master"]):
    raise Exception("Merge failed -- resolve conflicts manually.")
  log("Merge has completed successfully")

def IsMergeCommitOnThisBranch(robo_configuration):
  """Return true if there's a merge commit on this branch before it joins up
  with origin/master."""
  # Get all sha1s between us and origin/master
  sha1s = robo_configuration.run(["git", "log", "--format=%H",
          "origin/master..%s" % robo_configuration.branch_name()]).split()
  for sha1 in sha1s:
    # Does |sha1| have more than one parent commit?
    if len(robo_configuration.run(["git", "show", "--no-patch", "--format=%P",
         sha1]).split(" ")) > 1:
      return True
  return False

def MergeUpstreamToSushiBranchIfNeeded(cfg):
  """Start a merge if we've not started one before, or do nothing successfully
  if the merge is complete.  If it's half done, then get mad and exit."""
  if IsMergeCommitOnThisBranch(cfg):
    log("Merge commit already marked as complete")
    return
  # See if a merge is in progress.  "git merge HEAD" will do nothing if it
  # succeeds, but will fail if a merge is in progress.
  if call(["git", "merge", "HEAD"]):
    raise Exception("Merge is in progress -- please resolve conflicts and " +
            "complete it.")
  # There is no merge on this branch, and none is in progress.  Start a merge.
  MergeUpstreamToSushiBranch(cfg)

def CheckMerge(cfg):
  """Verify that the merge config looks good."""
  # If we haven't built all configs, then we might not be checking everything.
  # The check might look at config for each platform, etc.
  log("Checking merge for common failures")
  check_merge.main()

def WritePatchesReadme(cfg):
  """Write the chromium patches file."""
  log("TODO: write the patches file with find_patches.py")
