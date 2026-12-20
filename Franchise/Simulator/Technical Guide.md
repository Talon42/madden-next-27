Simulator technical guide
=========================

Tools/full_simulator.py uses reference-anchored regions, text/OCR checks and known phases. Screens are never inferred from a hover color alone. A checkpoint verifies the exact prefilled save slot and overwrite confirmation, closes File Management, and copies the completed save atomically to the run output. It will not move on to another overwrite until the previous copy verifies. Each run pins references, game build, starting identity and verified action state; resume uses the existing state, not the newest user save. Option 4 uses --detail lean, persisted in run.json. It follows the ordinary non-detailed offseason route and saves only Camp, Reg and Post; the existing all/selected/off policies are unchanged. Resume preserves the original run policy.

Run Data/CampToCamp01 and Run Data/DetailedOffseason are required screen metadata/fixtures. Their pixels and names contribute to the verified reference hash. Do not edit or delete them just to clean up. Run Data/Runs contains existing journals; optional screenshot per active run is Last Pause.png. Old one-off route experiments are not the supported work path. This preserves the filename scheme and existing external franchise checkpoint folders.

From the repo root:
    python -B -m unittest discover -s "Franchise/Simulator/Tests"
    python -B "Franchise/Simulator/Tools/audit_offseason.py" --strict "first.fra" "second.fra"

The second command checks native free slots and draft/roster/payroll consistency without advancing Madden. Replace filenames with existing disposable saves. Tools/simulator.py validates archived opening checkpoints and retains the older manual-watch helper; Tools/finance_checkpoints.py supplies phase labels and manual save/report parsing still used by the driver. Tools/annual_finance.py joins saved checkpoints by season, not file count. Camp helpers provide the verified recognition primitives rather than a second normal launcher. Do not confuse manual archiving with simulating seasons.

Full career runtime depends on real windows and game state. Offline tests are not proof of all focus, prompt and season branches. The two completed historical audit runs are summarized in Franchise/Budgets/Research/30-Year Audit.
