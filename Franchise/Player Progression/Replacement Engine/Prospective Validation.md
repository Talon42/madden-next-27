# Prospective candidate validation (audit v2.8.3)

Maintained research entrypoints: prospective_validation.py and
population_benchmark.py. These do not modify the game, installed runtime,
archived saves, canonical transition cache or audit standard. Run from the
Replacement Engine folder with Python 3.14, NumPy and the existing compiled
bridges. No package installation or live simulation is needed.

## Use

1. Verify current installation/hash/live-parity report and freeze the candidate.
   Current parent: Trial65. Keep Trial65 outside training during the chronological
   holdout. Run the chronological conditional holdout (realized class and market shapes, not a genuine prospective forecast) before adding it to the shared cache:
   python -B prospective_validation.py --mode holdout --output "<new Madden path>.json"
2. Use --mode baseline for a parent-only 12-path exploratory bank before a challenger exists. For a challenger with an approved, separately compiled bridge:
   python -B prospective_validation.py --mode screen --arms 65 66 --candidate-cal 66 --candidate-library "<absolute DLL path>" --candidate-sha "<SHA256>" --output "<new Madden path>.json"
   A screen requires --hypothesis and --hypothesis-sha as explained below; it is twelve paired 30-season forecasts with the same independent
   class, market-shape, progression, signing and workload seed in both arms.
   Early/live hypotheses need measured compiled lever effects, improvement in
   at least nine of twelve paired cases, and no material guardrail regression.
   The signal in JSON requires improvement of the frozen primary transition in both horizons, plus no material unrelated guardrail deterioration; it is
   not a universal automatic tuning recommendation.
3. Use --mode finalist with the same candidate, --screen-result and --screen-result-sha (the passing 12-path screening JSON), and a new output file. This uses
   a fresh pre-fixed 32-path bank rather than reusing the screen bank. Expand
   to --paths 64 for borderline results (first 32 kept, next 32 new). Pooling
   across years cannot hide final-five-year failure. Review per-path data before
   recommending a live check. --mode stress is a separate current-regime market
   shape sensitivity, not a probability sample.
4. Test the statistical benchmark independently:
   python -B population_benchmark.py --holds 9 10 11 12 --paths 12 --output "<new Madden path>.json" --career-holdout "<holdout result>.json"
   It estimates empirical age/rating/status flows and injects actual
   newly-available identities. It cannot evaluate a novel compiled lever.
   Historical chronological cutoffs prevent future archives leaking into fit.
   The two forecast families have different realized-supply conditioning; score
   comparisons are provisional until equivalent entry definition is implemented.
   Prefer simplicity only after >=10% reduction in normalized MAE, or equivalent
   uncertainty (within 10%) with lower model complexity, while protecting core
   guardrails. Never judge only a pooled error metric.

## Decision outputs

For each horizon (same 30-year path), per-arm means and 5/50/95 percentiles,
counts and fractions, individual path failures, annual extremes, equal-five-year
slopes and sustained movements, per-position normalized 90+ and age proxies,
mature-cohort results, and natural-position pool supply/forced/trimming
diagnostics. 75% or more of paths must clear each RAT-02..05 gate, including
final-five-year means; at least 50% joint core clearance at both horizons.
Pooled full and final means and mature-cohort mean must pass too. Missing/failed
paths count against these diagnostics. The 75%/50% values are validation
methodology, not changes to the user-approved gameplay audit tolerances.
Guardrails on sustained drift, bands, positional ratings/ages, pool shortfalls
and forced retention remain a separate explicit review. No automatic approval.

## Limits

Historical roster/draft shape is conditional to observed archives; donors are
not independently observed franchises. Draft recipe Test9 class donors are
past compatible archives, and FA768 market-shape supply currently has only
one prior source archive (Trial55). This makes 30-year uncertainty conditional
and likely understated. Archive bootstrap intervals of the simple
benchmark are parameter uncertainty, not full process prediction intervals.
Benchmark exit means no verified next available status, not retirement.
Week1-club participation age is a proxy, not full PRG-04 or top-band PRG-05.
Neither tool certifies native game cap/accounting, emergency signings,
injury-fill, CPU roster restrictions, or 15-year live stability. Prospective
screen and finalist are never folded into training or realized holdout scores.
The compiled/runtime parity check pins Trial65; candidate-specific live parity
must be run separately. --smoke is for entrypoint testing, not approval.

## Re-freezing inputs after Trial65

Preserve the completed Trial65 holdout outputs and pinned 12-archive cache
SHA before admitting Trial65 to training. In a separate reviewed change:
- verify all 30 archived save and ledger hashes, exact run identifier and
  calibration 65 bridge; generate and verify the new cache against that list;
- preserve a read-only snapshot of the pre65 cache as research evidence and
  document its archive order and SHA256;
