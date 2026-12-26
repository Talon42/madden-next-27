Coach philosophy aggression - US Patch 6
========================================

Question

What do COCH.COTA (offensive aggression) and COCH.CDTA (defensive
aggression) control in quick simulation and played games? Addresses
below are virtual addresses (VA); subtract 0x400000 for the RVA. All
findings use the verified decoded executable in Franchise/Player Progression/Native Research/native.py.
Stock COCH stores unsigned 7-bit COTA at bit 184 and CDTA at bit 177;
COTR/CDTR/CRBT are 7-bit too. COPS is 2-bit. The supported slider
range is 0..100; the 7-bit storage can represent up to 127. The native
gameplay loads below do not saturate out-of-slider input to 100.

Mechanic reference

Setting  Function / VA         Confirmed effect                  Mode       Confidence
COTA     40786B                 Red-zone run/pass bias            Quick sim  High
COTA     40797C                 Conditional short-yardage go      Quick sim  High
COTA     4048C3                 Two-point attempt selection       Quick sim  High
CDTA     40845F                 Loaded; no execution read found  Quick sim  High (load)
COTR     407816 / 518FE0        Baseline run weight / group bias  Both       High
COTA     51777F / GAMEDATA 44h  Offensive category selection      Played    High
COTA     script 015Eh,016Fh     PAT vs two-point decision         Played    High
COTA     script 01F5h           PAT vs two-point decision         Played    High
COTA     script 06D7h..530Bh    Situational play group / risks    Played    High
CDTA     5177F5                 Context loaded; no rule reads     Played    High
Both     554FC0 / 555160        Coach philosophy read/write       UI        High
Both     56DCA0                 Team template -> coach copy       Franchise High
Both     5588B0                 Philosophy description query     UI        High (query)

Quick simulation - loading and lifecycle

408580 initializes both teams via 408310 (calls at 4085AD and 4085BF).
ESI = game base + team*0x251C + 0x24. Game base 0x8E6A20 in this
entry. 4083A0..4083C2 pushes team ID and COPS=0, five destinations,
and SQL 0x80A840 to 6B5EB0:
  select COTR into ? and COTA into ? and CDTR into ? and CDTA into ?
  and CRBT into ? from COCH where TGID = ? and COPS = ?

For stored integer 0..100, A(p) = floor((255*p+99)/100).
4083C7..40845F multiply by FFh, add 63h, signed divide by 100 via
51EB851Fh, and store. No explicit clamp or SQL-return branch before the conversion. The
mechanics below assume a valid unique head-coach row.

Field   Team offset   Loader offset   Store VA   Working value
COTR    +50h          +2Ch            4083EB     256-A(p) (run weight)
COTA    +54h          +30h            408416     A(p)
CDTR    +58h          +34h            40843B     256-A(p)
CDTA    +5Ch          +38h            40845F     A(p)
CRBT    +60h          +3Ch            SQL output p (0..100)

Team offsets refer to game base + team*0x251C. Absolute aggression
addresses for these two contexts are 8E6A74/8E6A7C and 8E8F90/8E8F98.
They are distinct from zeroed state fields at 408550/408559, where ESI
still points 0x24 bytes into the team. 40A870 calls 4076B0 to select
an event, then 40A6A0 dispatches 2=pass (409400), 3=run (40A570 ->
408650), 1=punt (406D70), 4=FG (4072F0), 5=PAT (407100), 6=two-point
(407260). This is the shared sim path for both team indices. No user
controller or coordinator check occurs in the three aggression gates.

Quick sim - run/pass decision (407816..407905)

Symbols: D = zero-based down (+4A6C), Y = yards to go (+4A88),
F = signed field position (+4A84, -50 is opponent goal, +50 own goal),
Q = quarter/period (+4A7C), L = remaining seconds (+4A80),
S = offense minus defense score (EBX, 4076B0..4076DD),
Z = scoring-zone drive flag (+4A90). 403B70 sets Z when F < -30
and credits tsoz/tsdr; 403C8E and 40A7F6 clear it on change of possession
or restart. It is a latched flag, not simply current field position.

R = 256-A(COTR). On the normal selection branch:
  D=0: R += 25
  D=1: R += 63-10*Y
  D=2: R += (3-Y)*(25 if Y>=3 else 20)
  if Z: R += trunc(signed_random(128-A(COTA))/6)
  if F < -39: R -= 22
  if F > 40: R += 128
  if S > -35 and Q in {3,4}: R += S
  R = clamp(R,25,230)
  if rng(256) < R: event=3 else event=2

40786B reads COTA; 40786E..40788A subtracts it from 128, calls
403B40 and divides the signed result by 6 (2AAAAAABh). 403B40 uses
698620 with bound abs(n), then negates the draw for n<=0. For n=0
result is zero (698652 loads 0.0). Thus greater aggression reduces run
weight inside a scoring-zone drive, with random magnitude; 50 is zero.
4078BC..4078D0 clamps to 25..230, and 4078E1..4078FF compares
0..255 to R. The probability conditional on R is R/256. Other play
selection branches bypass this formula. It is not a pass-depth control.

