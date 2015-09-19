#!/usr/bin/python
#
# Copyright (c) 2012 The Chromium Authors. All rights reserved.
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.

import collections
import difflib
from enum import enum
import os
import re

# Minimum similarity ratio for two headers to be considered a match.
HEADER_MATCH_THREDSHOLD = .9

C_COMMENT_BLOCK_START = re.compile('/\*+')
C_COMMENT_BLOCK_MID = re.compile('^ *\* *')
C_COMMENT_BLOCK_END = re.compile('\*/')
ASM_COMMENT_PRE = re.compile('^;\**')
ASM_COMMENT_PRE2 = re.compile('^@')

FFMPEG_HEADER_START = re.compile(' *This file is part of FFmpeg')
ffmpeg_lgpl_ref = '''
 * This file is part of FFmpeg.
 *
 * FFmpeg is free software; you can redistribute it and/or
 * modify it under the terms of the GNU Lesser General Public
 * License as published by the Free Software Foundation; either
 * version 2.1 of the License, or (at your option) any later version.
 *
 * FFmpeg is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU
 * Lesser General Public License for more details.
 *
 * You should have received a copy of the GNU Lesser General Public
 * License along with FFmpeg; if not, write to the Free Software
 * Foundation, Inc., 51 Franklin Street, Fifth Floor, Boston, MA 02110-1301 USA
 */'''

# Known licenses
LIC = enum('LGPL', 'MIPS', 'JPEG')

# Tuple describing "file exception", or rather files expect to not match LGPL by given
# threshold and have inspected by hand.
FileException = collections.namedtuple("FileException", "license, lgpl_sim_ratio")

FILE_EXCEPTIONS = {
  os.path.join('libavcodec', 'codec_desc.c'): FileException(LIC.LGPL,  0.866791744841),
  os.path.join('libavcodec', 'mdct_fixed_32.c'): FileException(LIC.MIPS, 0.46479791395),
  os.path.join('libavcodec', 'fft_fixed_32.c'): FileException(LIC.MIPS, 0.46479791395),
  os.path.join('libavcodec', 'fft_init_table.c'): FileException(LIC.MIPS, 0.46479791395),
  os.path.join('libavutil', 'fixed_dsp.c'): FileException(LIC.MIPS, 0.474700399467),
  os.path.join('libavcodec', 'jfdctfst.c'): FileException(LIC.JPEG, 0.0342224458983),
  os.path.join('libavcodec', 'jrevdct.c'): FileException(LIC.JPEG, 0.0380479735318),
}


class CreditsUpdater(object):
  def __init__(self):
    # List of files where we couldn't identify any license header.
    self.difficult_files = []

    self.known_credits = {}
    self.generated_credits = {}


  def ProcessFile(self, file_path):
    comment_lines = ExtractFirstCommentBlock(file_path)
    if (not comment_lines):
      self.difficult_files.append(file_path)
      return

    # Try to pull out customizations in first few lines of license header
    # before "This file is part of FFmpeg." Failing to normalize indicates
    # either a totally different header or a header significant alterations.
    normalized_lines = NormalizeCommentLines(comment_lines)
    if normalized_lines:
      sim_ratio = difflib.SequenceMatcher(None, ConcatLines(normalized_lines), ffmpeg_lgpl_ref).ratio()
      if sim_ratio >= HEADER_MATCH_THREDSHOLD:
        #print "%s was well matched: %s" % (file_path, sim_ratio)
        if LIC.LGPL not in self.known_credits:
          self.known_credits[LIC.LGPL] = []
        self.known_credits[LIC.LGPL].append(file_path)
      else:
        print "%s was too dis-similar: %s" % (file_path, sim_ratio)
        self.HandleFailedMatch(comment_lines, file_path, sim_ratio)
    else:
      print "%s header is vastly different from typical LGPL" % file_path
      # Still calculate the ratio difference as this helps us track changes for FILE_EXPECTIONS table
      sim_ratio = difflib.SequenceMatcher(None, ConcatLines(comment_lines), ffmpeg_lgpl_ref).ratio()
      self.HandleFailedMatch(comment_lines, file_path, sim_ratio)

  def HandleFailedMatch(self, comment_lines, file_path, similarity_ratio):
    if file_path in FILE_EXCEPTIONS:
      file_exception = FILE_EXCEPTIONS[file_path]
      if abs(similarity_ratio - file_exception.lgpl_sim_ratio) > .001:
        exit('File %s header has changed since we last inspected (was:%s now:%s). '
             'Inspect the header and update the exceptions table to continue generating credits.'
             % (file_path, file_exception.lgpl_sim_ratio, similarity_ratio))

      if file_exception.license not in self.known_credits:
        self.known_credits[file_exception.license] = []

      self.known_credits[file_exception.license].append(file_path)
    else:
      print "file_path %s not in EXCPEIOTNS" % file_path
      self.generated_credits[file_path] = ConcatLines(comment_lines).strip()

  def PrintStats(self):
    num_known_credits = 0
    for license in self.known_credits:
      num_known_credits += len(self.known_credits[license])

    print 'CreditsUpdater status:'

    print '\t%s files w/ known_credits' % num_known_credits
    print '\t%s generated_credits' % len(self.generated_credits.keys())
    print '\t%s difficult_files files' % len(self.difficult_files)

  def PrintCredits(self):
    if len(self.difficult_files):
      # After taking a closer look, enhance this tool to work for these or
      # add them to the white-list if they truly have no licensing header.
      print '!**** ERROR: COULD NOT FIND LICENSE COMMENT FOR THESE FILES ****!'
      for file in self.difficult_files:
        print file
      return

    separator = '\n(@#&*$@#*&@(#$&(@#*$&@#(&$@(#*$&(@#*$&(@*#&$(@#*#&$(@#*&$(@*#&$(@#*&$(*#@&$(@*#&$@!\n'

    for filename, license  in self.generated_credits.iteritems():
      print separator
      print 'File: %s' % filename
      print license

    for known_license, filelist in self.known_credits.iteritems():
      # We print this one at the end every time because its crazy long.
      if known_license is LIC.LGPL:
        continue

      print separator
      for filename in filelist:
        print filename
      print
      print known_license

    print separator
    print LIC.LGPL



