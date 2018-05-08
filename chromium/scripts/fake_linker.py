#!/usr/bin/env python
# Find '-o' and create a file with that name.  Ignore everything else.

import sys

for idx, arg in enumerate(sys.argv[1:]):
  if arg == '-o':
    # Hopefully there is an |idx+1|.
    filename = sys.argv[1:][idx+1]
    print ("copying: %s" % filename)
    open(filename, "w+").close()
    sys.exit(0)

print ("Please supply a '-o filename\' somewhere on the command line")
sys.exit(1)