Quick sim - alternative decision (40793D..407BBD)

40778E routes here when D>=3, Q=2 and L<15, Q>3 and L<15 and
-3<=S<=0, or Q=5 and F<-27 with rng(256)<-5*F. This includes
late-clock earlier downs. Event starts as 1 on fourth down, 2 otherwise.
407949..4079C7: when Z and Y<5 and S<-3 and Q<4,
  T = clamp(A(COTA)-32*Y,3,253)
  if rng(256)<T: event=3
40797C is the COTA read, 407980..407996 shift and clamp, 4079A5..4079BD
perform the draw and choose event 3. It is a conditional decision to
run a scrimmage play in place of the initial punt/pass choice. The
probability of this intermediate branch is T/256, not final fourth-down
attempt probability. Independent subsequent decisions can override it:
  if F<5 and Y<4 and rng(100)<125-35*Y: event=3 (4079C7)
  if -18<S<0 and Q=4 and L<300 (407A06):
    if F<-17 and (S>-4 or -7>S>-11): event=4
    else if F<-17: event=3
    else if rng(256)>=8*Y: event=3
  if event=3: if rng(100)<20*Y: event=2 (407A6D)
    then credit fourth-down attempts if prior event/down flag permits.
  else if F<-10: kicker selection / FG and late pass fallback
    (407AE2..407BBD). If F<-27 set event=4 directly; otherwise
    compare rng(256) to clamp(KAC,0,255)-34*F-518 and set event=4 on
    success. On failure a separate rng(100)<50 can set event=2.
The kicker threshold is from 407B40..407B68, the selected player word
+1Ch clipped to 0..255 (KAC in Sim Stats kicking research). It is
separate from COTA.

Quick sim - two-point decision (404860..404961)

407771 calls this when event=5 (PAT selection); on true sets event=6.
The function uses S and Q, and converts the working aggression back to
P=floor(100*A/255). 4048C3..4048DB implements this with multiply 100
and signed magic 80808081h. Let M be score margins from table 894770:
  -16,-13,-12,-9,-5,-2,1,5,8,12 (255 sentinel).
  if S in M:
    x = P-50
    if Q==4 and x<0: x=0
    T = 30*Q+x-20
  else if S==-1 and Q==4: T=trunc((P-50)/3)
  else: T=trunc((P-50)/40)
  T=clamp(T,0,100)
  return rng(100)<T
4048E5..404902 is the listed-margin case; 404904..404931 the two
unlisted cases. 404932..40495E clamps and compares. COTA changes the
choice to attempt two, not the conversion success rate (407260 uses an
independent 45-of-100 gate). No player trait, difficulty or playbook
input in this particular choice.

Examples (native intermediate probabilities, assuming eligible branch)

COTA p                           0       25       50       75       100
A(p)                            0       64      128      192       255
P converted back                0       25       50       75       100
Zone run-weight delta         0..21   0..10      0     -10..0    -21..0
Short go gate T at Y=2          3        3       64      128       191
Short go gate % at Y=2        1.17     1.17    25.00    50.00     74.61
Two-point listed S, Q=1 %       0        0       10       35        60
Two-point listed S, Q=4 %     100      100      100      100       100
Two-point S=-1, Q=4 %           0        0        0        8        16
Two-point unlisted S %          0        0        0        0         1
Played context signed word      0       25       50       75       100
CDTA quick context              0       64      128      192       255
CDTA played context             0       25       50       75       100

CDTA and interactions

A linear disassembly with skipdata from 403000 through 40A900, literal
field-tag and SQL cross references, and exact absolute address searches
found only the three COTA execution reads above in the quick-sim core.
No semantic read of CDTA(+5C) or CDTR(+58) established there.
The alternate loader-relative offsets +30/+34/+38 were examined too.
Quick-sim reads at 40946D/409A33 (+30) and 40870E (+34) use TEAM.TRDB
and TRDL from the separate query 80A8D0, not coach aggression. 404782
reads a player word and 4081D3 builds a selection table from team+90h. The loader
writes both, but this is insufficient to declare them dead across all
indirect addressing or initialization paths. No evidence of a CDTA
blitz/coverage/pressure adjustment in quick sim. COTR and COTA combine
additively in the red-zone run weight; CRBT separately builds HB slot
weights at 408060..4081D0. Sum eligible position-1 depth-0/1 HB
weights, multiply by CRBT/100 (integer truncation) for depth 0, with
the remainder assigned to depth 1. Package and availability modify
which athletes are used. Changes to events affect usage, clock, score
and subsequent RNG. No direct COTA/CDTA interaction verified with CRBT,
CDTR, individual player ratings or formation. 4081FD uses 514C70 for
base-front personnel, separately from the aggression fields.

