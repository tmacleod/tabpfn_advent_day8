# The Skipped Beat

**Advent of TabPFN-4, Door 08: Thinking. When should Marzipan flip the switch?**

**It wasn't the thinking. It was the name tag.** We asked TabPFN-4 to find early heartbeats in people it had never met. Adding person IDs and Thinking together looked like a big win for Thinking. Then we kept the IDs and switched Thinking off:

| Same heartbeats, beats-only table | Early beats caught per 1,000 | Fit + predict | Tokens |
|---|---:|---:|---:|
| Plain | 332 | 10 s | 34k |
| Person IDs + Thinking | 435 | 111 s | 117k |
| **Person IDs, Thinking off** | **455** | **9 s** | **34k** |

The main test, fixed before the first run, used a richer table. There, Thinking with IDs gained 51 per 1,000 over plain (95% interval −12 to +93), but lost 4 against the same model with IDs (−24 to +9). We had said 20 was the smallest gain worth paying for. **Verdict: leave it off.**

**It isn't just hearts.** A public study found that Thinking pays on hard-drive failures and jet-engine wear, but gave the ID only to Thinking. We ran the missing case, the ID with Thinking off: it [explains the gain at four of the five table sizes where they reported one](#the-same-missing-control-in-a-published-result).

[![A heart trace with rows of marks: experts, you, plain, name tag, name tag plus Thinking](results/game.png)](https://tmacleod.github.io/tabpfn_advent_day8/)

**[▶ Play it in your browser](https://tmacleod.github.io/tabpfn_advent_day8/):** listen to a real heart, tap the early beats, and compare your marks with TabPFN-4's. Above, with sample taps, is the clip where Thinking gained the most; the next one is where it lost the most.

## The answer for Marzipan

1. **Does your table have several rows per person, machine or site?** Try that column as `group_col` first, with Thinking **off**. It works in normal mode too, and here it cost 0.4% more tokens.
2. **Then test Thinking against that**, not against the plain model. If you add the IDs and flip the switch at the same time, you can't tell which one helped.
3. **Flip it only if it wins by a margin you named first.** On our two kinds of table it didn't, and at four of five published table sizes it didn't either.

This script runs that test on your own table: three fits, then a verdict on each switch.

```
python scripts/name_tag_test.py my.csv --target failed --group machine_id --quote   # price first
python scripts/name_tag_test.py my.csv --target failed --group machine_id
```

## What we measured

284,395 heartbeats from 121 people or recordings, split so that nobody is in both training and test. The score is the share of early (supraventricular) beats caught when 10 of every 1,000 other beats may be flagged by mistake, averaged over the 81 people who have at least 10 early beats. The cut-off is set on the test fold itself, the same way for every arm, so read the scores as a comparison and not as a forecast.

![Early beats caught per 1,000 by arm: person IDs lift the catch, Thinking doesn't](results/hero.png)

| Table | Thinking | Person ID | Caught per 1,000 | All beats pooled | Average precision | Tokens per run | Fit + predict |
|---|---|---|---:|---:|---:|---:|---:|
| Beats only | off | no | 332 | 351 | 0.566 | 33,827 | 10 s |
| Beats only | off | **yes** | **455** | 400 | 0.651 | 33,966 | 9 s |
| Beats only | 60 s | yes | 435 | 396 | 0.640 | 117,372 | 111 s |
| + own rhythm | off | no | 480 | 388 | 0.614 | 34,662 | 9 s |
| + own rhythm | off | shuffled | 472 | 382 | 0.603 | 34,801 | 11 s |
| + own rhythm | 60 s | no | 479 | 382 | 0.611 | 118,764 | 83 s |
| + own rhythm | off | **yes** | **534** | 422 | 0.651 | 34,801 | 6 s |
| + own rhythm | 60 s | yes | 531 | 423 | 0.649 | 119,043 | 95 s |

"Own rhythm" means six features that compare each beat with that person's usual timing. CatBoost, with no IDs, catches 483 with own rhythm and 353 without. One run is one of four folds: about 36,000 training beats, about 71,000 scored. Times include the network.

Thinking was told to optimise average precision. It didn't improve that either: 0.640 against 0.651, 0.649 against 0.651, and 0.611 against 0.614. Meanwhile, plain mode with IDs on raw beats (0.651) matched the table with hand-made rhythm features and IDs (0.651).

**Did Thinking help, with everything else equal?** None of the three comparisons leaves room for a gain of 20 per 1,000.

| Thinking on minus off | Gain per 1,000 (95% interval) | People helped / hurt | Verdict |
|---|---:|---:|---|
| Own rhythm, both with IDs (the main test) | −4 (−24 to +9) | 21 / 28 | **OFF** |
| Own rhythm, both without IDs | −1 (−19 to +10) | 21 / 25 | **OFF** |
| Beats only, both with IDs | −20 (−44 to +13) | 28 / 32 | **OFF** |

**Did the name tag help, with Thinking off?** Yes on the simpler table; probably on the richer one.

| ID minus no ID | Gain per 1,000 (95% interval) | People helped / hurt | Verdict |
|---|---:|---:|---|
| Beats only | +123 (+28 to +177) | 56 / 14 | **ON** |
| Own rhythm | +55 (−6 to +105) | 36 / 28 | **CAN'T TELL** |
| Own rhythm, true IDs minus shuffled IDs | +63 (+1 to +121) | 39 / 28 | **ON, barely** |

Shuffled IDs added nothing over plain (−8, −28 to +6), which suggests that the grouping itself matters and not just an extra column. This control is borderline: with other random seeds the interval's lower end falls between −1 and +1. We didn't run it on the beats-only table. Gains are computed before rounding.

**Is the ID cheating?** Test people never appear in training, so no ID can be memorised. But ours look like `mitdb_100` and `svdb_800`, which names the source database, and one has 66 early beats per 1,000 while the other has 28. So we gave everyone a random code name and ran the beats-only table again. All 284,395 predictions came out identical (455 per 1,000). The model uses which beats belong together, not what the person is called.

**The trap.** On the beats-only table, "Thinking with IDs" against "plain" reads **+103 (+28 to +154)** and passes our ON rule. That comparison changes two things at once. With the IDs alone, the gain is +123.

![Tokens against early beats caught](results/tradeoff.png)

## Is a minute too short? Is it luck?

We repeated one 60-second fit and ran one of 300 seconds, on the same 30 people, 20 of whom count in the average (one fold, so a check and not a verdict):

| Own rhythm, with IDs | Caught per 1,000 | Tokens |
|---|---:|---:|
| Thinking off | 533 | 34,648 |
| 60 s | 529 | 118,736 |
| 60 s, repeated | 526 | 118,736 |
| 300 s | 527 | 316,496 |

Five minutes against off is −5 (−35 to +25): no sign of a gain, though one fold is too small to rule out 20. It used nine times the tokens. The repeat moved the score by 4.

## The same missing control, in a published result

[The Thinking Switch](https://github.com/abenvenho/tabpfn-thinking-switch) is the most thorough public study of Thinking we found. It reports that Thinking pays when rows repeat per machine and Thinking is told which rows belong together. There, the ID was given only to Thinking, so the comparison changes two things, as Marzipan did. Because its code and scores are open, we could add the missing arm on the same splits: **the ID, with Thinking off**.

| Table | Training rows | Plain | ID + Thinking (theirs) | ID, Thinking off (ours) | Thinking minus ID (three splits) | Tokens, theirs / ours | Verdict |
|---|---:|---:|---:|---:|---:|---:|---|
| Hard drives | 70,000 | 0.558 | 0.598 | **0.628** | −0.029 (−0.008, −0.057, −0.023) | 149,151 / 25,018 | THE ID EXPLAINS IT |
| Hard drives | 21,000 | 0.533 | 0.578 | **0.588** | −0.010 (−0.004, −0.024, −0.003) | 119,928 / 12,000 | THE ID EXPLAINS IT |
| Hard drives | 2,100 | 0.428 | 0.491 | 0.458 | +0.033 (+0.117, −0.015, −0.003) | 72,274 / 12,000 | CAN'T TELL |
| Jet engines* | 20,000 | 0.269 | 0.253 | 0.254 | +0.001 (+0.003, −0.000, +0.001) | 114,165 / 12,000 | THE ID EXPLAINS IT |
| Jet engines* | 2,000 | 0.304 | 0.293 | 0.293 | +0.001 (+0.006, −0.001, −0.002) | 40,846 / 12,000 | THE ID EXPLAINS IT |

Average precision for drives; \*error (RMSE of the log) for engines, where lower is better. Gains are signed so that plus favours Thinking.

**The ID explains the gain at four of five table sizes.** On the smallest drive table Thinking may add something, but all of it comes from one split. The verdict rule and its margins (theirs: 0.02 and 0.01) were [committed before the run](PROTOCOL.md). Two of their plain runs repeated within 0.002 first. With three splits each this is a check, not a proof, and their other findings, such as hand-made window features being hard to beat, are untouched.

## A second kind of table, and a bet

Before running it, we bet that Thinking would not help with hospital readmissions (99,343 stays, 1.4 per patient). If a hospital can phone the riskiest 10% of patients, how many calls per 1,000 reach someone who will be back within 30 days?

| | Per 1,000 calls | Tokens |
|---|---:|---:|
| Plain | 294 | 39,841 |
| + patient ID | 297 | 39,970 |
| + patient ID + Thinking | 293 | 111,007 |

Thinking minus the same table with IDs: −4 (−12 to +5). The bet held. The ID added just 3 per 1,000 here, on a table where most patients appear once.

## What the script prints

For a 14,520-beat slice of our data (86,753 tokens). With only 31 people held out, it can't tell, and it says so:

```
plain              average precision 0.668     5 s    12,000 tokens
+ IDs              average precision 0.663     5 s    12,000 tokens
+ IDs + Thinking   average precision 0.669    79 s    62,753 tokens
ID column: -0.005 (-0.089 to +0.090), no clear gain
Thinking: +0.006 (-0.016 to +0.039), no clear gain
```

Its verdict uses average precision and has no minimum gain built in, so name your own.

## Limits

- **We tested short Thinking on two kinds of table.** Longer efforts, wide tables or other targets may behave differently. That is what the script is for.
- **The ID gain is uneven.** On the own-rhythm table the typical (median) person gained nothing, and without the three people helped most the average gain falls from +55 to +28. On beats only, it falls from +123 to +96.
- **Pooled over all beats, no ID gain is certain** (+50, −119 to +163 on beats only), because a few people hold most of the early beats.
- **The shuffled-ID control, the 5-minute fit and the code-name check were added after the first results**; [PROTOCOL.md](PROTOCOL.md) says when. The main rules were committed before the first TabPFN call.
- **This is not a medical device.** The recordings are finished, some features look at later beats, and the databases supply the beat positions. Pacemaker recordings are left out.
- Intervals resample people, not fits.

## Rebuild the results, free

Needs Python 3.13. No API key and no tokens:

```
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/download_data.py      # heart recordings and hospital table
.venv/bin/python scripts/build_beats.py
.venv/bin/python scripts/analyze.py            # all results, from saved predictions
.venv/bin/python scripts/make_figures.py
.venv/bin/python scripts/make_demo.py          # the page's heart clips
.venv/bin/python -m pytest -q tests
```

## Rerun the experiments

Set `TABPFN_TOKEN`. Every call prints its price first (`--quote` stops there), and finished runs are skipped, so start from an empty `results/runs.jsonl`.

```
.venv/bin/python scripts/run_catboost.py
.venv/bin/python scripts/run_tabpfn.py --arms normal normal_ids think_ids think normal_scrambled raw_normal raw_normal_ids raw_normal_codes raw_think_ids
.venv/bin/python scripts/run_tabpfn.py --arms think_ids --folds 0 --rep 1
.venv/bin/python scripts/run_tabpfn.py --arms think_ids_5min --folds 0
.venv/bin/python scripts/run_hospital.py
git clone https://github.com/abenvenho/tabpfn-thinking-switch rival && git -C rival checkout 8204210
.venv/bin/python rival/scripts/prepare_data.py --datasets cmapss backblaze    # about 1 GB
.venv/bin/python scripts/run_rival.py rival
```

In all we used 3,200,671 tokens: 3,113,918 for the experiments and 86,753 to try the script above. Charges matched the quotes, except that two hospital runs with Thinking off cost 9,186 tokens more than quoted.

## Credits

- The Thinking Switch by Agnaldo Calvi Benvenho (MIT licence): splits, plain scores and Thinking scores for the drives and engines. Drive data: [Backblaze](https://www.backblaze.com/cloud-storage/resources/hard-drive-test-data). Engine data: NASA C-MAPSS (Saxena and Goebel, 2008).
- Heart recordings: MIT-BIH Arrhythmia Database (Moody and Mark, *IEEE Eng in Med and Biol* 20(3):45-50, 2001) and MIT-BIH Supraventricular Arrhythmia Database (Greenwald, 1990), from [PhysioNet](https://physionet.org) (Goldberger et al., *Circulation* 101(23):e215-e220, 2000), [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/).
- Hospital stays: [Diabetes 130-US Hospitals](https://archive.ics.uci.edu/dataset/296/diabetes+130-us+hospitals+for+years+1999-2008) (Strack et al., 2014), CC BY 4.0.
- Font: Fredoka, SIL Open Font License.
- Built with Claude Code; the idea came out of a four-model council (Claude Opus 5.6, Claude Fable 5.2, Gemini Neon, GPT Astra 6.3).
