Year 2 schedule evidence
========================

Opening year uses the ready-made 2026 matchups; later years arrange native divisional and rotating opponents, add the same-rank cross-conference opponent, and keep 17 games per club over 18 weeks. A native postseason or stock franchise must not be treated as a modern save merely because a calendar label is modern. RolloverRanks.inl keeps an authored-franchise-keyed standings snapshot and ScheduleRankStore.h rejects malformed data rather than guess an opponent.

Reproduce method: the native and Python schedule validators compare 32 distinct teams, 17 games per club and 272 total, no twice-in-week matchups, then inspect Thanksgiving and Christmas slot behavior. For full phase verification use a disposable modern franchise and its first rollover. Week 18 allocation depends on verified AWPL capacity, not only a visible label. Source/ and Tests/ retain executable evidence; old Year 2 saved fixtures are not release inputs.

Unknown: every future league's custom schedule and relocation scenario is not covered by the existing stock-origin solver and historical fixtures.