Played games - separate context and script engine

517810 constructs a decision record (signed 16-bit slots including
score/difference, down, distance, game context, random values and player
context). 517B30/34 initialize record +3A/+3C to 50. The offensive
callback 517B80 and defensive callback 517BD0 both invoke 517680 for
argument modes 0 and 2 (517BC8/517C1F); mode 4 takes other paths.
517680 builds native DB descriptors using COCH and COPS=0, TGID from
470AC0. COTA tag at 517719, 5296B0 returns current offense side from
[910A20]+48; 517775 calls 6B7720 and 51777F stores the result word at
[ESI+3A]. CDTA tag at 51778B; 5296C0 returns opposite side (xor 1),
5177E7 calls 6B7720 and 5177F5 stores at [ESI+3C]. Default output word
is 50 before each lookup; there is no multiplication or clipping here.
No coordinator value is requested. These context values are offensive
team COTA and defensive team CDTA in the same decision record, independent
of which callback constructed the record.

5155D0 -> 51564C loads a resource (index 44h), registers context pointer
[90FD74]+162ACh and callbacks 517C70/517EA0 via 5186C0.
5188C0 (offense) and 518940 (defense) call their context callbacks via
90FD84/88, take indexed rule pointer from [90FD8C]/[90FD90], call VM
5180B0 at 518902/518982, then 518450/5185C0 interprets its result.
51892D/5189AE copies 22 dwords of completed context, including both words.
Direct callers include 44CC40/44CCAB and 460474/460462, among others.

The VM has arbitrary signed word access; fields are slot indexes
0x1D and 0x1E. At 518140..51815C and 51817A..518193 an operand's two
high bits=10b selects [context+2*(operand & 0x7F)]. Encodings 9Dh and
9Eh therefore refer directly to aggression. 5181AB dispatches comparator
by opcode via 814298 (0/1 equal, 2 <, 3 >, 4 <=, 5 >=, 6 != at
518050..5180AB). 5181F4 and 518296 also read indexed variables; 51802C
is another general operand read. Results +52/+56 drive callbacks for
selection (518450/5185C0). This establishes an input path and a possible
indirect consumer; whether a specific loaded rule reads these indexes
must be established from the bytecode or an executed trace.

Rule data and complete aggression operand census

51564C calls 6AC960 with resource index 44h. 5B32BD calls 5155D0
with the archive handle retrieved by 5B4750 from global 92AC08+10.
5B4750 is a generic accessor. The decoded capture has vtable 829F48
at 92AC08, initialized by 5B45B8; the loader at 5B4573 opens
GAMEDATA.dat (string 8B47E8), stores handle at 5B4582. This resolves
the archive identity independently of its matching bytecode structure.

Both verified stock and installed GAMEDATA.dat have SHA256
17b53274d0ac18a31be6282fa8412a4eef9c11d89123e6a4b59b8d6ea97cd8e6.
DIR1/COMP/DATA start 80h/300h/580h; member 44h has offset 252200h
relative to DATA, 29,994 bytes, codec 0 (uncompressed); SHA256
87600834575d0b457039ba509fa4110caef77bc229a84c2af3e94983b8d4daa6.
The ten big-endian relative pointers at its start are relocated by
518717..51889F (five offense, five defense). Entry offsets and counts:

Entry  Side       Offset  Instructions  COTA tests  CDTA tests
0      Offense    0038     4229           56         0
1      Offense    54A4        2            0         0
2      Offense    54A6      116            0         0
3      Offense    577D      267            0         0
4      Offense    5EDA      219            2         0
0      Defense    63D6      709            0         0
1      Defense    6D35        1            0         0
2      Defense    6D36      170            0         0
3      Defense    6F84       43            0         0
4      Defense    7147      194            0         0

All ten bytecode ranges have been structurally decoded to their exact
boundaries. 62 raw 9Dh bytes comprise 58 actual COTA predicates and
four sound operand bytes (1555,2C93,3E18,5021). All four raw 9Eh bytes
(1561,2C9F,3E24,502D) are sound ID low bytes, not CDTA operands. The
opcode 7 handler at 51833F writes sound ID to +54. No CDTA reference
in comparisons, switch selectors, other operands or any defense entry.
This demonstrates that the loaded CDTA has no effect in these native
played-game rule decisions. A review of the 29 direct calls to 5188C0/518940 found no semantic
read of copied +3A/+3C in the immediate return paths. 5521E7 copies
the record but checks the result +56 at 5521F5; 5A4B52/5A4BB2 copy
and test +52/+56 for outcome, not the aggression words. Separate
downstream code could still read copied context or use a different path; a global absence claim would
require tracing those. The direct executed code and data do not support
any CDTA setting effect on blitz, coverage, pressure, risk or selection.

