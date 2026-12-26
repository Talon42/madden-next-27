# Franchise Finances - Technical Guide

The README explains what the mod does and how to change its settings. This guide covers the game mechanics and source files.

## Implementation

- Database: authoritative editable tables and import/staging tools.
- Source: finance runtime code compiled into the shared MaddenMods.dll.
- Tests: focused finance arithmetic checks.
- Tools: optional utilities for inspecting saves and financial data.
- Research: condensed findings, measurements and limitations.

Native finance code is built through Gameplay/Build-Test.ps1. Table-only changes do not require recompiling the DLL. The finance tables and runtime must agree on field widths.

## How game code is edited

The original mainapp.exe is not edited on disk. MaddenMods.dll loads when Madden starts and changes selected game routines in memory. The code first checks the supported game version and the expected original instructions. If they do not match, the mod will not apply that change.

For example, OwnerCashTrial.cpp intercepts the game's financial display routines and calls FormatBillions() in OwnerCashMath.h. If that function returns false, the original Madden display is used. FinanceNewsBillions.inl handles the separate signing and re-signing news messages.

## Example: display billions starting at $2 billion instead of $1 billion

This is an example of a display-only change. It does not change contract values, the salary cap, owner cash, or storage limits. The current mod still uses $1 billion.

1. Open Franchise/Budgets/Source/OwnerCashMath.h.
   Find the FormatBillions function. Change this line:

   if(dollars<1000000000ULL) return false;

   To:

   if(dollars<2000000000ULL) return false;

   This changes when the normal financial screens switch from millions to billions. The value is in dollars.

