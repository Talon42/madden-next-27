# Automatic rookie signing and preseason capacity (research only)

Question: can the existing fixed four-year offers be automatically accepted
for user-owned clubs, while retaining Sign Draft Picks, genuine cap charges,
and ordinary CPU activity? Do not remove the offseason task or change the
55-player ceiling.

## Observed scope and evidence

Relevant audit gates: ROS-01, ROS-02, CAP-03, CAP-05, MKT-02b. Existing rookie
price source is Source/RookieScale.h and PickPrice in RookieScaleTrial.cpp.
The current installed runtime SHA256 is d90b334085a8ff2d4d830021ae6d4d10f753741dff26e87da109a58ce445df29.

In the archived CINSigningTrace2032 03BeforeMarket.fra, 221 of 224 uniquely
selected rookies signed with their drafting team, two had been signed and
cut, and one had not signed. The single unsigned CIN OVR73 pick had 45
players on the roster and $638,032 room after signing; size was not the
obstacle. 05AfterMarket had 206 retained, seventeen signed-and-cut,
and the same unsigned player. Alternate 2032 market snapshots each had
212 retained and twelve cuts, no unambiguous unsigned player.

At Week 1 of 29 SIM048 generated classes, 6,225 of 6,496 nominal pick
slots had an identified current contract and 230 had a prior club; 37
were ambiguous, four missing. SIM051 (14 classes): 2,998 current and 114
known prior-club out of 3,136, seventeen ambiguous, seven missing.
Duplicate/ambiguous draft slot labels are not evidence of unsigned picks.
The direct DRPL records, rather than PDRO/PDPI alone, establish identity.

Native 55-player array at VA 6E9420 clears 55*4 bytes (6E9502)
and truncates at 55 (6E95FC/6E963F/6E9696). It has fourteen callers,
including UI, signing, roster and franchise logic. Native offer limit
72F8CD is count+1 <=55; FA 72B863 and other checks are independent.
A 60-player offseason limit is not safely achievable by changing a
single comparison. There is no confirmed separate 53 regular limit.
User declined offseason cap exemptions: preserve the actual cap and
existing cut penalties at every stage.

## Verified static routes

Source is the stock Patch 6 decrypted text capture referenced by
Player Progression/Native Research/native.py (text SHA256
71629155da1f3f07d1f9d0698216883abcb178c61fa063d21dc652f4e7d8e208).
Addresses are virtual addresses in the verified 0x400000 image.

- SEAI SEWT175, SEWN22 is offseason. MOIN MCSA19 is NFL Draft; MCSA20
  is Sign Draft Picks. Native phase dispatch 778E20 uses stage-indexed
  callback arrays (19 = 8D9A0C, 20 = 8D9A30). Simulated stage 19
  transition 779720 sets MCSA20 and invokes 737AD0; stage 20 setup
  callback 778D80 also invokes 737AD0. 778DC0 finishes stage 19; it is
  NOT the desired stage-20 opening hook.
- 778D40 closes stage 20, calls 74B580, 731D60, and 7381D0, then updates
  MOIN to finalize stage20. 731D60 invokes 730290 to sign CPU-delegated
  rookies and 72E860 to release remaining draft-pool players.
- 730290 enumerates DRPL joined against PLAY.TGID1015, checks actual
  drafted team and HC CFDP, uses existing fixed price quote return
  730414, then contract/cap and roster checks. Existing CPU release
  calls at 7304A4 (6EA210) and 730507 (6E9DA0) must not reach a
  human-owned club because the proposed feature never auto-cuts them.
- 72F770 is the read-only native rookie offer validation: status 1
  acceptable; status 0x11 cap; 0x12 roster. Native negotiation
  72FAB0 first deletes/replaces the SORD offer then inserts accepted
  terms; 72FB60 reads SORD and calls 72C170, the same signing function
  stock CPU uses. The stock signing function updates PLAY and contract
  ledgers and does not discard the DRPL pick row. The "Our Draft Picks"
  UI separately queries all club DRPL rows at 5584BA, independent of
  active club, so the draft identity still exists. Actual Sign Draft
  Picks UI rendering of the signed status and ratings still requires
  native verification.