Offense entry 4 has two tests (6039 and 62CD): v5<29, v26=1, v6<4,
COTA>60, with v19=2 or 13 and v24=-3, returning play code FFh (604C,
62E0). But callback 517B80 takes mode 4 to 5174D0 instead of 517680;
517810 has just initialized COTA to 50 at 517B30. 5174D0 populates
post-play slots and does not write +3A. In normal entry 4 invocation,
these two tests are unsatisfiable by the slider; this matters when
distinguishing static presence from live effect. FFh is a special
result (5183F0 dispatches callback 6 via 518411 when slot +4E=FFh).

Played offense entry 0 - exact predicates

Script locations below are offsets from the resource, not executable
VAs. Native interpreter IF opcode 1 at 518123 uses conjunction of n
comparisons and a signed big-endian relative skip from the opcode.
Comparison operands (9D=slot29) are decoded by 518158/51818F;
5181AB dispatches comparator. If false, 5181C3 jumps over the body.
A category return is opcode 4 (518380), returning type 1 and category
byte. First matching terminating return wins. Earlier siblings may
return before a listed gate; the ranges and conditions below preserve
all local/outer predicates, and the decoder reproduces the full
ordered tree including earlier exits and other category alternatives.

Variables (signed words; slot number = offset / 2):
  S=v2  offense-minus-defense score (517866..51787F, 529AC0).
  D=v3  game down/state (517883, 529470), normal downs 1..4.
  Y=v4  trunc(first-down line minus ball; 517994..5179AF).
  F=v5  trunc(50 minus ball coordinate; 5179B3..5179CF), yards to goal.
  Q=v6  period (5179D3..5179D8, 4286D0).
  L=v7  current period clock (5179DE..5179E3, 428780(1)).
  v8,v9 start with that same clock; v9 adds 3,2,1 regulation-period
  lengths in Q1,2,3 respectively, otherwise 0; v8 adds one period
  only in Q1 (517A00..517A80). Thus v9 is regulation time remaining.
  U=v10 RNG (0..99) at 517A97..517AAB, via 5B4EB0 -> 698620.
  If 4F5350 true, both v10 and v11 are set to zero instead.
  v14 = trunc(4351A0()*360/2^24) (5178BE, angle in degrees).
  v35 = trunc(100*float[435120()+14h]) (5178D5, weather working scale).
  529DF1..529E29 packs these same angle/magnitude calculations into
  GWWG (wind/weather game state). The raw magnitude threshold 40 means
  the underlying float >=.41 after truncation; physical MPH units are
  unverified. GTIM/GQLE stores at 529E2E..529E4D independently confirm
  the raw clock and period-length getters used in this record.
  K=v38 top-depth kicker PKPR (517B95..517B9A, 4613E0; queries DCHT
  PPOS=19, ddep=0, then 453660 PLGA raw field; cached at [8F7E1C]+1F8h,
  fallback 0; no explicit clipping in this getter).
  A=v29 raw COTA 0..100; B=v30 raw CDTA; v17=1 for game state 6
  (517980..51798E), the post-touchdown kick/conversion selection.
  472A90 special state can override S to -8 in 517BA7.

COTA tests are thresholds, not continuous weights or comparisons to a
0..255 RNG. Predicate counts over live offense entry 0: A<50 twice,
A>50 once, A>64 twice, A>65 thirteen times, A>75 thirty-eight times.
Every aggression operand in this entry is a comparison against a
literal. No COTA subtraction, multiplication, clipping or direct pass
trajectory adjustment occurs in the script.

PAT / two-point choice (v17=1; earlier F>=30 and score gates may exit):

Offset  All local predicates             Category if true  Else
015E    S=-2, Q<3, A<50                 00 PAT            25 go-two
016F    S=-1, v9<60, A>64, U>50         25 go-two         00 PAT
01F5    S=15, A<50                      00 PAT            25 go-two

01F5 is reached only if the earlier Q<3 S=15 PAT rule did not return.
016F random threshold is 49/100 when U is uniform, zero in the special
RNG-zero mode. Example: under otherwise eligible predicates same two
point tendency at A=0 and 25; at 50 the two low-aggression PAT
exceptions cease; 75 and 100 additionally enable the late one-point
choice. These are distinct from the quick-sim score-margin formula.

Normal-down and fourth-down affected rules, grouped by identical tests.
Notation F(lo..hi) expresses the actual strict/inclusive comparisons
as written below. Every offset is an individual branch. Decimal numbers
are the VM literals, categories are hex. U is the single U[0,100)
context draw reused across branches, so conditions are correlated.

Offsets               Outer guard       Additional guard -> category
06D7                  Q1 D4             30<F<40 Y<3 A>65 -> 01
078D                  Q1 D4             225<v14<315 v35>40 K<90,
                                         F>33 K<85 Y<3 A>75 -> 01
07CB                  Q1 D4             F>30 K<85 Y<3 A>75 -> 28 if
                                         Y<=3 and U<35, else 01
