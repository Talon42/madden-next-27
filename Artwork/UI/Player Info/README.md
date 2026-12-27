Player information circle
=========================

The existing player-info i circle is replaced at high resolution, without
altering its size, color, position, hover behavior, or top-right header
controls. Genuine player-info widgets use the shared runtime route guard;
other native circles retain their stock behavior.

Assets/Player Info Circle 4x.png is the authored 128 x 128 image used to
generate the compact runtime data bank through
Artwork/_Tools/generate_runtime_art.py. The runtime consumes the generated
data; no separate installed artwork file is needed.
