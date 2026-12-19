# Finance 2026 test handoff for Dots

> Historical Finance2026 test catalog. Do not stage this catalog over a current install or release. Use the [Database workflow](../../README.md) and [finance status](../../../Franchise/Budgets/README.md).

Use [Local/Finance2026/Catalog](../../../Franchise/Budgets/Local/Finance2026/Catalog) as the entire developer catalog with **Full** on a fresh disposable build when Jake requests staging. Create a new franchise. No saves, executable hooks or installer releases are supplied. Keep this catalog local. The game assets originate from the locally owned Schedule candidate and retain their original licensing.

## Compatibility and ownership

This build starts from Schedule/Local/InstallerCandidate-StartupVideos, Franchise 1.1.3, Gameplay 1.6.0 and Controller Config 1.3.2. [Hashes](../../../Franchise/Budgets/Local/Finance2026/Hashes.json) identifies every source and output. The [merge contract](../../../Franchise/Schedule/Installer%20Merge.md) assigns the three shared files to franchise-2026. Its test manifest is 1.2.0. Controller Config 1.3.3 updates only the exact Franchise dependency and its own version. Keep the existing Standard category so Core Only and Vanilla stay controls. Custom franchise-2026 includes the finance contribution.

Do not overlay this catalog on a newer roster, schedule or gameplay package. If the test branch differs, compare the source pins first, review changed tables, recompose through the same archive owner and revalidate all dependencies. Never add a second writer. Use the baseline hashes in the catalog operations for clean installation. To roll back, rebuild from the unchanged source catalog and use a separate control save.

## Offline reproduction

From Budgets with Python 3.10+ and the sibling Rosters reader available, run the following. Use a new output name each time.

~~~powershell
python -B finance.py
python -B test_finance.py
python -B finance.py --build Trial02
python -B verify_finance.py Local/Trial02
~~~

The first command is a dry run. [Configuration](../../../Franchise/Budgets/finance.json) pins source manifests and changed outputs. [Changes](../../../Franchise/Budgets/Local/Finance2026/Changes.csv) includes unchanged checks. The verifier reads the saved databases, recomputes expected amounts, compares all price sources and checks all bytes outside approved fields and table CRCs. Local installer profile plans are siblings of Catalog. They are planning records only.

## What to test

1. Verify $301.2M at creation. Both template copies have 19 experience floors and four tender amounts from [GlobalTargets](../../../Franchise/Budgets/GlobalTargets.csv). RFA1 through RFA4 assume ascending first refusal, original round, second round and first round amounts. Verify menu rights and prior-pay behavior. No new compensation logic was added.
2. Verify 2027 and 2028 caps near $325.296M and $351.320M. All 30 annual rows specify 8% for SCIP and SLIP. Check rookie floors near $955,800 and $1,032,264. Run python -B compare_market.py first.fra second.fra on consecutive opening UFA saves. Compare market parameters separately from actual offers.
3. Starting player and coach demand bands, global SMAD, individual contracts, tags, fullbacks and penalties retain native values. The [control evidence](Cap%20Test.md) predicts low initial asks. Test a single position before calibrating all starting bands. The separate [player salary plan](Player%20Salary%20Implementation%20Plan.md) remains deferred.
4. Owner amounts use 336.040 / 197.6 once. Check Baltimore maintenance $52.70M, Medical Facility $13.60M plus $3.40M annually, savings upgrades and a former 84-unit TV offer at $7.15M if awarded. Check price changes including luxury boxes with their original multiplier. Both opening price copies and stadium and city references were synchronized together for this test. Source precedence is unresolved. Confirm shared revenue of 6,024 units after 2026. Owner units stay $50,000.
5. Advertising, sponsorship, naming rights, relocation and construction await verified amounts. Check the [long-run gates](Technical%20Implementation%20Plan.md) before release. No overflow fix or growth ceiling was added. Annual totals may overflow before shared revenue alone exceeds 15 bits in 2049. Signed dollar arithmetic is at risk by 2052.

## Offline results

Four finance tests passed. Two builds matched. All 3,606 field checks passed including 3,601 changes and all 704 three-source prices. Installer synthetic tests and VanillaPortable, CoreOnly, Full, Custom franchise-2026 and Custom controller-config plans passed. Historical SalaryTest saves were unavailable for replay. No baseline installation, gameplay, actual rollover or 30-year simulation was performed for this candidate.
