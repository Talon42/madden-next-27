# Startup Videos

> The final test-pending note below describes an early candidate. The current package uses Gameplay.dll and the shared bundle; see [the feature guide](README.md).

Research only. No game files, saves, or installer payloads are changed.

Goal: bypass the EA Sports bumper and the random player clip on Madden NFL 2005
US Patch 6 startup, without disabling movies in the frontend or during games.

## Verified startup capture

The normal boot from the same local install was captured with a short Windows
file-read trace. Match the queried archive only within the game process. In
chronological order:

| Event | Archive | Directory member (zero based) | Absolute byte offset | Member length |
|---|---|---:|---:|---:|
| First startup movie payload | data0/MOVIEDAT.dat | 0 | 0x280 | 841332 |
| Second startup movie payload (one random selection) | data0/MOVIEDAT.dat | 43 | 0xAF02580 | 2909492 |
| Later frontend movie payload, keep unchanged | data0/UIS_LIB_FMV.dat | 21 | 0x7336880 | 5989152 |

The frontend archive is initialized before movie playback as well. Its initial
header/directory reads are not a video. The later payload read is distinct from
the two opening requests. Do not treat member 43 as the entire random pool.

Both archives have a TERF header and a DIR1 directory. For these exact archives,
add 0x40 plus the directory size at 0x44 to each stored relative member offset.
Each identified movie starts with MVhd. For the media format, see the
[FFmpeg EA demuxer source](https://github.com/FFmpeg/FFmpeg/blob/master/libavformat/electronicarts.c).
Other games' loose-file removal recipes do not establish that removing this
shared archive is safe.

Next: capture the call stack at the first two payload opens, then find the boot
sequencer and preserve its normal completion transition when skipping those
requests. Validate the exact Patch 6 binary and branch fingerprint. Leave the
archives intact; verify both clips absent on repeat launches, confirm the selected
monitor and main menu still work, and exercise a later frontend/game movie.
Do not ship an installer change before the manual test passes.

## Second startup capture

The EA bumper again used MOVIEDAT member 0. The second clip changed from member
43 to member 35 (offset 0x08D3AD80, length 3946784), proving that a single member
replacement does not fix this. The later frontend movie also varied independently
(UIS_LIB_FMV member 5 on this launch). Preserve it.

Windows file-create stacks reached the common game file opener at runtime VA
0x0069401D. Payload read stacks stopped in the shared asynchronous reader at
0x00694380 for both opening movies and the frontend movie. Those frames identify
the common I/O path, not the startup sequencer. Do not patch those shared
functions. The loaded build's startup path still needs a game-scoped trace or
equivalent evidence before making a production patch. No game files changed.

## Startup-only test build

The live game resolved MOVIEDAT to its movie playback routine. Its boot-only
caller begins at RVA 1E2190: it plays member zero and then the randomly selected
member plus three. The candidate only replaces the two CALL instructions at
RVA 1E21A0 and 1E21D4 after validating both instruction windows. It preserves the
third caller, argument cleanup, startup state and display setup, and both archives.
Build with Gameplay/Build-Test.ps1 -FranchiseCandidate -DepthChartRelease
-SkipStartupVideos. The module is inert without SkipStartupVideos.enabled.
The native tests passed, including mismatch checks and preservation of every
non-target byte. Live boot verification is pending; the installer is unchanged.
Installed the candidate in the main test game on 2026-12-15. Rollback is Local/Gameplay-1.2.2.0.pre-skip.dll; deleting SkipStartupVideos.enabled with Madden closed disables the feature on the next launch.

## Verified and staged

Jacob confirmed both intros were skipped and the main menu opened from the main
MaddenNext27 installation. Gameplay.log confirmed the startup module and existing
gameplay/Franchise modules were active. The normal installer catalog now has a
staged successor at Franchise/Schedule/Local/InstallerCandidate-StartupVideos.
Recreate it with stage_depth_chart_catalog.py --startup-videos, the exact 1.2.2.0
catalog as --source, and the verified StartupVideoTest Gameplay.dll as --dll.
The separate Startup Videos manifest owns only the optional marker; Gameplay
1.6.0 is still the sole Gameplay.dll owner. Full includes both. A Custom install
can omit the marker. All four installer plans passed; 1.2.2.0 was not rebuilt.
