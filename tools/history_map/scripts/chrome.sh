#!/bin/sh
# Chromium for Remotion without re-used raster tiles: with software GL a slice of an older frame stayed on screen in some renders
# (random: every second frame, 1 of 3 test renders; 0 of 4 with this flag).
exec "$CHROMIUM_REAL" --disable-partial-raster "$@"