def ConcatLines(lines):
  concat = ''
  for line in lines:
    concat += line
  return concat

def NormalizeCommentLines(comment_lines):
  # Copy a copy to leave orig const.
  comment_lines = list(comment_lines)

  # Find start of ffmpeg lgpl header.
  line_index = 0
  for line in comment_lines:
    if (FFMPEG_HEADER_START.search(line)):
      break
    line_index += 1

  if line_index == len(comment_lines):
    #print "Failed to find start of ffmpeg header"
    return None

  # Typically just a few lines for copyright and file description. More
  # than 10 to the start hints that this may not be the typical lgpl header.
  if line_index > 20:
    #print "Header start too far from the top of comment"
    return None

  # Pull out stuff before header start.
  comment_lines = comment_lines[line_index : len(comment_lines)]
  return comment_lines

def ExtractFirstCommentBlock(file_path):
  open_file = open(os.path.abspath(file_path))
  lines = []
  found_comment_start = False
  found_comment_end = False

  # A little hack on these two .S files, but it works well
  is_asm = (file_path.endswith('.asm') or
    file_path.endswith('hpeldsp_arm.S') or
    file_path.endswith('videodsp_armv5te.S'))

  if (is_asm):
    # Two types of comment prefix for assembly
    for comment_prefix in [ASM_COMMENT_PRE, ASM_COMMENT_PRE2]:
      for i in range(0, 100):
        line = open_file.readline()
        found_comment_start = (found_comment_start or
            comment_prefix.search(line))
        if not found_comment_start:
          continue

        lines.append(line)
        if not comment_prefix.search(line):
          found_comment_end = True
          break

      if found_comment_start:
        break;
      else:
        # re-open file for second pass from top
        open_file = open(os.path.abspath(file_path))
  else: # Assume C file
    for i in range(0, 100):
      line = open_file.readline()

      found_comment_start = (found_comment_start or
          C_COMMENT_BLOCK_START.search(line))
      if not found_comment_start:
        continue

      lines.append(line)
      if C_COMMENT_BLOCK_END.search(line):
        found_comment_end = True
        break

  if not (found_comment_start and found_comment_end):
    return None
  else:
    StripCommentChars(lines, is_asm)
    return lines

def StripCommentChars(comment_lines, is_asm = False):
  if is_asm:
    for i in range(len(comment_lines)):
      comment_lines[i] = re.sub(ASM_COMMENT_PRE, '', comment_lines[i])
  else:
    # Strip off the start slash-star
    comment_lines[0] = re.sub(C_COMMENT_BLOCK_START, '', comment_lines[0])
    # Strip off the comment end star-slash
    comment_lines[-1] = re.sub(C_COMMENT_BLOCK_END, '', comment_lines[-1])
    # Strip off the comment star for middle lines
    for i in range(1, len(comment_lines)):
      comment_lines[i] = re.sub(C_COMMENT_BLOCK_MID, '', comment_lines[i])

def main():
  #src = '/ssd/blink3/src/third_party/ffmpeg/libavcodec/x86/autorename_libavcodec_x86_mpegaudiodsp.c'
  #src = '/ssd/blink3/src/third_party/ffmpeg/libavcodec/x86/h264_intrapred.asm'
  #src = '/ssd/blink3/src/third_party/ffmpeg/libavcodec/x86/me_cmp.asm'
  #src = 'libavcodec/codec_desc.c'
  src = 'libavcodec/arm/videodsp_armv5te.S'
  #src = '/ssd/blink3/src/third_party/ffmpeg/libavcodec/arm/vp8dsp_armv6.S'
  updater = CreditsUpdater()
  updater.ProcessFile(src)
  #updater.PrintStatus()
  updater.PrintCredits()

if __name__ == '__main__':
  main()