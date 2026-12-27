# The Skipped Beat

**Advent of TabPFN-4, Door 08: Thinking. When should Marzipan flip the switch?**

**It wasn't the thinking. It was the name tag.** We asked TabPFN-4 to find early heartbeats in people it had never met. Thinking plus person IDs caught 103 more of every 1,000 than the plain model, a clear win by the rules we set in advance. Then we gave the IDs to the plain model, with Thinking off. It did just as well, for less than a third of the tokens.

![Early beats caught per 1,000 by arm: the person ID lifts the catch, Thinking doesn't](results/hero.png)

**[▶ Play it in your browser](https://tmacleod.github.io/tabpfn_advent_day8/):** listen to a real heart, tap the early beats, and see your marks beside TabPFN-4's, with Thinking off and on.

## The answer for Marzipan

1. **Does your table have several rows per person, machine or site?** Pass that column as `group_col` and leave Thinking **off**. It works in normal mode too, and here it cost 0.4% more tokens.
2. **Then test Thinking against that**, not against the plain model. If you add the IDs and flip the switch at the same time, Thinking gets the credit for both.
3. **Flip it only if it wins by a margin you named first.** On both of our tables it didn't.

Run that test on your own table, three fits and one answer:

```
python scripts/name_tag_test.py my.csv --target failed --group machine_id --quote   # price first
python scripts/name_tag_test.py my.csv --target failed --group machine_id
```

Here is what it printed for a 14,520-beat slice of our data (86,753 tokens). With only 31 people held out, it can't tell, and it says so:

```
plain              average precision 0.668     5 s    12,000 tokens
+ IDs              average precision 0.663     5 s    12,000 tokens
+ IDs + Thinking   average precision 0.669    79 s    62,753 tokens
ID column: -0.005 (-0.089 to +0.090), no clear gain
Thinking: +0.006 (-0.016 to +0.039), no clear gain
```

## What we measured

284,395 heartbeats from 121 people or recordings, split so that nobody is in both training and test. The score is the share of early (supraventricular) beats caught when 10 of every 1,000 other beats may be flagged by mistake, averaged over the 81 people who have at least 10 early beats.

| Table | Thinking | Person ID | Caught per 1,000 | All beats pooled | Tokens per run | Fit + predict |
|---|---|---|---:|---:|---:|---:|
| Beats only | off | no | 332 | 351 | 33,827 | 10 s |
| Beats only | off | **yes** | **455** | 400 | 33,966 | 9 s |
| Beats only | 60 s | yes | 435 | 396 | 117,372 | 111 s |
| + own rhythm | off | no | 480 | 388 | 34,662 | 9 s |
| + own rhythm | off | shuffled | 472 | 382 | 34,801 | 11 s |
| + own rhythm | 60 s | no | 479 | 382 | 118,764 | 83 s |
| + own rhythm | off | **yes** | **534** | 422 | 34,801 | 6 s |
| + own rhythm | 60 s | yes | 531 | 423 | 119,043 | 95 s |

"Own rhythm" means six features that compare each beat with that person's usual timing. CatBoost, with no IDs, catches 483 with own rhythm and 353 without. One run is one of four folds: about 36,000 training beats, about 71,000 scored. Times include the network.

**Did Thinking help, with everything else equal?** No, three times out of three.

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

Shuffled IDs did nothing (−8, −28 to +6), so an extra column isn't enough: the model needs to know whose beat is whose. That result is borderline. With other random seeds for the interval, its lower end falls between −1 and +1.

**The trap.** On the beats-only table, "Thinking with IDs" against "plain" reads **+103 (+28 to +154)** and passes our ON rule. That comparison changes two things at once, and the switch wasn't the one that worked.

![Tokens against early beats caught](results/tradeoff.png)

## Is a minute too short? Is it luck?

We repeated one 60-second fit and ran one of 300 seconds, on the same 30 people, 20 of whom count in the average (one fold, so a check and not a verdict):

| Own rhythm, with IDs | Caught per 1,000 | Tokens |
|---|---:|---:|
| Thinking off | 533 | 34,648 |
| 60 s | 529 | 118,736 |
| 60 s, repeated | 526 | 118,736 |
| 300 s | 527 | 316,496 |

Five times the thinking bought nothing here, and a repeat moved the score by 4.

## A second kind of table, and a bet

Before running it, we bet that Thinking would not help with hospital readmissions (99,343 stays, 1.4 per patient). If a hospital can phone the riskiest 10% of patients, how many calls per 1,000 reach someone who will be back within 30 days?

| | Per 1,000 calls | Tokens |
|---|---:|---:|
| Plain | 294 | 39,841 |
| + patient ID | 297 | 39,970 |
| + patient ID + Thinking | 293 | 111,007 |

Thinking minus the same table with IDs: −4 (−12 to +5). The bet held. With so few stays per patient, the ID had little to add as well.

## Limits

- **We tested short Thinking on two kinds of table.** Longer efforts, wide tables or other targets may behave differently. That is what the script is for.
- **The ID gain is uneven.** On the own-rhythm table the typical (median) person gained nothing, and without the three people helped most the average gain falls from +55 to +28. On beats only, it falls from +123 to +96.
- **Pooled over all beats, no ID gain is certain** (+50, −119 to +163 on beats only), because a few people hold most of the early beats.
- **The shuffled-ID control and the 5-minute fit were added after the first results**; [PROTOCOL.md](PROTOCOL.md) says when. The main rules were committed before the first TabPFN call.
- **This is not a medical device.** The recordings are finished, some features look at later beats, and the databases supply the beat positions. Pacemaker recordings are left out.
- Intervals resample people, not fits.

## Rebuild every number, free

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
.venv/bin/python scripts/run_tabpfn.py --arms normal normal_ids think_ids think normal_scrambled raw_normal raw_normal_ids raw_think_ids
.venv/bin/python scripts/run_tabpfn.py --arms think_ids --folds 0 --rep 1
.venv/bin/python scripts/run_tabpfn.py --arms think_ids_5min --folds 0
.venv/bin/python scripts/run_hospital.py
```

In all we used 2,821,753 tokens: 2,735,000 for the experiments and 86,753 to try the script above. Charges matched the quotes, except that two hospital runs with Thinking off cost 9,186 tokens more than quoted.

## Credits

- Heart recordings: MIT-BIH Arrhythmia Database (Moody and Mark, *IEEE Eng in Med and Biol* 20(3):45-50, 2001) and MIT-BIH Supraventricular Arrhythmia Database (Greenwald, 1990), from [PhysioNet](https://physionet.org) (Goldberger et al., *Circulation* 101(23):e215-e220, 2000), [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/).
- Hospital stays: [Diabetes 130-US Hospitals](https://archive.ics.uci.edu/dataset/296/diabetes+130-us+hospitals+for+years+1999-2008) (Strack et al., 2014), CC BY 4.0.
- Font: Fredoka, SIL Open Font License.
- Built with Claude Code; the idea came out of a four-model council (Claude Opus 5.6, Claude Fable 5.2, Gemini Neon, GPT Astra 6.3).
