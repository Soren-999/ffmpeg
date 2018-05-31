#!/usr/bin/env python
#
# Copyright 2018 The Chromium Authors. All rights reserved.
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.
#
# Verify HEAD against origin/master to see if anything bad has been added to
# HEAD that we would not want to roll.

import os
import re
import sys
import subprocess

# The current good ffmpeg + config that we're diffing against.
#existing_commit = "origin/master"
existing_commit = "77bb6835ba752bb9335d208963a53227bbb1bc63"
# What we're considering merging, and would like to check.
new_commit = "HEAD"

# If any of these regexes match, it indicates failure.  Generally, we want to
# catch any change in how these are defined.  These are checked against things
# that are added to |new_commit|.
#
# Remember that we're going to check ffmpeg files and Chromium files (e.g.,
# the build configs for each platform, ffmpeg_generated.gni, etc.).
# TODO(liberato): consider making these a dictionary, with the value as some
# descriptive text (e.g., the bug number) about why it's not allowed.
insertion_tripwires = [
    "^.define.*UNCHECKED_BITSTREAM_READER.*1",
    "^.define.*SPIDF_DEMUXER.*1",
    "^.define.*CONFIG_W64_DEMUXER.*1",
    "^.define.*CONFIG_LZO.*1",
    "^.define.*CONFIG_SIPR_DECODER.*1",
    "^.define.*[Vv]4[Ll]2.*1",
    "^.define.*CONFIG_PRORES_.*1",
]

# Filenames that will be excluded from the regex matching.
excluded_filenames = [
    r"^configure$",
    r"^chromium/scripts/",
    r"^chromium/patches/",
]

print "Comparing %s to baseline %s..." % (new_commit, existing_commit)

diff = subprocess.Popen(["git", "diff", "-U0", existing_commit, new_commit],
        stdout=subprocess.PIPE).communicate()[0]
filename="none"
skip = False
files_encountered = 0
files_skipped = 0
failures = set()
for line in diff.splitlines():
    if line.startswith("+++"):
      # +++ b/filename => filename
      filename = (line.split()[1])[2:]
      skip = False
      files_encountered = files_encountered + 1;
      for exclude in excluded_filenames:
        if re.search(exclude, filename):
            skip = True
            files_skipped = files_skipped + 1
      pass
    elif line.startswith("+") and not skip:
      # Insertion into |new_commit|.
      for tripwire in insertion_tripwires:
        if re.search(tripwire, line):
            failures |= set(["Tripwire '%s' found in %s" %
                    (tripwire, filename)])

# If we have failures, then print them and fail.
if len(failures) > 0:
  for failure in failures:
    print "Failure: %s" % failure
  raise Exception("%d failures found" % len(failures))

print ("No problems found!  Checked %d files, skipped %d." %
    (files_encountered - files_skipped, files_skipped))
