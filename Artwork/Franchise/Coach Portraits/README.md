Coach portraits
===============

127 named NFL head coaches/coordinators use verified 256 x 256 transparent
headshots, with player-style framing. Tampa Bay's unnamed DC and all
177 original stock faces remain intact. Team Information uses a scoped
80% sprite fit to avoid overlapping the record text.

Replacements contains portrait PNGs indexed by logical CSXP. For example,
Matt LaFleur is 188.png, which maps to physical member 189. This is a coach
slot, not a player portrait ID. TextureIndex.json maps each filename to
CCID, CSXP, raw member and dimensions. Older provisional images are not
replacement inputs.

Edit 188.png at the same dimensions, then use Artwork/Stage Installer.cmd.
The unchanged or omitted images retain their committed art. The installer
changes data1/UIS_LIB_COACH_PORT.dat using a verified archive delta; the
opening database's three COCH mirrors point to the new IDs. Test Import
does not independently deploy these dependency-bound archives. A modified
archive requires matching compatibility approval before an installer build.

The approved reference and stock files pinned in TextureIndex.json are
required build inputs. Do not delete them with historical test output.
See Rosters/Portraits/Coach Portrait Technical Guide.md for details.