- update the chronological reporting cutoff so the Trial65 evaluation always
  trains only on the exact prior 12 archives, while later prospective screens
  explicitly select the new training cutoff;
- update the exact compatible draft and FA768 market source lists only for
  verified regime-compatible archives; freeze class/shape seeds and parent
  calibration/hash at the candidate declaration;
- run a fresh baseline screen, never reuse old cached candidate pass rates.

This version intentionally rejects a cache containing Trial65 rather than
silently incorporate an archive that was meant to remain a holdout. A later
archive admission requires the deliberate new pinned validation context above.

## Trial65 workflow evidence

Two chronological conditional holdout paths completed against the 12 earlier
archives and realized Trial65 supply. The independent two-path benchmark uses
realized incoming available identities. Normalized annual MAE, excluding the
known opener: core rating gates 0.502 career vs 0.804 benchmark; positional
90+ 0.260 vs 0.739; rating bands 0.158 vs 0.312. These are provisional,
different supply conditioning and only two paths. Keep compiled career model;
the simpler benchmark is a diagnostic, not a replacement. Neither two-path
interval constitutes a calibrated prediction interval.

## FA768 market qualification and new candidate gate

The pre-65 archive cache SHA is pinned literally, not re-derived to claim
unchanged provenance. The regime-specific market odds offset uses prior
postseason status (club vs available FA), age, aged OVR and natural position;
old archives provide hierarchical regularization, and Trial55 is the only
FA768 donor. Trial65 is excluded throughout fit. The earlier pooled market
overpredicted FA exits severely. In the 35,217-transition chronological
Trial65 holdout, multiclass Brier improved 0.18126 -> 0.12601 overall and
0.33961 -> 0.18786 for prior FA. Prior FA actual exit/FA/club: 21.27/75.95/2.77%.
Old model 44.82/51.68/3.50%; calibrated 24.04/72.72/3.24%.
Across supported natural position / age / OVR / prior-status cells of at
least 25 transitions, macro status-share MAE improved 7.49 -> 4.25pp overall
and 16.69 -> 7.06pp for prior FA; club 2.94 -> 2.86pp.

The optional model interface leaves legacy callers unchanged. The prospective
entrypoint defaults to --market-policy fa768. Its two matched baseline smoke
paths cut restored player-year FA slots from 8,022/7,944 to 3,820/3,642
(about 33% to 16.0/15.3%). The 123/176 shortages were unchanged. Thus
calibration fixes much of the restoration bias but absolute supply shape
still needs review. --market-policy fa768-unforced disables FA-only
restoration; mandatory club slot recovery is still recorded. The
fa768-continuity sensitivity transports each sampled donor year's actual
same-archive year-over-year position count delta onto previous model
stock rather than resetting to a new absolute sample at each block.
Absolute-shape shortfall and surplus are separately recorded. These are
stress/sensitivity tests, not authority to change gameplay or certify the
market model on synthetic equality. One prior FA768 archive is still a
limited basis for class/market-variation inference.

## Frozen hypothesis and statistical decision modes

A candidate JSON is a declaration of test intent, not a new audit standard:
{
  "primary_transition": "QB_90-94_club_retained_age29-31",
  "direction": "decrease",
  "min_effect_pp": <measured meaningful threshold chosen BEFORE screening>,
  "candidate_sha256": "<actual bridge SHA>",
  "compiled_effect_evidence": "<Madden-root path to measured effect>",
  "evidence_sha256": "<actual evidence SHA>",
  "compiled_effect_measured": true
}
The alternative registered primary is DE_90-94_club_to_95plus_age_lt29.
Numerator: starting club player in 90-94 OVR and selected age range who
remains 90+ (QB) or crosses to 95+ (DE) on a club within the grouped position next Week1. Denominator:
ALL qualifying starting players, not only survivors. The final five
measurable transitions within each horizon are used for the directional
effect; full-horizon rates and annual counts are retained separately.
The compiled-effect evidence must be JSON with parent_sha256, candidate_sha256, primary_transition, eligible_n and signed measured_effect_pp (challenger minus parent in percentage points). It must support the declared directional minimum. The candidate bridge, declaration and direct measured compiled evidence
must be hash-pinned. The candidate direction and minimum meaningful
percentage-point effect cannot be chosen after looking at screening paths.

For short live hypothesis eligibility, at least 9 of 12 complete paired
paths must improve this PRIMARY transition by the declared amount at BOTH
15- and 30-year horizons. Improvement in unrelated aggregate counts cannot
substitute. Unrelated core, positional, age, band, mature, drift and market
guardrails are tracked in normalized outside-target distance; >0.10 mean
paired worsening is a material protocol guardrail failure, with 5pp
FA-restoration-share deterioration also material. This is a conservative
test-method filter, not a new gameplay threshold.