090C                  Q2 L>=210 D4      0<=S<=7 A>75 U>75 Y<=7
                                         18<F<33 -> 0C
092D                  Q2 L>=210 D4      30<F<40 Y<3 S<-3 A>65 U>50 ->22
0951                  Q2 L>=210 D4      Y<4 37<=F<45 A>65 U>50 ->0B
0AD5                  Q2 L>=210 D4      F>30 K<89 Y<3 A>75 -> 28 if
                                         Y<=3 and U<35, else 01
0C64,120B,17C4,1D65   Q2 D4 L>=         30<F<40 Y<3 S<-3 A>65 ->22
                        120,60,30,20
0C87,1261,181A,1DBB   Q2 D4 L>=         Y<4 F<45 A>65 U>70 ->0B;
                        120,60,30,20     F>=37 at 0C87, F>37 at others
0D9D,1377,1915,1ED1   Q2 D4 L>=         0<=S<=7 A>75 U>75 Y<=7
                        120,60,30,20     18<F<33 ->0C
0EA1,147B             Q2 D4 L>=120,60   F>30 K<85 Y<3 A>75 ->28 if
                                         Y<=3 and U<35, else 01
1A19,1FD5             Q2 D4 L>=30,20    F>30 K<85 Y<3 A>75 ->01
22B1                  Q2 L<=8           F<=37 F>30 K<85 Y<3 A>75 ->01
236C                  Q3 D4             30<F<40 Y<3 S<-3 A>65 ->22
238C                  Q3 D4             Y<4 37<F<45 A>65 U>70 ->0B
2454                  Q3 D4             0<=S<=7 A>75 U>75 Y<=7
                                         18<F<33 ->0C
2531                  Q3 D4             F>30 K<85 Y<3 A>75 ->28 if
                                         Y<=3 and U<35, else 01
2626                  Q4 L>=210 D3      Y<15 0<S<15 A>64 ->08
27F3                  Q4 L>=210 D4      S<-3 F<=37 Y<3 A>50 ->22
2800                  Q4 L>=210 D4      S<-3 F<=37 Y<6 A>75 ->23
2987                  Q4 L>=210 D4      S>=-3 F<=37 F>30 K<85
                                         Y<3 A>75 ->01
2A54                  Q4 L>=210 D4      F>30 K<85 Y<3 A>75 ->01
30CF                  Q4 L>=120 D4      F>30 K<85 Y<3 A>75 ->01
31CB,3A9A,4351        Q4 D1 L>=60,30,20 S=0 F>=70 A>75 ->0A
3388,3C63,44DE        Q4 D2 L>=60,30,20 S=0 F>=70 A>75 ->0A
35B9,3EAC,46DF        Q4 D3 L>=60,30,20 S>0 Y<4 A>75 ->01
35C9,3EBC,46EF        Q4 D3 L>=60,30,20 S>0 4<=Y<=7 A>75 ->07
366F,3F62,4795        Q4 D4 L>=60,30,20 S=0 37<F<=55 Y<2 A>75 ->22
39A2,4295,4AF0        Q4 D4 L>=60,30,20 F>30 K<85 Y<3 A>75 ->01
52FE                  Q4 L<=8           S=0 F<=37 F>30 K<85
                                         Y<3 A>75 ->01

The paired/repeated offset lists correspond one-to-one with the listed
clock thresholds in order. 22B1 and 52FE do not explicitly test D=4;
they are late-clock branches. 2800 follows 27F3 and cannot select 23
if the earlier short-yardage condition already returned 22. The weather
branch 078D has the redundant K<90 and stronger K<85 predicates. These
are script gates, not per-season frequencies; all preceding ordered
returns count. Direct random gate probabilities: U>50 = 49%, U>70 =
29%, U>75 = 24%, U<35 = 35% when uniform. A>75 is strict; 75 itself
never passes those branches. In special RNG-zero mode the positive
U> thresholds fail and U<35 passes.

Examples - slider thresholds in played decision rules

A             0     25    50    75    100
A<50          true  true  no    no    no
A>50          no    no    no    true  true
A>64/65       no    no    no    true  true
A>75          no    no    no    no    true

Native offline interpreter replay

The existing Unicorn package ran 5180B0 against the actual script
and fixed synthetic contexts. The output type was 1 in all cases;
columns are category IDs in hex. All five CDTA values were crossed
with all five COTA values for each of six contexts (150 executions).
The optional playbook-query callback returned false in the isolated
emulator; the cases use direct predicates and category returns.

Context (all unlisted words zero)       COTA 0  25  50  75  100
PAT S=-2 Q1 F2 U51 v17=1                    00  00  25  25   25
PAT S=-1 Q4 F2 v9=40 U51 v17=1              00  00  00  25   25
PAT S=15 Q4 F2 v9=40 U51 v17=1              00  00  25  25   25
Q1 D4 Y2 F35 S0 L500 K95 U10                00  00  00  01   01
Q2 D4 Y5 F25 S0 L220 K95 U80                00  00  00  00   0C
Q4 D1 Y10 F75 S0 L80 K95 U50                06  06  06  06   0A

