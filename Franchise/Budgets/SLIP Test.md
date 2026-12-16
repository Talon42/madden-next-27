# Salary inflation rollover experiment

## Measured results

**Confirmed in Slip8Y2.** Changing only SAYR.SLIP for season index 1 from 1 to 8 changed salary growth independently of cap growth. Both branches ended at $412,999,936 with 7,000 shared revenue units. Both were at the same active bidding stage.

|Parameter|Cap350Y2 (1%)|Slip8Y2 (8%)|
|---|---:|---:|
|Top QB initial amount|$9,695,998|$10,367,998|
|Global maximum parameter|$14,139,998|$15,119,998|
|Head coach initial amount|$3,535,000|$3,780,000|
|Rookie minimum|$202,000|$216,000|
|Highest RFA tender|$1,838,200|$1,965,600|

All 170 SADP bands (minimum, initial, maximum and bonus), four SACP bands, 19 SAYP floors, four RFA amounts and global SMAD followed 8% growth within $1 of the seed-based calculation. Coach results measure market parameters. Signed deals were not tested.

The control had 611 free agents and the test had 603. Among 422 unbid matches across 14 position groups by ID, name, age, position, OVR and experience, 419 annual requests rose and three fell. All 422 terms matched. The median individual increase was 6.78% against a prediction of 6.93% (1.08 / 1.01 minus one). For the 91 also matching PSRR, all increased with a median of 6.94%. PSRR semantics remain unverified.

Use SLIP for recurring market growth after calibrating the starting values. Avoid a second increase on the same fields. Exact CBA floors and independent coach or tender growth require separate treatment. One rollover does not validate long-term storage limits.

The isolated test changed only member 9 SAYR row SEYR 1 SLIP and its payload CRC. Its SHA-256 was 1e84f8299359e3401ad714070173353b5ad9e78b90f7594790f0f21d4aedbdbd. See [the current staging guide](STAGING.md) for the combined test.
