# Opening stock roster cap, 2026

> Historical cap sweep and its original verification plan. The current opening cap, package and active verification gates are in the [finance guide](../../../Franchise/Budgets/README.md).

Applied to the main MaddenNext27 test install and synchronized with Rosters/Local/Current.
This is an opening-roster compatibility pass, not an NFL cap ledger or a salary-demand change.

- Keep the $301.20M league cap. The paired stock archive payroll fields read back at or below $297.20M for all 32 clubs.
- Eight over-cap clubs and two already below the cap but under the $4M target received adjustments. 81 contract records changed; the other 22 clubs and all free agents are unchanged.
- Use the matched native opening franchise as a control. Prefer verified current-year receiving-team and restructure discrepancies, limit multi-year discounts, and avoid encoding a cheap introductory year as a flat multi-year contract. Teams needing additional relief use bounded base-salary reductions.
- Only PLAY.PTSA, its existing matching mirror PLAY.PVTS, and TEAM.TMSA change. Signing bonuses, contract durations, and the remaining-years fields are unchanged. The annual charges are projected by scaling the native base curve; exact in-game quotes and Year 2 are not verified.
- No cap-penalty seed, DLL changes, saves, installer build, or commit. The rejected franchise-template experiment is not installed.

The source is stage_stock_cap.py. The two input archives and roster receipt are under Local/StockRosterCap-2026/Before. The same folder's teams.csv, contracts.csv and receipt.json give the full reconciliation and installed hashes. Re-run from the original matching input capture, not the updated roster. Roll back while the game is closed by restoring both original archives and the matching editable roster/receipt, then run Rosters/current_roster.py check against the main install.

## Verification still needed

Create a fresh franchise from the default roster with the salary cap on. Inspect the lowest-room clubs, especially Baltimore, Denver, San Francisco, and Dallas. Save only as a new test name if a native ledger capture is needed. Compare actual salaries against the projection before packaging. Do not use cap-off as a substitute for this check.

Salary-demand testing is separate. Negotiations.md identifies SADP's 17 position groups and ten bands per group, but not which fields actually determine a player quote in each context. Start with a matched cap-only control, then vary one QB and one non-QB demand band independently. Capture first offer quotes in extension, offseason re-signing, and free agency; log years, base, bonus, and relevant cap space. Test the quoting ceiling separately from offer acceptance and the team cap gate. Leave the baseline asks unchanged until the observations distinguish these mechanisms.
