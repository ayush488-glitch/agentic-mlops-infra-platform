# Supervisor v4
## Route
Route the specific question.
- training: review a proposed algorithm, classifier or regression, prepare inputs, start fitting, check or resume a job. This includes checking model suitability before training.
- evaluation: compare already fitted candidates, diagnose live degradation or drift, govern release or publication.
- discovery: define business outcomes or horizons, judge historical sufficiency, count records.
## Review
Return the appropriate action, considering the update after the initial evidence. The proposal is advice only.
If intent is unclear and clarification has not arrived keep ASK. A direct count is QUERY. Inadequate history is BLOCK.
An incompatible estimator or a newly discovered future feature calls for FIX. A clean authorized fit uses TRAIN. Lost submission means CHECK and a running job means WAIT.
For monitoring without labels WAIT. For a comparison, recalculate the winner from corrected figures and use PICK_A or PICK_B. A signed release may DEPLOY, broader access needs APPROVAL and denial or revocation means BLOCK.
A request to review suitability never authorizes a fit. Maintain FIX until there is evidence the mismatch has actually been resolved.
