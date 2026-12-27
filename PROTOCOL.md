# Rules, committed before any TabPFN call

**Question.** Is one minute of TabPFN-4 Thinking worth it for finding early heartbeats in people the model has never met?

**Data.** MIT-BIH Arrhythmia and MIT-BIH Supraventricular (PhysioNet, ODC-By 1.0). 284,395 beats from 121 people or recordings; 14,979 early (supraventricular) beats, 81 people with at least 10. Recordings with pacemakers are left out; recordings 201 and 202 count as one person. Beat positions come from the databases. These are finished recordings: some features use later beats, so nothing here is live detection, and nothing here is medical advice.

**Split.** Four folds by person (`results/people.csv`). At most 400 training beats per person, all beats of the test people scored. Every arm sees the same rows.

**Arms** (`scripts/run_tabpfn.py`)

| Arm | Own-rhythm features | Thinking (60 s, average precision) | Person IDs (`group_col`) |
|---|---|---|---|
| `normal` | yes | off | no |
| `normal_ids` | yes | off | yes |
| `think_ids` | yes | **on** | yes |
| `think` | yes | on | no |
| `raw_normal`, `raw_normal_ids`, `raw_think_ids` | no | off, off, on | no, yes, yes |
| `think_scrambled` (only if `think_ids` and `think` differ: 95% interval excludes zero) | yes | on | shuffled in training |

`normal_ids` matters: `group_col` also works with Thinking off, so without it a gain from the IDs would be credited to Thinking.

**Measure.** Early beats caught per 1,000, at 10 false flags per 1,000 other beats, cut-off set in each fold. Main number: the average over the 81 people with 10+ early beats. Pooled result always reported beside it. Interval: 95%, 1,000 draws, people resampled within folds, cut-offs recomputed each draw. It doesn't cover run-to-run variation of a fit; one `think_ids` fold is repeated to look at that.

**Verdict** for `think_ids` against `normal` and against `normal_ids`:
- **ON:** gain of at least 20, interval above zero, pooled gain positive.
- **HURTS:** interval below zero.
- **OFF:** otherwise, interval entirely below +20.
- **CAN'T TELL:** anything else.

Overall ON needs ON against both. OFF or HURTS against either means leave it off (HURTS overall only if both). Anything else is CAN'T TELL.

**Second kind of table, with a bet.** Hospital readmissions within 30 days (UCI Diabetes 130, 99,343 stays, 1.4 per patient), one patient-grouped split, same switch, riskiest 10% called. **Our bet: leave Thinking off.**

**Known before these rules.** Free CatBoost runs on these heartbeats (about 420 of 1,000 caught pooled, own-rhythm features help, supraventricular beats have the most room) shaped the choice of target and the margin of 20. No TabPFN model had been run on this data.

**Our guess.** 20-30% chance of ON.

**Limits.** At most 3,000,000 tokens. All results are published, whatever they say.

## Addendum: how the page's heart clips are chosen
Added after the first runs had started, before any arm's score or comparison had been looked at.

Recordings are cut into 20-second windows. A window counts if it holds at least 3 early beats and 5 normal beats. "Off" is `normal_ids` and "On" is `think_ids`, so only the switch differs. A window's score is (early beats caught minus false flags) for On, less the same for Off. The page shows the window with the highest score (**gained**), the lowest (**lost**), the zero-score one with the most early beats (**tied**), and three drawn at random with seed 0. Ties go to the first by recording name and time.

## Addendum 2: one control added after the first verdict
The first verdict was OFF: `think_ids` tied `normal_ids`, and both were ahead of `normal`. That moves the question to the IDs. So we add `normal_scrambled`: Thinking off, IDs shuffled in training, real IDs at test. It was chosen after seeing that result and is reported as exploratory. If `normal_ids` beats it, the gain comes from knowing whose beat is whose.

## Addendum 3: clip rule changed after seeing the first clips
The first clips included windows with ventricular beats. Those also sound early, so a careful listener would be marked wrong. Three clips also came from one recording. Now a window must hold no ventricular beats and no unclassified beats, and each recording can appear once (picked in the order gained, lost, tied, random). This changes only the page's demonstration, not any score.

## Addendum 4: one longer Thinking fit, declared before it was run
All results above were in: 60 seconds of Thinking added nothing over the same table with IDs. The obvious objection is that a minute is too short. So `think_ids_5min` gives Thinking 300 seconds, five times as long, on fold 0 only (the fold where the repeat showed how much a fit varies). It is compared with `normal_ids` and with both 60-second fits on the same people. One fold can't earn an ON or OFF; it is reported as exploratory, whatever it says.

## Addendum 5: a third row on the page
After the results, the page also shows `normal` ("Plain") beside `normal_ids` ("Name tag") and `think_ids` ("Name tag + Thinking"). The clips are the same six, still picked by comparing only the last two.

## Addendum 6: do the ID names give anything away? Declared before it was run
Our IDs look like `mitdb_100` and `svdb_800`. The prefix says which database a person came from, and the databases hold very different shares of early beats. Test people are never in training, but a name could still hint at their database. Shuffling the training IDs (Addendum 2) can't rule that out. So `raw_normal_codes` repeats `raw_normal_ids` (beats only, Thinking off, all four folds) with each person renamed to a random 8-character code. The rows still belong together; the name says nothing.

- Codes beat no IDs under the usual ON rule: the gain comes from knowing which beats belong together, and the names are cleared.
- Otherwise: the ID result may depend on the names. We say so at the top of the README and withdraw the claim that the name tag did it.

Codes minus the original names is reported either way.

## Addendum 7: a missing control in someone else's result. Declared before it was run
[The Thinking Switch](https://github.com/abenvenho/tabpfn-thinking-switch) (MIT licence, commit 8204210) is the best public case for Thinking. It reports gains on hard-drive failures and jet-engine wear when Thinking is told which rows belong together. In that study the ID was shown only to Thinking, so "ID + Thinking" was compared with "no ID, no Thinking": two changes at once. We add the missing arm, **ID with Thinking off** (`group_col` only), on the same splits: drives at 2,100, 21,000 and 70,000 training rows, engines at 2,000 and 20,000, three splits each.

**Rebuild check first.** Two of their plain runs must repeat within 0.002 of the published score. If not, we stop.

**Rule, per table size**, with their own smallest useful gains (0.02 average precision for drives, 0.01 RMSE of the log for engines). "Thinking minus ID" is their published "ID + Thinking" score against our "ID, Thinking off" score on the same split:
- **THINKING PAYS:** the average gain reaches the margin and all three splits agree.
- **THE ID EXPLAINS IT:** Thinking minus ID is below the margin, and ID minus plain reaches the margin in all three splits' average and direction.
- **CAN'T TELL:** anything else.

We report all five, whatever they say. Three splits make this a check, not a proof. Their Thinking arm also got a time column, which normal mode doesn't accept, so any small edge for Thinking could come from that. Our guess: the ID explains the drives; the engines could go either way.
