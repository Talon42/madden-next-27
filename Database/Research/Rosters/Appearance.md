# Appearance conversion references

Run `python appearance.py` after roster intake and stock extraction. It generates a [legacy field reference](../../../Rosters/Working%20Data/M27/appearance05_reference.csv), a [modern item inventory](../../../Rosters/Working%20Data/M27/equipment27_inventory.csv) and [body slider trials](../../../Rosters/Working%20Data/M27/body05_trial.csv). These are research exports.

## Faces and hair

The observed Create-a-Player categories have 111 Light, 49 Medium and 275 Dark faces. Use a seeded random choice over valid faces in the corresponding category once the menu-to-database lookup is available. The counts do not establish PFEx ranges. Verify SKNT category breaks and PSKI pairing using rendered players before assigning numeric face IDs. Marcelino Ball lacks source SKNT. The appearance archive supplies GENR tokens for a fallback check.

PHCL options 0 black, 1 blonde, 2 brown, 3 red, 4 light brown and 5 grey follow the PS2 dictionary and match PC menu order. PC stock actually uses 0–4. Use only 0 and 2 on Medium or Dark as requested. PHED candidate style codes are in the reference. Portrait work is deferred.

## Body build

The PC screenshot confirms separate controls for overall build, visual weight, muscle, fat, shoes, thigh pads, pad height, pad width, pad shelf, flak jacket, and the arms, legs and rear sliders. Keep PMTS visual weight separate from actual PWGT. The field atlas records candidate aliases, including the PMGS rear-muscle versus rear-fat conflict. PMUS is a distinct option with no verified whole-body preset behavior.

Estimate each slider from the twelve closest stock players at the same position. Distance combines actual weight and height, with one inch weighted like three pounds. Average their slider vectors with closer peers weighted more heavily. Then draw one peer using those same weights and move 65% from the average toward that player's slider vector. Use one seeded draw per source player so the sliders vary together and rebuilds are repeatable.

The CSV shows each baseline slider, the twelve stock player IDs and the player sampled for variation. Distant height and weight combinations use the nearest available examples. This is a fit to stock slider values, so verify the resulting builds in the game. Modern body types may refine a later pass. WLBS agrees with PWGT + 160 wherever both are present. Three omitted PWGT values have WLBS 160 and should be reviewed as source defaults.

## Equipment

Numeric labels below come from the Madden 05 PS2 dictionary and are supported where possible by stock PC values and Create-a-Player observations. Menu order differs from numeric facemask order.

* PHLM 0, 1 and 2 are the standard helmets. Use masks 0 two-bar, 1 three-bar, 2 half cage, 3 full cage, 7 two-bar RB, 8 three-bar RB, 9 RB Robots or 10 RB Bull. Ban 4 one-bar, 5 thin two-bar and 6 three-bar QB for this conversion. The stock PC file contains values 4–6, so the ban is a roster rule.
* PHLM 3 is Revolution. PFMK 11 RevoG2B, 12 RevoG3BDU and 13 RevoG2EG. Restrict 12 to OL, DL and LB. Check helmet and mask jointly.
* PVIS 0 none, 1 clear, 2 dark, 3 amber. Modern Clear and Dark variants are useful candidates. Prizm is a product family and needs a tint lookup.
* PMPC 0 none, 1 white, 2 black, 3 team color. Reduce hanging and brand variants to color. PNEK 0 none, 1 neck roll, 2 extended black, 3 extended team color. Map named modern rolls to 1 as a starting point.
* PEYE 0 none and 1 black. PBRE 0 none, 1 white and 2 black. Named EyePaint variants are candidates for PEYE. Combined nose and eye marks need a separate rule.
* Hands, wrists, elbows, sleeves, shoes, braces and tattoos have enumerated candidates in the CSV. Use modern part type and color where explicit. Verify left/right from SLOT before assigning paired items. The PS2 guide labels the T-prefixed variants turf. MaddenAmp labels them team equipment. Keep this distinction pending a PC test.
* Guardian caps, flags, towels, hand warmers, backplates and modern brand-specific items have no established direct target field. Review them as omissions or approximations. Avoid encoding missing modern gear as a legacy accessory at random.

Sources include the [Madden 05 PS2 dictionary](https://github.com/procwin/madden-db-tools/tree/7c036cbc043627291dd61e1b3bb565b394916d32/setup), [MaddenAmp player field definitions](https://github.com/keylimesoda/MaddenAmp/blob/f10982720d17b934ec8cd7d3a4dee5e01f6f1acb/MaddenEditor/Core/Record/PlayerRecord.cs) and [period Create-a-Player examples](https://www.supercheats.com/playstation2/walkthroughs/madden2005-walkthrough03.txt).

## Create-a-Player follow-up

Face selection is local to the category. Draw a reproducible random menu index from Light 1–111, Medium 1–49 or Dark 1–275. Use the same source tone category for the face and skin. The menu index and encoded PFEx are distinct until checked against a saved face selection. For one-sided gear with uncertain handedness, use the left side by convention. Copy the same setting into the corresponding turf field for the first preview.

Checked the supplied TESTREAR.ros against the Patch 6 stock roster. Rear muscle moves PMGS from 27 to 99 for Olin Kreutz and 30 to 0 for Brian Urlacher. PFGS remains 25 for Kreutz and 0 for Urlacher. PQGS remains 0 for both. The save establishes PMGS as rear muscle and leaves the Rear Fat mapping provisional because its reported max setting does not appear as a changed candidate field. Separate glove and morale differences were also present.