- Critical discovery: returning failure from 778D40 is too late.
  Its outer dispatch callers 775B20/776F70 execute substantial cleanup,
  commit (6B67C0), and stage finalization even when it fails.
  Do not hook a late error return or invent a status code. A safe
  actionable prompt must be proven at an earlier UI advance/validation
  seam that has not yet entered these transaction teardown paths.

## Proposed narrow policy

At verified entry of MCSA20, and at safe re-entry after loading the
same stage, enumerate actual unique DRPL.DPNM 0..223, DRTM 0..31 and
PLAY.PGID. Restrict to independently verified human CFUC ownership
and currently unsigned TGID1015, no conflicting SORD offer. Leave
CPU-owned behavior untouched. Use PickPrice and normal native offer
validation/acceptance, four years, no edits to roster capacity, cap,
bonus, dead money, user control or draft identity. Re-read cap and
headcount via the existing validator after every accepted pick.
Never retry unknown or partially committed state; inspect persisted
team, term, schedule and DRPL first. Already-signed rows must remain
visible and unchanged on every repeated screen entry.

On advance, only after the user initiates it, retest remaining
unsigned picks. If real cap or size blocks them, preserve the current
task and use native actionable roster/finance resolution. No silent
release, forced signing, artificial cap, or automatic human-team cut.
The existing stage-20 delegated CPU path must not bypass this rule.
This advance gate is not yet bound to a proven safe native UI seam.

## Verification status

Offline behavioral proof: py -B "Franchise/Budgets/Research/rookie_signing_policy.py"
from the repository root. It exercises stage scope, human-only
eligibility, exact native status routing, duplicate detection,
sequential revalidation, already-signed idempotence and the intended
advance gate. It cannot prove the actual UI or game transaction.

## Exact stage-20 UI candidate

The installed decoded UI archive group 16/member 14 has 841,721 bytes,
SHA256 239aab9b8d57226002782af695ec935a0c327d321e0da59cf1b65a84ea3f2283.
Its advance controller calls native VM dispatch ID 0x80000017 at
scene offset CC760 -> 641090 -> 6406D0, the unsigned, unassisted
draft-pick predicate. The warning already offers Cut Remaining,
CPU Sign and Cancel. The two destructive warning paths at CC7D1 and
CC80A call VM ID 0x80000016 -> 6407B0, which writes temporary CFDP
for CPU signing or advances without signing. Both would then move to
the next scene. Native Cancel at CC831 instead restores/refreshes the
current scene. The separate all-signed confirmation starts CC846.

The optional candidate in Source/RookieAutoSign.inl hooks only the
predicate caller 6412DD return address 6412E2, before any prompt or
transaction closure. At actual Sign Draft Picks scene opening the
shared scene loader calls eligibility and, only after the exact
decoded SHA and opcode-guarded clone succeed, activation. It signs
eligible user-owned picks in draft order using fixed PickPrice,
stock 72F770 legal validation and 72C170 (identical normal signing
core used by manual and CPU acceptance). It verifies actual persisted
player terms/current charge/payroll before signing the next pick.
No phantom SORD offer, direct roster/payroll or control writes.

RookieAutoSignScene.h changes the warning to one Cancel button and
two lines: "Draft picks need cap room or roster space." /
"Make room and try advancing again." Both old destructive ordinals
also branch to the original Cancel, even if an older ordinal is
returned. Normal all-signed Yes/No is byte-identical. The native
stage20 display cursor 640930 -> SQL 838160/8380B8 includes every
record of that selecting club, regardless of PLAY current team.
640CA0 uses TGID !=1015 for signed status; 640D20 opens player
contract information. Contracted picks remain in DRPL.

C++ regression against the exact decoded scene passes: only 87
bytes change, exact Cancel destinations, original normal path, stale
size/opcode rejection. The actual policy source compiled against
mock native callbacks passes cap, full55, retry, idempotence, pending,
ambiguity, CPU-owned untouched, delegated human, phase scope. The
full isolated runtime build preserved the 33 other d90 release
objects. Exact static receipt is stored in Gameplay/Build Output/
Rookie Auto Sign Shared Loader Integration/Rookie Auto Sign Static
Verification.json.

