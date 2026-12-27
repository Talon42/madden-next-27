Franchise History technical guide
================================

The two Owner Mode header calls at RVAs 0x27F607 and 0x27F61A add baseline W/L/T and winning seasons using the original TOID, not team name or current city. Source/HistoryMath.h computes thousandths of win percentage as 500 * (2W + T) / games, truncated (or zero if no games). Ties count half. Player card counters call native logic first, then add by verified POID and exact opening first/last name. Prior awards do not enter AYPL/AWPL, which the game uses to simulate its own history.

Tools/generate_history.py reads Assets/baseline-2025.csv; Tools/generate_player_awards.py reads Assets/player-awards-through-2025.csv. The normal build consumes these tracked assets and emits generated includes, no NFL download. The latter tool's optional --make-baseline regeneration requires the matched Rosters/Working Data/CareerStats source; this is not the normal runtime build. Preserving TOID, name and POID matches is essential.

2026 NFL Record & Fact Book (printed pp. 337, 383-417 for records and pp. 540-542 for AP awards). Winning seasons need wins > losses. Franchise lineage includes recognized AFL/AAFC records and excludes combined wartime teams from individual totals. Audit command: python -B Franchise/History/Tools/audit_fact_book.py <owned-official-PDF> (PyMuPDF). Official PDF: https://static.www.nfl.com/image/upload/league/apps/league-site/media-guides/2026/2026-Record-and-Fact-Book.pdf . Original PDF SHA-256 B0EB0939DF12F6200DC0534EDD2A00697377F91B35D5918EFDBD4B3681649949; it is not a required local build input. Research/MaddenHistoryAudit.csv retains the audit comparison, including real differences from final reviewed values. Contract/career stat and award evidence is documented in Rosters/Career Stats Sources.md.

Verify Lamar Jackson (at least two MVPs), Matthew Stafford (at least one), and Myles Garrett (two DPOYs) against a rookie and a stock-origin franchise. Historical card counters were confirmed in-game; this is not evidence that the detailed season-by-season list was changed.

## Verified record source reproduction

From the repo root, choose new output paths under the existing local History/Build Output folder. These commands rebuild factual header content without replacing installed or canonical files:

```powershell
python -B Franchise/History/Tools/compile_verified_team_records.py Franchise/History/Assets/team-records-1966-2025.csv --expected-sha256 14c2ac82df0fd60c3f2f0806f48ad2b8ddf09c2dc9d3bc97f78abeb0bbf34a34 --expected-verified 1024 --allow-verified-status verified_rank_and_exact_boxscore --allow-verified-status verified_primary_source_reconciliation --out "Franchise/History/Build Output/VerifiedTeamRecords.h" --receipt "Franchise/History/Build Output/Team Records Reproduction.json"
python -B Franchise/History/Tools/compile_verified_league_records.py --out "Franchise/History/Build Output/League Record Reproduction"
```

Expected SHA-256: VerifiedTeamRecords.h b1ee111c26eea6a2d62c2d297a6b8e8688c8f3be9a650f4a877f3f9b8d07ddf5; LeagueRecordHistoryData.h b74209900fc43afe45c2171951948f1543bdf89c4b9a10428ca5df1f7f9e40c8. Both exact results were independently reproduced before repository adoption.

Super Bowl XXXIX–LX factual rows are pinned to 20eb1e161fec7f5882b756494ee68acdabc83f0ba020cc037a687d41e0b24fad. The staged native template retains the original 76 historical rows and appends 44 rows to both SBHY copies. Historical franchise logos remain identity-specific; do not overwrite the generic future-franchise logo or existing stock members.
