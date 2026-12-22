# Task C — pre-test record

Rule: When confidence falls below 0.5 during a straight traversal, the robot will stop, re-align with the travel axis, take a fresh wall-range measurement, correct its pose and resume.

Confidence is 1/(1+S), where S is the larger of a filtered axial range discrepancy divided by 0.032 m and a short-memory encoder–gyro turning discrepancy divided by 0.055 rad. Only compare a ray with a reliable unsaturated return near the travel axis. During a deliberate turn reset the straight-line evidence. A new check is armed after a cooldown. Routine grid corrections remain active under both conditions.

Hypothesis: Across three trials per condition, the mean of the trial mean planar position errors with the rule enabled will be at least 10% lower than with the rule disabled.

Protocol: maze417, seed 12345. Stop at 600 s, goal entry or any proximity reading above 1000, whichever occurs first. Compare matched timestamps, without extending early terminated traces.
Tue Dec 22 02:41:51 UTC 2026