Important scope: the interactive Sign Draft Picks advance and
simulate-rest-period are guarded. An engine simulation that never
opens this scene is still stock; its 779780/730290/72E860 route may
release unsigned players, and has not been independently proven as
a user-accessible bypass or patched. Unusual CPU-owned unassisted
coaches, invalid/missing picks, or mismatched scene/hash fall back
to stock. Native UI operation and end-to-end saved accounting have
not been tested. No game launch, installed files, installer staging
or actual franchise save changes were done by this research.

Before release, validate a legal complete class, insufficient cap
and full55 cases, manual correction/retry, repeat open/reload,
multiple human-owned teams and CFDP on/off, normal CPU market order,
unchanged cap/dead money and no user cuts. Native tests require
Jacob's explicit "launch the game and test" permission.
## Dynamic cap and roster warning

On every attempted advance, after retrying legal signings, read all
remaining actual picked rookies and sum each club's exact fixed
first-year charge from PickPrice, 704D30 base schedule and bonus/4.
Native 713CD0 reads SLRI.SCAD and SMAD and rounds cap to the nearest
SMAD unit ($10,000). Thus the minimum native cap relief is:
max(0, TEAM.TMSA + sum remaining current charges - rounded cap)
times SMAD. Required roster space is max(0, native team count +
remaining picks - 55). No cap, rookie price, contract or roster rule
is changed. The warning updates the first affected owned club only;
multiple owned clubs are handled on successive fresh advances.

Example outcomes are "CIN: clear $500,000 cap room." or
"CIN: clear $0 cap room." and "Roster slots needed: 2. Retry."
All remaining picks for that club are included, not only the next
one. A manual roster release changes the next warning based on
fresh native ledger data. The team abbreviation is read from TEAM.

The cloned UI descriptor and both string pointers must be fully
relocated to the exact live scene allocation, the patched Cancel
branches must still match, and VirtualQuery must prove writable
committed memory for the entire scene. Only the two existing bounded
text payloads are updated. No object or descriptor writes. Unknown
price, missing identity, read/relocation mismatch or unrelated
native rejection retains a generic safe Cancel warning rather than
inventing a financial amount.

The revised C++ tests exercise actual policy source with mock
native reads, 500,000 exact shortfall after one prior acceptance,
roster-only $0/two slots, retry and clear, large numeric formatting,
native nearest-$10k rounding, exact relocated scene updates and
rejection of unrelocated/stale descriptor pointers. Both tests pass.
See Gameplay/Build Output/Rookie Auto Sign Dynamic Warning
Integration/Dynamic Rookie Warning Static Verification.json for
source/fixture/executable hashes and test output. This is static
evidence, not proof of real in-game rendered dynamic text.
## Revised Sign All UX (offline candidate)

Manual test of the earlier warning confirmed three controls remained
visible despite the count argument. The cause is the three non-null
button labels; the stock single-button popup at scene offset CCCBA
uses literal zeros for both unused label arguments. The new warning
copies that stock shape and routes every dismissal to native Cancel,
retaining the original advance confirmation and both defensive
destructive-branch cancellations.