This independently verifies the native branch behavior from the
bytecode and confirms CDTA invariance for these contexts. The test
ends at the VM category result, before any actual play selection or
player action. verify_examples() contains exact context initializers.

Play groups, playbook and actual effects

The category byte is not a play ID or an exact formation. 518450
selects callback 8 at 5184C5 for entry 0, then 517CDF calls 514270 ->
580CD0 -> 580990. 580990 builds a join on the active playbook's PBAI
(AIGR, PBPL, prct) and PBPL/PLYL (PLYT, PLF_, Flag, etc.); 57FC50
resolves the chosen PBPL into formation/set/play indices. The following
stock archive evidence uses all 38 offensive playbook DB members 8..45
of GAMEDATA.dat, with PBAI.AIGR positive prct rows joined to PBPL and
PLYL. Counts are membership, not probabilities or game results.

AIGR  Positive rows / actual playbook content             Effect of selecting it
00    38 Field Goal (PLYT=21)                            Kick/PAT in state 6
01    2592 mixed, many HB dives/sweeps/counters           Run-oriented mixed group
07    2768 mixed, pass types 3/4/5 dominate               Pass-oriented mixed group
08    1305, 1301 pass-type 3/4/5 rows                    Predominantly pass group
0A    735 pass-type rows, Deep Cross/Attack, FL Fly       Pass group with deep plays
0B    114, 38 each Fake Punt Pass, RB Direct Snap,       Fake-punt group incl.
       Max Prot. Pass                                    pass and direct snap
0C    76, 38 Fake FG - Pass and 38 Fake FG - Run          Fake-field-goal group
22    1269 mixed, many HB Dive/Off Tackle/Smash           Run-oriented mixed group
23    699 mixed, mostly pass types, HB Screen/Drag       Pass-oriented mixed group
25    1029 mixed, HB Sweep/Blast/Lead Toss, pass plays    Go-two group in PAT state
28    308 PLYT=4, PA Rollout, PA TE Drag, Play Action     Play-action group

The precise counts are reproducible with group_inventory(). Higher COTA
can select ordinary scrimmage categories instead of kick/punt choices
on fourth down; it also enables fake punts and fake field goals in the
listed contexts, and selects some aggressive late-game pass categories.
The group 28 branch causes an eligible play-action group selection, not
an individual QB decision. Route target depth, formation frequencies
and completion/sack/pressure rates require actual selected plays and
subsequent player AI; no direct COTA formula for those was found.

COTR interaction within the played-group selection

51AB40 sends offense group weights to 51A450. 518FE0 queries raw COTR
by TGID and COPS=0 (SQL 8142C0) and centers at 50 with fallback 50.
519026..519076 creates signed offsets +/-0.01*(COTR-50). These are
class 2 (pass) positive, class 1 (run) negative. 51A584 maps PLYT-1 to
classifier jump index: values 0 -> class 2, 1 -> class 1, 2 -> class 0
(51A4CE/51A4D2/51A4D6). The mapping includes nonstandard play types;
actual PLYT categories are from the DB. 519210 also returns recent-play
history preferences (flag masks H, preferred class K, with 0 meaning no
class preference). At 51A4D8..51A55B each unsigned native prct weight
is updated approximately as this single-precision native arithmetic:
  m = 1 + (2 if K!=0 and class==K else 0)
        + (1.5 if (H&0x38E) intersects candidate flags else 0)
        + (1.5 if (H&0x70) intersects candidate flags else 0)
        + (0.01*(COTR-50) for class 2, negative for class 1, else 0)
  w = trunc(prct * max(0,m) + 0.5)
No local upper clamp, stored as a 16-bit weight. This follows the
x87 constant values at 80C764=2, 80CE60=1.5, 80A550=1, 80A560=.5;
80C72C=.02 and .5 multiply in 518FE0. COTA acts upstream on group
selection, then COTR influences the within-group draw. These settings
therefore interact even in played games. 580C50 initially sorts
candidates by prct; 580C71..580C84 sums resulting weights and draws
U[0,sum). 580C9B..580CA4 selects the first cumulative weight >= draw
(inclusive comparison, including boundary ticks). For sum=0 the helper
returns zero. This is the actual group draw, not always simply prct/100.
51A5B0 separately adjusts defense using CDTY formation and opponent
context (SQL 814308); no aggression read established in that function.
No played CRBT/CDTR effect or COTA-CDTA numerical interaction established.
The listed COTA branch tests have no difficulty or direct skill-trait
input other than kicker PKPR. Difficulty and formation/player AI can
affect the surrounding state and final play outcomes; their effects
on the aggression-driven choice beyond the mapped group selection
remain unverified.

Controller and mode evidence

