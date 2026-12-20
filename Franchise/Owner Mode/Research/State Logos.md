Owner Mode city labels and fallback evidence
============================================

Question: can city, venue and relocation labels agree with the game without writing franchise data or inventing active club identities?

The native state/count renders a strip of existing team art only when the selected state and count agree. The state lookup has a stock fallback for zero/unmatched cities. Edge-connected white pixels are removed from source thumbnails; internal white lettering is retained. Nevada and California are useful positive controls; an unsupported state must keep its stock count. Logo strips are not current realignment data.

City Information scene 22/19 string 48 uses Metro Area, not the same field as Stadium Information's venue. Twelve opening teams require distinction between venue municipality and principal metro city. Pinned native string call sites at RVAs 0x145B25, 0x145B74 and 0x145CBC validate before applying; only the last substitution changes displayed metro name. NYC/New Jersey is a useful control. Relocated or unmatched venues retain native location.

The intermittent Maitland fallback was traced to selected team lookup error 17, stadium error 23 and FogStadium sentinel SGID 127. The narrow retry uses the same visible team order and a temporary native cursor; it writes no city, stadium or relocation data. A later live run verified initialization, but did not naturally repeat the failure, so recovery rate across all user saves remains unknown.

The single package's CityInformation.bdelta and MaddenMods.NEXT are owned by Installer_Source/Build Inputs/Catalog/Owner Mode. Full and feature-specific plans accepted the pinned assets; duplicate UI ownership and changed logo payloads rejected. Old loose marker and prototype catalogs are not part of current staging. Reproduce region/display checks through the walkthrough in Franchise/Owner Mode/Technical Guide.md and format validation in Tests/NextBundleTests.cpp.