The warning now changes the native descriptor lengths to the actual
un-padded strings (e.g. "$13,540,000 CAP ROOM NEEDED TO SIGN DRAFT
PICKS"). It omits the zero-shortage line entirely; single shortage
uses a true null second body argument, rather than padded/empty text.
Both amount and roster counts retain the existing native ledger
calculation. Team name is no longer displayed. Centering and
vertical placement are delegated to the stock popup geometry and
require visual verification.

The Sign Player action in stage 20 now branches from CCC18 to the
bounded appended Sign All confirmation. It uses native Yes/No with
"Continue to Sign All Players" and stock labels. No explicitly jumps
past the signing dispatch. Yes invokes the selected-team action
rather than entering the individual contract screen. Exact native
team selector 6408F0 / 6412C6 records the current owned club before
the confirmation; 640D20 / 641287 revalidates the same selector
and ownership after Yes. The highlighted row is not used to select
the team. Normal compliant auto signing at opening and advance is
unchanged. Other human clubs are untouched by the explicit selected
team button, and a CPU-owned club retains stock CPU-assisted handling.

Static C++ tests pass exact one-button null arguments, one/two-line
format, original Cancel, ordinary advance, explicit Yes/No routes,
stale pointer rejection and selected-team-only policy. The compiled
candidate is not evidence of actual UI frame execution; manual test
must verify Yes, No, warning dismissal, return-to-list refresh and
rendering, plus no cuts or unintended contracts. See Gameplay/Build
Output/Rookie Auto Sign Dynamic Warning Integration/Rookie Sign All
UX Static Verification.json for exact source and executable pins.
## Native warning dismissal correction

Manual test of the previous UI candidate displayed the intended
centered amount and one Cancel but crashed on dismissal. Windows
error reporting/minidump showed c0000005 at native VA 6E57CA,
VM opcode 0x55 indirect pointer read; the exact failed later scene
continuation is not retained in the minidump. The earlier direct
jump had the same symbolic stack height but changed the native modal
resume address and skipped its stock result-choice dispatch.

The revised Warning popup uses the actual stock titled one-button
shape, literal-null unused labels and a null second body when only
one shortage is present. Native opcode 0x6A is a true no-op as
verified in the native dispatcher table. NOP padding before the
modal instruction keeps the original dispatch VA/scene offset
CC7B7 and exact return IP CC7B9. The original result store,
conditional branch instructions, stock Cancel callback CC831 and
method return remain at their original addresses. Only the two
old destructive compare immediates are changed to impossible
positive ordinals, so real Yes/OK/dismiss/Escape values all take
the same original Cancel path; defensive branches also prevent
unexpected values reaching release or temporary CPU signing.

The native interpreter at 6E4A32 dispatches through table 6E6274:
41 duplicates top, 42 pops one, 1A reads indexed stack slot,
1B stores value and removes value/index, 36 compares then removes
one, 3F consumes result/displacement, 40 consumes displacement,
43 pushes return IP and 44 consumes it. The Sign All native
one-argument call requires two cleanup pops; the method then has
three local slots, not four. Both No and Yes/refresh endings now
use three pops before the caller return. Scope-specific scene
string descriptors 272 and 275 now show Sign Players.

The executable symbolic VM regression runs the actual patched
bytecode from the original warning method entry, models native
popup/dispatch completions, and checks the original scene pointer
passed to Cancel/refresh plus correct caller return IP and stack
depth. Five representative actual dismissal ordinals and ten
Sign All Yes/No/dismiss success/failure outcomes pass, alongside
cap/roster/both display and existing finance-policy tests. Native
visual spacing and actual crash recovery still require a manual
in-game retry. Source/scene/test pins live in Gameplay/Build Output/
Rookie Auto Sign Dynamic Warning Integration/Rookie Popup Return
Static Verification.json.
## Explicit human signing and stock list refresh (supersedes automatic entry/advance above)

User confirmed the batch button accepts all eligible picks, but old list
cells stayed Unsigned/?? until a rookie row was clicked. The exact stock
list-rebuild routine CC489 opens the current DRPL/PLAY native query via
80000010 -> 640930. It retains team/filter scene fields +98/+94 and the
current sort globals 8C6020/8C6024, refreshes row count and invokes CC5BA,
the same renderer used by stock row-click callbacks CD76B/CCE5F. Its
native row renderer 640F70 hides ratings while TGID=1015. The batch-return
path now invokes CC489 directly, followed by the existing CC8C9 dropdown
refresh, both with the same verified one-argument scene pointer and exact
caller cleanup. Native list rebuild can select the first visible row.

The Sign Players confirmation uses a stock titled single-line two-button
shape (group16/scene15 EB8F6), scene-local title Sign Players and existing
body Continue to Sign All Players. Native Yes/No ordinals are unchanged.
User-owned teams no longer sign at scene opening or advance checks:
opening only arms the scene, and the interactive advance gate reads all
picks and owners without signing. If required picks remain, it reports
the exact cap/roster shortage, or when both are sufficient, instructs the
user to use Sign Players. Only an explicit Yes on the selected-team
button calls the native signing policy. The stock CPU path is unchanged.
The ordinary interactive task remains in place and no user picks are
released by its warning. Direct simulation paths bypassing the scene are
not changed or represented as covered. Both focused offline suites pass;
manual in-game verification of the stock list rebuild and layout remains.
See Gameplay/Build Output/Rookie Auto Sign Dynamic Warning Integration/
Rookie Explicit Signing and Refresh Static Verification.json for pins.
## Complete-batch affordability gate (supersedes sequential partial signing)

Manual testing showed roster49 with seven picks signed six, leaving one
unsigned. The selected human team now plans every remaining valid pick
before committing, using the identical PickPrice and 704D30 native base
schedule with per-year bonus. Aggregate first-year cost plus current
TEAM.TMSA must fit the rounded actual cap, and existing PLAY count plus
remaining picks must be at most55. Otherwise it signs zero and displays
the full shortage. Native 72F770 individually validates each offer
before any write; current cap/payroll/count and all quotes/identities
are rechecked before signing. Existing signed picks are excluded. The
native 72C170 contract core makes separate writes to PLAY and auxiliary
tables, ownership and news; a complete rollback of unforeseen native
mid-commit I/O failure is not established. Stop and report such errors,
never release or mutate accepted contracts to pretend rollback. This is
an all-or-none deterministic affordability/legality preflight, not a
crash-atomic transaction. CPU, task opening/advance, popup and list
rebuild are unchanged. Focused tests verify cap3/7 and roster6/7 and both
reject without signatures, legal7/7 exact limits, previously partially
signed saves, last validation failure, pending/invalid/duplicate IDs and
roster64 safeguards. Native manual testing remains pending; see Gameplay/
Build Output/Rookie Auto Sign Dynamic Warning Integration/Rookie Complete
Batch Static Verification.json for exact pins.
## Confirmed Skip All Offseason Tasks

The Coach Management option controls COCH.CFDP. Stock 730290 queries
this setting at 7303CC; 0 bypasses signing, and the subsequent 72E860
cleanup releases unsigned rookies. The stock CPU-assisted branch can
also seek roster/cap relief, so toggling CFDP globally is not a safe
replacement. The native CPU path and stored settings remain unchanged.

The exact Offseason Schedule scene16/8 Accept loop calls native ID3 at
4EDC3, before the current task's native phase close. The guarded scene
uses previously unused dispatcher IDs 13/14, scoped to this accepted
loop, to check the actual phase. At MCSA20 it applies the same complete
batch preflight to every human club before any acceptance. All eligible
user contracts must fit together; no automatic cuts or salary change.
When blocked it shows the exact shortage, does not call native ID3,
and returns to the real current task through the original stock refresh
and method return. It temporarily changes only the dismissed Skip All
confirmation/stage note descriptors, restoring both exact stock labels
when the warning returns. Direct native full-season simulation routes
that bypass the schedule scene are still stock; a safe pause before
irreversible cleanup is not proven for those routes. Scoped manual
Sign Players and its advance protection remain unchanged.

All three focused x86 tests pass, including exact stock schedule VM
branch, 15 warning dismissal combinations, original caller return,
current stage selection, actual callback with relocated scene and mocked
DB, collective multiuser preflight, explicit selected-team and all prior
batch cases. No native game execution; manual confirmation remains.
See Gameplay/Build Output/Rookie Auto Sign Dynamic Warning Integration/
Rookie Confirmed Skip All Static Verification.json for source/test pins.
## Coach Management presentation correction

The obsolete Sign Draft Picks management row is moved beyond the viewport and its callback is inert. Fill Rosters occupies its former position. All eight native children and the full object graph remain initialized; deleting the child caused a native UI crash and is not a supported method. Existing human all-or-nothing signing and CPU policy are unchanged. Keyboard focus at the hidden row is not asserted here.