Entry 0 is called from native CPU-controlled play selection at
44CDC5/44CDF6 when 44CBB0 returns false. 44CBB0 explicitly returns false
for controller ID FFh (4561A0), with additional mode-specific branches.
CPU-vs-CPU can execute both offensive and defensive engine entries;
only offense entry 0 consumes COTA. 44CC40 also calls offense entry 0
without a controller-ID filter (game mode and state flag guards), so
coach-assisted/preselected plays can use COTA even for assigned human
controllers. 45C8BB calls it on a playbook-valid route. A subsequently
manual-selected play can supersede the script output. No COTA operand
in the defense selection tree, and no evidence that raw COTA/CDTA
changes a user's direct controls or in-play AI attributes. Other UI
and special-mode entry call distinctions remain to be fully mapped.

Database/UI paths (separate from gameplay)

Native exact SQL text scans in both byte orders found the following.
Literal COTA/CDTA field tags are at 51771D/51778F (DB load) and
55518F/5551AF (UI setter); the rest of the direct references below
are SQL field names stored in reverse tag byte order.
- 81B9CC/81B95C: select COTA/CDTA from COCH by CCID, at 55501C/555058
  through 554FC0; 555410 invokes the getter. Index 5/7 selects the
  respective field; returns the raw stored value. 555160 setter cases
  55518D/5551AD push COTA/CDTA then call 71F060, via 555450. The setter
  contains no local range correction.
- 81CBB8: COTR,COTA,CDTR,CDTA by TGID and COPS at 55892B. 5588B0 uses
  text labels Establish Run, Ball Control, Vertical Passing, West Coast,
  Shut Down Runs, Force the Pass, Disrupt Passing, Contain Passing, with
  ranges 0..50 and 51..100. This is a text-building path calling 68EAD0,
  separate from play decisions. The four labels are selected as follows:

  COTR band  COTA band   Offense label       Defense label
  0..50      0..50       Establish Run       Shut Down Runs
  0..50      51..100     Ball Control        Force the Pass
  51..100    0..50       Vertical Passing    Disrupt Passing
  51..100    51..100     West Coast          Contain Passing

  Stack trace of the four SQL destinations (L = local base after SUB
  ESP,10h at 5588B0): COTR=L+4, COTA=L+0, CDTR=L+0Ch, CDTA=L+8.
  5589B7 loads COTR and 5589C7/558A10 loads COTA for offense. The
  successful offense path reloads COTR at 558A53 before stack cleanup;
  558A5A reloads COTA, and 558A5E..558B2B selects defense descriptions
  from the same two registers. On bypass paths those registers already
  contain the offensive values. This suggests a native description bug
  (readback of the actual UI is still pending). It does not establish
  a defensive gameplay interaction. Values outside either range skip
  the corresponding text selection.
- 821088: select CPID,CDID,COTR,CDTR,COTA,CDTA from CTCI by TGID;
  56DCFA loads fields. 56DD56 updates COCH by selected CCID via 821008
  if ID is not 511. 56DCA7..56DCCD initializes the four strategy values
  to 50 and playbook IDs to zero before SELECT. 820CC0 resolves CCID
  by TGID/COPS with COPS=0 pushed at 56DD02. This establishes a
  team-template-to-head-coach copy,
  separate from both actual gameplay loaders. 56F4BA calls 56DCA0.
- 85C200 and 864B08: COCH INSERT statements at 710D42 and 72153D
  include COTA/CDTA and other coach attributes, establishing row creation.
  The 7214C0 creation path pushes 50 for each of COTA, COTR, CDTA, CDTR
  at 721508..72150E (reverse SQL argument order). The 710AF0 generation
  path also pushes four 50s at 710C48..710C4E (preceded by CRBT=90 at
  710C46, followed by CDTY=95 at 710C50). This establishes why newly
  generated coach aggression can converge to neutral 50. The getter
  and setter addresses above query/update by CCID; 71F076 executes
  SQL 863C60 (update COCH set ? = ? where CCID=?). No evidence
  here that coordinators override the head coach in either game path.

Supporting matched save evidence

2_CoachA/B and 2_CoachEndA/ProgCareer27 in MaddenNext27/Saves/Saved
still exist (opening 4,922,808 bytes each; end 10,564,984 each).
Read-only check_calendar.database/load verified 32 head-coach rows, 32
unique five-factor tuples per save, 16 high/16 low per field, exact
EndA=A and ProgCareer27=B, and complementary values in every A/B pair.
The existing Sim Stats Technical Guide also records the B identity,
272 matched games per arm, complete 544 stat reconciliations per arm,
and the randomized complementary five-factor assignment. COTA 35->85
had pass share +0.39 pp (SE .35), fourth attempts +0.04/game (SE .06)
and sacks -0.18 pp (SE .23). These aggregate outcomes are consistent
with conditional mechanics but cannot recover their rates or CDTA
function. No new save mutation or statistical regression was needed. Reproduce the
identity check from the repository root in Python with the existing
Franchise/Player Progression/Tools/check_calendar.py database/load
functions, selecting COCH rows where COPS=0 and 0<=TGID<32. Compare
(TGID, COTR, COTA, CDTR, CDTA, CRBT) for EndA against A and ProgCareer27
against B; each corresponding opening tuple differs in all five fields.
Use the Sim Stats technical guide for previously reconciled season stats.

