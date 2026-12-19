# Franchise Depth Chart

Refreshes CPU-managed lineups before Play or Sim. A human-owned team with Reorder Depth Chart set to **User** keeps its manual lineup. **CPU** enables the refresh. Later games in the same week only reconsider teams whose inputs changed.

**Scope:** Runtime in the primary Gameplay.dll, included in the 1.2.5.0 Gameplay payload and guarded by the Patch 6 executable and Franchise 2026 bundle membership. Older installations can use the legacy Franchise2026.enabled marker. No archive replacement or standalone save patch. The routine works with the live DCHT depth chart and roster, injury and rating inputs; normal game saving handles persistence. See [native paths and test evidence](Research.md) for exact hook locations and byte checks.

**Verify:** Check Play and Sim, a same-week reload, and both lineup settings. Build-Dev.ps1 runs synthetic rollback tests and emits a local test DLL without installing or launching it. See [technical notes](TECHNICAL.md) for release build and packaging.
