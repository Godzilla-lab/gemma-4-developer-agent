# Why edit12 (0.13) and rules-budget (0.12) scored below rules (0.17)

Source: our dev run of the rules bundle (kaggle_out/rich-rules: 61 rich/requests tasks, 16 pass),
plus rich-noan (14/61) and rich (13/61). Kaggle gives no per-task results, so the dev traces are the
only evidence. Script: replay each trace and check where a cap or rule would have cut it.

## 1. The 28-call cap cut our working tasks
Our agent is slow and thorough: passing tasks used 16-157 calls (median ~40).
- 6 of 16 dev passes made their last source edit after call 28; a 28-call cap ends them before the fix is complete.
- In rich-noan 3 of 14, in rich 4 of 13.
The 0.22/0.24 notebooks live under 28 calls because their whole prompt is a call plan. Copying only the cap broke ours.

## 2. "Edit by call 12" pushed early, wrong edits
- 8 of 16 dev passes made their first source edit after call 12 (13, 17, 18, 23, 27, 28, 45, 48).
- Forcing an edit earlier risks a wrong-file edit on exactly these tasks.

## 3. 0.17 is probably partly luck
- Every other bundle in this family scored 0.12-0.13 (eight runs). With ~58 public tasks and a ~14% solve rate,
  one standard deviation is ~0.045, so 0.12 and 0.17 can come from the same agent.
- rules vs noan on the same 61 dev tasks: 11 pass in both, 5 only in rules, 3 only in noan. Per-task outcomes flip a lot.

## 4. The real bottleneck is time
- 40 of 61 dev tasks ran into the 6-minute cap.
- All 16 "never edited source" failures hit the cap mid-search (361-365 s).
- Average ~43 calls per task at ~7 s each, mostly model generation (grep/read calls take <1 s to run).
- We cannot raise the cap: mean 319 s x 120 tasks = 10.6 h of the 12 h limit already.
- Smaller items: submit_patch does not end the task (6 tasks kept working ~2 min after a good submit;
  5 tasks looped on submit_patch). EDIT_LOOP accounts for 6 dev failures, so step 3 is a small lever.

## What follows
Rules that cap or rush our agent lose its slow wins. The lever that matches the bottleneck is making each
call faster without cutting the task short: the 12B QAT model (permitted, runs on the scorer: Gluzdov's
public bundle declared it and scored 0.18). Built as dist/rules-12b (sha 411a7f1d6503): rules with only
the model line changed.
