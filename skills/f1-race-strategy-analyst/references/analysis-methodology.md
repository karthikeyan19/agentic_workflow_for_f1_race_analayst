# Analysis methodology

## Pace
Report median/mean valid lap time and sample sizes. Exclude inaccurate, deleted and pit-in/out laps where flags are available. Raw pace is not a direct measure of car performance.

## Tyre degradation
Regress valid lap time against tyre age per driver/compound/stint only with at least five laps and four distinct tyre-age values. Treat the slope as exploratory association, not a causal tyre model.

## Pit timing
Pit-in to subsequent pit-out timestamps may estimate a pit-lane interval. Do not confuse this with stationary tyre-change duration or total strategy loss.

## Events
Use available track-status and race-control messages. Missing messages do not prove that no event occurred.

## Iteration
Critique after synthesis, route fixable issues to relevant specialists, enforce a hard retry limit and expose unresolved findings.