Focused follow-up (read-only trace; no game files need changing)

1. In quick sim, watch both context +54/+5C dwords once 408416/40845F
   stores complete. Break 40786B, 40797C, 4048C3 on team index; collect
   D/Y/F/Q/L/S/Z, pre/post EDI threshold, result at 4078E6, 4079B6,
   404952, event at 40A6A0. Compare to exact formulas above. Use existing
   A/B saves and watch CDTA/CDTR reads (hardware data breakpoints) once
   per team in separate runs. Exclude loader writes from consumer logs.
2. In played franchise, breakpoint 51564C and 515651; confirm the
   GAMEDATA handle, resource index and returned EAX; compare ten
   relative offsets to the verified on-disk rule resource before
   relocation. At 518902/518982 capture rule, context and callback;
   at 51777F/5177F5 log team IDs, words and incoming mode.
3. At 518158/51818F/5181F4/518296/51802C condition on index 1D or 1E.
   Log interpreter IP, rule entry, other operand, comparison opcode,
   result of 5181AB, subsequent returned +52/+56 and callback invoked.
   Log at 51892D/5189AE for copied context, then track caller and selected
   play ID/formation/assignment. The current stock defense rules
   contain no aggression operand; check subsequent copied +3C reads
   and any context calculations to cover other native decision paths.
4. Compare CPU offense, CPU defense, CPU-vs-CPU and human-controlled
   snaps in existing matched A/B franchise data. Match situational
   state (down/distance, clock/score, field, playbooks, player personnel,
   difficulty, other philosophy settings); record these even for
   identical team pair. Use rule entry and operand hit as the primary
   result. In A/B values 35/85 should appear as raw words 35/85 in
   entry 0, quick-sim integers 90/217. The above COTA gates predict a
   changed category when other predicates are satisfied (e.g. 06D7:
   Q1, D4, F35, Y2, high COTA -> category 1 if earlier exits fail).
   The CDTA read watch should show loads/copies but no rule operand
   hits; verify any later gameplay reads separately. Entry 4 should
   contain 50 on both sides despite the different database aggression.

Reproduction

From Franchise/Player Progression/Native Research use python -B and native.py, which
validates all three capture/image hashes on import. Examples:
  python -B -c "from native import *; d(0x408310,0x260); d(0x4076b0,0x510); d(0x404860,0x102)"
  python -B -c "from native import *; d(0x517680,0x180); d(0x517b80,0xa6); d(0x5180b0,0x320); d(0x5188c0,0xf2)"
  python -B -c "from native import *; print(refs('ATOC'),refs('ATDC'),refs('COTA'),refs('CDTA')); cs.skipdata=True; d(0x403000,0x7900,r'\[(?!sp)[^]]*(54|5c|58)\]')"
  python -B -c "from native import *; print([u(x) for x in range(0x894770,0x89479c,4)])"
  python -B inspect_coach_rules.py
  python -B -c "from inspect_coach_rules import *; group_inventory()"
  python -B -c "from inspect_coach_rules import *; verify_examples()"
The inspect_coach_rules.py command decodes all ten rule entry ranges
and prints the 58
predicates, ancestors and true-branch returns. To examine all preceding
branches in an entry, use disassemble(rules(), start, end), with the
entry offsets above. For the complete ordered main-offense entry:
  python -B -c "from inspect_coach_rules import *; [print(row) for row in disassemble(rules(),0x38,0x54a4)]"
The group_inventory() command emulates the native LZH1 codec
for playbook members in isolated Unicorn memory, verifies DB8 extent
and joins group membership. verify_examples() executes 150 native VM calls and
asserts the output for all six contexts and every slider pair. All three
commands read the verified stock archive and write no binary, game, save or raw captures. The maintained
inspect_coach_rules.py is specific to reproducible played-game rule
and group analysis; it reuses the existing native image and DB readers.

Relevance and future tuning

Use COTR for baseline quick-sim pass share. COTA is a situational
control around scoring-zone play balance and exceptional conversion
choices. Do not change it to target overall YPA or global fourth-down
rate without gate-frequency evidence. Keep CDTA at its existing
settings until another path is established;
there is no aggression read in the stock played-defense script. For
played games, 0/25 mostly share the low threshold behavior, 50 is
neutral at strict 50, 75 enables some but not the >75 gates, and 100
activates the high-threshold conditions (subject to other guards).
Tune per-mode with event-conditional decision counts, not correlations
with game-level blitz frequency or YPA.