A real statistical rating gate is eligible only for a fresh complete
32/64-path finalist bank with the exact hash-pinned, passing 12-path screen,
same calibration candidate and same market policy. Smoke, stress, baseline,
holdout and incomplete banks cannot pass the statistical gate. Wilson 95%
frequency intervals quantify the uncertainty around observed conditional
path pass counts. Individual scenario draws are not independent real
franchises; such intervals must not be treated as real-world confidence.

Benchmark --matched-career-supply matches the career model's raw opening
and rookie entry rows; the simple benchmark still lacks preseason awards
and native club/FA slot constraints. Comparable rating-score targets only;
not a proof of same mechanics or interchangeable flow metrics.

Measured same-seed sensitivities, 30-year path zero:
- Calibrated absolute target: 123 missing slot-years / 3,820 restored FA
  player-years / 0 forced mandatory club slots.
- Unforced FA: 6,958 missing slot-years across all 29 markets, 0 restored
  FA / 10 forced mandatory club slots. Removing restoration is not viable.
- Continuity: 23 missing relative to the continuity target, 2,989 restored FA
  (14.65%), 0 forced mandatory club slots. But 4,855 absolute-reference
  missing slot-years and 1,319 surplus slot-years: lower apparent shortages
  largely reflect a smaller stock target. Do not adopt as default.

Keep calibrated absolute supply as the baseline, preserve both sensitivities,
and do not claim supply bias is solved. The same-raw-entry benchmark remains
inferior on conditional holdout rating scores (normalized MAE core .919,
positional .742, bands .275 vs career .502/.260/.158); retain it only as an
independent diagnostic.

Verification: 13 automated selector/protocol tests passed. All four
prospective smoke trajectories completed (two calibrated, one restoration-free,
one continuity). No production challenger, 12-path screen or finalist bank
was run. Original pre65 training cache unchanged.

## Independent candidate screen (Trial66 and Trial67)

Run user entrypoint: python -B prospective_screen_bank.py --workers 6
 --output "<new Madden-root bank JSON>". Shared pinned parent trajectory
per case; 12 cases, exact FA768 absolute regime, fixed pre65 cache,
no combined challenger. For each candidate report:
python -B screen_review.py --input "<bank stem>-Trial66.json"
 --output "<new Madden-root Markdown report>"

The 36 30-year trajectories completed in 196.2 seconds, 0 failures.
Six workers each fit once; BLAS threads capped at one to reduce oversubscription.
The two independent hash-pinned hypotheses were declared before simulation:
DE age<29 90-94 to club95+, minimum 4pp reduction (one of 21 actual eligible
opportunities); QB age29-31 90-94 remaining club90+, minimum 20pp (one of
five actual opportunities). Fixed-input measured lever reductions were
14.29pp and 40pp, respectively. No primary threshold changed after results.

DE T66: 3/12 significant paired directional wins across both late windows,
8/12 positive in either magnitude at both horizons. Pooled transition
13.61->9.05% at Y15 and 13.19->8.40% at Y30. Final-five DE90+ count
14.27->8.84 / 13.16->8.68. First90 emergence 63.42->47.00 at 30 years,
global95+ 15-year late 27.89->25.56 [outside 26-34]. Guardrails fail.

QB T67: 5/12 meaningful paired wins, 9/12 directional positive at both
horizons. Pooled transition 72.29->35.09% at Y15, 67.05->43.24% at Y30.
Late QB90+ 5.82->4.73 / 6.43->5.18. First90 emergence 26.50->26.42,
top10 final-five under28 share 39->48%, but QB95+ 2.13->1.45 and
age/envelope guardrails fail. Both independent arms rejected; no finalist
bank or combined candidate, and no game installation.

Future hypothesis: QB is the more promising targeted mechanism, but
narrowly preserving 95+ viability matters. Prefer a new preset that
targets age29-31 and 90-94 OVR maintenance only, if a direct compiled
effect can be demonstrated; gentler indiscriminate aging risks reducing
the primary directional effect further. DE broad practice taper suppresses
first90 emergence; do not promote. A narrower near-elite lever could be
assessed independently with a fresh preregistered bank, rather than
post-hoc changing thresholds or installing either failed candidate.

Reports under Prospective Candidates/Trial66 and Trial67 include the full
league-band monitor, grouped positional90+ counts, first-90 outcomes,
maturity and age metrics, specialist populations separately, drift,
uncertainty, and every paired primary transition. Final audit-reference
copies compare RAT07 league shares with its measured 2026 opener instead
of the path-specific diagnostic ref used in the frozen screening gate.
Offline outputs do not certify actual team cap, full season statistics,
position-role-level attribute distribution, roster legality, or live
stability. The conditional forecast has only one earlier FA768 source.
