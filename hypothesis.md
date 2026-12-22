# Task C — pre-test record

Rule: When confidence falls below 0.5 during a straight traversal, the robot will stop, re-align with the travel axis, take a fresh wall-range measurement, correct its pose and resume.

Confidence is 1/(1+S), where S is the larger of a filtered axial range discrepancy divided by 0.032 m and a short-memory encoder–gyro turning discrepancy divided by 0.055 rad. Only compare a ray with a reliable unsaturated return near the travel axis. During a deliberate turn reset the straight-line evidence. A new check is armed after a cooldown. Routine grid corrections remain active under both conditions.

Hypothesis: Across three trials per condition, the mean of the trial mean planar position errors with the rule enabled will be at least 10% lower than with the rule disabled.

Protocol: maze417, seed 12345. Stop at 600 s, goal entry or any proximity reading above 1000, whichever occurs first. Compare matched timestamps, without extending early terminated traces.
Tue Dec 22 02:41:51 UTC 2026

## Calibration amendment before any fixed-layout trials
Two random engineering runs showed many interventions below 3 cm caused by ordinary steering slip. Retain the same rule and hypothesis but replace the 0.055 rad divisor by 0.16 rad to reject transient skid. Use a 1.5 s cooldown and a 0.75 exponential smoothing factor on range residuals. The signed turning discrepancy retains 0.86 of its previous value per sample. The threshold remains 0.5. The 0.032 m range scale is unchanged.
Tue Dec 22 02:45:31 UTC 2026

## Trial setup note
A preliminary ON launch did not capture controller stdout. Its pose log stopped at 187.648 s after a restart on ice. This diagnostic is archived separately as console_pilot. Before the six measured trials we changed the common locomotion policy to coast through straight ice cells. The registered confidence function, effect size, seed, stop criteria and comparison remain as above. No OFF data were collected in the pilot.
Tue Dec 22 02:49:58 UTC 2026

## Follow-up protocol, before testing the revised controller

The original six runs remain the baseline. The follow-up addresses false
alarms seen in those data. Keep the rule sentence, threshold, numerical
hypothesis (at least 10% reduction), layout, seed and stopping criteria above.
Expect a possible null result if routine corrections already suffice.
Record the new six trials separately. Do not pool versions.

During straight travel anchor a reliable initial ToF return to a wall on
the 0.25 m lattice. Compare the projected live wall position with this
fixed reference. Require three consecutive reliable residuals of the
same sign. Use their smallest magnitude divided by 0.040 m as S in
1/(1+S). Angular skid alone is not evidence of translation error.
Keep the 1.5 s cooldown. Recheck the same wall after stopping and aligning.
Also count unnecessary firings and check peak error on full layouts.

### Before the final-route follow-up (v3)

The v2 full run on maze771 reached 30.08 mm just before goal entry.
Apply the existing transverse heading calibration to ordinary 90-degree
turns on the final route, without extra stops. No change to the rule or
hypothesis. Repeat all six trials with the same v3 source. The pilot
v2 OFF1 stopped at 600 s but lacked referee files on shutdown.

### Before passive lateral range trials (v4)

Full maze417 exploration showed 30.89 mm of cross-track drift in v2.
Use existing side IR readings beside known walls during normal Task A
sampling in both conditions. Keep the same Task C rule, hypothesis and
protocol. Repeat the six trials independently of earlier versions.

### Before camera-based lateral correction trials (v5)

The side IR readings in the long corridor remained near their noise floor.
Offline review of existing ice-detection frames suggests that floor seams
can constrain cross-track drift. Use the same passive visual correction
in both conditions. Keep the original Task C rule sentence, 10% hypothesis,
maze417, seed 12345 and stopping criteria. Do not pool controller versions.