2. Open Franchise/Budgets/Source/FinanceNewsBillions.inl.
   Find the PrintStory function. Change:

   if(millions >= 1000.0) {

   To:

   if(millions >= 2000.0) {

   The news routine receives millions rather than dollars. Do not change the division by 1000.0; it still converts millions to billions.

3. Open Franchise/Budgets/Tests/OwnerCashTests.cpp.
   Update the existing $1B and $1.99B formatter expectations to return false, since those values should now use Madden's original format. The old rounding-up check at $1.995B should also return false. For example, replace the assertion for FormatWide(text,20000,50000) with:

   assert(!FormatWide(text,20000,50000));

   Add boundary cases:

   assert(!FormatBillions(text,1999999999ULL));
   assert(FormatBillions(text,2000000000ULL)&&std::strcmp(text,"$2.00B")==0);

   Keep the existing $2.13B, negative amounts and cash calculation tests unchanged.

4. Save the files. Build the shared DLL using PowerShell from Madden Mods. The full runtime build requires the existing x86 C++ Build Tools and pinned Detours dependency. Use the complete profile so other mods are not dropped.

   .\Gameplay\Build-Test.ps1 -FranchiseCandidate -DepthChartRelease -SkipStartupVideos -FranchiseHistory -FinanceCandidate -TeamRatingTrial -EditPlayerTrial -TendencyTrial -PlayerAwardsTrial -CombinedDisplayTrial

   Set TEMP and TMP to a writable build folder under F:\Madden 05 before running the command. The script builds the DLL and runs the finance tests, including OwnerCashTests.cpp. It does not install the DLL into Madden. A failed test or build means do not use the output.

5. The new file is Gameplay/Build Output/CombinedDisplayTrial/MaddenMods.dll.
   To test it, close Madden. Keep a rollback copy of the existing MaddenMods.dll and madden05-build.json together under the project root, outside the installed game. Copy the new DLL into the test game folder, replacing only MaddenMods.dll. Calculate its SHA-256:

   Get-FileHash "Gameplay/Build Output/CombinedDisplayTrial/MaddenMods.dll" -Algorithm SHA256

   Update only the corresponding MaddenMods.dll hash in the test game's madden05-build.json: the files entry with path MaddenMods.dll and owner borderless-window, and the borderless-window display-dll asset entry. Both must match the exact new file. Do not remove the receipt or disable the launcher verification. Do not update the release runtime or stage yet.

6. Launch Madden using its normal launcher. Check MaddenMods.log for the finance module status and confirm the other modules still load. Using a test franchise with sufficiently large amounts, check:

   $1.50B displays as $1500.00M
   $2.00B displays as $2.00B
   $2.13221B displays as $2.13B

   Check both the finance/contract screens and contract signing news. Confirm the underlying amounts remain unchanged when saving and reloading. Read the file values with the tools if necessary.

7. To undo the example, close Madden, restore the original DLL and receipt together, and restore the two threshold lines and test expectations. If the change is accepted for a future release, revalidate the complete runtime and update the pinned database release runtime and its SHA-256 receipt before restaging with Database/_Stage Installer.cmd. Do not substitute a partial build.

## Game tables and units

SLRI (template members 3 and 6)
- SCAD: opening salary cap; SMAD: annual offer ceiling; RFA1-RFA4: tenders.
- Values are dollars.

SAYR (template member 9)
- SCIP and SLIP: annual cap and salary demand growth as whole percentages.
- SEYR identifies the season; there are 30 rows.

SAYP and SADP (template members 3 and 6)
- SAYP: experience-based salary minimums.
- SADP: 17 position groups, 10 demand anchors per group.
- The game interpolates neighboring rating anchors; the offer ceiling is separate.
- The signing bonus is part of the total contract, not additional pay. It is prorated against the cap and can create release or trade penalties.

PLAY and TEAM
- PCSA, annual PSA/PSB slots, TMSA, TCP0/TCP1: contract charges and penalties, generally $10,000 per unit.
- Reconcile team payroll and penalties without double-counting.

Owner pricing
- OSUI, OWSM, OTVI, OWSP, OWCP, OTGO control fixed and starting prices.
- Stadium costs, maintenance and TV money use $50,000 units. Other fields have their own units.
- Owner prices were modernized once (+70.06% selected values); this is not a blanket annual expense inflator.
- Cash and cap room are independent.

## Financial storage limits

Field                         Bits   Unit      Maximum
Signing bonus (PSBO)          17     $10,000   $1,310.71M
Contract total (PTSA)          18     $10,000   $2,621.43M
Owner revenue/expense ledger  17     $50,000   $6,553.55M

These are unsigned storage bounds, not guaranteed safe offer maxima. Intermediate signed calculations and UI limits can impose lower ceilings.

Original narrower fields caused wrapping in large contracts or owner ledgers. The expanded template and matching runtime fix those specific paths. The billion-dollar formatter changes only presentation.

## Development and validation

- Use Database/_Test Import.cmd to apply changes to a closed test build.
- Verify the opening cap and prices in a fresh franchise, then check the following season's demand and cap growth.
- For contract limit changes, test signing, save/reload, cuts, trades and future penalties.
- Do not bypass database staging guards. The guard pins ten protected template member 3 table bodies: PLAY, FAPL, PSTA, SIOF, PLRS, RFPL, RFST, DROS, OWMI and OTIS. The release runtime is independently pinned.
- Ordinary SAYR, SLRI and SADP edits do not change those protected layouts.
- For changes to protected fields, independently verify bytes, field layout and readback, then validate the matching runtime.

The Database tools maintain the stage and release-runtime inputs. The shared installer catalog is maintained in Installer_Source/Build Inputs/Catalog. The older finance template is in Database/Build Inputs/Legacy Finance Template.dat.

## Evidence and limitations

- The 5% README example was verified offline: 60 intended cells changed; protected table digest and other archives remained identical.
- The earlier 30-season runs tested 8% growth and older salary tables. They support the wide-storage fixes, but do not validate every contract, remaining roster balance or every owner price under the current 6% settings.
- Salary and cap growth are linked by configuration; neither is a direct control for all owner cash or expenses.

Further reference:
- Database/Research/Budgets/Negotiations.md
- Database/Research/Budgets/OwnerAccounting.md
- Database/Research/Budgets/README.md (index)
- Database/Research/Budgets/Research Notes.md (opening cap and payroll)
- Database/Research/Budgets/Long Franchise Audit.md (storage and limits)
- Research/README.md
- Tools/README.md

## Draft pick contracts (test profile)

Sign Draft Picks uses four-year contracts for both manual and CPU signings. Total and bonus are priced by overall pick, not player ratings or position. The 2026 cap-share benchmarks scale with the signing-year cap, so the first franchise draft uses the 2027 cap. Native base salary floors and contract schedules remain in force. The signing controls cannot edit salary, bonus or term. Free agents, undrafted rookies, veteran salaries and extensions are outside the trial.

The next-installer profile builds with Gameplay/Build-Test.ps1 -Release and produces Gameplay/Build Output/RookieScaleRelease/MaddenMods.dll. The fullback test profile adds -KickoffPersonnelTrial -FullbackUiTrial -FullbackSimTrial -FullbackDraftTrial and produces Gameplay/Build Output/RookieScaleTrial/MaddenMods.dll. For local testing, match the target install's profile and follow the paired receipt procedure above. To adjust the slot curve, edit the APY or bonus anchors in Franchise/Budgets/Source/RookieScale.h, rebuild, and compare a manual quote and CPU signings from the same untouched Sign Draft Picks save. Restore the exact previous DLL and paired receipt to undo.

Example: pick 28 in the 2027 test shows $19.44M over four years, including $9.16M in signing bonus. The rookie signing audit matched all 224 saved four-year schedules to their totals and bonuses and found the veteran SADP table unchanged. Recheck CAP-03 and CAP-05 in the next long franchise run; one draft does not establish league-wide cap usage.

Native injury cap guard
-----------------------
InjuryCapGuard.cpp protects IR cap relief from stale injury rows after
career-ending retirement or other team changes. At Patch 6 VA 6EA34D
the guard checks PLAY.TGID against the requesting club before the
native planner appends an INJY candidate. On mismatch or failed read,
it returns to the next cursor iteration without adding the candidate.
The guard at 7531A0 independently rejects an invalid IR commitment.
Both native sites are signature checked and installed in one Detours
transaction. No direct database mutation or change to legitimate IR
rules, debt, salary curve or general quote helper 702340.

Tests/InjuryCapGuardTests.cpp runs the real x86 append hook against a
synthetic native stack and checks current membership, stale retired/FA
players, read failure, invalid IDs/teams, register/flag preservation,
and native commit behavior. Build via Gameplay/Build-Test.ps1 -Release;
for the full test profile add -KickoffPersonnelTrial -FullbackUiTrial
-FullbackSimTrial -FullbackDraftTrial -MarketDeadlineTrial
-ReplacementProgressionTrial. Never stage a replacement-progression
trial just to ship this guard. The installer stage uses the approved
release runtime, not the installed experimental game DLL.

Live validation: replay a copy of Post2034 from Run-20261222-141641-710
through retirement and signing, checking the injury-cap-guard log,
PLAY.TGID, effective payroll and TEAM.TMSA for Atlanta. Compare before
and after. Verify real IR relief, team minimums and no spurious credits.
The guard is automatic; no additional loose installed file or setting.
See Franchise Experiment History.md for the evidence and exact staged
build.
