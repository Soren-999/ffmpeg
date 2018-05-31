#!/usr/bin/env python
#
# Copyright 2018 The Chromium Authors. All rights reserved.
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.
#
# Verify HEAD against origin/master to see if anything bad has been added to
# HEAD that we would not want to roll.  For example, if HEAD introduces any
# UNCHECKED_BITSTREAM_READERs, then we definitely want to fix that before
# including HEAD in Chromium.
#
# Usage: check_merge.py [new_branch]
# where |new_branch| is the branch that we'd like to compare to origin/master.

import os
import re
import sys
import subprocess

# The current good ffmpeg + config that we're diffing against.
EXISTING_COMMIT = "origin/master"

# What we're considering merging, and would like to check.  Normally, this is
# HEAD, but you might want to verify some previous merge.
if len(sys.argv) > 1:
  NEW_COMMIT = sys.argv[1]
else:
  NEW_COMMIT = "HEAD"

# If any of these regexes match, it indicates failure.  Generally, we want to
# catch any change in how these are defined.  These are checked against things
# that are added to |NEW_COMMIT|.
#
# Remember that we're going to check ffmpeg files and Chromium files (e.g.,
# the build configs for each platform, ffmpeg_generated.gni, etc.).
# TODO(liberato): consider making these a dictionary, with the value as some
# descriptive text (e.g., the bug number) about why it's not allowed.
INSERTION_TRIPWIRES = [
    "^.define.*UNCHECKED_BITSTREAM_READER.*1",
    "^.define.*SPIDF_DEMUXER.*1",
    "^.define.*CONFIG_W64_DEMUXER.*1",
    "^.define.*CONFIG_LZO.*1",
    "^.define.*CONFIG_SIPR_DECODER.*1",
    "^.define.*[Vv]4[Ll]2.*1",
    "^.define.*CONFIG_PRORES_.*1",
]

# Filenames that will be excluded from the regex matching.
EXCLUDED_FILENAMES = [
    r"^configure$",
    r"^chromium/scripts/",
    r"^chromium/patches/",
]

def main():
  print "Comparing %s to baseline %s..." % (NEW_COMMIT, EXISTING_COMMIT)

  diff = subprocess.Popen(["git", "diff", "-U0", EXISTING_COMMIT, NEW_COMMIT],
          stdout=subprocess.PIPE).communicate()[0]
  filename="none"
  skip = False
  files_encountered = 0
  files_skipped = 0
  failures = set()
  for line in diff.splitlines():
      if line.startswith("+++"):
        # +++ b/filename => filename
        filename = line.split("/",1)[1]
        skip = False
        files_encountered += 1
        for exclude in EXCLUDED_FILENAMES:
          if re.search(exclude, filename):
              skip = True
              files_skipped += 1
      elif line.startswith("+") and not skip:
        # Insertion into |NEW_COMMIT|.
        for tripwire in INSERTION_TRIPWIRES:
          if re.search(tripwire, line):
              failures.add("Tripwire '%s' found in %s" % (tripwire, filename))

 # If we have failures, then print them and fail.
  if failures:
    for failure in failures:
      print "Failure: %s" % failure
    sys.exit(2)

  print ("No problems found!  Checked %d files, skipped %d." %
      (files_encountered - files_skipped, files_skipped))

if __name__ == '__main__':
  main()
