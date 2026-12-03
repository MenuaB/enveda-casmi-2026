# EXP031 — fast hidden readings

**Order (user, 2026-11-17):** lower the bar for our own ideas, use the five daily submissions on fast and simple ideas, and let the hidden set judge them.
No plan document and no local proxy gate. Two rules of the user's stay: no visible-test leak, no NIST data.

**Base from 11-25:** N2, public **.505** (`exp031-n2` v1, submission 58803493, read on 11-24): N1b with the public .505 chain's cells on our packaging. Fallback: N1b, public **.492** (`exp030-n1b` v1, submission 58422208), the base of every reading through 11-24. One public molecule at rank 1 is .0077; one rank-2-to-1 move is .0038.

**How a reading is used.**

| Reading | Meaning | What happens |
|---|---|---|
| ≥ .500 | at least one molecule gained | goes into the stack; the stack gets its own reading |
| .493 – .499 | less than one molecule | kept; two or more of these are combined for one reading |
| ≤ .492 | no gain | dropped, unless it was one arm of a dose series or it is "own, at par" (next row) |
| .487 – .492, and the change is our own model or a mechanism of our own | at par by a different route (the user, 11-21: "even if we equal the previous best its valuable if it's our model or at least something different than the swarm of public notebooks") | kept as **own, at par**; these are stacked and the stack gets its own reading. A variant made of public models only stays dropped at par. .005 is the size below which a public difference is not evidence |

**From 11-25 the bands move with the base (+.013):** ≥ .513 goes into the stack; .506 – .512 kept; ≤ .505 dropped; .500 – .505 and our own model or mechanism = own, at par. The Δ column of a row dated 11-25 or later is against .505.

**Picks (the user selects):** pick 1 is the plain chain (N1b through 11-24, N2 from 11-24's reading on). Pick 2 is the best stack once one exists; since 11-21 a stack of own changes that holds par counts for pick 2 as well, because it is a different bet from the public notebooks at the same public score. Many readings on 130 molecules select partly on
noise, so the climbed build is never the only pick.

**What still runs before every push** (it protects the slot and the GPU quota, it does not judge the idea): a 48-molecule CPU replay of the notebook
(about 1 minute), the fast-path proof (about 4 minutes), `scripts/gate.py`.

## Readings

| Day (UTC) | Name | One change on N1b | Submission | Public | Δ vs .492 |
|---|---|---|---|---:|---:|
| 11-17 | OV3 | library overlay: the next two distinct library structures take ranks 2 and 3 | 58462252 | .492 | 0 (own, at par; relabelled 11-21) |
| 11-17 | OV70 | library overlay: minimum cosine for a rank-1 promotion .80 → .70 | 58462258 | .484 | −.008 (dropped) |
| 11-17 | NT5 | network cell: edge threshold .6 → .5 | 58462845 | .486 | −.006 (dropped) |
| 11-17 | R1 | the EXP030 reranker as fitted (score alone, 25 + outsiders), before the overlay | 58462853 | .407 | −.085 (dropped) |
| 11-17 | R1S | the EXP030 reranker blended with the chain's order (weight 1.0) | 58463810 | .480 | −.012 (dropped) |
| 11-18 | OVG | library overlay: a third reference source, the rest of GNPS (443,930 spectra, 50,796 structures new to the overlay), same .80 rule | 58486416 | .473 | −.019 (dropped) |
| 11-18 | LNET | library analogues (all three libraries) vote on the list, weight .35 | 58486441 | .490 | −.002 (own, at par; relabelled 11-21) |
| 11-18 | OVG90 | OVG, but the new source promotes only at cosine ≥ .90 | 58486775 | .488 | −.004 (own, at par; relabelled 11-21) |
| 11-18 | LNET10 | LNET at weight 1.0 | 58486789 | .457 | −.035 (dropped) |
| 11-18 | OV85 | library overlay: minimum cosine for a rank-1 promotion .80 → .85 | 58486996 | .485 | −.007 (dropped) |
| 11-19 | SCB1 | neural scorer: our own trained model b1 (13.0 M parameters, diagnostic .795) in the public long-trained model's place; the 50/50 average stays | 58531012 | .470 | −.022 (dropped) |
| 11-19 | NEUO | neural scorer: the public long-trained model alone (the 16-epoch model gets weight 0) | 58531032 | .471 | −.021 (dropped) |
| 11-19 | NEG3 | a listed structure whose own training spectra all match the query below cosine .3 goes behind the rest | 58531443 | .488 | −.004 (own, at par; relabelled 11-21) |
| 11-19 | NEG5 | NEG3 with the threshold at cosine .5 | 58531458 | .480 | −.012 (dropped) |
| 11-19 | NEG7 | NEG3 with the threshold at cosine .7 | 58531780 | .469 | −.023 (dropped) |
| 11-20 | V80B | neural scorer twin: the public long-trained run's own best-validation checkpoint (epoch 52 of its 90 % run, diagnostic .660) in its refit model's place; same recipe, size and average | 58585273 | .491 | −.001 (dropped) |
| 11-20 | V80L | neural scorer twin: the same run's last checkpoint (epoch 56, diagnostic .658) in the refit model's place | 58585296 | .480 | −.012 (dropped) |
| 11-20 | SCB1E | neural scorer: our model b1e (13.0 M parameters, instrument emphasis, diagnostic .778 / .849 enveda-180) in the public long-trained model's place | 58585708 | .477 | −.015 (dropped) |
| 11-20 | SCL1C | neural scorer: our model l1c (the public size, 2.96 M parameters, 120,000 steps, diagnostic .726 / .780) in the public long-trained model's place | 58585727 | .474 | −.018 (dropped) |
| 11-20 | MW4 | the Mirror in the final joint re-rank for molecules without a real [M+H]+ spectrum, weight 4.0 | 58586049 | .489 | −.003 (own, at par; relabelled 11-21) |
| 11-21 | PUBO | neural scorer: the public 16-epoch model alone (weights 1 / 0; NEUO's mirror image) | 58641072 | .487 | −.005 (dropped) |
| 11-21 | ENT | neural scorer: the long-trained half = mean of that public run's three checkpoints (refit, best, last; 1/6 each); the 16-epoch model keeps .5 | 58641104 | .482 | −.010 (dropped) |
| 11-21 | ENT5 | neural scorer: both halves = mean of their own run's checkpoints (16-epoch run: two at .25; long run: three at 1/6); five public models | 58641471 | .489 | −.003 (dropped) |
| 11-21 | ENA | neural scorer: our large model b1 joins the source's two as a third, 1/3 each; nothing removed | 58641483 | .477 | −.015 (dropped) |
| 11-21 | ENF | neural scorer: nine models, three families at 1/3 (16-epoch run 2, long public run 3, ours 4) | 58642101 | .474 | −.018 (dropped) |
| 11-22 | NONEU | neural scorer switched off: the finalists' neural order = the pipeline's own order; every weight and constant unchanged | 58693095 | .475 | −.017 (dropped; the layer's worth) |
| 11-22 | SCS8O | neural scorer: our own 8,000-step run of the public recipe (s8, diagnostic .494 / .533 enveda-180) alone (PUBO's twin; the public 16-epoch model gets weight 0) | 58693120 | .471 | −.021 (dropped) |
| 11-22 | S8R | neural scorer: s8 in the public 16-epoch model's place, 50/50 with the public long-trained refit (v80) | 58693495 | .479 | −.013 (dropped) |
| 11-22 | SCS4O | neural scorer: the same recipe and seed stopped at 4,000 steps (s4, diagnostic .404 / .439) alone | 58693511 | .469 | −.023 (dropped) |
| 11-22 | OWN3 | own stack: the Mirror in the final re-rank at weight 4.0 (MW4) + library analogues voting at weight .35 (LNET) + library structures at ranks 2 and 3 (OV3) | 58693851 | .487 | −.005 (own, at par; kept) |
| 11-23 | SCK16SO | neural scorer: our rerun of the public kit's refit stage with the public seed (k16s, one H100; agreement with the public model .904, same top candidate on 30 of 48) alone | 58748533 | .475 | −.017 (dropped; = no layer) |
| 11-23 | SCK16AO | neural scorer: the same rerun with a new seed (k16a; agreement .768, 17 of 48) alone | 58748571 | .474 | −.018 (dropped) |
| 11-23 | PUBHO | neural scorer: the public 16-epoch run's own 90 % model (`best_validation_model.pt`) alone; public models only | 58749000 | .464 | −.028 (dropped; public only) |
| 11-23 | K16E4O | neural scorer: the mean of our four new-seed reruns (k16a - k16d, .25 each) alone | 58749011 | .471 | −.021 (dropped) |
| 11-23 | K16E4R | neural scorer: k16a - k16d (.125 each) in the public 16-epoch model's place, beside the public long-trained refit (v80, .5): the short half of the average is ours, the long half public | 58749279 | .487 | −.005 (own, at par; kept) |
| 11-24 | KK4 | neural scorer: k16a - k16d and k52a - k52d (our four short and four long runs of the public recipe, .125 each), both public models at weight 0: every scorer weight ours | 58801910 | .474 | −.018 (dropped; = no layer) |
| 11-24 | X16E4R | neural scorer: K16E4R with x16a - x16d (the same recipe and seeds on train.parquet + 141,690 molecules it does not hold) in k16a - k16d's place | 58802081 | .478 | −.014 (dropped; −.009 against K16E4R) |
| 11-24 | V505 | the public notebook kozykappa/casmi26-lb-0-505, unchanged, on our account (a measurement of the public claim) | 58802097 | .505 | +.013 (the public claim holds on our account; not a candidate) |
| 11-24 | N2 | the public .505 chain's cells (network stage D-L1, wider overlay library, P5 tail, FR 3-25, APRIOR, UNIQ, NPX, E180X), verbatim, on our packaging | 58803493 | **.505** | +.013 (= V505: the port is faithful; **new base from 11-25**) |
| 11-24 | N2K | N2 with K16E4R's scorer (k16a - k16d as the short half of the neural average, beside the public long-trained model) | 58803508 | .500 | +.008 on N1b; −.005 against N2 (own, at par on N2; kept) |
| 11-25 | N2X | N2 without the overlay library's 117 NIST-named rows (control of every build from 11-25, and a repeat reading of the plain chain); Δ from here on is against N2X once it reads, .505 until then | 58856528 | **.505** | = N2 (.505): dropping the 117 NIST-named rows costs nothing on the public split, and the plain chain repeats; **N2X = base from 11-26** |
| 11-25 | N2OWN | the whole own build on N2X: Mirror 4.0 + LNET .35 + OV3 + K16E4R's scorer | 58856555 | .484 | −.021 (dropped; the parts alone read −.004, −.009, −.005 and 0 to −.001 on N1b: about additive) |
| 11-25 | N2A | N2X with `_AP_KEEP1` False (the adduct-pattern prior may change rank 1) | 58856970 | .505 | 0 (tie; a public knob, not ours: not kept) |
| 11-25 | N2M | N2X with the Mirror at weight 4.0 in the final joint re-rank | 58856986 | .501 | −.004 (own, at par; kept; MW4 on N1b read −.003) |
| 11-25 | N2L | N2X with LNET (library analogues voting at .35) | 58857241 | .496 | −.009 (dropped; LNET on N1b read −.002) |
| 11-26 | N2PK | N2X with our four reruns of the public 16-epoch recipe at .0625 each beside both public models (Δ from here on against N2X .505) | 58916184 | .500 | −.005 (own, at par; kept; the same as N2K at four times the share) |
| 11-26 | N2O | N2X with OV3 (library structures at ranks 2 and 3) | 58916214 | .505 | 0 (own, at par exactly, as on N1b; kept) |
| 11-26 | N2M2 | N2X with the Mirror at weight 2.0 | 58916615 | **.509** | **+.004** (kept: the first own change above its base in 50 readings; one rank-2-to-1 move in size, below the .005 evidence line) |
| 11-26 | N2MK | N2X with Mirror 4.0 + OV3 + K16E4R's scorer half | 58916635 | .498 | −.007 (dropped) |
| 11-26 | N2T | N2X with the overlay's rank-2 tier from cosine .60 (the chain: .72) | 58916923 | .505 | 0 (tie; a public knob, not kept; the tier did not fire on the replay either) |
| 11-27 | N2M2R | repeat reading of N2M2: the same kernel version 1 submitted again (no commit) | 58970831 | **.509** | **+.004** (= N2M2 exactly: the reading repeats on a second hidden run of the same kernel version) |
| 11-27 | N2M1 | N2X with the Mirror at weight 1.0 | 58971997 | .505 | 0 (the Mirror at 1.0 changes nothing that scores; dose arm, not kept) |
| 11-27 | N2M3 | N2X with the Mirror at weight 3.0 | 58972029 | .501 | −.004 (= the Mirror at 4.0; dose arm, not kept) |
| 11-27 | N2M2O | N2X with Mirror 2.0 + OV3 | 58972461 | **.509** | **+.004** (= N2M2: OV3 adds nothing and costs nothing, the third exact par; kept: the own build with two mechanisms) |
| 11-27 | N2M2P | N2X with Mirror 2.0 + OV3 + our four scorer runs at .0625 each | 58972473 | .506 | +.001 (kept: the fullest own build above the base; the scorer runs cost .003 here) |
| 11-28 | N2M15 | N2X with the Mirror at weight 1.5 | 59025022 | .505 | 0 (dose arm, not kept) |
| 11-28 | N2M25 | N2X with the Mirror at weight 2.5 | 59025054 | .505 | 0 (dose arm, not kept) |
| 11-28 | N2M2B | N2X with the Mirror at 2.0 added beside ICEBERG and the proxy GLACIER (EXP024's B2 arm) | 59025432 | **.509** | **+.004** (= N2M2: the added-term branch at 2.0 reads the same; kept as a variant of N2M2) |
| 11-28 | N2M4B | the same added-term branch at weight 4.0 | 59025448 | .505 | 0 (dose arm, not kept) |
| 11-28 | N2M2K3 | N2X with Mirror 2.0 + the overlay's minimum matched peaks 4 → 3 | 59025719 | **.509** | **+.004** (= N2M2, as the replay said: the looser match changes nothing that scores; not kept as its own build) |
| 11-29 | N2V | N2X + the public .509 chain's last cell (virtual natural-product tier, public library and prior) | 59075495 | **.509** | **+.004** (= the public notebook's own .509: the tier ports onto our chain at full size; kept as the reference for the own-library builds) |
| 11-29 | N2VM2 | the same tier on N2M2 (Mirror at weight 2.0) | 59075521 | **.513** | **+.008** (the tier and the Mirror add up: +.004 each; best reading so far; public library and prior, so CC-BY-NC-SA assets without build code) |
| 11-29 | N2W | N2X + the tier on OUR library with OUR prior at weight .25 (public scorers in the tier) | 59090436 | .502 | −.003 (−.007 against N2V .509, its public-library twin: with our prior v1 the tier costs instead of gaining; dropped as a build, kept as the reference for the next prior) |
| 11-29 | N2WM2 | the same on N2M2 (Mirror at weight 2.0): the own-library twin of N2VM2 | 59090448 | .506 | +.001 (−.007 against N2VM2 .513 and −.003 against N2M2 .509: the same loss as on the plain line; kept, not a pick candidate) |
| 11-29 | N2WSM2 | N2WM2 with OUR scorers (k52a, x52a) in the tier's re-rank | 59092738 | .505 | .000 (−.001 against N2WM2: our two scorers do the public scorers' job in the tier; own, at par) |
| 11-30 | N2WQM2 | N2M2 + the tier on OUR library with OUR prior v2 (no PubChem flag, structure fingerprint) at weight .25 | 59129234 | **.512** | **+.007** (−.001 against N2VM2 .513, its public-library twin; +.003 against N2M2 .509; +.006 against N2WM2 .506 with prior v1: with prior v2 our own library step does the public one's job. **Best own build**; kept) |
| 11-30 | N2WQ4M2 | the same at weight .4 (the public prior's reach) | 59129265 | **.510** | **+.005** (−.002 against N2WQM2: more weight on the prior does not help, so prior v3, which is v2 with more spread, gets no slot; kept, not a pick candidate) |
| 11-30 | N2WQSM2 | N2WQM2 with OUR scorers (k52a, x52a) in the tier: every model and data file of the step ours | 59129749 | **.508** | **+.003** (−.004 against N2WQM2, −.001 against N2M2: the first build above the base in which every model and data file of the library step is ours; own, at par with N2M2) |
| 11-30 | N2WQPA | PROBE on N2X: the tier's own top 25 (prior v2) on the stratum the tier is applied on | 59129769 | .013 | probe (the library's structures that the pipeline list does not hold carry .013 when they stand alone: the most any merge rule can add. The merge collects .003-.004 of it) |
| 11-30 | N2WQPB | PROBE on N2X: the same on the stratum the public rule skips | 59130037 | .000 | probe (no credit on the stratum the public rule skips: the skip is right, no rule of our own is needed there. The tier ran: a failed tier would read near .5) |
| 12-01 | N2WQC8M2 | N2WQM2 with the merge margins 1.5 / 1.0 moved to .8 / .3 (our prior's level: its top rows sit 2.9 log-odds under the public prior's) | 59181876 | **.512** | **+.007** (.000 against N2WQM2 .512: on the .509 cell the margins at our prior's level change nothing that the public set sees; kept, not a pick candidate) |
| — | N2WQC3M2 | N2WQC8M2 with margins .3 / −.2 (looser by another .5: the dose) | not pushed | | built and gate-ready; slot given away on 11-30: the public arm `c` .75 on the public prior read −.003, so a looser lower margin is expected to lose |
| — | N2WQK0M2 | N2WQM2 with no tier structure above the pipeline's first two answers (kmax 0: the block from rank 3 only) | not pushed | | built and gate-ready; a spare (the public lists cut short already say ranks 3-25 hold .009) |
| — | N2WQP1 | PROBE on N2X: the tier's first new structure alone (score / .0077 = molecules whose answer it is) | not pushed | | built and gate-ready; a spare (the new cell changes the tier's first structure) |
| — | N2WQSPA | PROBE on N2X: N2WQPA with OUR scorers in the tier's re-rank (the ceiling under our ordering; .013 under the public scorers') | not pushed | | built and gate-ready; a spare |
| 12-01 | N2VEM2 | FRANK: N2M2 + the public .512 notebook's tier cell verbatim (kmax 1, third re-rank scorer = the pipeline's v80, parent-spectrum evidence; public library, prior and parent file) | 59181309 | **.515** | **+.010** (+.002 against N2VM2 .513; the public chain gained +.003 from the same cell: **best reading so far, the best-of-everything candidate**; public library, prior and parent file are CC-BY-NC-SA) |
| 12-01 | N2WQEM2 | OWN: the same cell on OUR library, OUR prior v2 and OUR parent file (the cell's scorers) | 59181320 | **.513** | **+.008** (+.001 against N2WQM2 .512; −.002 against N2VEM2, its public-library twin: our library, prior and parent file carry the .512 cell as well as the public ones, inside the noise) |
| 12-01 | N2WQESM2 | OWN: N2WQEM2 with OUR two scorers in the tier and no third one: every model and data file of the step ours | 59181645 | **.509** | **+.004** (+.001 against N2WQSM2 .508; −.004 against N2WQEM2: our two scorers cost the same .004 in this cell as in the .509 cell; the best build in which every model and data file of the library step is ours) |
| 12-01 | N2WQEC8M2 | OWN: N2WQEM2 with the merge margins at our prior's level (.8 / .3) | 59181658 | **.514** | **+.009** (+.001 against N2WQEM2 .513; −.001 against N2VEM2: **best own build**; own library, own prior v2, own parent file, margins at our prior's level) |
| 12-02 | N2VEFM2 | FRANK: N2VEM2 + a last forward-model re-rank of the final lists (ICEBERG + GLACIER at 0.5 / 0.5 inside the formula groups of the first 25 ranks: the public exp355 rule, on our chain's pinned runners) | 59228360 | **.517** | **+.012** (+.002 against N2VEM2 .515; the public chain gained +.003 from the same step: **best reading so far, the best-of-everything candidate**) |
| 12-02 | N2WQEC8FM2 | OWN: N2WQEC8M2 + the same re-rank | 59228398 | **.515** | **+.010** (+.001 against N2WQEC8M2 .514: **best own build**; own library, own prior v2, own parent file, margins at our prior's level, the re-rank on our chain's pinned runners) |
| 12-02 | N2VEF1LM2 | FRANK: N2VEFM2 with the two models at 1.0 / 1.0 and rank 1 held (the dose point) | 59228830 | **.517** | **+.012** (.000 against N2VEFM2: twice the weight with rank 1 held reads the same; the dose is flat, 0.5 / 0.5 stays) |
| 12-02 | N2WQESFM2 | OWN: N2WQESM2 + the re-rank (every model and data file of the library step ours) | 59229196 | **.510** | **+.005** (+.001 against N2WQESM2 .509: the best build in which every model and data file of the library step is ours) |
| 12-02 | N2WQES5M2 | OWN: N2WQESM2 with FIVE of our own scorers in the tier (k52a + k52b in the first scorer's place, x52a + x52b in the second's, x52c in the third's) | 59228851 | .508 | +.003 (−.001 against N2WQESM2 .509: five of our scorers read no better than two; kept as a reading, the two-scorer form stays) |
| 12-03 | N2VEDFM2 | FRANK: N2VEM2 + the public documentation re-rank of the final lists (guard `formula_consensus`), then the forward re-rank: the public ".516" order | 59276670 | | |
| — | N2VEGFM2 | FRANK: N2VEFM2 with the parent-spectrum evidence left in the tier's score at the merge (the tier cell's own switch `gate`; our stand-in for the agreement step of the notebook first in Kaggle's score order, whose analogue channel is private) | not pushed | | built and gate-ready; dropped from 12-03 (user, 12-02: every slot must count; it changes 1 of 48 replay lists and the public author's own ablation of this switch read .508 against .510) |
| — | N2VEDCFM2 | FRANK: N2VEDFM2 with the stricter guard (`corroborated_challenger`) | not pushed | | built and gate-ready; a spare (its slot of 12-03 went to N2VEGFM2: a third step instead of a second guard) |
| — | N2WQEC8GFM2 | OWN: N2WQEC8FM2 with the evidence in the merge | not pushed | | built and gate-ready; for 12-04 if N2VEGFM2 reads up |
| 12-03 | N2VEFAM2 | FRANK: N2VEM2 + the forward re-rank with OUR Mirror as the third model of EVERY molecule (the FX build: only where the two public models are blind; replay: the Mirror scores 46 of 48 molecules against 18) | 59276966 | | |
| — | N2WQEC8FAM2 | OWN: the same on N2WQEC8M2 | not pushed | | built and gate-ready; for 12-04 with whichever Mirror form reads better on the FRANK track |
| 12-03 | N2VEFR2 | PROBE on N2VEFM2 (.517): the final lists cut to the structure at rank 2 alone. The score is the share of public molecules whose answer sits at rank 2; promoting all of them would add half of it | 59277266 | | |
| — | N2VEFR3 / N2VEFS4 | PROBES on N2VEFM2: rank 3 alone / ranks 4-25 moved up to start at rank 1 | not pushed | | built and gate-ready; for 12-04 if the rank-2 reading calls for the rest of the histogram |
| — | N2VEFR1S / N2VEFR2S | PROBES on N2VEFM2: rank 1 alone / rank 2 alone, only on the molecules whose first two structures are ONE-SITE VARIANTS of each other (one group at a different place: a bond-cut test; 6 of the 48 replay lists), 'C' elsewhere: the prize and the risk of a step that decides between two such leaders | not pushed | | built and gate-ready (replay: 6 of 48 molecules meet the condition); for 12-04 if N2VEFR2 reads at or above about .040. A first form on "the first two share a formula" (N2VEFR1I / N2VEFR2I, packaged, never pushed) restricts almost nothing (40 of 48 replay lists) and is dropped |
| 12-03 | N2VEFXM2 | FRANK: N2VEFM2 with OUR Mirror as a third model of the forward re-rank, for the molecules without a real positive [M+H]+ spectrum (our own addition) | 59276688 | | |
| — | N2WQEC8DFM2 | OWN: N2WQEC8M2 + the documentation re-rank (`formula_consensus`), then the forward re-rank | not pushed | | built and gate-ready; its slot of 12-03 went to the probe N2WQPD (the documentation step is read on N2VEDFM2 that day); for 12-04 if N2VEDFM2 reads up |
| — | N2WQEC8FXM2 | OWN: N2WQEC8FM2 with the Mirror in the forward re-rank | not pushed | | built and gate-ready; for 12-04 with whichever Mirror form reads better on the FRANK track |
| 12-03 | N2WQPD | PROBE on N2M2 (own library, own prior v2), the stratum without a spectral anchor: the library's first 150 new structures of each list re-sorted by the forward models (ICEBERG 2.0, GLACIER 2.0, our Mirror 2.0 where the two are blind; base z(-ln rank)), cut to 25. Reads against N2WQPB .000 | 59276988 | | |
| — | N2VEFDCM2 / N2WQEC8DCFM2 | the documentation step after the forward re-rank (FRANK) / the stricter guard on the own build | not pushed | | built and gate-ready; spares |
| — | N2VEDFXM2 / N2WQEC8DFXM2 | documentation re-rank + forward re-rank with the Mirror (both tracks) | not pushed | | built and gate-ready; for 12-04 if both parts read up |
| — | N2VEDM2 / N2VEDCM2 / N2WQEC8DM2 | the documentation re-rank alone (no forward re-rank) | not pushed | | built and gate-ready; spares (the forward re-rank read up on all three lines, so the documentation step is measured on top of it) |
| — | N2WQEFM2 | OWN: N2WQEM2 + the re-rank | not pushed | | built and gate-ready; a spare (N2WQEC8FM2 is the same step on the higher own base) |
| — | N2VFM2 / N2WQFM2 | the re-rank on the .509 cell's builds (N2VM2 .513 / N2WQM2 .512) | not pushed | | built and gate-ready; spares (the .512 cell's builds read higher on both tracks) |

## Notes

- 11-17: on the 48-molecule replay slice R1 changes rank 1 on 23 of 48 molecules before the overlay (17 after it) and brings 424 outside candidates into the lists;
  R1S changes rank 1 on 7 and brings in 323. OV3 changes 1 list; OV70 and NT5 change none on that slice (it has 10 library hits either way and no network neighbours).
- 11-17 13:11 UTC, first readings. OV70 lost .008: the promotions the overlay adds between cosine .70 and .80 put a wrong structure above a right rank 1 about twice (one rank-1 → rank-2 move costs .0038) and added no right one. Rank 1 carries most of the score, so loosening the promotion rule is the wrong direction. OVK3 (3 matched peaks, another loosening) is not sent on 11-18; OV85 (.80 → .85) is built as a reserve. The fifth slot of 11-18 goes to OVGL, the stack of the two variants that bring new information (a new library, a new signal), so its reading arrives a day earlier. OV3 read exactly .492: filling ranks 2-3 with further library structures earned nothing.
- 11-17 13:56 UTC, day 1 complete: **0 of 5 above .492.** NT5 −.006: more and weaker network edges cost rank-1s. R1 −.085 and R1S −.012: the reranker fitted on our local proxy sets does not transfer to the hidden set at all, which settles the open question of EXP030 (the proxies' truths have deposited spectra and popularity by construction). The reranker line is closed, follow-ups included. What the day says together: N1b's rank 1 is right far more often than anything that displaces it on weak evidence, so a variant must either bring a new candidate with strong evidence or move very few rank-1s.
- 11-17, list for 11-18 after these readings: OVG and OVG90 (the new library at promotion cosine .80 and .90), LNET and LNET10 (analogue vote at weight .35 and 1.0), NL5. Two doses of each own idea instead of the stack (OVGL waits until both parts read up) and instead of further threshold tweaks.
- 11-17 15:48 UTC, board survey: top .549 (unchanged), 32 teams ≥ .500 (28 on 11-16), rank 100 .493, ours .492 at rank 406 of 5,455 (ranks 200–500 all sit at .492). New public notebook names, none verified: `helios495` forks (a .495 public version, +.003, under the +.008 refresh bar), `h495-multilib` (others test more reference libraries, as OVG does), three 0-vote `.510` titles by one author. No verbatim run before the quota reset on 11-21: a foreign notebook's commit is a full GPU run and about 9,500 s of quota are left.
- 11-17: the visible test set says nothing about the overlay. Among the 400 visible molecules no library match with 4 or more peaks reaches cosine .70 (`scripts/overlay_band_stats.py`, job 392313), while the 48-molecule replay slice has 10 hits and the hidden set has enough to move the score. Overlay variants can only be read on the hidden set.
- 11-17: a fast commit costs about 270 s of GPU quota; five a day is about 1,350 s of the 21,600 s weekly allowance.
- 11-17: all five submitted between 08:19 and 09:18 UTC. Kaggle held two commits in its queue (NT5 20 minutes, R1S 33 minutes). GPU quota after the five commits: 12,021 of 21,600 s (1,341 s for the five; refresh 11-21).
- 11-17 16:15 UTC, list changed to OVG, LNET, OVG90, LNET10, **OV85**. NL5 is out: its reading is already public (see its row).
- 11-17, every own idea against its own base at the time (all 96 submissions, from the submission list): Mirror bipolar +.001 (EXP017, on F1 .433); PubChem join −.016 (EXP018, on G1 .439); deeper PubChem channel 0 (EXP019); third fusion engines −.022 / −.024 / −.023 (EXP020, on R .439); generated candidates in slots 16–25 +.001 (EXP023); **Mirror re-rank for molecules without [M+H]+ +.001 / +.003 / +.004 / +.008 by weight (EXP024, on B0 .463)**; third engine for the same molecules −.006 / −.009 / −.013 / −.016 (EXP025, on A0 .477); Mirror weight 2 +.001 (EXP027, on A0); the five of 11-17 0 … −.085 (on N1b .492). Every step of the base itself (.393, .439, .463, .477, .487, .492) came from a public notebook.
- 11-17, the local gates against the hidden readings, where both exist: passed → FP1 −.022, R+U2 0, A0N −.009 (0 of 3 gained); failed → MF1 −.024, R1 −.085 (the gate was right), Mirror on B0 +.003 … +.008 and on A0 +.001 (the gate was wrong). The gates caught the two large failures and carried no information inside ±.01, where every real decision lay; the only own idea that gained is one they failed.
- 11-18 00:18 UTC: the five of 11-18 are pushed and submitted (00:00:30 to 00:18:37 UTC, `push_day.sh`); GPU quota 13,230 of 21,600 s after the commits (refresh 11-21).
- 11-19 00:19 UTC: the five of 11-19 are pushed and submitted (SCB1, NEUO, NEG3, NEG5, NEG7; 00:00:40 to 00:19:35 UTC, `push_day.sh`, code a29d3e3); all five PENDING on Kaggle; GPU quota 14,574 of 21,600 s after the commits (1,344 s for the five; refresh 11-21). Score watcher: `watch_scores.py --day 2026-11-19 --done 5`.
- 11-19 05:11 UTC, day 3 read: SCB1 .470, NEUO .471, NEG3 .488, NEG5 .480, NEG7 .469. **0 of 15 above .492 after three days.** The NEG rule loses more the more it demotes (.3 / .5 / .7: −.004 / −.012 / −.023): a training structure whose spectra do not match the query is still more often right than the rest of the list, so the idea is dropped. Both scorer changes lose the same amount (−.021 / −.022), although one removes the weak public model and the other puts a model with a much higher diagnostic in the long-trained model's place; see the scorer section ("First hidden reading").
- 11-20 00:21 UTC: the five of 11-20 are pushed and submitted (V80B, V80L, SCB1E, SCL1C, MW4; 00:00:55 to 00:20:57 UTC, `push_day.sh`, code 330fb08); all five PENDING on Kaggle; GPU quota 15,945 of 21,600 s after the commits (1,370 s for the five; refresh 11-21 00:00 UTC). Score watcher: `watch_scores.py --day 2026-11-20 --done 5`.
- 11-20 05:47 UTC, day 4 read: V80B .491, V80L .480, SCB1E .477, SCL1C .474, MW4 .489. **0 of 20 above .492 after four days.** The twins: two checkpoints of the same public run, four epochs apart, with the same diagnostic (.660 / .658), read .491 and .480 in the refit model's place. So (1) the strong form of hypothesis A is wrong: a same-recipe scorer can read the base's score (−.001), the base does not lose .02 with any other order; (2) one hidden reading of a scorer exchange carries about ±.006 of chance (three same-recipe checkpoints: .492, .491, .480; mean .488), so the refit's .492 is the top of its own range; (3) our three models in the same place read .470, .477, .474 (mean .474): below every twin, .014 under the twins' mean, about three times the twins' spread. A diagnostic of .78–.85 against .66 therefore bought nothing in the chain: hypothesis B (the public recipe's model is the better scorer for the chain's 25 finalists), with a small share of chance. The plain exchange of the scorer is closed. One lead remains from the same readings: NEUO (the refit alone, the 16-epoch model removed) lost .021, far outside the twins' spread, so the average of two different models is worth much more than either twin's choice; an average of more models is the next cheap reading (11-21). MW4 −.003: the Mirror dose series on N1b ends (MW2 on A0 +.001, MW4 on N1b −.003).
- 11-21 00:26 UTC: the five of 11-21 are pushed and submitted (PUBO, ENT, ENT5, ENA, ENF; 00:00:33 to 00:26:03 UTC, `push_day.sh`, code 7d24343); all five PENDING. ENF's first submit gate failed on a connection timeout to the Kaggle API while fetching the commit output (no receipt read); fetch, gate and submit repeated by hand at 00:25:47 UTC, all checks ok. GPU quota 1,303 of 21,600 s in the new week (refresh 11-28). Score watcher: `watch_scores.py --day 2026-11-21 --done 5`.
- 11-21 06:07 UTC, day 5 read: PUBO .487, ENT .482, ENT5 .489, ENA .477, ENF .474. **0 of 25 above .492 after five days.**
  - The short-trained public model alone holds the base within chance (PUBO −.005); the long-trained one alone lost .021 (NEUO). Nearly all of the neural
    layer's value sits in the 16-epoch model; the long-trained model adds at most .005 on top of it.
  - No wider average beats the two-model base: the long run's three checkpoints in the refit's place −.010 (the three singles read .492 / .491 / .480),
    five public models −.003. The wider-average lead is closed.
  - Every average that holds a model of ours loses, roughly by its share: one third ours −.015 (ENA) and −.018 (ENF), one half −.015 to −.022 (11-19, 11-20).
  - Ordered by training length the readings fall: 8,000 steps alone .487; 26,000 steps alone .471; beside the 8,000-step model the 26,000-step model reads .492
    and ours (120,000 to 200,000 steps) .470 to .477. Open: why less training reads better, and what the neural layer is worth at all in this chain
    (no reading of N1b without it exists).
- 11-18 05:05 UTC, day 2 complete: **0 of 5 above .492.**
  - OVG −.019 and OVG90 −.004: the rest of GNPS holds same-mass structures whose spectra match the query at cosine ≥ .80 (and still at ≥ .90) without being the answer. The overlay's rule works for its two libraries only because they hold the answers' own spectra; a wider library adds look-alikes. More libraries for promotion: closed.
  - LNET −.002 and LNET10 −.035: the analogue vote costs in proportion to its weight. Closed.
  - OV85 −.007, with OV70's −.008 on the other side: the public threshold .80 sits at its optimum on the board. Overlay thresholds: closed.
- 11-18, sweep of EXP017–030 for own ideas that never got a hidden reading (subagent, with file references): the cheap leftovers are EXP024's additive Mirror arm (B2: the chain's own re-scorers plus the Mirror, read .467 against B1's .466 on B0, never ported to the current chain) and EXP026's DISTINCT (two molecules sharing a rank 1; 5 rows changed locally). CONSENSUS (one merged spectrum per molecule) was never built and needs a scorer. Everything else needs a new model or belongs to a closed line. None of these is on the 11-19 list: the Mirror dose series and NEG come first.
- 11-18, facts for the Mirror variants: 34 of the 400 visible molecules have no [M+H]+ spectrum (32 the Mirror can score, nearly all [M-H]- only), so MW2 / MW4 / MW8 touch about 8 % of molecules and the stage needs a few minutes of its 3,000 s budget. The Mirror is a forward model of the ICEBERG family (4–10 s per molecule on a local H100), so "the Mirror for every molecule" would add a second, correlated forward model at high cost: not built.
- 11-18, **NEG, a new signal: evidence against a candidate.** The public isomer reranker (cell 27) freezes training-set structures in their slots; nothing in the chain asks whether a training structure's own spectra match the query.
  - Measurement (`scripts/neg_evidence_stats.py`, job 392968; 2,241 timsTOF training molecules against the three overlay libraries, same precursor and ion mode, the overlay's cosine): the true structure's best cosine is below .3 in 0.6 % of cases and below .5 in 1.1 % (median .90); a wrong same-mass structure's is below .3 in 86 % and below .5 in 97 % (median .12).
  - Scope, no labels read (`scripts/neg_visible_stats.py`): in real visible lists (the B0N visible output; the N1b fixture is a one-structure dummy) 692 of the 1,600 candidates at ranks 2–5 have training spectra of their own at the query's precursor, and 118 of them match below .3 (275 below .5). On the 48-molecule replay slice, 11 of 48 lists have such a candidate in the top 5 and 2 at rank 1.
  - Almost every visible rank 1 is a training molecule whose spectra match at ≥ .80 (395 of 400), so the visible set cannot read this rule; the hidden set, where most answers are not training molecules, can.

- 11-21 08:50 UTC, the user's steer on reading the days so far: a tie with the base is valuable when it comes from our own model or from something different from the public notebooks. The table at the top has a new row for it (.487 – .492 and own = kept as "own, at par"). Re-read under it, five of the 25 readings are own changes at par: OV3 .492 (library ranks 2 and 3), LNET .490 (analogue vote, weight .35), MW4 .489 (our Mirror model in the final re-rank), NEG3 .488 and OVG90 .488. None of them gained; each sits within one rank-2-to-1 move of the base, which the public set cannot tell from zero. NEG and OVG are left out of the first stack because their dose series fall steadily (NEG .488 / .480 / .469 at .3 / .5 / .7; OVG .488 at cosine .90, .473 at .80), which says the small loss at the mildest dose is real. LNET also loses at a high dose (.457 at weight 1.0) but its mild dose is the closest to the base after OV3. First stack: **OWN3** = MW4 + LNET + OV3 (variants.py `own3`). If the three losses add, it reads about .487. Public-only variants at par (V80B .491, ENT5 .489, PUBO .487) stay dropped. The scorer variants of 11-22 are read by the same row: SCS8O or S8R at .487 or above = a scorer trained by us holds par.
- 11-22 00:21 UTC: the five of 11-22 are pushed and submitted (NONEU, SCS8O, S8R, SCS4O, OWN3; 00:00:47 to 00:20:51 UTC, `push_day.sh`, code 2b1e65a); all five PENDING on Kaggle; nothing was retried. GPU quota 2,690 of 21,600 s after the commits (1,387 s for the five, OWN3's with the Mirror smoke; refresh 11-28).
- 11-22 05:07 UTC, day 6 read: NONEU .475, SCS8O .471, S8R .479, SCS4O .469, OWN3 .487. **0 of 30 above .492 after six days; one own stack at par.**
  - **What the neural layer is worth: .017** (NONEU .475 against .492). The public 16-epoch model alone gives .012 of it (PUBO .487) and the long-trained refit beside it the other .005.
  - **Nothing holds without the public 16-epoch model.** Alone: the refit .471, our 8,000-step model .471, our 4,000-step model .469; all three sit just under "no layer" (.475) and within .002 of each other, although they are three very different trainings (26,000 steps of the long public recipe; 8,000 and 4,000 steps of the short one). s8 beside the refit reads .479 (+.004 over no layer; the public model in the same place gives +.017).
  - **A model of ours beside the public one takes its value away:** .470 / .477 / .474 (b1, b1e, l1c in the refit's place), mean .474 = no layer, against .487 for the public model alone.
  - **The recipe as our trainer runs it is not what carries the value.** s8 is the public recipe (same model, loss, rate, batch, negatives, 8,000 steps) on the same data: checked today, our cache's molecule table equals the public bundle's row for row, and the spectrum order equals its manifest. Its diagnostic is .494 against the public run's .484. Alone it reads .016 below the public model. What is left: (a) the kit as its author ran it (its own sampling loop, a GPU with half-precision arithmetic, all molecules, its seed) differs from our trainer on CPU in something that matters, or (b) the public model is one draw that reads high on these 130 molecules, and the public notebooks kept the chain that scored best with it. Two checkpoints of one public run already read .011 apart in the same place (V80B .491, V80L .480).
  - **OWN3 .487** = −.005, exactly the sum of its parts' own readings (OV3 0, LNET −.002, MW4 −.003). At par by the rule, on its edge; three small losses that add up look real, not noise. Kept as the own stack: on the 48 replay molecules it reorders 29 lists.
  - By the day's rule: the layer is worth about .02 and the short models of our trainer do not carry it. The own-at-par row keeps OWN3 and drops SCS8O, S8R, SCS4O.
  - **Next (11-23): the kit's own refit stage run by us, unchanged** (`scorer/kit_refit.py`: `kit.train_stage(refit=True, epochs=16)` with the public config on one H100; the public run took 17 s per 500 steps on a T4). The public seed (the same sampling sequence; the public run's epoch losses 4.269 … 2.463 are the check) and new seeds. Read alone, they separate (a) from (b); the author's own 90 % model (`best_validation_model.pt`, never read alone) is a third twin that needs no training.
- 11-23 00:19 UTC: the five of 11-23 are pushed and submitted (SCK16SO, SCK16AO, PUBHO, K16E4O, K16E4R; 00:00:55 to 00:18:32 UTC, `push_day.sh`, code 5142ef8); all five PENDING on Kaggle; nothing was retried. GPU quota 3,909 of 21,600 s after the commits (1,218 s for the five; refresh 11-28).
- 11-23 05:55 UTC, day 7 read: SCK16SO .475, SCK16AO .474, PUBHO .464, K16E4O .471, K16E4R .487. **0 of 35 above .492 after seven days; two own builds at par (OWN3, K16E4R).**
  - **The public model's value alone belongs to that one file.** Its near copy by our own run (same code, config, data and seed; agreement .904, same top candidate on 30 of 48) reads .475 = no layer; a new seed .474; the mean of four new seeds .471; its author's own second model (PUBHO) .464. The public file alone reads .487. By the day's rule this is the third case: even a near copy loses it, so the .012 sits at the level of single rank swaps on the 130 public molecules (one rank 1 = .0077). Nothing in the recipe, the seed or the hardware explains it.
  - **Alone, every model reads the same as no layer**, whatever its training: .464 - .475 for seven models (refit .471, s8 .471, s4 .469, k16s .475, k16a .474, four-seed mean .471, the public 90 % model .464) against .475 without the layer. A model of this kind alone adds nothing to this chain.
  - **K16E4R .487: the layer's value comes back when the short-recipe models stand beside the public long-trained refit (v80)**, with the public 16-epoch model at weight 0: +.012 over no layer, +.016 over either half alone (four-seed mean .471, refit .471). The same place filled by one CPU model of ours read .479 (S8R), by the public model .492 (N1b). So what carries the layer is the pair "short recipe + long recipe", and four seeds in the short half read .008 better than one (one rank 1; not evidence on its own).
  - By the own-at-par row: K16E4R is kept (−.005, on the edge, like OWN3). Half of its scorer average is ours (the four reruns), half is the public v80 model. SCK16SO, SCK16AO, K16E4O and PUBHO are dropped.
  - For the picks: N1b's .492 holds about .005 that K16E4R does not show, and the single-file reading says an amount of that size can be the draw. On the private molecules N1b and K16E4R are expected to read alike; K16E4R averages five models (four of ours, one public) where N1b averages two public ones. Not measured; no local set separates them.
  - **Correction (11-23 06:20 UTC).** The ledger and two reports to the user called S8R and K16E4R "every scorer weight trained by us". That is wrong: the "refit" in the chain's private slot is the public v80 model (popwenman's public run of the kit, sha c08d2101…; the public notebook's own variable names call it "ours"). In both builds only the short half of the average is ours. The rows, the Day 7 table and `variants.py` are corrected; the submitted K16E4R notebook carries the wrong sentence in its note. No reading changes. The v80 config equals the 16-epoch one except `epochs` (80, stopped at 56, best 52), so its refit is the same function with 52 epochs and the same seed as the 16-epoch model's refit (20261024): the public pair is one sampling sequence read at epoch 16 and at epoch 52.
  - **Next (11-24):** our own long models (`kit_refit.py --epochs 52`, new seeds), so that a build with every scorer weight ours exists; the stack the rule asks for (K16E4R + OWN3); our four seeds beside the public pair (the one arm that can pass .492); our long models beside the public short one (K16E4R's mirror image).
- 11-24 00:22 UTC: `push_day_v.sh` (code 1e04caa) pushed and submitted KK4, X16E4R and V505 (PENDING). **N2 and N2K were not pushed: Kaggle answered 400 to the save.** The client showed no reason; the response body says "The kernel source must be less than 1 megabytes in size". N2's notebook is 1,162,834 bytes as sent (N1b's lineage about 1.00 MB, the largest that went through is OWN3 at 1.02 MB; the .505 chain's cells add 160 KB). No slot and no quota was lost. Fix (code 819c924): N1b's pinned-sources cell holds the frozen pipeline notebook as plain base64 (544 KB for 408 KB of JSON); N2 stores the same bytes as zlib + base85 (137 KB) and rebuilds the same `FROZEN_B64` string at run time, where `materialise_sources()` still checks the file against `FROZEN_SHA256` (fails closed). N2 755,662 bytes, N2K 760,138; against the refused notebooks only that one cell differs and its payload decodes to the same string. `gate.py` now checks the size of every notebook as sent (< 1 MB less 8 KB) and, for N2 variants, that the compressed cell decodes to N1b's payload with nothing else changed; `kaggle_ops.py` records Kaggle's error body. Replay and proof run again on the new notebooks (jobs 398904 - 398907); the refused packages are kept as `package/n2_plain_1mb_refused`, `n2k_plain_1mb_refused`.
- 11-24 01:00 UTC: the rebuilt N2 and N2K pass replay (answers on the 48 molecules byte-equal to the refused notebooks'), proof 4/4 and the push gate; pushed and submitted with `push_pair.sh n2 n2k` (code 83a4e94; 00:53 to 01:00 UTC). **All five of 11-24 are PENDING: KK4, X16E4R, V505, N2, N2K.** GPU quota 5,657.6 of 21,600 s (refresh 11-28). The hidden runs of V505, N2 and N2K hold the longer chain and can take up to 9 hours.
- 11-24 06:21 UTC, first two readings of the day (V505, N2 and N2K still PENDING):
  - **KK4 .474: a scorer with every weight ours reads the same as no scorer** (NONEU .475). KK4 differs from K16E4R (.487) only in the long half of the average: our four 52-epoch runs (k52a - k52d) in the public long-trained refit's (v80) place. So the .012 that K16E4R holds over no layer needs the public v80 file; four runs of the same recipe and length with new seeds do not stand in for it. This is the second public file of the pair whose value a rerun does not carry (the 16-epoch one: 11-23). By the day's rule: the public long model is needed, K16E4R (half ours) stays the own scorer, KK4 is dropped.
  - **X16E4R .478: the wider data did not help.** Against its twin K16E4R (.487; same recipe, seeds and weights, the four short models trained on 415,523 molecules instead of 273,833) it reads −.009, a little more than one rank 1 (.0077) on the public molecules. By the rule set on 11-23 (.481 or below): the line "more molecules for the scorer" is closed. XX4 (all eight wider-data models, every weight ours; control KK4 .474) is not a candidate; it is built and checked, so it may take a slot that would otherwise stay empty, as a reading, not as a lead.
  - **The scorer line as a whole (11-19 to 11-24, 22 readings):** longer (.474), larger (.470, .477), more seeds (.471 alone), more molecules (.478), all weights ours (.474): none passes the public pair's .492, and without the public v80 file none passes no-layer by more than .003. What we hold from it is K16E4R (.487, own at par, short half ours). The layer is worth .017 in total; no further scorer training is planned.
- 11-24 07:31 UTC, the day's last three readings. **V505 .505, N2 .505, N2K .500.**
  - **V505 .505: the public claim holds on our account**, to the digit. The first of three verbatim runs of a public claim that does (EXP029: .465 / .487 for a claimed .500; EXP030: .099).
  - **N2 .505 = V505: the port is faithful, and N2 is the base from 11-25** (+.013 over N1b, above the +.008 bar for a refresh). It is the same chain on our packaging: pinned and hashed assets, fail-closed stages, fast-path commit (about 270 s of quota a version against V505's 21 - 30 minutes), a receipt. One refresh chore, done in two days beside the scorer line; no experiment was spent on it.
  - **N2K .500: our scorer half holds on the new base** within the rule's .005 (−.005, the same distance K16E4R keeps from N1b: .487 against .492). N2K is the own build on N2: the short half of the neural average is ours, the long half public. The −.005 has now read twice, on two bases, so it is likely real and about half a molecule.
  - Day 8 as a whole: 2 of 5 at or above .500 (N2, N2K), both through the public chain's cells; the two readings of our own training (KK4, X16E4R) are below their controls. **Readings so far: 40; own ideas above their base: 0; own at par: OV3, LNET, OVG90, NEG3, MW4, OWN3, K16E4R, N2K.**
  - Rank: .505 is where the two public notebooks sit, so the place on the board is that of everyone who ran them (survey below).
- 11-24 07:35 UTC, board survey (`manifests/frontier_survey.json`, tag x31_1124): top .554 (unchanged since 11-22), rank 10 .526, rank 20 .519, rank 50 .510, rank 100 .507, rank 200 .506, rank 500 .505, rank 1,000 .495; **860 teams at .500 or above** (492 a day earlier, 78 the day before that). Ours: .505, rank 552 of 5,897 (1,156 on 11-23). Public notebooks, by the score their titles state (none verified): .512 `ozertuu/0-512-casmi26-dual-neural-physical-isomer` (86 votes) and three zero-vote forks at .510 - .512; .509 `ishankarnick/casmi26-lb-0-509-47-7m-virtual-natural-products` (26 votes); .506 `alexchilton/casmi26-0-506-what-moved-the-board-70-arms` (67 votes). The best public claim is +.007 over N2: under the +.008 bar, so no refresh chore. The three notebooks were pulled as untrusted data (`manifests/pulled_sources_1124.json`) and read for what they say moved the board, not to port them.
- 11-24 07:40 UTC, **list for 11-25: the own changes on the new base, one reading each, and the whole own build** (code a266247):

  | Name | Change on N2 (.505) | Read on N1b (.492) |
  |---|---|---|
  | N2O | OV3: the next two distinct library structures take ranks 2 and 3 (new anchor: N2's overlay nests the rank-1 branch deeper; the extras pass the overlay's own exact-mass check) | .492 |
  | N2L | LNET: library analogues vote on the list, weight .35 (with the fail-closed end check) | .490 |
  | N2M | MW4: the Mirror in the pipeline's final re-rank, weight 4.0 (the pinned-sources cell is compressed after the Mirror patch; `gate.py` has a branch for the pair) | .489 |
  | N2OWN | all three + K16E4R's scorer: the whole own build on N2 (by addition: .505 − .005 − .005 = .495) | OWN3 .487, K16E4R .487 |

  Replay and proof jobs 398959 - 398966 (CPU). The fifth slot is open until the public notebooks are read. OWNK and XX4 (both on N1b) are withdrawn: their base is no longer ours.
- 11-24 07:45 UTC, the three public notebooks read (a subagent, code and text only, nothing run; scores are their authors' statements):
  - `alexchilton` "70 arms" (.506): 70 one-knob arms on 24 public bases, 191 submissions. 5 gained more than .002, 22 tied, 39 fell. Gained: overlay cosine .85 → .80, network weight .35, APRIOR allowed to change rank 1 (+.004 on a .501 base, +.001 on .498), two others. **Every retrain of a public model by that team fell (−.007 to −.024)**, as ours did. Five submissions of one notebook read .467, .467, .466, .466, .447: a hidden run is not exactly repeatable. Their words on progress: "mostly by running other authors' new public notebooks".
  - `ishankarnick` (.509) = the .505 chain + one cell: a "virtual natural product" tier. 47.7 M structures made offline by applying the pipeline's 45 one-step transforms to its 710,701 pool structures; about 2,800 per molecule in the mass window, scored by three fingerprint models, a learned prior and two spectrum scorers, merged by score margin. Stated .505 → .509; "every gain in this table is one or two molecules". The tier, the prior and one scorer are offline products without build code.
  - `ozertuu` (".512+") = a different base (pablodiegoo v30, page .506) + the same tier cell; no submission id. It mounts a dataset (`quantum-sim-linalg-cache`) that the code never reads except in a print, while the chain finds its inputs by recursive file-name search: a file of the same name there would replace an input silently. **Not to be run.**
  - Neither tier claim reaches +.008; nothing is ported. One knob is taken as an arm (N2A below).
- 11-24 07:45 UTC, **NIST-named rows.** N2's overlay library holds 117 rows of `gnps2:GNPS-NIST14-MATCHES` (116 structures, 93 of them in no other row); N1b's library held 258. They were kept under EXP029's Rule B1, and the host allows exactly this set by name ("specifically GNPS-NIST14-MATCHES is allowed ... Allowed for library matching and training", thread 745832, 10-09; repeated 10-14 and 11-16). Both newer public chains drop them all the same. The user's rule reads "no NIST data", so **from 11-25 every N2 build drops them** (`no_nist`: the rows never become references; the overlay receipt expects 198,464 / 322,624 references and a drop count of 117, and fails otherwise). N2 (.505) and every earlier base since F0 carry the rows; within the host's rule, stricter than it from now on.
- 11-24 07:48 UTC, **list for 11-25, revised** (code fafd1d1; the first four builds, with the rows, were removed before any push; jobs 398959 - 398966 cancelled):

  | Name | On N2X = N2 without the 117 NIST-named rows | Why |
  |---|---|---|
  | N2X | nothing else | the base from now on, and a second reading of the plain chain (the size of the run-to-run spread) |
  | N2OWN | the Mirror 4.0 + analogue vote .35 + library ranks 2 - 3 + K16E4R's scorer | the whole own build; by addition .495 |
  | N2A | `_AP_KEEP1` True → False: APRIOR may change rank 1 (library-backed leaders stay protected by the cell's own rule) | the one evidence-backed public knob N2 lacks; one line in an added cell, declared in the record |
  | N2M | the Mirror in the final re-rank, weight 4.0 | part of the own build, read alone (N1b: .489) |
  | N2L | library analogues vote, weight .35 | part of the own build, read alone (N1b: .490) |

  Spare, built and checked with the others: N2O (library ranks 2 - 3; N1b: .492 = par exactly). Replay and proof jobs 398967 - 398976, 398979, 398980 (CPU). From 11-25 the Δ column is against N2X once it reads, .505 until then.
- 11-24 08:10 UTC, checks of the six builds done (jobs 398967 - 398976, 398979, 398980): replay ok, fast-path proof 4/4 and the push gate pass for all six; the only open check is the day's slot count (5 of 5 used on 11-24). On the 48 replay molecules, against N2X: **N2X = N2 on every list** (the 117 rows are dropped: 198,464 / 322,624 references loaded); N2A 2 lists, 1 rank 1; N2O 1 list (one structure inserted); N2L 25 lists, 3 rank 1 (28 molecules with analogues); N2M 0 lists (the replay does not rerun the frozen pipeline, where the Mirror acts; MW4's replay on N1b showed 0 as well and its hidden run read .489 against .492; N2M and N2OWN carry the byte-identical patched pipeline of MW4 and OWN3, sha cca7f4c7…, and the same verification cell); N2OWN: both neural passes on all 1,200 rows, the neural top candidate differs from the source average for 15 of 48. **Scheduled** (code d071a05; quota 5,657.6 of 21,600 s): `push_day.sh --not-before 2026-11-25T00:00:30Z n2x n2own n2a n2m n2l`, two at a time, in the background of the agent session.
- 11-25 00:21 UTC, day 9 pushed and submitted (code 948a639; start 00:00:59, done 00:20:24 UTC): all five through the push and submit gates at version 1, all PENDING: N2X 58856528, N2OWN 58856555, N2A 58856970, N2M 58856986, N2L 58857241. 5 of 5 slots used on 11-25. Quota after the five commits: 6,901.4 of 21,600 s (5,657.6 before; refresh 11-28). Hidden runs of this chain took about 6 - 6.5 h on 11-24, so readings are expected from about 06:15 UTC.
- 11-25 05:58 UTC, first three of day 9 read: **N2X .505** (= N2: the NIST-free build loses nothing; base from 11-26, N2 stays as the same score with the rows), N2M .501 (−.004: the Mirror costs about one rank-2-to-1 move on this chain, as on N1b; own, at par), N2L .496 (−.009: the analogue vote costs more on N2's wider library than on N1b, where it read −.002; dropped). N2OWN and N2A still pending.
- 11-25 06:00 UTC, board survey (`manifests/frontier_survey.json`, tag x31_1125): top .554 (unchanged), rank 10 .526, rank 20 .520, rank 50 .513, rank 100 .509, rank 200 .509, rank 500 .506, rank 1,000 .500; 1,047 teams at or above .500 (860 a day earlier); ours .505 at rank **781** of 5,955 (552 of 5,897 a day earlier). The crowd moved to the .509 virtual-natural-product chain: ranks 100 - 200 sit on it, and six public notebooks now carry .509 in the title (ishankarnick 119 votes, goodpjw2008 "Virtual NP + E180X 1.1" 84, ozertuu retitled from .512+ to ".509+" 90, alexchilton "71 arms" 70, two reruns). Highest claims: .512, three notebooks of one account without votes (titles only). So the verified public find is +.004 over our base and the highest claim +.007: both under the +.008 bar, no refresh.
- 11-25 06:28 UTC, day 9 complete: N2OWN **.484** (−.021: the own changes add up as losses on this chain: Mirror −.004, analogue vote −.009, own scorer half −.005 give −.018 by addition), N2A **.505** (the adduct prior allowed to change rank 1: no change of the score). Totals: 45 readings, 0 own ideas above their base. Own at par on the N2 chain: N2M .501, N2K .500. Every knob of the public chain read so far sits at its best public value (OV70 / OV85 both fell on N1b; N2A ties), so knob arms are not expected to gain. For 11-26, all on N2X: N2O (OV3 alone, checked 11-24), N2M2 (Mirror at weight 2.0), N2MK (Mirror 4.0 + OV3 + own scorer half, no analogue vote; jobs 399829 - 399832: replay, proof and gate pass), plus two more below.
- 11-25 07:05 UTC, list for 11-26 fixed, all on N2X (.505), every build through replay, fast-path proof 4/4 and the push gate (only the day's slot count open; jobs 399829 - 399832, 399940 - 399943, 400001, 400002):

  | Name | One change on N2X | Why |
  |---|---|---|
  | N2PK | our four reruns of the public 16-epoch recipe join the scorer at .0625 each beside both public models (public 16-epoch .25, long-trained .5) | the own scorer at a quarter of N2K's dose (N2K .500); no public model removed; replay: the neural top candidate differs for 7 of 48 (N2K: 15) |
  | N2O | library structures at ranks 2 and 3 (OV3) | own mechanism; exactly par on N1b |
  | N2M2 | the Mirror at weight 2.0 | half of N2M's dose (N2M .501) |
  | N2MK | Mirror 4.0 + OV3 + K16E4R's scorer half | the own build without the analogue vote; by addition about .496 |
  | N2T | library overlay: rank-2 tier from cosine .60 (the chain: .72) | one dumb knob; on the 48 replay molecules the tier fires for neither threshold, so it may repeat .505 |

  Spare, checked: N2MO (Mirror 4.0 + OV3 with the public scorer pair). Quota before the push: 6,901.4 of 21,600 s.
- 11-26 00:18 UTC, day 10 pushed and submitted (code b8e7d3e; start 00:00:34, done 00:18:08 UTC): all five through the push and submit gates at version 1, all PENDING: N2PK 58916184, N2O 58916214, N2M2 58916615, N2MK 58916635, N2T 58916923. 5 of 5 slots used on 11-26. Quota after the five commits: 8,162.5 of 21,600 s (refresh 11-28). Readings expected from about 06:00 UTC.
- 11-26 06:15 UTC, day 10 read: **N2M2 .509 (+.004)**, N2O .505, N2T .505, N2PK .500, N2MK .498. Totals: 50 readings, 1 own change above its base.
  - **The Mirror at weight 2.0** (our EXP016 spectrum model in the final joint re-rank, molecules without a real [M+H]+ spectrum) is the same patched pipeline that EXP027 ran, byte for byte. Its public readings on three bases: B0 .463 → .471 (EXP024 B1W20, +.008), A0 .477 → .478 (EXP027, +.001), N2X .505 → .509 (+.004). At weight 4.0: N1b −.003, N2X −.004. Three readings of one sign at 2.0, each within one molecule: weak evidence of a small real gain, and a dose that turns at higher weight.
  - The own scorer runs cost .005 at a quarter share as at a half (N2PK = N2K = .500): one list decides it, not the share.
  - Board survey 06:15 UTC (`manifests/frontier_survey.json`, tag x31_1126): top .562, rank 10 .527, rank 20 .520, rank 50 .514, rank 100 .511, rank 200 .509, rank 500 .509, rank 1,000 .505; 1,208 teams at or above .500; **ours .509 at rank 158 of 6,028** (781 a day earlier). Highest public claims: .512 (one account's titles plus a second account's "rerun" title, no votes). +.003 over our best, +.007 over the base: under the +.008 bar, no refresh.
  - Standing after day 10: base N2X .505 (plain chain, NIST-free); best own build N2M2 .509; own at par N2O .505, N2M .501, N2K / N2PK .500.
- 11-26 06:40 UTC, list for 11-27 fixed: follow-ups on the Mirror reading, all on N2X; the four new builds pass replay, fast-path proof 4/4 and the push gate (only the day's slot count open; jobs 401319 - 401326):

  | Name | One change on N2X | Why |
  |---|---|---|
  | N2M2R | none: N2M2's kernel version 1 submitted again (`scripts/resubmit.sh`; no commit, no quota) | whether .509 repeats; a public study read one notebook at .467, .467, .466, .466, .447 |
  | N2M1 | the Mirror at weight 1.0 | the dose below 2.0 |
  | N2M3 | the Mirror at weight 3.0 | the dose between 2.0 (.509) and 4.0 (.501) |
  | N2M2O | Mirror 2.0 + OV3 | our two own mechanisms; OV3 read exact par twice |
  | N2M2P | Mirror 2.0 + OV3 + our four scorer runs at .0625 each | the own build around the Mirror; by addition about .504 |

  **Scheduled** (code at the commit of this note; quota 8,162.5 of 21,600 s): `resubmit.sh --not-before 2026-11-27T00:00:30Z n2m2`, then `push_day.sh n2m1 n2m3 n2m2o n2m2p`, one after the other in the background of the agent session.
- 11-26 20:30 UTC, frontier survey (tag x31_1126b): rank 10 .527, rank 20 .522, rank 50 .516, rank 100 .512, rank 200 - 500 .509, rank 1,000 .506; 1,300 teams >= .500; ours .509 at rank 180 (158 in the morning). Highest public claims .512 (no votes) and .511 (21 votes): under the +.008 bar over the base, no refresh. Open question put to the user: port the public virtual-natural-product tier under the Mirror build (a public port worth +.004, under the bar; not started without a yes).
- 11-27 00:15 UTC, day 11 pushed and submitted (builds from code b90f667; start 00:00:38, done 00:15:27 UTC): the repeat through the submit gate alone (N2M2R 58970831, kernel version 1 of exp031-n2m2 again), the four new builds through the push and submit gates at version 1 (N2M1 58971997, N2M3 58972029, N2M2O 58972461, N2M2P 58972473); all five PENDING. 5 of 5 slots used. Quota 9,330.7 of 21,600 s (refresh 2026-11-28).
- 11-27 06:30 UTC, day 11 read: **N2M2R .509** (the repeat: the same kernel version on a second hidden run reads the same .509, so the reading is not run-to-run noise of the notebook), N2M1 .505, N2M3 .501, **N2M2O .509**, N2M2P .506. Totals: 55 readings; 4 above the base, all four carry the Mirror at weight 2.0.
  - **Dose on N2X: a peak, not a plateau.** Weight 1.0 -> .505 (0), 2.0 -> .509 (+.004, twice), 3.0 -> .501 (−.004), 4.0 -> .501 (−.004). The gain is one rank-2-to-1 move in size and sits at one weight; on B0 the same weight read +.008 (and .5 / 1.0 read +.001 / +.003), on A0 +.001. Three bases gain at 2.0, none loses; the width of the window on this chain is not known (1.5 and 2.5 are unread).
  - **Stacks:** OV3 on top of the Mirror: exact par again (.509). The scorer runs at a quarter share on top: −.003 (.506; .504 by addition), the fourth reading in which our scorer runs cost .003 - .005.
  - **Standing:** base N2X .505. Best own builds **N2M2 / N2M2O .509** (the same score; N2M2O carries two own mechanisms). Fullest own build above the base: N2M2P .506. Own at par: N2O .505, N2M .501, N2K / N2PK .500.
  - **Survey 06:35 UTC (tag x31_1127):** top-10 line .532, rank 20 .523, rank 50 .516, rank 100 .512, rank 200 - 1,000 .509 (the crowd on the public virtual-natural-product chain now fills down to rank 1,000); 1,354 teams >= .500; ours .509 at rank 191 of the board. Highest public claims unchanged: .512 (no votes), .511 (21 votes): +.007 over the base, under the +.008 bar, no refresh.
- 11-27 07:00 UTC, list for 11-28 (all on N2X; CPU checks running, jobs 404988 - 404995):

  | Name | Change on N2X | Why |
  |---|---|---|
  | N2M15 | the Mirror at weight 1.5 | width of the window around 2.0 (1.0 reads 0, 3.0 reads −.004) |
  | N2M25 | the Mirror at weight 2.5 | the same, upper side |
  | N2M2B | the Mirror at 2.0 added beside ICEBERG and the proxy GLACIER (EXP024's B2 arm) instead of taking the GLACIER slot | the other way to put the Mirror into the re-rank; B2 read +.004 on B0 at weight 1.0 |
  | N2M2K3 | Mirror 2.0 + the overlay's minimum matched peaks 4 -> 3 (OVK3, built on 11-17, never sent) | a looser library promotion on the Mirror build |
  | N2M4B | the same added-term branch at weight 4.0 | beside ICEBERG and the proxy GLACIER the Mirror at 2.0 has half the share it has in N2M2; 4.0 gives N2M2's share |

  The public .509 chain's virtual tier, read not run (details in `docs/COMMUNITY_INSIGHTS.md`): two public datasets, 4.5 GB, 47.7 million one-step derivatives of the public candidate pool plus a learned prior; **licence CC-BY-NC-SA-4.0 (non-commercial; flagged)**; three further datasets in that notebook are not in our N2 build. No port without the user's yes.
- 11-27 07:16 UTC, the five for 11-28 pass replay, fast-path proof 4/4 and the push gate (only the day's slot count open; jobs 404988 - 404995, 405064, 405065). Notes on the checks:
  - The CPU replay does not run the Mirror stage (full path only), so the replay lists of every Mirror build are equal (N2M15 = N2M25 = N2M2B = N2M4B = N2M2 on the 48 molecules). The added-term branch is covered by `experiments/exp031/tests/test_n2m2b.py` on EXP027's synthetic molecules: where a Mirror molecule has ICEBERG and GLACIER evidence the result equals EXP024's B2 arm (18 of 200, all 18 lists differ from the replace branch), everywhere else it equals EXP027's result.
  - N2M2K3: the looser overlay match changes nothing on the 48 replay molecules (10 hits, 6 promotions, as N2M2), so it is a likely repeat of .509 and goes last; a port of the public virtual tier would take its slot if the user says yes in time.
  - **Scheduled:** `push_day.sh --not-before 2026-11-28T00:00:30Z n2m15 n2m25 n2m2b n2m4b n2m2k3` in the background of the agent session (quota refreshes at 00:00 UTC on 11-28).
- 11-28 00:19 UTC, day 12 pushed and submitted (start 00:00:34, done 00:19:20 UTC): all five through the push and submit gates at version 1, all PENDING: N2M15 59025022, N2M25 59025054, N2M2B 59025432, N2M4B 59025448, N2M2K3 59025719. 5 of 5 slots used. Quota 1,372.1 of 21,600 s (new week; refresh 2026-12-05). No answer from the user on the virtual-tier port, so it is not started.
- 11-28 06:30 UTC, day 12 read: N2M15 .505, N2M25 .505, **N2M2B .509**, N2M4B .505, **N2M2K3 .509**. Totals: 60 readings; 6 above the base, all six carry the Mirror at weight 2.0.
  - **The Mirror's gain on N2X sits at weight 2.0 alone.** Replace branch: 1.0 -> .505, 1.5 -> .505, 2.0 -> .509 (N2M2, its repeat, and under OV3 and OVK3), 2.5 -> .505, 3.0 -> .501, 4.0 -> .501. Added-term branch: 2.0 -> .509, 4.0 -> .505. One rank-2-to-1 move in size, inside a window narrower than 1.0 in weight, with a compensating loss already at 2.5. It repeats on the public molecules; it is not evidence of a gain on other molecules (the private part of the test set). The three bases that gained at 2.0 (B0 +.008, A0 +.001, N2X +.004) were all read on the same public molecules.
  - **The Mirror line is finished:** dose, both ways into the re-rank, and stacks with OV3, OVK3 and our scorer runs are read. Nothing above .509.
  - **Standing:** base N2X .505; best own build N2M2 .509 (equal: N2M2O, N2M2B); fullest own build above base N2M2P .506.
  - **Survey 06:30 UTC (tag x31_1128):** rank 3 .551, rank 10 .533, rank 20 .523, rank 50 .517, rank 100 .513, rank 200 .510, rank 500 - 1,000 .509; 1,488 teams >= .500; **ours .509 at rank 358** (191 a day earlier: ties rank by date and the crowd keeps arriving at .509 - .511). Highest public claims: .512 (three notebooks, no votes), .511 (koushikrudra v80, 30 votes; govindupadhyay1307 V3, 21 votes): +.006 / +.007 over the base, under the +.008 bar.
  - **No own fast idea is left unread on this chain.** No list for 11-29 unless the user answers the open question (stack the Mirror on the public virtual-tier chain) or names another direction; sending repeats only to use the slots adds nothing.
- 11-28 09:20 UTC, **user order (verbatim): "Only make 2 subs with mounting our chain on the public set, at the same time work on our own version".** Read as: exactly two submissions with the public virtual tier under our chain (11-29), and our own build of the library in parallel.
  - **Port (`scripts/vt_port.py`, commit f6e8394).** The public .509 notebook (`ishankarnick/casmi26-lb-0-509-47-7m-virtual-natural-products`, pinned copy under `untrusted/pub509_vnp/`) is the .505 chain with four differences: a readers' figure removed, three lines that keep the pipeline's scorer when the tier's scorers are mounted, the NIST-named overlay rows dropped (ours: the same since 11-25), and one last cell, the tier (62 KB; four embedded modules, read before use: array loads, RDKit, one torch load with `weights_only=True`, no network, no pickle). Ported: that last cell verbatim, under the fast-path switch, after E180X and before the stage receipt; a header that pins 12 files of the four public datasets by size and sha256 and fails closed; a tail that writes `exp031_vt_receipt.json`.
  - **Trap found before any run:** with the tier's two scorer datasets mounted, the pipeline's own scorer swap (`_swap_to_ours`, first `final_model.pt` found) takes `casmi-scorer-x1full` instead of the pinned v80 copy. Shown on the local roots; the builds hold the pipeline to `exp029-scorer-v80` and fail closed otherwise (`VT.SCORER_EDIT`, our form of the .509 notebook's own three lines).
  - **Assets and flags.** Mounted by slug: `ishankarnick/casmi26-vt0` (47.7 M rows, 4.9 GB) and `ishankarnick/casmi26-vtlp` (learned prior), **both CC-BY-NC-SA-4.0 (non-commercial) and without build code**; `ishankarnick/casmi-scorer-x1full` and `bgunshui/casmi26-scorer-v2-model` (the tier's two re-rank scorers). The two builds are kept apart from every other build, so a pick without these assets stays possible.
  - **Builds for 11-29 (only these two):** N2V = N2X + the tier; N2VM2 = N2X + Mirror 2.0 + the tier. Replay of N2V (job 406284): tier applied on 48 of 48 molecules in 209 s, 26 lists changed (its stratum rule covers 26), first inserted structure at rank 1 in 2 molecules and at ranks 2 - 5 in 24; fast-path proof 4/4; push gate: only the day's slot count open.
  - **Own library:** a background worker builds it from the candidate pool with the pipeline's transform table, in the public tier's layout, without test data (`scripts/build_vt_own.py`, output `CASMI_Experiment_031/vt_own/v1/`). Its first imports wrote `__pycache__` folders into the replay input roots (the first N2VM2 replay failed its mounted-file check on them, job 406286); removed, replay requeued (406303), worker told to import with bytecode writing off.
- 11-28 10:15 UTC, N2VM2 passes too (replay job 406305: tier applied on 48 of 48 molecules in 223 s, 26 lists changed, rank 1 changed in 2; fast-path proof 4/4; push gate: only the day's slot count open). Note for later replays: the tier's runner writes `__pycache__` into the input root's `casmi` code folder during a replay; the folder must be removed before the next replay of that root (the mounted-file check counts it).
  - **Scheduled:** `push_day.sh --not-before 2026-11-29T00:00:30Z n2v n2vm2` in the background of the agent session. Only these two on 11-29 (user order). Expected run time: the chain's usual 6 h plus the tier's budget of at most 100 minutes; its own session guard stops it before 8.75 h.
- 11-28 11:40 UTC, **our own library is built** (second half of the user order: "at the same time work on our own version"). `build_vt_own.py` (commit cd69ee5; receipt `manifests/vt_own_v1.json`): every one-step derivative of the 697,182 pool structures of 100 to 1100 Da (of the pool's 710,701: train, COCONUT, LOTUS) by the pipeline's own transform table (`casmi/derive.py`, 45 transforms), one row per plain InChIKey block 1, pool structures removed, mass-sorted, in the public tier's file layout. No test-set file, no spectrum, no NIST data. 48,936,798 products, 47,954,533 identities, 252,141 of them pool structures (kept aside as the positives of a prior), **47,702,392 rows**.
  - **Against the public library (`casmi26-vt0`): the same row set.** Every SMILES string equal in both directions (47,702,392 shared, 0 only ours, 0 only theirs), the transform mask and the parent count equal on every row, rows per transform equal for all 45. Second check with an independent reader: 300 random mass windows, 1,123,161 rows, the same SMILES set, parent count and mask in 300 of 300. Not reproduced: the public order of rows inside a run of equal mass (no rule found), the last bit of 1.1 % of the masses (at most 2.3e-13 Da), and 533 of 500,265 PubChem flags (the flag never enters a score). Rules found by comparison and not stated anywhere in public: parents of 100 to 1100 Da only; at most 64 products per parent and transform; the "parent count" counts products.
  - **Consequence for the prior:** the public learned prior (`casmi26-vtlp/vt_lp_e1.npy`) is one value per row in the PUBLIC row order, and the reader checks only the length. Mounted on our library it would be misassigned without an error. It is never mounted on our library; own builds do not mount `casmi26-vt0` or `casmi26-vtlp` at all (gate check).
  - **Licence:** the library is a derivative of the pool, so the non-commercial restriction of the competition's train structures carries over (COCONUT CC BY 4.0, LOTUS CC0). It is ours with build code; the two re-rank scorers of the tier cell stay the public ones (`casmi-scorer-x1full`, `casmi26-scorer-v2-model`).
  - Uploaded as the private dataset `menoobedrosian/exp031-vt-own-v1` (7 files, 4.43 GB, manifest without local paths). Pins: `manifests/vt_own_pins.json`. Builder: `vtier = {'lp': KEY}` (commit a1d2a63) puts the same public cell on our library, with the prior entry of its config line as the only change; the public builds' cell text is byte-identical to before (checked against N2V's and N2VM2's records, and N2V still passes the gate).
  - **N2W0** = N2X + the tier on our library, no prior (W_LP 0): built, replay 406374 and proof 406375 queued. **In work:** our own learned prior (worker; LightGBM on route and product features, positives = the 252,141 pool structures a one-step derivation reaches, out-of-fold log-odds for every row) -> N2W (our prior) and N2WM2 (on the Mirror build); and N2WAB, a local-only replay with the public prior re-indexed onto our rows, to show that our library gives N2V's lists when everything else is equal.
- 11-28 11:55 UTC, **N2W0 passes** (replay 406374: the tier applied on 48 of 48 molecules in 245 s on our library; proof 406375 4/4; push gate: only the day's slot count open; 14 mounted datasets exist on Kaggle, the own library among them). What the prior does, on the 48 replay molecules (no labels, lists only): both builds touch the same 26 molecules; with the public prior (N2V) rank 1 changes in 2, without any prior (N2W0) in 5; of about 250 tier entries per build 120 are shared. So the prior decides about half of what enters, and without it the tier takes rank 1 more than twice as often. N2W0 is the plain reading of that; the own prior (in work) is the real replacement.
- 11-28 12:25 UTC, **our library gives the public library's lists** (N2WAB, local only, replay 406402): the same notebook on our library, with the public prior moved onto our row order by exact SMILES (checked on 3,000 sampled rows: 3,000 carry the public value of the same structure; 2,925 of them sit at another row index than in the public file, which is why the public file itself can never be mounted on our rows). Final lists against N2V's replay: **0 of 48 differ**. So the library is replaced like for like; what is left of the public tier's own data is the prior. N2WAB is refused by the push gate (local_only) and its prior file is not uploaded anywhere.
- 11-28 12:55 UTC, **our own prior, version 1** (`vt_own_prior.py`, commit 1f42e98; receipt `manifests/vt_own_lp1.json`; private dataset `menoobedrosian/exp031-vt-own-lp1`, 95 MB). One log-odds per row of our library that the derivative is a reported structure. Labels from the pool alone: positives = the 252,141 pool structures that some pool parent gives in one step (their route features come from the other pool rows), negatives = the 47,702,392 library rows. 88 features (the 45 transform bits and route counts, 27 RDKit counts of the product, the first parent's mass / size / source / NP-likeness, our own PubChem flag). LightGBM, 5 folds by first parent, out-of-fold value for every row, corrected to the true base rate, no other rescaling. Nothing public enters it (not the public library, flag or priors); no test-set file, no NIST data.
  - On its own labels: out-of-fold AUC .9973, log-loss .0071 against .0328 for the base rate alone. Half of the gain is the PubChem flag (93.6 % of the positives are PubChem structures against 1.05 % of the rows), then the number of parents (.20), the first transform (.06), the product count (.06).
  - **It is a different prior from the public one, not a copy:** Pearson .71 with the public e1 (the two public priors agree with each other at .93); inside a mass window the two pick the same top row in 22 % of 398 windows (the two public ones: 59 %). Its spread inside a window is about half the public prior's (median sd 1.75 against 3.27), so at the cell's weight 0.25 it moves the order about half as far.
  - Builds: **N2W** (our library + our prior at the cell's weight 0.25) and **N2W5** (weight 0.5 = about the public prior's reach); Mirror stacks N2WM2 / N2W5M2 defined. N2W and N2W5: replays 406463 / 406465, proofs 406464 / 406466 queued.
- 11-28 13:10 UTC, **N2W and N2W5 pass** (replays 406463 / 406465: the tier applied on 48 of 48 molecules in 200 / 208 s; proofs 4/4; push gate: only the day's slot count open; 16 mounted datasets exist on Kaggle). The four tier builds on the 48 replay molecules, against the list before the tier (no labels):

  | Build | Library | Prior | Lists changed | Rank 1 changed | Tier entries | Entries shared with N2V | Rank 1 equal to N2V |
  |---|---|---|---|---|---|---|---|
  | N2V | public | public e1, weight .25 | 26 | 2 | 244 | 244 | 48 |
  | N2WAB (local only) | ours | public e1 moved onto our rows | 26 | 2 | 244 | 244 | 48 |
  | N2W0 | ours | none | 26 | 5 | 252 | 120 | 43 |
  | N2W | ours | ours, weight .25 | 26 | 2 | 227 | 129 | 47 |
  | N2W5 | ours | ours, weight .5 | 26 | 0 | 212 | 88 | 46 |

  Reading: the prior enters the tier's score with its level as well as its spread (score = fingerprint z-score + weight x log-odds, compared with fixed thresholds of the public cell). Our prior sits lower (mean -11.2 against -8.0), so a larger weight also pushes every library row down: N2W5 puts fewer rows in and none at rank 1. N2W behaves closest to N2V (the same rank 1 on 47 of 48). Our prior also separates PubChem rows from the rest more widely than the public one (8.9 against 6.1 log-odds), because 93.6 % of the pool structures it learned from are PubChem structures. None of this says which is right: the hidden reading does, and differences between the priors are expected to be inside the public score's resolution (the whole tier was +.004 for the public chain).
  - Mirror stacks N2WM2 / N2W5M2 built; replays 406471 / 406473, proofs 406472 / 406474: **both pass** (13:27 UTC; tier applied on 48 of 48, rank 1 changed in 2 / 0; proofs 4/4; push gate: only the day's slot count open).
- **Ready for 11-29, after N2V and N2VM2 are read (about 08:00 UTC):** N2W0, N2W, N2W5, N2WM2, N2W5M2, all through replay, proof and gate. The user's order of 11-28 limits the builds on the PUBLIC library to two; the own-library builds fall under the standing order (up to 5 a day for our own ideas). Rule for the day's three other slots: if N2V reads at or below the base (.505) and N2VM2 at or below N2M2 (.509), the tier gives nothing under our chain and the own-library builds get at most one slot (N2W); otherwise N2W first, then the Mirror stack if N2VM2 read above N2V, then N2W5 or N2W0.
- 11-29 00:08 UTC, day 13 pushed and submitted (start 00:00:41, done 00:07:46 UTC): N2V 59075495 and N2VM2 59075521, both through the push and submit gates at version 1, both PENDING. These are the two public-library builds of the user's order of 11-28; no other public-library build goes out. 2 of 5 slots used. Quota 1,913.3 of 21,600 s (refresh 2026-12-05). Scores expected about 07:30 - 08:00 UTC; the own-library builds wait for them (rule above).
- 11-29 00:35 UTC, **N2WS and N2WSM2 pass** (replays 406994 / 406996, proofs 406995 / 406997, push gate: every check ok). N2WS = N2W with OUR scorers in the tier's re-rank in place of the cell's two public ones, like for like: k52a (our run of the public long recipe on train.parquet) for `casmi26-scorer-v2-model` at 0.125, x52a (the same recipe on train.parquet plus the external reference spectra) for `casmi-scorer-x1full` at 0.375 (`vt_port.spec`'s `neural` option, commit 1c36cc5; the text of every earlier tier build is unchanged, `test_vt_port.py`). With it every model and data file the library step adds is ours; the step's code stays the public cell's. N2WSM2 = the same on the Mirror build.
  - Replay (48 molecules, against the list before the tier): the lists before the tier equal N2V's on 48 of 48 (mounting our scorers changes nothing upstream); the tier applied on 48 of 48 in 225 s; 26 lists changed, rank 1 changed on 2, 227 tier entries (124 shared with N2V), rank 1 equal to N2V on 47. Against N2W: rank 1 equal on 48 of 48, 25 final lists differ below rank 1. Licence: k52a = train.parquet only, x52a = train.parquet + external reference spectra; both non-commercial, no NIST.
  - Slot order for 11-29 after the two readings (rule above unchanged): N2W first; N2WS is the next own-library build after it (it replaces N2W5 / N2W0 in the order, since it is the more different build); the Mirror versions N2WM2 / N2WSM2 only if N2VM2 read above N2V.
- 11-29 07:00 UTC, day 13 read (first two): **N2V .509, N2VM2 .513**. The tier gives +.004 under our chain (the public notebook's own gain) and stacks with the Mirror (.505 -> .509 with either, .513 with both). Totals: 62 readings; 8 above the base. N2VM2 is the best reading so far and reaches the stack band (>= .513); it rests on the public library and prior. Board at 07:00 UTC: rank 10 .536, rank 50 .518, rank 100 .514, rank 200 .511; ours .513, rank 135.
  - By the rule above (N2V above the base, N2VM2 above N2V): the three other slots go to own-library builds. Sent: **N2W** (own library + own prior against N2V .509), **N2WM2** (the own-library twin of N2VM2 .513: the candidate for our best build) and **N2WSM2** (N2WM2 with our scorers: the fully own step on the best build; it takes the slot named for N2WS, because the Mirror stacks and the pair N2WM2 / N2WSM2 reads the scorer change on the build that matters). N2WS, N2W5, N2W0 wait for 11-30.
- 11-29 08:09 UTC, the three own-library builds are pushed and submitted, all through the push and submit gates at version 1, all PENDING: N2W 59090436 (07:07 UTC), N2WM2 59090448 (07:08 UTC), N2WSM2 59092738 (08:08 UTC; its commit run waited about an hour in Kaggle's queue). 5 of 5 slots used. Quota 2,715.6 of 21,600 s (refresh 2026-12-05). Scores expected about 14:30 - 15:30 UTC.
- 11-29 09:45 UTC, **ready for 11-30** (commit 18e7fab: `vt_port.spec` option `rule` changes the cell's one `VT_RULE` line; all on OUR library with OUR prior, public scorers in the tier; each through replay, fast-path proof and the push gate, only the day's slot count open):

  | Build | What | Replay (48 molecules) |
  |---|---|---|
  | N2WPA | PROBE: the cell's own mode `vnew` on the stratum the tier is applied on (`notrestpos`): the list is the tier's top 25 structures that the pipeline's list does not hold; every other molecule is 'C' | 26 molecules carry tier lists (all 227 of N2W's tier entries are in them), 22 are 'C'; no structure of the pipeline's list in any |
  | N2WPB | PROBE: the same on the stratum the public rule leaves out (`restpos`: no library match >= 0.825, ExtLib left rank 1 alone, positive spectra) | the other 22 molecules carry tier lists, 26 are 'C' |
  | N2WK1M2 | N2WM2 with at most one tier structure placed by score in front of pipeline answers (`kmax` 10 -> 1; the fill of 8 from rank 3 stays) | rank 1 equal to N2WM2 on 48 of 48, rank 2 differs on 2, 13 lists differ, 204 tier entries against 227 |

  - Why the probes (the defining measurement of this line, before any larger library): the tier's gain under the merge is +.004 (N2V against N2X), which is one or two molecules. The probe reads the credit the library's own structures can add at most (sum of 1 / tier rank over the public molecules it holds, over about 130 molecules; one molecule at tier rank 1 = .0077). Reading of PA: under .004 = the merge already collects what the library reaches in this stratum; .004 - .012 = about what it collects; above .015 = the library holds answers the merge places too low, so the prior, the scorers and the rank-1 threshold have room. Reading of PB: above .008 = answers exist in the stratum the public rule skips, so a rule of our own for it (for example the fill alone) is a new step; near 0 = the public choice of stratum is right. A reading near .5 on either = the tier failed in the hidden run and the pipeline list was kept.
  - The probes are measurements, not candidates for a pick. They decide whether a larger library of our own (two steps, or more parents) is worth building.
  - First replay of N2WK1M2 (407099) ran on a loaded node: the network stage hit its 1,800 s cap and failed closed, so the lists before the tier differed; set aside as `runs/replay48_n2wk1m2.slow1`, repeated as 407110 (18 min 50 s, every stage applied).
- 11-30 07:05 UTC, day 14 read (the five builds on our prior v2): **N2WQM2 .512, N2WQ4M2 .510, N2WQSM2 .508; probes N2WQPA .013, N2WQPB .000**. 70 readings, 12 above the base.
  - **Our own library step now equals the public one.** N2WQM2 .512 against N2VM2 .513 (public library and prior) and N2M2 .509 (no library step): the step gains .003 with our library and our prior v2, .004 with the public files. The .001 between the twins is under one rank move. Prior v2 against prior v1 on the same build: +.006 (N2WM2 .506). N2WQM2 is the best build that holds no public library or prior file; what is still public in its library step is the two re-rank scorers.
  - **Fully own step:** N2WQSM2 .508, .004 under N2WQM2 (one rank move; on prior v1 the same swap cost .001). Above the base, at par with N2M2 .509.
  - **Weight:** .4 reads .002 under .25. No gain from more reach, so prior v3 (v2 with more spread) gets no slot. Note for the next builds: the merge rule compares the tier score, which holds weight x prior (a negative log-odds for most rows), with a fixed margin over the pipeline answer's score, so a higher weight also lowers how often a tier structure is put above a pipeline answer. Weight and margin are one knob in two places.
  - **Probe PA .013 = the ceiling.** Placed alone, the library's structures that the pipeline list does not hold are worth .013 (about 1.7 in reciprocal-rank units over about 130 molecules: for example one molecule at tier rank 1 and two or three lower down). The merge collects .003-.004. Every molecule in this sum is one where the pipeline list has no right answer at all, so a better placement there is pure gain; the cost of a looser rule falls on other molecules, where a wrong tier structure pushes a right pipeline answer down. By the rule set on 11-29, .013 is under the .015 bar for a larger library: no two-step library now. The room is in the merge rule: where the tier's first structures are placed.
  - **Probe PB .000:** nothing on the skipped stratum. No own rule for it.
  - Next (12-01, own builds only): split the .013 by tier rank (two probes), and move the merge margin in both directions on N2WQM2.
- 11-29 14:50 UTC, day 13 read (the three own-library builds): **N2W .502, N2WM2 .506, N2WSM2 .505**. 65 readings, 9 above the base (N2WM2 by .001).
  - Each own-library build reads **.007 under its public-library twin** (N2W against N2V .509, N2WM2 against N2VM2 .513) and .003 under the same chain without the tier (N2X .505, N2M2 .509). The library itself is like for like (N2WAB, 11-28: 0 of 48 lists differ with the public prior on our rows), so the .007 is the prior: with the public prior the tier gains .004, with our prior v1 it costs .003. The two pairs share most tier lists, so this is one finding read twice, about one molecule.
  - Our scorers in the tier cost nothing (N2WSM2 against N2WM2: −.001). The scorer side of the step is ours at par.
  - **Why prior v1 fails (local arrays, no labels):** it is close to a PubChem flag. PubChem-flagged rows (1.05 % of the library) sit 8.9 log-odds above the others with a spread of only 1.8-2.0 inside each group; 85 % of its top 1 % of rows and 98 % of its top 0.1 % are PubChem rows. The public prior: gap 6.1, spread 4.1 among the rows that are not in PubChem, 20 % and 31 % PubChem rows in the top 1 % and 0.1 %. So ours lifts structures the pipeline's own PubChem channel already offers and is nearly flat over the new structures, which are what the tier is for; the public one orders the new structures by how real they look.
  - Next: **prior v2** (`vt_own_prior.py --version 2`): same labels and folds, the PubChem flag removed, a 512-bit Morgan fingerprint of the product added to the route and count features. Readings planned for 11-30: the probe under both priors (N2WPA with v1, N2WQPA with v2: the tier's credit alone, the direct comparison of two priors), N2WPB, the candidate N2WQM2 and N2W0 (no prior at all: the baseline of both). If v2 is not through its checks by 23:00 UTC, the ready list goes instead: N2WPA, N2WPB, N2WK1M2, N2W0, N2W5.
- 11-29 15:55 UTC, **our own prior, version 2** (`vt_own_prior.py --version 2`, commit c7f3d6f; receipt `manifests/vt_own_lp2.json`; private dataset `menoobedrosian/exp031-vt-own-lp2`, 95 MB; pinned as `own2`, commit 195c576). Same labels (252,141 pool structures that another pool structure gives in one step against the 47,702,392 library rows), folds, sampling and LightGBM settings as version 1. Two changes to the features: the PubChem flag is out (no PubChem file is read), and the product's 512-bit Morgan fingerprint (radius 2) is in: 599 features. Jobs 407259-407262, 55 minutes. No test-set file, no NIST data, nothing public in it.
  - On its own labels: out-of-fold AUC .9739 (v1 .9973, which had the PubChem flag), log-loss .0157 against .0328 for the base rate alone. The fingerprint carries 19 % of the gain; the first transform, the number of transforms and the number of parents carry 47 %. Every fold ran to the cap of 1,500 rounds, so the model was still gaining.
  - Against the public prior (local arrays only, after the build, no labels): Pearson **.88** (v1 .71; the two public priors agree at .93). In 400 runs of 2,800 mass-neighbouring rows it picks the public prior's top row in 183 (v1: 59) and shares 14.8 of the top 25 (v1: 7.2). PubChem rows are 19 % of its top 1 % (public 20 %, v1 85 %). So without the flag our prior orders the new structures much as the public one does, which says the public prior is built the same way.
  - Spread inside a run: median sd 2.21 against the public 3.48 (0.63), so weight 0.4 gives it the public prior's reach at the cell's 0.25.
  - Builds defined (`variants.py`, all on our library, public scorers in the tier unless named): N2WQ / N2WQM2 (weight 0.25, plain / Mirror), N2WQ4 / N2WQ4M2 (weight 0.4), N2WQSM2 (N2WQM2 with our scorers: every model and data file of the step ours), N2WQPA / N2WQPB (the probes of 09:45 UTC on this prior). Replays and proofs queued 15:55 UTC: N2WQM2 407285 / 407286, N2WQ4M2 407287 / 407288, N2WQSM2 407289 / 407290, N2WQPA 407291 / 407292, N2WQPB 407293 / 407294.
  - **List for 11-30** (replaces the 14:50 plan: with version 2 this close to the public prior, a probe under version 1 and a build without any prior tell less than two weights and the fully own build): N2WQM2, N2WQ4M2, N2WQSM2, N2WQPA, N2WQPB. Each one that does not pass its checks is replaced from the ready list (N2W0, N2WPA, N2WPB, N2WK1M2, N2W5).
- 11-29 16:40 UTC, **the five builds on prior version 2 pass** (replays 407285 / 407287 / 407289 / 407291 / 407293: the tier applied on 48 of 48 molecules; proofs 4/4; push gate: only the day's slot count open; the new prior dataset exists on Kaggle). Five replays shared one node and took 36-43 minutes; the gate's replay check (lists before the tier equal to the reference) holds for all five, so no stage was lost.
  - Final lists on the 48 replay molecules (no labels), Mirror builds, against N2VM2 (public prior): N2WQM2 differs in the top 3 on 13 molecules and at rank 1 on 2; N2WM2 (prior v1) on 20 and 1. Of 25 answers, 23.6 are shared (v1: 22.6). Weight 0.4 against 0.25: top 3 differs on 4, rank 1 on none. Our scorers against the public ones on prior v2: top 3 differs on 15, rank 1 on none.
  - Push scheduled for 11-30 00:00:30 UTC in this order: N2WQM2, N2WQ4M2, N2WQSM2, N2WQPA, N2WQPB. Quota before: 2,715.6 of 21,600 s.
  - How to read them (base N2X .505; N2M2 .509; N2VM2 .513 = the public-library twin; N2WM2 .506 = prior v1):
    - N2WQM2 / N2WQ4M2 at .512-.513: the own library step equals the public one, and the fully own chain is at our best reading. At .509: the tier neither helps nor costs on our prior. At .506 or less: the prior is not the whole difference.
    - N2WQSM2 against N2WQM2: our scorers on the new prior (on v1: −.001).
    - N2WQPA: the credit of the tier's own top 25 on the stratum it is applied on. Under .004: the merge already collects what the library reaches. Over .015: room for the rank-1 threshold, more weight or better scorers. N2WQPB over .008: answers exist in the stratum the public rule skips. Either near .5: the tier failed in the hidden run and the pipeline list was kept.

**11-30 00:22 UTC: day 14 push.** The five prior-v2 builds went out at 00:00:38 UTC through the push and submit gates (N2WQM2 59129234, N2WQ4M2 59129265, N2WQSM2 59129749, N2WQPA 59129769, N2WQPB 59130037; code 913360f; all five slots of 11-30 used). GPU quota 4,056.5 of 21,600 s after the five fast commits (2,715.6 before; refresh 12-05). Scores are expected about 07:30 UTC.

**11-30 01:30 UTC: own prior version 3 (a spare).** Version 2 trained to early stopping (cap 6,000; the folds ended at 3,093-3,801 rounds; jobs 407770-407773, 55 min on research_cpu; commit 6a0bc87). Out-of-fold AUC .9764 (v2 .9739), log-loss .01536 (v2 .01573), fingerprint gain share .230 (v2 .193). Against version 2 and the public prior (local arrays only, no labels): Pearson with v2 .986; Pearson with public e1 .883 (v2 .883); sd among non-PubChem rows 3.12 (v2 2.66, public 4.07); in 400 runs of 2,800 mass-sorted rows the same top row as the public prior in 165 (v2 183), 14.4 of the top 25 shared (v2 14.8), median in-window sd 2.60 (v2 2.21, public 3.48). Reading: version 3 is version 2 with more spread and is not closer to the public prior's order; at weight .25 it reaches about as far as version 2 at .29, between today's two version-2 builds (.25 and .4). It gets no slot of its own unless today's readings show that reach matters (N2WQ4M2 above N2WQM2). File `vt_own/lp3/vt_lp_own3.npy` (sha256 70fb9199...), private dataset `menoobedrosian/exp031-vt-own-lp3`, pin key `own3`, receipt `manifests/vt_own_lp3.json`; work folder removed. More rounds are exhausted as a lever for the prior: the remaining difference from the public prior (Pearson .88) is in features or labels, not in training length.

**11-30 07:45 UTC: the 12-01 list, and why.** The merge rule of the tier (`vt_core.merge` in the public cell) puts a tier structure above pipeline answer i when tier score > pipeline score_i + margin (1.5 for rank 1, 1.0 below; at most 10), then places the first 8 new tier structures from rank 3 on, under the pipeline's first two answers. The tier score is (fingerprint score − window mean) / window sd + route terms + weight × prior, so the prior enters with its level, not only its order. Local arrays, no labels: in 400 runs of 2,800 mass-sorted rows the top row's prior is .09 (ours, v2) against 2.92 (public e1); the mean of the top 25 is −2.45 against .48. Our prior sits 2.9 log-odds lower among the rows that matter: .72 in the score at weight .25. On the 48 replay molecules the first new structure lands at rank 1 / 2 / 3 in 2 / 5 / 19 lists with the public prior (N2VM2) and in 1 / 3 / 22 with ours (N2WQM2, and the same with weight .4 and with our scorers). So the public margins are too strict for our prior by about .7, and the weight-.4 build of 11-30 moved level and order together (its −.002 does not speak against more reach on its own). The readings of 12-01: N2WQC8M2 above N2WQM2 .512 = the margin was the missing piece (and the .513 of the public twin is in reach or passed); N2WQC3M2 against it = the dose; N2WQK0M2 = what the margin rule adds at all (equal to .512 = all of the gain is the block from rank 3; under it = the inserts above carry gain). N2WQP1 / .0077 = the number of public molecules whose answer is the tier's first new structure; with PA .013 this splits the ceiling into rank 1 and the rest. N2WQSPA against .013 = whether our scorers order the tier's structures worse than the public scorers (N2WQSM2 read .004 under N2WQM2).

**11-30 08:40 UTC: the 12-01 builds on the 48 replay molecules (a packaging check and a count, not a gate).** Position of the first new tier structure, as rank 1 / rank 2 / rank 3, and in brackets the number of new tier structures in the first two ranks over the 48 lists:

| build | rank 1 / 2 / 3 | new in top 2 | against N2WQM2: lists with another rank 1 / another top 3 |
|---|---|---|---|
| N2VM2 (public library and prior, .513) | 2 / 5 / 19 | 8 | |
| N2WQM2 (ours, .512) | 1 / 3 / 22 | 5 | |
| N2WQC8M2 (margins .8 / .3) | 1 / 6 / 19 | 8 | 0 / 3 |
| N2WQC3M2 (margins .3 / −.2) | 4 / 8 / 14 | 16 | 3 / 8 |
| N2WQK0M2 (kmax 0) | 0 / 0 / 26 | 0 | 1 / 4 |

The level-matched margins give the public build's count (8); the looser pair doubles it; kmax 0 leaves the block from rank 3 only. Probes: N2WQP1 gives one structure in 26 lists and C in 22, and that structure is N2WQPA's first in all 48; N2WQSPA gives C in the same 22, its first structure is N2WQPA's first in 36 of 48, and it shares 11.8 structures a list with N2WQPA on average. Packaging: the first builds of N2WQC8M2, N2WQC3M2 and N2WQP1 failed the gate's cell check, because the cell header printed the rule change in the order it was written and the package record stores it sorted; `vt_port.py` now sorts the keys (commit db56cc6, with a test), the three were rebuilt, and their second replays give the same submission files as the first (sha256 cea8a5a1…, 6cac58db…, a01e47a3…). The first packages, replays, roots and proof folders are kept aside with the suffix `.order1` / `.used1` / in `proof/order1`. The second replay of N2WQP1 lost its network stage to the 1,800 s CPU cap on a busy node (1,814 s; 170-390 s is usual), so the gate refused it; a third replay on another node passed with the same submission file (the first two are kept as `replay48_n2wqp1.order1` and `.slow1`). 09:10 UTC: all five pass every packaging check (commits d9be5f2, 32e807c); the push waits for the slots of 12-01 (`push_day.sh --not-before 2026-12-01T00:00:30Z`). GPU quota: 4,056.5 s used of 21,600 s.

**11-30 12:15 UTC: user orders, the public reading, and the new 12-01 list.** User, 11-30 (verbatim): "see if you can use any more public finds to improve our full stack. keep working on each part separatly also" and "at the end we can select two subs. we'll do one of our own full stack and one frankstein of anything good we find". This lifts the two-submission cap of 11-28 on public-library builds. Two tracks from here: **OWN** (our own version of every part of the library step, on our chain) and **FRANK** (the best reading from anything, public finds included). Survey 11:57 UTC: rank 1 .569, rank 10 .536, rank 50 .519, rank 100 .515, rank 200 .512; ours .513, rank 154. Thirteen public notebooks read as text (`untrusted/pub_1130`; details in `docs/COMMUNITY_INSIGHTS.md`): the highest MEASURED public notebook is the tier author's .512 (kmax 1 + a third scorer + parent-spectrum evidence, on junlaii's .511 pipeline); the ".515" to ".522" titles are targets, mount a dataset of the author we do not run, and are not used. Ported: the .512 notebook's tier cell as cell 2 of `vt_port.py` (commit 3fc9ac1), for the public library and for ours; our own parent file built (`vt_own_pid.py`, 47,702,392 rows, 99.0 % with one parent, 29.6 % of rows with a train-structure parent; private dataset `exp031-vt-own-pid1`, receipt `manifests/vt_own_pid1.json`). The gate now also requires, on the replay, that the evidence ran and gave a non-zero value for at least one molecule and that the third scorer was found. 12-01 list: N2VEM2 (FRANK), N2WQEM2, N2WQESM2, N2WQEC8M2, N2WQC8M2 (OWN). Reading rule: N2VEM2 against N2VM2 .513 = what the .512 cell adds on our stack (the public chain gained +.003 from .509); N2WQEM2 against N2WQM2 .512 = the same on our library; N2WQESM2 against N2WQSM2 .508 = the same with every file ours; N2WQEC8M2 against N2WQEM2 and N2WQC8M2 against N2WQM2 = the margin at our prior's level, on each cell.

**11-30 13:30 UTC: the 12-01 builds pass, and what the .512 cell does on the 48 replay molecules (a packaging check and a count, not a gate).** All five pass every packaging check (receipts in commits 52c01b3 and the next); the push is scheduled for 00:00:30 UTC (`push_day.sh --not-before 2026-12-01T00:00:30Z n2vem2 n2wqem2 n2wqesm2 n2wqec8m2 n2wqc8m2`). Public parent file pinned (`casmi26-vtpid`, CC-BY-NC-SA-4.0, sha256 a97aacf9…); our own parent file holds the same 697,109 parents the same number of times each (local comparison, `manifests/vt_own_pid1.json`); the two differ only by the row order of the two libraries. On the replay the evidence found a train spectrum for 9,824 of the 14,999 parents in the mass windows, gave a non-zero value for 22 (public library) or 23 (ours) of 48 molecules, and all three scorers loaded.

| build | first new tier structure at rank 1 / 2 / 3 | new in top 2 | against its .509-cell twin: lists with another rank 1 / another top 3 / any change |
|---|---|---|---|
| N2VEM2 (public library) | 1 / 5 / 20 | 6 | N2VM2: 2 / 11 / 25 |
| N2WQEM2 (our library, prior, parent file) | 1 / 3 / 22 | 4 | N2WQM2: 0 / 8 / 25 |
| N2WQESM2 (and our scorers) | 1 / 3 / 22 | 4 | N2WQSM2: 0 / 5 / 19 |
| N2WQEC8M2 (N2WQEM2, margins .8 / .3) | 1 / 6 / 19 | 7 | against N2WQEM2: 0 / 3 / 3 |

The new cell changes rank 1 in 2 of 48 lists on the public library and in none on ours; most of what it moves is rank 3 and below, where the public lists hold .009 in total. Expect small steps. One replay (N2WQEM2) lost its network stage to the CPU cap on node gpu08 again and was repeated on another node (`--exclude=gpu08`; the first is kept as `replay48_n2wqem2.slow1`).

## Day 2 candidates (11-18), prepared on 11-17 before any day-1 score was read

| Name | One change on N1b | State |
|---|---|---|
| OVG | library overlay: a third reference source, the rest of GNPS's reference libraries, used where the two current libraries give no hit; same thresholds | ready: fast-path proof 4/4; replay ok (job 392138: 443,930 Source C spectra loaded, 324,884 in sources A+B as before, overlay 22 s on the 48-molecule slice against 10-17 s without; no Source C hit on the slice) |
| NL5 | network cell: weight of the neighbour score .35 → .5 | built; replay ok; fast-path proof 4/4; **not sent**: the cell's author published this reading (weight .50 = .484), and our N1 / N1b reproduced the author's .25 / .35 readings exactly |
| OVK3 | library overlay: minimum matched peaks 4 → 3 | built; replay ok; fast-path proof 4/4; **not sent on 11-18** (a loosening, after OV70's reading) |
| OV85 | library overlay: minimum cosine for a rank-1 promotion .80 → .85 | built after OV70's reading; replay ok; fast-path proof 4/4; **on the 11-18 list in NL5's place** (OV70 showed every promotion between .70 and .80 is wrong; this reads the .80–.85 band) |
| OVGL | stack of OVG and LNET (weight .35) | built; replay ok; fast-path proof 4/4 ; **held** until OVG and LNET are read |
| OVG90 | OVG with a stricter rule for the new library: a Source C structure is promoted only at cosine ≥ .90 | replay ok (Source C 443,930 loaded, 22 s); fast-path proof 4/4; on the 11-18 list |
| LNET | library analogues: reference spectra of the three libraries (769,000) that match a test spectrum by modified cosine (≥ .6, ≥ 6 peaks) vote on the list by structure similarity, like the network cell's neighbours (weight .35); exact-match promotions unchanged | built; replay ok: 28 of the 42 unprotected slice molecules get analogues, 28 lists reordered, 1 rank-1 change, 16 s; fast-path proof 4/4 |
| LNET10 | LNET with the weight of the analogue vote 1.0 | built; replay ok: the same 28 lists reordered, 9 rank-1 changes of 42 before the overlay (LNET: 1); fast-path proof 4/4 |
| NTA | network cell: spectra of every adduct | **dropped, a no-op**: 110 edges instead of 109 among the 400 visible molecules |

The other slots are filled from the day-1 readings.

**12-01 00:22 UTC: day 15 push.** The five builds went out at 00:00:50 UTC through the push and submit gates (N2VEM2 59181309, N2WQEM2 59181320, N2WQESM2 59181645, N2WQEC8M2 59181658, N2WQC8M2 59181876; code 2230513; all five slots of 12-01 used). GPU quota 5,432.6 of 21,600 s used after the five fast commits (4,056.5 before; 16,167 s left; refresh 12-05). Scores are due about 07:00 UTC; the reading rule is in note "11-30 12:15 UTC".

**12-01 00:45 UTC: one more public find, ported for both tracks (FWD).** Kaggle's score order now lists `adityaraj0612/casmi26-exp355-0511-icegl-only` first, above the .512 notebooks (no score on its page). Its one new cell re-sorts, at the very end, every same-formula group inside the first 25 ranks by z(1 / rank) + 0.5 z(ICEBERG) + 0.5 z(GLACIER). The two datasets it mounts are byte-identical to runner packages our chain has pinned and run in its main stage since B0 (MIT; MassSpecGym-trained weights; no NIST data), so nothing new is mounted: the new thing is where the models speak (after the tier). The cell is not taken verbatim (it would call the runners without our main stage's flags, read another test table and score [M+Na]+ with GLACIER): `fwd_port.py` keeps the rule and uses the main stage's calls, the pipeline's spectra table, the main stage's scores for the candidates it already scored, a session clock and a receipt (`exp031_fwd_receipt.json`); option `fwd` in `variants.py`; gate and replay know the cell; nine tests (commit 028e049). On the 48 replay molecules the final first-25 lists hold 725 candidates of ICEBERG-covered molecules; 387 have a main-stage score, 338 are new to the models (the tier's and the later stages'), so the hidden run predicts about half of them again (estimate: about 10 minutes per model on a T4; budget 1,500 s each inside the session clock).
Builds defined: n2vefm2 (FRANK: N2VEM2 + FWD), n2wqefm2 and n2wqesfm2 (OWN), n2vfm2 and n2wqfm2 (the same on the .509 cell's builds). Which of them go out on 12-02 is decided by today's reading (N2VEM2 against N2VM2, N2WQEM2 against N2WQM2). Packaging: CPU replay 408617 and proof 408618 of n2vefm2; one-H100 dry run 408619 of the cell alone with the real runners (`fwd_dry.py`) on N2VEM2's replay lists. Also read and not ported: the neighbour-analogue cell of `mathleteutd` (its candidates are tier rows already; no score stated), details in `docs/COMMUNITY_INSIGHTS.md`.

**12-01 01:05 UTC: FWD dry run with the real models (one H100, job 408619, 1 min 54 s; `fwd_dry.py`).** The cell alone on N2VEM2's 48 replay lists, with the rehearsal's wheel site and main-stage scores in place. A packaging check, not a gate.

| | ICEBERG | GLACIER |
|---|---|---|
| molecules covered (of 48) | 29 | 28 |
| candidates in formula groups of the first 25 ranks | 696 | 671 |
| score reused from the main stage | 377 | 361 |
| predicted now | 319 of 319 | 310 of 310 |
| runner time | 55 s (25.5 predictions / s) | 29 s (57.5 / s) |

Lists: 29 re-ranked, 29 changed; rank 1 changed in 0, rank 2 in 8, the first three in 16. First new tier structure at rank 1 / 2 / 3: 1 / 5 / 20 before, 1 / 7 / 17 after (new in the top two: 6, then 8). Of the 20 tier candidates at rank 3, 15 stay, 1 goes to rank 2, 4 go down (ranks 4, 6, 8, 8). So the step moves ranks 2 and below only; its public effect can be a few thousandths either way, no more.
Two changes after the first build (both before any push): (1) when the session clock leaves no time for a runner the list is kept, and a molecule a runner does not reach inside its budget stays out of that model (a new candidate never stands unscored against scored ones); on the CPU replay no runner starts and the cell works with the main stage's scores alone, which checks the packaging only; (2) budget 2,400 s per model instead of the public cell's 1,500 s: at a T4's 1 / 1.7 of the measured rate, about 600 covered hidden molecules need about 2,000 s with ICEBERG and 600 s with GLACIER (commits 6e5982e, 7cbfcbe). The four builds n2vefm2, n2wqefm2, n2vfm2, n2wqfm2 are in replay and proof (jobs 408622 – 408629); the first two builds of n2vefm2 are set aside (`package/n2vefm2.first1`, `.first2`).

**12-01 01:25 UTC: the four FWD builds pass the packaging checks** (replays 408622 / 408624 / 408626 / 408628, 24 minutes each; proofs 4 of 4; push gate: every check ok, the daily slot count aside). On the CPU replay no runner starts, so the cell works there with the main stage's scores alone (the real behaviour is the dry run above):

| build | base | track | replay: lists changed / rank 1 / rank 2 / rank 3 (of 48) | main-stage scores reused (ICEBERG / GLACIER) | new to the models (ICEBERG) |
|---|---|---|---|---|---|
| N2VEFM2 | N2VEM2 (pending) | FRANK | 28 / 0 / 7 / 13 | 377 / 361 | 319 |
| N2WQEFM2 | N2WQEM2 (pending) | OWN | 28 / 0 / 7 / 13 | 377 / 361 | 321 |
| N2VFM2 | N2VM2 .513 | FRANK | 28 / 0 / 8 / 13 | 367 / 352 | 333 |
| N2WQFM2 | N2WQM2 .512 | OWN | 28 / 0 / 6 / 13 | 365 / 350 | 336 |

For 12-02: one per track, on the base that reads higher today (the .512 cell's build if N2VEM2 is at least N2VM2's .513, and if N2WQEM2 is at least N2WQM2's .512; otherwise the .509 cell's). Reading rule: against its own base, same day's noise of about .004. Not built: the Mirror as a third model at the end (rank 1 does not move under this rule, so it could only reorder lower ranks on about 11 public molecules); a rank-1-locked variant (rank 1 changed in 0 of 29 lists in the dry run).

**12-01 07:30 UTC: day 15 read, the public reading, and the 12-02 list.** All five scored (seen 07:12 UTC; the last one was submitted at 00:20 UTC, so a hidden run of the tier builds takes at most 6 h 52 min; the re-rank's session clock of 8.45 h then leaves about 5,400 s, more than the 2 x 2,400 s budget):

| build | score | against |
|---|---|---|
| N2VEM2 (FRANK: the .512 cell, public library) | **.515** | N2VM2 .513: +.002 (the public chain gained +.003 from the same cell) |
| N2WQEC8M2 (OWN: the .512 cell, our library, prior v2, parent file, margins at our prior's level) | **.514** | N2WQEM2 .513: +.001 |
| N2WQEM2 (OWN: the same without the margins) | .513 | N2WQM2 .512: +.001; N2VEM2 .515: −.002 |
| N2WQC8M2 (OWN: the .509 cell with the margins) | .512 | N2WQM2 .512: .000 |
| N2WQESM2 (OWN: our two scorers in the cell) | .509 | N2WQSM2 .508: +.001; N2WQEM2 .513: −.004 |

Reading: the .512 cell adds +.001 to +.002 on each of our three lines (FRANK, OWN, OWN with our scorers); one reading each is inside the noise, three in the same direction are a small real step. **Best reading: N2VEM2 .515 (FRANK). Best own build: N2WQEC8M2 .514.** Our library, prior and parent file stay within .001 to .002 of the public ones; the one own part that costs a measurable amount is the pair of scorers in the tier (−.004 in both cells). 75 readings, 17 above the base. Board at 07:15 UTC: 6,406 teams; rank 1 .573, rank 10 .537, rank 50 .521, rank 100 .516, rank 200 .513, rank 500 .512; ours .515, rank 111.

Public reading (eight notebooks pulled as text into `untrusted/pub_1201b`; details in `docs/COMMUNITY_INSIGHTS.md`): the end-of-chain re-rank is now MEASURED. exp355 (the rule's source) scored .514 against .511 for the same notebook without it (stated in the hardened copy `kozykappa/casmi26-0-514-exp355-ice-gl-guarded-h1n1` and in `mathleteutd/casmi26-parent-spectra-forward-model-isomers`), and exp356 (the same plus NPX .38 and a neutral-loss re-rank, rank 1 held) also .514: so the step is worth about +.003 on the public chain and the two extras add nothing visible. The hardened copy explains why the step only runs in the scoring rerun (the frozen pipeline builds the runners' wheel site there; in a fast commit the runners cannot start), which is the path our own cell takes by design. Not ported: a JESTR score as a third channel for ranks 2 to 5 (`voidhydra/casmi26-v512-jestr`: +.009 on a 216-query panel, no Kaggle score, needs a re-implemented model and a weights dataset), a documentation prior (`dennis6886`, no score), neutral-loss consistency (`samarthmishra208`, no score; exp356 says nothing visible).

Two checks of our cell on one H100 (jobs 408671 and 408672, 3 minutes each), both on N2VEM2's 48 replay lists:
- **Reuse is safe.** With reuse off every candidate is predicted again: ICEBERG gives the main stage's score on 377 of 377 shared pairs exactly, GLACIER on 361 of 361 within .0007, and the final lists are the same as with reuse (29 changed; rank 1 in 0, rank 2 in 8, rank 3 in 15). Peak GPU memory: ICEBERG 3.3 GB, GLACIER 0.4 GB.
- **Weights 1.0 / 1.0 move rank 1** on 4 of 29 lists (0 at 0.5 / 0.5), rank 2 on 13, the first three on 24. A rank-1 swap pays only when the evidence outweighs how much more often rank 1 is right than rank 2 (several times, on every list we have scored locally; not measured on the hidden set), so the dose build holds rank 1 (N2VEF1LM2).

**12-02 list** (five rows above): the re-rank on the best build of each track (N2VEFM2, N2WQEC8FM2) and on the line where every tier file is ours (N2WQESFM2): three paired readings of one step; its dose point with rank 1 held (N2VEF1LM2); and the scorers, the one own part that costs: five of our own scorers in the cell's three places instead of two (N2WQES5M2, against N2WQESM2 .509; k52a - d and x52a - d are four seeds of one recipe each, all packaged since 11-22, so this is a config change). Reading rule: each re-rank build against its own base (.515, .514, .509), the public chain's +.003 as the reference; three builds that all read exactly their base would mean the cell did not run in the hidden rerun.

**12-01 07:45 UTC: the harness environment was repaired.** The first replays of the new builds failed in one second on two nodes (exit 127: the harness venv's interpreter "No such file or directory"). Cause: the venv `CASMI_Experiment_015/venv` linked to a uv-managed CPython 3.12.3 under `/mnt/weka/mbedrosian/pretraining-v2-rehearsal/…`, and that folder left the shared disk at about 06:19 UTC today (not removed by this session; the disk stood at 100 %). Repair in place, nothing deleted: `bin/python` now points to `/usr/bin/python3.12` (the same 3.12.3, present on every node) and `pyvenv.cfg` has `home = /usr/bin`; the old values are kept beside them (`python_link.before_1201.txt`, `pyvenv.cfg.before_1201`). The site-packages were untouched (numpy 2.5.3, pandas 3.0.6, RDKit 2026.03.3, torch 2.14.1 import as before). The replays were resubmitted (408688 to 408691); the proofs use the notebook environment and had passed.

**12-03 00:25 UTC: day 17 pushed.** The scheduled push ran from 00:00:58 to 00:21:59 UTC through both gates (code 0587d0e): N2VEDFM2 59276670, N2VEFXM2 59276688, N2VEFAM2 59276966, N2WQPD 59276988, N2VEFR2 59277266 (five of five slots of 12-03). GPU quota after the five fast commits: 8,396.311 s used of 21,600 s (1,538.7 s for the five; refresh 12-05). Scores are expected by about 07:30 UTC (watcher: `logs/watch_scores_1203.log`). Reading rules as fixed on 12-02: N2WQPD < .004 closes the deep-library line, .004-.012 builds the merge on both tracks, > .012 also the two-edit library; N2VEFR2 >= .040 sends N2VEFR1S / N2VEFR2S on 12-04, .020-.040 only with N2WQPD > .004, below both the rank-1 / rank-2 decision step is not built; the better of N2VEFXM2 / N2VEFAM2 decides which Mirror form goes onto the OWN track (N2WQEC8FXM2 or N2WQEC8FAM2, both gate-ready).

**12-02 17:45 UTC: the 12-03 five revised (user, 12-02: "i think we really need to maximize our subs outcome every day by this point").** Rule from today: every slot can either set a new best or settle a decision that redirects the work. The five: N2VEDFM2 (documentation re-rank, FRANK), N2VEFXM2 (Mirror where the public models are blind, FRANK), N2VEFAM2 (Mirror on every molecule, FRANK), N2WQPD (deep probe of the library step, reads against .000), N2VEFR2 (rank 2 alone on N2VEFM2). Out: N2VEGFM2 (1 of 48 lists; the author's own ablation read down) and N2WQEC8FXM2 (repeats the Mirror step on the OWN track: the winner goes there on 12-04). New code (commits 205b574, 39c19ed): `fwd_port` option `probe` (rank K alone, or ranks K..25 moved up, optionally only where the first two structures share a formula), with its gate rule; 17 tests. N2VEFR2's first replay ran 57 min on gpu09 and its network stage hit the 1,800 s cap (failed closed; the probe step itself was right); the rerun on gpu01 passes. `SBATCH_EXCLUDE` in the environment is NOT applied by this cluster's sbatch (ExcNodeList null): pass `--exclude` on the command line. A second outside note supplied by the user (a modification-site model for two same-formula leaders) agrees with the correction above; taken from it: decide by probes before any H100 time; changed: the count it wants on "downloaded lists" is not available for the hidden set, so N2VEFR1I / N2VEFR2I read it there.

**12-02 15:40 UTC: CORRECTION (an outside review supplied by the user; checked against our records).** The .037 of EXP027 is the credit A0 earns at ranks 2-25, not a ceiling on re-ordering: the re-order headroom is Recall@25 - MRR, of which .037 is the lower bound. The public tier author's cut lists on the .509 notebook (our 11-30 notes) put 7.2 % of the public molecules' answers at rank 2 (.036 of credit) and .009 of credit at ranks 3-25, so the rank-2 pool alone (+.036 if promoted without loss) is larger than the +.020 to rank 10. The 14:30 UTC note's reading that the gap is the molecules in no catalogue is therefore too narrow: both pools are open. Also: our two rank-1-only probes (.401, .440) fit N = 127 (truncated display) or N = 182 (rounded), not 130; per-molecule values are 1 / N. Full entry: docs/COMMUNITY_INSIGHTS.md, 2026-12-02 15:40 UTC. Next, for 12-04: single-rank probes of N2VEFM2's lists (rank 2 alone, rank 3 alone, ranks 4-25 moved up) to read the rank histogram and N on the hidden split.

**12-02 15:00 UTC: N2WQPD passes every check and takes a slot of 12-03.** Replay (job 413287): 22 probe lists built to depth 150 (3,231 structures; 14 molecules for ICEBERG / GLACIER, 8 for the Mirror), nothing predicted on the CPU as expected; fast-path proof (413288) passes. One-H100 dry run of the build's own replay (413643, `runs/fwd_dry_n2wqpd`): ICEBERG 2,028 of 2,028 candidates in 81 s (84 / s), GLACIER 2,028 in 62 s (109 / s), the Mirror 1,199 in 34 s, no runner error; all 22 lists re-sorted, 262 structures from beyond rank 25 reach a list, 18 of them a top-3 slot, rank 1 changes on 19 of 22. At a T4's 1 / 1.7 of these rates about 120 hidden molecules at depth 150 need about 6 min per public model. The gate's replay rule for the deep form (commit d16c628): long lists built on the CPU replay, the runner path shown by the build's own dry run with the same configuration. The 12-03 five: N2VEDFM2, N2VEFXM2, N2WQPD, N2WQEC8FXM2, N2VEGFM2 (N2WQEC8DFM2 becomes a spare). Also built for 12-04 (in packaging checks): N2VEFAM2 / N2WQEC8FAM2 = the forward re-rank with the Mirror as the third model of EVERY molecule (`fwd_port` option `mirror_all`, commit 8a3d86e).

**12-02 14:30 UTC: the moat line (user order of 12-02: analyse the forum, code, papers and datasets; find a step that is unique and performs better; top 10).** Full record: docs/COMMUNITY_INSIGHTS.md, section 2026-12-02 14:10 UTC (commit bd627be). In short: (1) the gap to the top 10 is the molecules in no catalogue; the host says they are reached by generation only and allows enumerated tables; (2) calibration on 8,419 recently catalogued natural products: 24 % are a one-step product of an older one (the library's 45 transforms), 53 % within two edits; (3) the library's own first 25 read .013 on the anchored stratum and .000 on the unanchored one (11-30), where a row shares its mass with a median of 966 others: the limit there is the order inside the library; (4) our local absent sets (G-ABS, BENCH ABSENT) are `enveda-180` synthetic compounds, so only a masked hidden probe reads a step of this kind. First step: N2WQPD (row above; code 0a44e55: `fwd_port` deep form, `vt_port` option `k`, 33 tests pass). Reading rule: under .004 = the forward models do not order the library either, close the line at one-step depth; .004-.012 = they do, build the merge (first structure at rank 2 or 3 on this stratum) and read it on both tracks; above .012 = also build the two-edit library, pruned by the prior. One literature search (methods that generate novel structures) was stopped by the model's safety filter and not redone.

**12-02 07:50 UTC: the evidence in the merge (PSG); the fifth slot of 12-03 changes.** What `josepedrosolano/casmi26-v66ag` adds to the .512 notebook (its author's team stands at .518; the notebook is first in Kaggle's score order) is read from its two cells: a private analogue channel proposes derivatives of mass-shifted spectral neighbours, and a tier candidate the channel also proposes gets +.33 to +1.0 on its tier score BEFORE the merge with the pipeline's answers is redone. The tier cell we run holds the same kind of evidence (the query against the parent's library spectra by modified cosine, weight 1.0), but as published it uses it for the tier's own order only and takes it out again before the merge (`'gate': False`; the author's comment: the evidence is as true of a correct pipeline answer). `'gate': True` leaves it in: no file, no model, one entry of the cell's config (`vt_port.py`: a public build may now set the evidence config; commits ef31957, bf2c19b; 32 tests pass). Two builds, replays 412145 / 412147 (20 minutes), proofs 412146 / 412148, push gate ok (the slot count aside): N2VEGFM2 (FRANK, on N2VEFM2) and N2WQEC8GFM2 (OWN, on N2WQEC8FM2). On the 48 replay lists the switch changes ONE list on each track, at rank 1 (a tier structure with parent evidence takes it): a narrow step, about two to three lists on the public 130, each worth ±.004 to .008. N2VEGFM2 takes the fifth slot of 12-03 in place of the stricter-guard documentation build (three different steps read in one day instead of two). The first schedule (task bxeh7sfg2) was stopped while it was still waiting; nothing had been pushed.

**12-02 07:20 UTC: day 16 read; the 12-03 list.** All five scored (80 readings, 22 above base).

| Build | Public | Against |
|---|---:|---|
| N2VEFM2 (FRANK + forward re-rank) | **.517** | N2VEM2 .515: +.002 |
| N2VEF1LM2 (FRANK, weights 1.0 / 1.0, rank 1 held) | **.517** | N2VEFM2 .517: .000 |
| N2WQEC8FM2 (OWN + forward re-rank) | **.515** | N2WQEC8M2 .514: +.001 |
| N2WQESFM2 (OWN with our scorers + forward re-rank) | .510 | N2WQESM2 .509: +.001 |
| N2WQES5M2 (OWN, five of our scorers) | .508 | N2WQESM2 .509: −.001 |

Reading: the forward re-rank ran in the hidden rerun on all three lines (no exact tie) and reads +.001 to +.002 on each, against +.003 on the public chain: one reading each is inside the noise, three in one direction are a small step, and the three builds share most of their molecules, so they are not three independent draws. The dose is flat (twice the weight with rank 1 held = the same score), so 0.5 / 0.5 stays. Five own scorers read no better than two: the scorer count is closed, as the scorer training is. **Best reading: N2VEFM2 .517 (FRANK). Best own build: N2WQEC8FM2 .515.**

Board at 07:15 UTC: 6,497 teams, rank 1 .573, rank 10 .537, rank 50 .522, rank 100 .517, rank 200 .515, rank 500 .514; ours .517 = rank 103 (178 at midnight). Public notebooks since midnight (four pulled as text into `untrusted/pub_1202b`): Kaggle's score order is unchanged at the top (`josepedrosolano/casmi26-v66ag` first); `kozykappa/casmi26-v66ag-public-inputs` is that notebook with its analogue channel and agreement step SKIPPED when the private dataset is absent (two guards added, nothing else), so it is the documentation chain and gives nothing to port; `josepedrosolano/casmi26-p518ag` mounts `nakhun/casmi26-extlib2` and the ozertuu dataset (not used). `yuna5577/casmi26-shake-up-rehearsal-is-0-004-real` draws public and private boards of the real sizes from the 250 example molecules: a change picked because it looked best on a 130-molecule board keeps 44 % of its public gain early and none once the base is tuned (the pick is below the base in 45 % to 64 % of draws); this is our reading rule (under .005 is not evidence) from another side, and it argues for final picks that differ in kind, not in a knob.

**12-03 list** (five rows above): the documentation re-rank on the best build of each track with the public notebooks' looser guard (N2VEDFM2, N2WQEC8DFM2: two paired readings of one step; it moved rank 1 on 5 of our 48 replay lists, so it is the step that can swing) (its stricter guard, N2VEDCFM2, rank 1 on 1 of 48, is a spare since 07:50 UTC: see the note above); the evidence in the merge on FRANK (N2VEGFM2); and our own addition, the Mirror in the forward re-rank, on both tracks (N2VEFXM2 against .517, N2WQEC8FXM2 against .515; on the H100 dry run it re-ranked 46 of 48 lists against 29). The two combination builds (N2VEDFXM2, N2WQEC8DFXM2) wait for these readings.

**12-02 01:46 UTC: three documentation-only spares pass the packaging checks** (N2VEDM2 and N2VEDCM2 = N2VEM2 + the documentation step with the two guards, N2WQEC8DM2 = the same on N2WQEC8M2 with the looser guard; no forward re-rank; replays 411869 / 411871 / 411873, proofs 411870 / 411872 / 411874; push gate ok, the slot count aside). They go first on 12-03 if today's forward builds read flat or down, and they are the arm that isolates the documentation step. Twelve candidates are gate-ready.

**12-02 01:25 UTC: the four Mirror-extension candidates pass the packaging checks** (N2VEFXM2, N2WQEC8FXM2, N2VEDFXM2, N2WQEC8DFXM2: replays 411856 / 411858 / 411860 / 411862, 16 to 18 minutes; proofs 411857 / 411859 / 411861 / 411863; push gate: every check ok, the daily slot count aside). On the CPU replay the cell finds the 18 molecules for the Mirror (432 candidates) and starts no runner, so the lists there are the two-model ones (28 changed, rank 1 on 0); the Mirror's real effect is the H100 dry run above (46 lists re-ranked, rank 1 on 2). Nine candidates are gate-ready for 12-03; five are chosen after today's reading.

**12-02 01:10 UTC: the five documentation candidates pass the packaging checks** (replays 411840 / 411842 / 411844 / 411846 / 411848, 24 to 26 minutes each; proofs 411841 / 411843 / 411845 / 411847 / 411849; push gate: every check ok, the daily slot count aside; receipts in commit 36b93f7). On the 48-molecule replay (the documentation step is a CPU step, so this is its real behaviour; the forward step works with the main stage's scores alone there):

| build | documentation step: lists changed / rank 1 / rank 2 / rank 3 | forward step after or before it: changed / rank 1 / rank 2 | final lists against the build without the documentation step: rank 1 / top 3 / any |
|---|---|---|---|
| N2VEDFM2 (`formula_consensus`, before the forward step) | 48 / 5 / 12 / 12 | 28 / 0 / 8 | 5 / 17 / 44 (against N2VEFM2) |
| N2VEDCFM2 (`corroborated_challenger`, before) | 48 / 1 / 11 / 15 | 28 / 0 / 12 | 1 / 14 / 45 |
| N2VEFDCM2 (`corroborated_challenger`, last) | 48 / 0 / 11 / 16 | 28 / 0 / 7 | 0 / 16 / 48 |
| N2WQEC8DFM2 (OWN, `formula_consensus`, before) | 48 / 5 / 12 / 13 | 28 / 0 / 8 | 5 / 18 / 44 (against N2WQEC8FM2) |
| N2WQEC8DCFM2 (OWN, `corroborated_challenger`, before) | 48 / 1 / 11 / 15 | 28 / 0 / 12 | 1 / 14 / 45 |

511 of 1,196 structures have a catalogue entry; the step takes 86 to 92 s on 48 molecules. The looser public guard moves rank 1 on about one list in ten, which on the 130 public molecules is about 13 leaders: the widest single move among tomorrow's candidates.

**12-02 01:05 UTC: the Mirror in the end-of-chain re-rank (our own addition; `fwd_port.py` option `mirror_lam`, commits 5682dd8, c451127).** The two public forward models leave a molecule without a real positive [M+H]+ spectrum as it is (GLACIER scores [M+H]+ only; ICEBERG [M+H]+ / [M+Na]+). With the option those molecules' first 25 ranks are scored on their native spectra by the Mirror (the main stage's own runner call) and the Mirror joins the same formula-group re-sort at weight 1.0 (twice GLACIER's .5: the ratio the main stage reads best at). A Mirror failure leaves the two-model re-rank; the cell without the option is byte-identical to the packaged one (pinned in the tests). H100 dry run on N2VEM2's 48 replay lists (job 411851, gpu03, 3 min 15 s): the Mirror runner scored 18 molecules, 432 candidates in 57 s (peak figures of the other two as before: ICEBERG 319 new candidates in 84 s, GLACIER 310 in 25 s); 46 lists re-ranked against 29 with the two models; rank 1 changes on 2 lists (0 with the two models), rank 2 on 18 (8), rank 3 on 27 (15); no tier structure enters or leaves rank 1. Four candidates built, replays and proofs queued (jobs 411856 to 411863): N2VEFXM2 (FRANK: N2VEM2 + the re-rank with the Mirror), N2WQEC8FXM2 (OWN), N2VEDFXM2 and N2WQEC8DFXM2 (the same after the documentation re-rank).

**12-02 00:45 UTC: frontier survey and the 12-03 candidates.** Board at 00:25 UTC: 6,469 teams, rank 100 .516, rank 200 .515, rank 500 .514, ours .515 = rank 178 (111 yesterday morning: the public .514 to .516 notebooks). The public board's new step is a documentation re-rank of the final lists (`dennis6886/casmi26-parent-spectrum-reranking`; named .515 after the forward re-rank and .516 before it; `docs/COMMUNITY_INSIGHTS.md`, 12-02). Ported as `doc_port.py` (DOC; commits 42d0190, 0569aaf; 29 tests pass with the tier and forward tests). On our 48 replay lists every list changes below rank 1; rank 1 changes on 5 lists with the public `formula_consensus` guard, on 1 with the stricter `corroborated_challenger` guard. Five candidates built, replays and proofs queued (jobs 411840 to 411849): N2VEDFM2 (FRANK: N2VEM2 + DOC `formula_consensus` + forward re-rank, the public .516 order), N2VEDCFM2 (the stricter guard), N2VEFDCM2 (forward re-rank, then DOC with the stricter guard: the public .515 order; the forward step's session clock lowered to hour 8), N2WQEC8DFM2 and N2WQEC8DCFM2 (OWN: the same two on N2WQEC8M2). Which five go on 12-03 is decided after today's reading (if the three forward re-rank builds tie their bases exactly, the forward cell did not run in the hidden rerun and that is fixed first).

**12-02 00:25 UTC: day 16 pushed.** The scheduled push ran from 00:00:30 to 00:23:23 UTC through both gates: N2VEFM2 59228360, N2WQEC8FM2 59228398, N2VEF1LM2 59228830, N2WQES5M2 59228851, N2WQESFM2 59229196 (five of five slots of 12-02). GPU quota after the five fast commits: 6,857.651 s used of 21,600 s (1,425 s for the five; refresh 12-05). Scores are expected by about 07:15 UTC (a tier build's hidden run took at most 6 h 52 min on 12-01; the re-rank adds up to 80 minutes inside its session clock). Reading rule unchanged: N2VEFM2 against .515, N2WQEC8FM2 against .514, N2WQESFM2 against .509 (public reference +.003; three exact ties = the cell did not run in the hidden rerun); N2VEF1LM2 against N2VEFM2; N2WQES5M2 against N2WQESM2 .509.

**12-01 08:15 UTC: the five 12-02 builds pass the packaging checks** (replays 408688 to 408691, 42 minutes each on the repaired environment against 24 yesterday, the shared disk being full; proofs 408675 / 408679 / 408681 / 408683; N2VEFM2's checks of 01:25 UTC repeated; push gate: every check ok, the daily slot count aside). On the CPU replay the re-rank works with the main stage's scores alone (a packaging check; the real behaviour is the H100 dry run):

| build | track | replay (48 lists): against its base, lists with another rank 1 / another top 3 / any change | note |
|---|---|---|---|
| N2VEFM2 | FRANK | N2VEM2: 0 / 13 / 28 | built 01:25 UTC |
| N2WQEC8FM2 | OWN | N2WQEC8M2: 0 / 14 / 28 | re-rank receipt: applied, 28 changed, rank 2 on 7, rank 3 on 13 |
| N2VEF1LM2 | FRANK | N2VEFM2: 0 / 6 / 21 | weights 1.0 / 1.0, rank 1 held: rank 2 changes on 8 |
| N2WQESFM2 | OWN, every tier file ours | N2WQESM2: 0 / 13 / 28 | |
| N2WQES5M2 | OWN, every tier file ours | N2WQESM2: 0 / 7 / 24 | all five scorers loaded (receipt lists the ten files); against N2WQEM2 (the cell's public scorers): 0 / 14 / 25 |

Push scheduled for 00:00:30 UTC on 12-02: `push_day.sh --not-before 2026-12-02T00:00:30Z n2vefm2 n2wqec8fm2 n2vef1lm2 n2wqes5m2 n2wqesfm2` (quota before the push: 5,432.6 s used of 21,600 s).

**The wider GNPS table** (`scripts/build_gnps_wide.py`, record `CASMI_Experiment_031/libs/gnps_wide/SOURCE.json`, private dataset `menoobedrosian/exp031-gnps-wide`):
- Source: GNPS's no-propagated export (downloaded 11-12 in EXP029), 868,735 records. The overlay's current libraries are extlib (93% one GNPS synthesis library) and
  MassBank-harmonized, so most of GNPS was not in the overlay.
- Kept: **443,930 reference spectra of 64,076 structures; 50,796 of these structures are in neither current overlay library.** The largest parts are MSnLib (254,194 rows),
  MoNA (34,017), BMDMS-NP (22,432) and Berkeley Lab (20,883).
- Left out: 5,763 records of NIST-named libraries (user rule), 56,310 without a readable structure, 36,073 whose precursor the structure does not explain under a common
  adduct (.02 Da), 102,369 with fewer than 3 peaks, 1,853 without a precursor or ion mode, and 310,060 over the cap of 6 spectra per structure, ion mode and adduct.
- The stored precursor is the theoretical m/z of the structure's adduct, so the overlay's 10 ppm window compares the query with the structure's own mass.
- Licence: GNPS reference libraries are CC0 by default. The export also carries GNPS's copies of MassBank, MoNA, HMDB and other libraries under their own licences,
  some non-commercial. **Flag: non-commercial parts, same as MassBank-harmonized in EXP029.**

No-op check for network variants (`scripts/net_visible_stats.py`, no labels read): among the 400 visible molecules N1b's network has 109 edges over 114 molecules;
NT5 has 331 edges over 204 molecules; NTA has 110 edges.

## Day 5 candidates (11-21), prepared on 11-20 after the day-4 readings

One generic edit (`scorer_ensemble_edits` in `variants.py`): every further scorer model gets its own pass of the notebook's scorer (a bundle built like the source's
`ours_bundle`, found by the checkpoint's sha256, its own config where it is one of ours), then one weighted z-average over all models; the private slot stays the
source's refit model (cell 19's pin unchanged), cell 19 fails closed when the average did not run as built. Why: NEUO (refit alone) lost .021, a twin in the refit's
place lost .001 / .012, so the two-model average matters much more than which equal model sits in it. Short-trained models may also be what the chain likes
(public 16-epoch run: 8,000 steps, diagnostic .484; long run 52 epochs; ours 120,000 to 200,000 steps): PUBO reads that.

| Name | One change on N1b | State |
|---|---|---|
| PUBO | the public 16-epoch model alone gives the neural score (weights 1 / 0; NEUO's mirror image) | built (notebook sha b4ec3175…); replay ok (neural top-1 differs from N1b's for 19 of 48); proof 4/4; push gate passes except the day's slots |
| ENT | the long-trained half = mean of that public run's three checkpoints (refit, best, last; 1/6 each); the 16-epoch model keeps .5; no model of ours | built (46f94ed4…); replay ok, two extra passes, receipt as built (top-1 differs for 9 of 48); proof 4/4; gate as above |
| ENT5 | both halves = mean of their own run's checkpoints (16-epoch run: refit + its 90 % run, .25 each; long run: three at 1/6); five public models | built (cc6843c7…); replay ok, three extra passes (16 of 48); proof 4/4; gate as above |
| ENA | our large model b1 joins the source's two as a third, 1/3 each; nothing removed | built (c18bcbd5…); replay ok on the `ens` input roots (N1b's roots + our four model datasets), one extra pass (16 of 48); proof 4/4; gate as above |
| ENF | three families at 1/3: 16-epoch run (2 models), long public run (3), ours (b1, b1e, l1c, l1e); nine models | built (3b0e33ed…); replay ok, seven extra passes of 65 to 81 s each on CPU for 48 molecules (all nine receipts); proof 4/4; gate as above |

Packaging check on the 48 replay molecules (in-sample for every model, so no forecast): MRR of the answer in the notebook's neural order: N1b's average .231,
PUBO .192, NEUO .247, V80B .231, V80L .235, SCB1 .244, ENT .247, ENT5 .238, ENA .261, ENF .279 (`scratchpad/neural_mrr48.py`).
Runtime: a pass takes 65 to 81 s on CPU for 48 molecules; ENF adds seven passes to the hidden run (base about 4.5 h of 9 h; SCB1 with the 13 M model finished).

**List for 11-21 (set 11-20 07:30 UTC): PUBO, ENT, ENT5, ENA, ENF from 00:00:30 UTC, two at a time.** Reserves: SCL1E, MW8, MW2, `sc<run>o`.
Frontier survey 11-20 06:20 UTC: top .552, 52 teams >= .500, ranks 100 to 500 at .496 / .495, ours .492 = rank 728 of 5,614; best voted public notebooks .496
(heliosli) and .495 (three): +.004 over N1b, under the +.008 refresh bar and inside the range one scorer checkpoint moves the reading (.480 to .492).

## Day 6 candidates (11-22), prepared on 11-21 after the day-5 readings

Where the neural score acts (read in the notebook on 11-21). It almost never decides rank 1: the consensus takes the leader of `1/(3 + b) + 0.25/(3 + n)`, so a
pipeline rank 2 passes the pipeline leader only when it is the scorer's first choice and the leader is the scorer's 18th or lower. It sorts ranks 2 to 25, twice
(consensus weight .75, then the final layer's `0.75 / (3 + neural rank)` beside the popularity, library and natural-product terms). The outside candidates that
fill empty places are scored by the long-trained refit alone. So a scorer exchange moves the public score through the answer's place among ranks 2 to 25.

Check on the 48 replay molecules, answer removed (`scratchpad/m1_what_scorers_reward.py`; 1,173 other finalists, 398 of them training molecules): no scorer
prefers training molecules among the finalists (AUC .47 to .52 for all eight models), so "long training memorises the training molecules" does not explain the
readings. What follows the readings is the distance from the 16-epoch model's order: per-list Spearman with it is .71 for the refit (read .492 beside it), .63 for
the long run's two other checkpoints (.491, .480), .58 for l1c (.474), .45 / .48 for b1 / b1e (.470, .477).

No reading of this chain without the neural layer exists, so its worth is unknown (the public record is +.003 for an earlier chain). NONEU reads it.

| Name | One change on N1b | State |
|---|---|---|
| NONEU | the neural layer off: the finalists' neural score = minus their pipeline rank, so every stage that reads the neural order sees the pipeline's own; all weights and constants unchanged; both scorer passes still run | built (notebook sha 2df766dc…); replay ok (receipt: 1,200 of 1,200 candidates; final rank 1 differs from N1b's for 0 of 48); proof 4/4; push gate passes except the day's slots |
| PUB2R | the short-trained half = mean of the public 16-epoch run's two models (refit + its 90 % run, .25 each); the long-trained refit keeps .5; public models only | built (c42c1d0d…); replay ok, one extra pass of 65 s (receipt as built; neural top-1 differs from N1b's for 6 of 48); proof 4/4; gate as above |
| SCS8O | our own 8,000-step run of the public recipe (s8) alone gives the neural score: PUBO's twin (PUBO read .487) | built (8ec9da16…); s8 diagnostic .494 all / .533 enveda-180 (the public 16-epoch run reported .484 on its own validation set); private dataset `exp031-scorer-s8` verified; replay ok (weights 0 / 1 receipt); proof 4/4; gate as above |
| SCS4O | the same recipe and seed stopped at 4,000 steps (s4) alone: is even less training better | built; s4 diagnostic .404 all / .439 enveda-180; private dataset `exp031-scorer-s4` verified; replay ok; proof 4/4; gate as above |
| S8R | s8 in the public 16-epoch model's place, 50/50 with the refit: a twin of the base's short half | built (b21832ea…); replay ok (receipt public16 0 / refit .5 / s8 .5, one extra pass of 65 s); proof 4/4; gate as above |
| OWN3 | stack of the three own changes that read at par: the Mirror in the final re-rank at weight 4.0 (MW4 .489) + library analogues voting at weight .35 (LNET .490) + the next two library structures at ranks 2 and 3 (OV3 .492); added 11-21 08:50 UTC after the user's steer (own, at par = kept) | built (ed32c9b1…; 12 mounts: N1b's ten + `exp031-gnps-wide` + `exp020-mirror-v2`); replay ok (job 396828: analogue vote ran on 28 molecules, OV3 inserted on 1, Source C 443,930 rows; against N1b's replay 29 of 48 lists change, rank 1 on 0, the top three on 11; the Mirror stage is not part of the replay, MW4's hidden run covers it); the analogue vote now fails closed; proof 4/4 (396829); push gate passes except the day's slots; the commit runs the Mirror smoke on the GPU (about 610 s of quota) |

Short runs (`scorer/configs/s4.json`, `s8.json`): the public recipe exactly as far as our trainer goes (constant rate 2e-4, batch 96, 16 hard negatives, no
warm-up, no decay), seed 20261121, 99 % of the identities, the last step is the model; 1.9 steps/s on 8 CPU threads, no GPU.

Both short runs finished on 11-21 (s4 06:55 UTC, s8 07:30 UTC; 37 and 72 minutes on 8 CPU threads). The two runs gave the same diagnostics at steps 2,000 and
4,000 (.2938, .4040), so s4 is s8 stopped at half way. Packaging check on the 48 replay molecules (in-sample, no forecast), MRR of the answer in the
notebook's neural order: N1b's average .231, PUBO .192, SCS8O .182, SCS4O .177, S8R .220, PUB2R .255, NONEU .411 (= the pipeline's own order).

**List for 11-22 (changed 11-21 09:00 UTC): NONEU, SCS8O, S8R, SCS4O, OWN3 from 00:00:30 UTC, in this order, two at a time.** OWN3 takes PUB2R's slot: PUB2R is made of public models only, and under the user's steer of 11-21 a tie from it is worth nothing, while a tie from OWN3 or from a scorer of ours is. PUB2R stays built as a reserve. (Earlier list, 07:40 UTC: NONEU, SCS8O, S8R, SCS4O, PUB2R; its background task was stopped.) Quota: 1,303 + about 1,690 s (four fast commits and one with the Mirror smoke) of 21,600 s.

Reading rule for the day: NONEU at .487 or above = the layer is worth nothing in this chain and the scorer line ends; NONEU near .47 = the layer is worth
about .02, and the short models carry it (SCS8O / SCS4O / S8R then say whether the recipe or the one public model does). By the own-at-par row: SCS8O or S8R at .487 or above = a scorer trained by us holds par (kept, whatever NONEU reads); OWN3 at .487 or above = the own stack holds par and becomes the build to stack further own changes on and the candidate to name for pick 2.

## Day 7 candidates (11-23), prepared on 11-22 after the day-6 readings

**The question.** The neural layer is worth .017 here and only the public 16-epoch model carries it (day-6 note). Is that the recipe's doing or that one draw's?
The public model is the product of the kit's refit stage: a fresh model, seed + 1, all 273,833 molecules, 16 x 500 steps at a constant rate, half-precision
arithmetic on a GPU. `scorer/kit_refit.py` calls that function unchanged (`kit.train_stage(refit=True, epochs=16)`) with the public config (hash pinned) on our
cache, whose molecule table and spectrum order equal the public bundle's row for row (asserted on every run). CPU preflight 397684 ok; one H100 job (397688,
gpu07, 22 minutes = 0.37 H100-hours for all five runs, 12 s per 500 steps):

| Run | Seed | Mean loss, epoch 1 / 8 / 16 (public run: 4.269 / 2.821 / 2.463) | Model sha | Agreement with the public model on the 48 replay molecules (per-list Spearman; same top candidate) |
|---|---|---|---|---|
| k16s | 20261023, the public seed: the same sampling sequence | 4.266 / 2.805 / 2.458 | f70ada10… | **.904; 30 of 48** |
| k16a | 20261122 | 4.243 / 2.773 / 2.445 | e536ca35… | .768; 17 of 48 |
| k16b | 20261222 | 4.253 / 2.799 / 2.475 | 6c4a1d3f… | not measured (no replay of its own) |
| k16c | 20261322 | 4.246 / 2.786 / 2.457 | f7e5c05f… | not measured |
| k16d | 20261422 | 4.260 / 2.800 / 2.465 | 437acf95… | not measured |

For scale: our CPU run of the same recipe (s8) agrees with the public model at .763 (20 of 48), the long-trained refit at .71. So the same-seed rerun is a near
copy of the public model (GPU arithmetic is not bit-reproducible, which leaves it at .90), and a new seed is as far from it as any other model.
Private datasets `menoobedrosian/exp031-scorer-k16{s,a,b,c,d}`, each re-downloaded and hash-checked. The first upload of k16s carried two local folder paths in
its config file; the driver now writes neutral paths, all five configs were rewritten, and k16s was replaced by a clean version (the old version deleted).

| Name | One change on N1b | State |
|---|---|---|
| SCK16SO | the same-seed rerun (k16s) alone gives the neural score: PUBO's twin by our own training (PUBO .487; no layer .475) | built (notebook fc91b534…); replay ok (weights 0 / 1 receipt); proof 4/4; push gate passes except the day's slots |
| SCK16AO | a new-seed rerun (k16a) alone | built (a5d6bf55…); replay ok; proof 4/4; gate as above |
| PUBHO | the public run's own first-stage model (`best_validation_model.pt`: same recipe, code, hardware; seed 20261023 where the refit uses 20261024; 90 % of the molecules) alone; public only, no training | built (a40a3a62…); replay ok (receipt public16 0 / refit 0 / pub16h 1, one extra pass of 93 s); proof 4/4; gate as above |
| K16E4O | the mean of the four new seeds (k16a – k16d, .25 each) alone: what the recipe gives on average | built (dd374477…); replay ok (receipt as built, four extra passes); proof 4/4; gate as above |
| K16E4R | the four-seed mean in the public model's place (.125 each) beside the long-trained refit (.5): N1b with the short half of the scorer average trained by us (corrected 11-23: the refit is the public v80 model) | built (61e56e56…); replay ok; proof 4/4; gate as above |

Packaging check on the 48 replay molecules (in-sample, no forecast), MRR of the answer in the notebook's neural order: SCK16SO .177, SCK16AO .253, K16E4O .221,
K16E4R .257, PUBHO .204 (N1b .231, PUBO .192, SCS8O .182).

**List for 11-23 (set 11-22 05:55 UTC): SCK16SO, SCK16AO, PUBHO, K16E4O, K16E4R from 00:00:30 UTC, in this order, two at a time.** Quota: 2,690 + about
1,350 s of 21,600 s.

Reading rule for the day (alone readings against PUBO .487 and no layer .475; the own-at-par row applies to all four of ours):
- SCK16SO at .487 or above and the new seeds near .47: the value belongs to that one draw. A near copy keeps it, a fresh training does not, so no model of ours
  can carry it and the scorer line ends. It also says the .017 was found on these 130 molecules and should not be counted on in full on the private board.
- SCK16AO and K16E4O at .487 or above: the recipe carries it when its own code runs on a GPU. Then K16E4R is the own-scorer base (at par or better), and it is
  stacked with OWN3.
- SCK16SO near .47 as well: even a near copy loses it; the value sits in the exact checkpoint, at the level of single rank swaps on the public molecules.
- PUBHO answers the same from the public side: the author's own second model under identical conditions.

## Day 8 candidates (11-24), prepared on 11-23 after the day-7 readings

**Two things changed on 11-23.**
1. *The own scorer holds par in the pair.* K16E4R .487: our four reruns of the public 16-epoch recipe as the short half of the neural average, beside the public
   long-trained model (v80). Alone, every model reads about .47 (day-7 note). Open: can the long half be ours too, so that every scorer weight is ours?
2. *The public chain moved to .505* (CI-049; survey 11-23 06:05 UTC: 492 teams at .500 or above, 78 the day before; ours rank 1,156 of 5,823). +.013 over N1b, above the
   +.008 refresh bar. The refresh is a chore (user, 11-17): one reading of the public notebook on our account, then a port onto our packaging if it holds .500.

**Our own long models.** v80's config equals the 16-epoch one except `epochs`; its refit is `train_stage(refit=True, epochs=52)` with the same seed. `kit_refit.py
--epochs 52` runs that unchanged with new seeds (CPU preflight 398262 ok):

| Run | Seed | Where | State |
|---|---|---|---|
| k52a – k52d | 20262122 … 20262422 | one H100, job 398263 (with k16e – k16h, four more short seeds 20261522 … 20261822) | done 07:55 UTC (started 06:50 UTC on gpu07, nine hours before the estimate; 1.1 h, 12 s per epoch). Loss at epoch 1 / 16 / 52: k52a 4.258 / 2.462 / 1.873, k52b 4.249 / 2.450 / 1.877, k52c 4.242 / 2.473 / 1.872, k52d 4.238 / 2.465 / 1.871 (public 4.269 / 2.463 / 1.865). k16e – h at epoch 16: 2.440 / 2.474 / 2.468 / 2.463. All eight packed, uploaded as private datasets and verified by re-download (model and config hashes equal) |
| k52e, k52f | 20262522, 20262622 | CPU (`--cpu`: float32, no AMP, 8 threads; jobs 398273 / 398274), a hedge against the H100 queue | done 10:07 UTC (3.8 h, 264 s per epoch). Loss at epoch 1 / 16 / 32 / 52: k52e 4.254 / 2.458 / 2.127 / 1.862, k52f 4.258 / 2.458 / 2.137 / 1.866 (public 4.269 / 2.463 / 2.124 / 1.865). Packed, uploaded private, verified by re-download. Spare long models: on no list |

**Candidates.**

| Name | One change on N1b | State |
|---|---|---|
| V505 | none of ours: `kozykappa/casmi26-lb-0-505` unchanged on our account (`exp031-v505`, sha 9c011a3a…); a measurement of the public claim, not a candidate | packaged from the audited pull; gate passes except the day's slots (9 SMILES-like literals reviewed: self-test molecules and substructure patterns) |
| OWNK | OWN3 (Mirror 4.0 + analogue vote .35 + library structures at ranks 2 and 3) on K16E4R's scorer: the two own builds at par, stacked | built (b97d52d4…); replay ok; proof 4/4; gate as above |
| PK | our four reruns share the short half with the public 16-epoch model (public .25, ours .0625 each) beside v80 (.5): the one arm that can pass .492 | built (67d4cc3a…); replay ok; proof 4/4; gate as above |
| KK4 | k16a – d and k52a – d, .125 each; both public models at weight 0: every scorer weight ours | built (08:01 UTC); replay ok (neural rank 1 differs from N1b's on 24 of 48); proof 4/4; gate passes except the day's slots |
| KL | k52a – d (.125 each) in v80's place beside the public 16-epoch model (.5): K16E4R's mirror image | built; replay ok (neural rank 1 differs from N1b's on 13 of 48); proof 4/4; gate passes except the day's slots. Not on the list (see below) |
| K16E8R | eight short seeds (.0625 each) beside v80 (.5): K16E4R with a wider short half | built; replay ok (neural rank 1 differs on 14 of 48); proof 4/4; gate passes except the day's slots; reserve |
| N2 | the public .505 chain on our packaging (`n2_port.py`): the eight cells that `kozykappa/casmi26-lb-0-505` replaces or adds, verbatim; the two new datasets as pinned private copies | built at commit 15498e3 (77e7b03c…; the first build, 787b81a3…, differs in the header text only, so its replay stands and the proof was run again); replay ok; proof 4/4; gate passes except the day's slots; see "N2" below |
| N2K | N2 with K16E4R's scorer (our four short reruns beside v80) | built (3112895a…; the rebuild at 15498e3 is byte-identical); replay ok (27 minutes: both neural passes of every model and every added stage applied; neural rank 1 differs from the source average on 15 of 48); proof 4/4; gate passes except the day's slots |
| K16SR (reserve) | the same-seed near copy k16s in the public 16-epoch model's place beside v80 (.5 / .5) | built (d1c52714…); replay ok; proof 4/4; gate as above |
| KLC (reserve) | k16a – d (.125 each) beside our own-trainer long model l1c (.5): every scorer weight ours without new training | built (de2af849…); replay ok; proof 4/4; gate as above |

**N2: the port, done on 11-23 ahead of V505's reading** (it puts the port's score beside the public notebook's on the same day; adoption still waits for the scores).
- *What it is.* The .505 notebook's 23 code cells are the .488 notebook's 17 (N1b's lineage) with two replaced and six added; `n2_port.py` checks this (cells 0 – 13 and 16
  byte for byte) and carries the eight cells into N1b's notebook verbatim: the D-L1 network stage in N-1c's place, the wider overlay in the old overlay's place, then
  P5 tail, FR 3-25, APRIOR, UNIQ, NPX, E180X after the layer audit, in the source's order. No constant is changed. No cell needs the exec fallback.
- *Packaging on top of N1b's.* The integrity table lists `exp031-extlib-gnps-full` and `exp031-fr3to25` and no longer `exp029-extlib` (with both overlay libraries mounted,
  the cells' shortest-path lookups would take the old one): 643 pinned files. The overlay receipt fails closed on the new library's expected rows (198,581 from the
  library, 322,741 with MassBank). The network receipt reads the cell's own audit. One new receipt covers the six added stages; a stage that leaves the list as it
  was is reported as "degraded", not fatal (the source's rule).
- *The two datasets* (`snapshot_n2.py`): both downloads equal their own SHA256SUMS (4 of 4 and 9 of 9 files); both are CC BY-NC-SA 4.0 (non-commercial, flagged). The
  library has 198,581 rows, every one with three or more peaks; 117 rows name NIST in `source_library` (all `gnps2:GNPS-NIST14-MATCHES`, kept by EXP029's Rule B1).
  The FR dataset's two code files import numpy and torch only; its weights were trained by its author on the competition train set and public structure
  databases (its SOURCE.md). Private copies uploaded; Kaggle's stored names and sizes equal the manifests.
- *Checks.* Fast-path proof 4/4 (all 643 files verified). 48-molecule CPU replay (21 minutes): every added stage applied — network 571 s (21 lists changed, rank 1
  locked), overlay 10 hits and 6 promotions, P5 tail 478 s on CPU (the Engine 1 rerun runs inside our patched pipeline; 290 candidates inserted in 31 lists), FR 14.5 s
  (48 lists), APRIOR 65 s (42 lists), UNIQ 32 s (0 lists), NPX 55 s (24 lists), E180X 2 s (36 lists, 12 leaders). Against N1b's replay: 48 of 48 lists differ, rank 1 on
  20. Gate passes except the day's slots. The gate now parses cells as they are for its undefined-name check (the EXP029 helper drops every line starting with `%`,
  which breaks three of the added cells) and requires every added stage to apply on the replay.
- *Kaggle's copies:* both private snapshots downloaded again at 08:52 UTC; every file's sha256 equals its manifest.
- *Not checked locally:* the hidden run's time. N1b takes about 4.5 h; the added stages' own caps sum to 4.2 h, and each stage has a session guard near 8.6 h.

**Scheduled at 08:55 UTC on 11-23** (code c536e2d; quota 3,908.5 of 21,600 s, refresh 11-28): `push_day_v.sh --not-before 2026-11-24T00:00:30Z exp031-v505 V505 kozykappa/casmi26-lb-0-505 n2 n2k kk4 ownk`, waiting in the background of the agent session.

**List for 11-24: V505, N2, N2K, KK4, X16E4R** (changed at 15:05 UTC on 11-23: X16E4R takes OWNK's slot, because the user asked on 11-23 whether more data helps and its control K16E4R is already read; OWNK moves to 11-25; the driver was stopped before its start time and scheduled again with `n2 n2k kk4 x16e4r`). The list at 08:55 UTC was V505, N2, N2K, KK4, OWNK. KL and PK give way: KK4 differs from K16E4R (.487) only in whose long models it uses, so it answers KL's question; PK's aim
was to pass .492, which stops mattering if the base moves. If N2K's checks fail, KL takes its slot. V505 is pushed first (its commit runs 21 – 30 minutes), the four
variants go one at a time beside it, V505 is submitted last.

Reading rule for the day:
- V505 at .500 or above on our account: the public claim holds. N2 within .005 of V505: the port is faithful and N2 is the next base (pinned assets, fast path); N2
  lower by more than .005: the port lost something, and the stage receipts of the hidden run are not visible, so the next step is a T4 run of both on the visible set.
- N2K against N2: at par (within .005) our scorer half holds on the new base, and N2K is the own build on it; lower, the public pair stays.
- KK4 at .487 or above: the neural layer can be entirely ours at par; KK4's scorer replaces the public pair in our own build. KK4 near .47: the public long model is
  needed, and K16E4R (half ours) is the own scorer.
- OWNK at .487 or above: the own stack holds par on the own-scorer base; by addition it reads .482. Its three changes then move onto N2 (the overlay edits need
  new anchors in the wider overlay cell).

**More molecules for the scorer (started 11-23 12:10 UTC; the user: "no way to push further than the public training? train more? download more data? combine
different datasets?").**
- Longer and larger are read already and are not repeated: l1c (the public size, 120,000 steps) .474, b1 (13.0 M parameters, 200,000 steps) .470, b1e .477,
  against .492 with the public long-trained model in the same place; their validation scores were .726 / .795 / .778 against the public .660 (11-19, 11-20).
- Not read before: molecules outside train.parquet. The kit has an external-data path (`external_paths`) that its author left empty.
- `scorer/prep_ext.py` → `cache/ext1` (job 398399, 35 minutes, 8 workers, code 0b43d0e): train.parquet's rows as a byte-identical prefix of every array, plus the
  spectra of identities train.parquet does not hold, from the three libraries we already have.

  | Source | Rows | Identity already in train.parquet | Accepted spectra | New identities |
  |---|---|---|---|---|
  | gnps_full (the .505 chain's overlay library; 98 % GNPS MULTIPLEX-SYNTHESIS-LIBRARY) | 198,581 | 8,744 | 186,205 | 141,464 |
  | MassBank (EXP029 snapshot; 118,402 MS2 rows) | 139,744 | 114,303 | 3,325 | 263 |
  | gnps_wide (the rest of GNPS's reference libraries) | 443,930 | 440,326 | 3,536 | 1,173 |

  Left out: 117 gnps_full rows whose library names NIST, 21,342 MassBank rows that are not MS2, 3,628 duplicates of a model input, 673 rows with fewer than three
  peaks, 56 without a precursor. Total: **415,523 molecules (273,833 + 141,690, +52 %), 2,623,393 spectra (2,430,327 + 193,066, +8 %)**. An external molecule has
  one spectrum (median), a competition molecule six. Adducts of the new spectra: [M+H]+ 104,244, [M+NH4]+ 41,405, [M+Na]+ 23,661, [M+H-H2O]+ 20,136.
- So "combine datasets" comes down to one library: MassBank and the rest of GNPS are already inside train.parquet (97 % and 99 % of their rows); the synthesis
  library is not (4 % of its rows).
- Rule of the cache: a molecule of train.parquet keeps exactly its own spectra; new molecules join as positives and as hard negatives. The kit samples by
  molecule, so 34 % of each batch is now an external molecule. Nothing of the test set is read. Licence: flagged non-commercial (gnps_full is labelled
  CC BY-NC-SA 4.0 by its owner; MassBank records partly NC), as N2 and V505 are.
- Runs (`kit_refit.py --cache ext1`: the same function, config and seeds as the k-runs; CPU preflight job 398582 ok): x16a – x16d = k16a – k16d's twins (CPU jobs
  398583 – 398586, 8 threads each), x52a – x52d = k52a – k52d's twins (one H100, job 398587, queued behind others at 13:02 UTC).
- All eight finished by 14:37 UTC on 11-23. x16a – x16d: 70 – 95 minutes each on CPU (257 – 352 s per epoch), loss at epoch 16 2.378 – 2.407 (k16a: 2.445).
  x52a – x52d: 49 minutes for the four on one H100 (12 s per epoch, 0.8 H100-h), loss at epoch 52 1.855 – 1.873 (k52a: 1.873). The losses of the two caches are
  not comparable (a third of each batch is now a molecule with one spectrum) and no validation score exists for a model trained on everything. Packaged with
  `pack.py` (SOURCE.json names the external spectra, their sources and the licence flag; no local path in any file), uploaded as the private datasets
  `menoobedrosian/exp031-scorer-x16a` … `-x52d`, each model and config downloaded again and hashed: equal.
- Candidates: **X16E4R** = K16E4R (.487 on 11-23) with x16a – x16d in k16a – k16d's place: one change, its control is already read. **XX4** = KK4 with all eight
  twins (its control is read on 11-24).
- Checks (11-23 15:00 UTC, jobs 398602 – 398605): X16E4R built (notebook sha 630fa4f9c218…); scorer replay ok: receipt ok, both neural passes on all 1,200 rows, the neural top candidate
  differs from N1b's for 16 of 48 molecules (K16E4R: 24), no final rank 1 differs; fast-path proof 4/4; push gate passes except the day's slot count. XX4 built (notebook sha
  93f1d488f3bc…); scorer replay ok: 27 of 48 (KK4: 15), no final rank 1 differs; fast-path proof 4/4; push gate passes except the day's slot count. X16E4R goes on 11-24, XX4 on 11-25
  (after KK4's reading).
- Reading rule: X16E4R at .493 or above: the data helps, XX4 follows and the same models go onto N2. At .482 – .492: par (two checkpoints of one public run read
  .011 apart in a scorer slot), XX4 is still read once. At .481 or below: the wider data hurts, the line is closed.

## Day 3 candidates (11-19), prepared on 11-18

| Name | One change on N1b | State |
|---|---|---|
| MW2 | the Mirror (our EXP016 spectrum model) in the pipeline's final joint re-rank for molecules without a real [M+H]+ spectrum, weight 2.0 (EXP024's B1 arm, EXP027's port) | built; the patched pipeline is byte-identical to the one EXP027 ran on the hidden set inside A0 (sha ff335283…); replay ok; fast-path proof 4/4 with the Mirror smoke; push gate passes except the day's slot count |
| MW4 | the same at weight 4.0 (never read before) | built (pipeline sha cca7f4c7…, differs from MW2 in the weight constant only); replay ok; fast-path proof 4/4 with the Mirror smoke; push gate passes except the day's slot count |
| MW8 | the same at weight 8.0 (the Mirror decides the order of these molecules almost alone) | built (commit 9d972cd); replay ok; fast-path proof 4/4 with the Mirror smoke |
| NEG3 | a listed structure whose own training spectra (same ion mode and precursor) all match the query below cosine .3 goes behind the rest of the list; runs before the library overlay; the notebook fails if the step does not run | built (commit 872cc6b); replay ok: 30 of 48 lists reordered, 2 rank-1 changes, 39 s; full-scale dry run on 400 real visible lists: 1,564 of 4,315 candidates with a reference demoted, 330 lists reordered, 0 rank-1 changes, 37 s (`scripts/neg_cell_dryrun.py`, job 392976); fast-path proof 4/4 |
| NEG5 | NEG3 with the threshold at cosine .5 | built; replay ok: 30 lists reordered, 4 rank-1 changes; dry run: 2,859 candidates demoted, 379 lists reordered, 2 rank-1 changes, 35 s; fast-path proof 4/4 |
| NEG7 | NEG3 with the threshold at cosine .7 (nearly every training structure that is not a match is demoted; the true structure's best cosine is below .7 in 4.4 % of the cross-laboratory cases) | built (commit e56926e); replay ok: 31 lists reordered, 7 rank-1 changes; dry run: 3,504 candidates demoted, 389 lists reordered, 2 rank-1 changes, 41 s; fast-path proof 4/4 |

| NEUO | neural scorer: the long-trained model alone gives the neural score (the source averages it 50/50 with the public 16-epoch model, whose own validation score is .48 against .66); no new training | built (commit cc765b2); scorer replay ok (`replay_sc.py`: both neural passes for real on CPU): the neural top candidate differs from N1b's for 19 of 48 molecules; fast-path proof 4/4; push gate passes except the day's slot count |

| SCB1 | neural scorer: our own model b1 (width 384, 6 layers, 13.0 M parameters, 200,000 steps on train.parquet only; diagnostic .795 against the public long-trained model's .660 on its own set) in the public long-trained model's place; the 50/50 average with the public 16-epoch model stays | built (commit 63bd746, notebook sha 81d83f4b…); private dataset `menoobedrosian/exp031-scorer-b1` (5 files at its root; the uploaded model and config downloaded again and hashed: equal); scorer replay ok: receipt ok, both passes on all 1,200 rows, the neural top candidate differs from N1b's for 25 of 48 molecules (NEUO: 19); fast-path proof 4/4; push gate passes except the day's slot count |

| SCB1E | neural scorer: our model b1e (b1 with the instrument emphasis; diagnostic .778 all / .849 enveda-180) in the public long-trained model's place; the 50/50 average stays | **for 11-20**; built (commit 63bd746, notebook sha 20492b5e…); private dataset `menoobedrosian/exp031-scorer-b1e`; scorer replay ok (job 394305): receipt ok, both passes on all 1,200 rows, the neural top candidate differs from N1b's for 20 of 48 molecules (SCB1: 25, NEUO: 19); fast-path proof 4/4 (job 394306); push gate passes except the day's slot count |

| SCL1E | neural scorer: our small model l1e (the public architecture, 120,000 steps, instrument emphasis; diagnostic .703 all / .791 enveda-180) in the public long-trained model's place; the 50/50 average stays | reserve; built (commit 931bf21, notebook sha 410a4f81…); private dataset `menoobedrosian/exp031-scorer-l1e`; scorer replay ok (job 394557): receipt ok, both passes on all 1,200 rows, the neural top candidate differs from N1b's for 17 of 48 molecules; fast-path proof 4/4 (job 394558); push gate passes except the day's slot count |

| SCL1C | neural scorer: our small model l1c (the public architecture, 120,000 steps, no emphasis; diagnostic .726 all / .780 enveda-180) in the public long-trained model's place; the 50/50 average stays | **for 11-20**; built (commit 059de6c, notebook sha 1be4b9bc…); private dataset `menoobedrosian/exp031-scorer-l1c`; scorer replay ok (job 394571): the neural top candidate differs from N1b's for 18 of 48; fast-path proof 4/4 (394572); push gate passes except the day's slot count |
| V80B | neural scorer twin: the public v80 run's best-validation checkpoint (epoch 52 of its 90 % run, .660) in the place of its refit model; nothing else changes; no new dataset | **for 11-20**; built (commit 059de6c, notebook sha 397d0d0b…); the checkpoint's hash is checked in cell 18 and pinned in the receipt; scorer replay ok (394564): receipt ok, 17 of 48 neural top candidates differ; fast-path proof 4/4 (394565); push gate passes except the day's slot count |
| V80L | the same with the run's last checkpoint (epoch 56 of the 90 % run, .658) | **for 11-20**; built (notebook sha 7198bbee…); scorer replay ok (394566): 17 of 48; fast-path proof 4/4 (394567); push gate passes except the day's slot count |

**List for 11-20 (set 11-19 05:40 UTC): V80B, V80L, SCB1E, SCL1C, MW4 from 00:00:30 UTC, two at a time.** The twins decide how to read every scorer change; SCB1E and SCL1C are two more of our models (one large, one of the public size) in the same place; MW4 is the Mirror at weight 4 (the one own idea with repeated small gains, never read on N1b). Reserves: SCL1E, MW8, MW2, `sc<run>o`. Quota: 14,574 + about 1,690 s (four fast commits and one with the Mirror smoke) of 21,600 s.

**List for 11-19 (changed 11-18 17:25 UTC): SCB1, NEUO, NEG3, NEG5, NEG7 from 00:00:30 UTC, in this order, two at a time** (one background task; the earlier four-name task and the MW4 fallback were stopped). MW4, MW8 and MW2 stay built as reserves. Earlier lists: NEG3, NEG5, NEG7, NEUO + a held slot; before that NEG3, NEG5, NEG7, MW4, MW8.

Notes on the Mirror variants: they are the one exception to "cells after the guard only" (`variants.mirror_port`, gate check "Mirror variant"). The private dataset
`menoobedrosian/exp020-mirror-v2` (41 files on Kaggle, 59 MB) is mounted and verified by one cell before the guard; the commit runs EXP027's Mirror smoke on the GPU,
so a commit costs about 610 s of quota instead of 270 s. The 48-molecule replay and the proof do not run the Mirror stage itself (the pipeline is stubbed / stopped
early); at weight 2 that stage is covered by EXP027's hidden run. With the Mirror mount present the replay's output is byte-identical to N1b's own replay, so the extra mount changes no other cell. The stage fails closed (it raises when it scores no molecule). Local roots with the Mirror mount:
`CASMI_Experiment_031/inputs/mir_mini`, `inputs/mir_visible`, `proof_inputs/mir`.

## Scorer line (started 11-18: the user asked for a model of our own, "Yes, train it")

**What it is.** The chain's second neural scorer ("v80") is Saner Turhaner's public kit `sanpier/casmi-spectrum-model-v1` (stated Apache-2.0 on popwenman's notebook
`casmi26-scorer-train-v80`; about 390 lines): a 3-layer transformer of width 192 over at most 96 peaks, a fingerprint tower, a contrastive loss with same-formula /
nearest-mass negatives. The public v80 run trained it for 28,000 steps at a constant rate on a Kaggle T4, about 17 s per 500 steps, so about 30 minutes in all;
its own validation score went .484 (16 epochs) to .660 (56 epochs). It reads train.parquet as one table and makes no use of `ingest_lib`.

**Where it enters the chain** (read in the notebook on 11-18): cell 18 scores every listed candidate with the public 16-epoch model and with v80 and takes
`0.5*z + 0.5*z`; the final layer (cell 25) adds `0.75 / (3 + neural rank)` beside `1 / (3 + base rank)`. `_swap_to_ours` builds the private model from the PUBLIC
`config.json`, so a model of another size needs the EXP031 edit (`variants.scorer_model_edits`: the bundle is chosen by folder name, both hashes are checked, the
bundle's own config is used). The fast-path commit skips cells 18 / 19; the EXP030 replay stubs the two neural passes, so scorer variants use `scripts/replay_sc.py`
(both passes and the notebook's own averaging block for real, on CPU; the consensus stays stubbed, so the replay proves the code path and measures the change of the
neural order, not the effect on the final lists). Reference: `runs/replay48sc_n1b` (N1b itself; differs from the source average for 0 of 48, as it must).

**Our training** (`experiments/exp031/scorer/`): `kit/` = the kit's model.py / features.py / train.py / inference.py unchanged; `prep.py` = the kit's prepare with
`normalized_smiles`, a process pool and `ingest_lib` per row (cache job 393092, 26 min: 2,430,327 spectra, 273,833 molecules, 10,242 duplicates, 99,039 short
spectra = the public v80 audit exactly; enveda-180 = 1,153,785 spectra of 182,941 molecules, 66.8 % of the training molecules); `train_x.py` = same model and loss,
warm-up + cosine decay, a fixed number of steps, 1 % validation identities and no refit, resumable (`state.pt`), optional instrument emphasis, a second diagnostic
on enveda-180 query spectra; `pack.py` = the Kaggle dataset folder and the local input roots. CPU preflights passed (393131, 393132, 393155, 393156: two pieces,
resume, evaluation, the bundle check, pool equality with the kit).

| Run | What | Where | State |
|---|---|---|---|
| l1c | the public architecture, 120,000 steps with warm-up and cosine decay (4.3 times the public step count) | 8 CPU threads, 4-hour pieces (job 393165 first) | **DONE 05:22 UTC 11-19** (CPU): final model = step 116,000, diagnostic .726 all (top-1 .606) / .780 enveda-180; sha 633f5b67…; packaged, candidate SCL1C for 11-20 |
| l1e | l1c with instrument emphasis: 90 % of each batch from molecules measured on the test's instrument (natural share 67 %), their spectrum from that instrument 90 % of the time; checkpoint chosen on the instrument diagnostic | 8 CPU threads (job 393164 first) | **DONE 04:46 UTC 11-19** (five 4-hour pieces, 8 CPU threads, no GPU): final model = step 112,000, diagnostic .703 all / .791 enveda-180 (top-1 .685); sha 218230ed…; packaged, candidate SCL1E |
| b1 | width 384, 6 layers, 8 heads (13.0 M parameters against 2.96 M), 200,000 steps, batch 128, 32 hard negatives | one H100, 1-hour pieces on gpu01 (393509, 393967, 394204; 393166 and 393859 failed, see below) | **DONE 17:11 UTC 11-18**: 1.85 H100-hours; final model = step 184,000, diagnostic .795 all / .846 enveda-180; sha bf4eda02…; packaged, read as SCB1 on 11-19 |
| b1e | b1 with the instrument emphasis | the same H100 chain, after b1: gpu04 (394210), gpu01 (394226), gpu03 (394291; 394290 failed at the CUDA check on gpu01 and resubmitted itself) | **DONE 20:19 UTC 11-18**: 2.2 H100-hours (131 minutes in three pieces: 53 + 53 + 25; 3.1 hours on the clock, the second piece waited 53 minutes for a GPU); final model = step 176,000, diagnostic .778 all / .849 enveda-180; sha 5835321f…; packaged, candidate SCB1E for 11-20 |

CPU speed (preflight, 8 threads): 1.6 steps/s for the small model, 0.4 for the large one, so the small model takes about a day on CPU and the large one needs the H100.
Measured in the real runs: 1.9 steps/s for both small runs (the first 500 steps of l1c read 1.3), so 120,000 steps take about 17.5 hours: both are due about 05:00 UTC 11-19.
H100 queue on 11-18: about 50 of 56 busy, 183 jobs waiting on priority. One GPU at a time (what the user agreed to). All four runs are done; nothing of the scorer line is running (the H100 is free).

**First diagnostics (11-18 14:40 UTC, step 24,000 of 120,000, learning rate still 1.83e-4).** MRR@25 of the gold molecule among 256 candidates (the kit's diagnostic) on
our 2,738 validation molecules, and on the 1,831 of them that have enveda-180 spectra, using those spectra only:

| Run | step 4,000 | 8,000 | 12,000 | 16,000 | 20,000 | 24,000 all (top-1) | 24,000 enveda-180 (top-1) |
|---|---|---|---|---|---|---|---|
| l1c | .379 | .481 | .535 | .572 | .605 | .635 (.502) | .689 (.559) |
| l1e | .369 | .459 | .520 | .548 | .577 | .610 (.484) | .708 (.582) |

The emphasis does what it is built for (+.019 on the instrument's spectra, -.025 on all spectra at the same step). Both curves still rise. The public v80 run reported .660
at 26,000 steps on its own validation set (1,000 molecules of a 10 % holdout), which is another set of molecules, so the numbers are not comparable one to one.
None of this is a hidden score.

**GPU incident 11-18 14:31 UTC.** Job 393166 (b1) started on gpu02 a day before the scheduler's estimate and failed after 7 s: `nvidia-smi` listed the H100, torch reported
"CUDA driver initialization failed", and the trainer refused to run without a GPU (`require_gpu`), so nothing was trained on the wrong device. The cause is the node, not our
code: between 14:06 and 14:35 UTC about 40 single-GPU jobs of two other users failed on gpu02 within 2 to 15 s, while jobs on its GPUs 0-3 and 5 keep running (so one or more
of GPUs 4, 6, 7 is dead, and every job that lands there dies and frees it again). `gpu_train.slurm` now checks CUDA before the trainer; on failure it adds the node to an
excluded list and submits the same piece again (at most 3 times) without using up a piece. b1 was resubmitted as job 393509 with `--exclude=gpu02` (commit 310359c). The
fault was not reported to anyone (messages to others need the user's go-ahead).

**b1's first hour (11-18 14:44-15:37 UTC, gpu01).** The resubmitted job got an H100 six minutes after submission (the scheduler had said 16:40 UTC on 11-19) and ran
84,265 steps in 53 minutes: 32 steps/s (median; 28 to 35), so the whole 200,000-step run is about 1.8 H100-hours, not the 3 to 4 estimated. Diagnostic MRR@25 (top-1),
same validation molecules as the small runs:

| step | 8,000 | 16,000 | 24,000 | 32,000 | 48,000 | 64,000 | 84,000 |
|---|---|---|---|---|---|---|---|
| b1, all spectra | .566 | .664 | .720 | .736 | .757 | .770 | .776 (.671) |
| b1, enveda-180 spectra | .616 | .715 | .765 | .791 | .807 | .826 | .832 (.738) |

At step 24,000 the small models read .635 (l1c) and .610 (l1e) on all spectra, at step 32,000 .659 and .633 (l1e .733 on enveda-180): the larger model is far ahead at
equal steps, and the learning rate is still at about 60 % of its peak. Not a hidden score. Slurm's "MaxRSS" for the piece reads 32.0 GB = the job's limit; the process
itself holds about 6 GB, the rest is the page cache of 168 checkpoint writes (156 MB each), which the kernel drops on demand: no memory growth in the trainer.

**Resume bug on the GPU (11-18 15:38 UTC).** The second piece (393859) failed after 64 s at `torch.set_rng_state`: the state file was loaded with `map_location=device`,
which also moved the saved generator states to the GPU, and torch takes them only from the CPU. The CPU preflights could not see this (there the device is the CPU).
Fixed in `train_x.py` (commit f995aaa: both generator states go back to the CPU); the saved state of step 84,265 loads with the fix (checked on CPU). Resubmitted as
393967 with 11 pieces left; nothing was lost but the 12 minutes until the watcher reported.

**b1 finished (11-18 17:11 UTC).** Three pieces on gpu01, 200,000 steps in 1.85 H100-hours.

| step | 100,000 | 120,000 | 140,000 | 160,000 | 180,000 | 184,000 (kept) | 200,000 |
|---|---|---|---|---|---|---|---|
| b1, all spectra, MRR@25 (top-1) | .785 | .786 | .789 | .788 | .791 | .795 (.694) | .794 (.692) |
| b1, enveda-180 spectra | .837 | .839 | .843 | .842 | .844 | .846 (.757) | .846 (.756) |

The curve is flat from about step 100,000 (+.010 in the second half), so more steps of the same model buy little; the gain over the small model comes from the size.
For scale: the public long-trained model the chain uses reported .660 on its own validation set (another set of molecules), and when it replaced a .48 model the public
board moved about +.003. A diagnostic of .795 is therefore no promise of a hidden gain; SCB1 reads it on 11-19.

**Packaging catch (11-18 17:17 UTC).** `pack.py` uploaded the model inside one folder (`exp031_scorer_b1/`); Kaggle's file listing showed the five files at the dataset's
root (a one-folder upload is stored flat), while v80's dataset keeps its folder because it has files beside it. The first SCB1 build selected the bundle by that folder
name, so the hidden run would have raised and lost the slot (the fast-path commit skips the cell, so nothing would have shown before). Changed before any push: the edit
now finds the model by its sha256 under `/kaggle/input`, wherever it is mounted, and checks the config's hash beside it; `pack.py` writes flat packages; b1's local roots
were rebuilt flat so that the replay and the proof read the layout Kaggle serves. Replay and proof were run again on the rebuilt notebook (jobs 394213, 394214).
The larger model costs nothing on the hidden run: the scoring module encodes a handful of spectra per molecule, the candidate fingerprints dominate (replay 274 s against
NEUO's 260 s for the whole 48-molecule replay).

**b1e finished (11-18 20:19 UTC).** The large model with the instrument emphasis (90 % of each batch from molecules measured on the test's instrument; checkpoint chosen
on the enveda-180 diagnostic).

| step | 8,000 | 16,000 | 24,000 | 32,000 | 48,000 | 64,000 | 100,000 | 140,000 | 176,000 (kept) | 200,000 |
|---|---|---|---|---|---|---|---|---|---|---|
| b1e, all spectra, MRR@25 | .568 | .641 | .694 | .718 | .739 | .754 | .766 | .778 | .778 | .777 |
| b1e, enveda-180 spectra (top-1) | .680 | .741 | .792 | .811 | .823 | .836 | .841 | .846 | .849 (.759) | .846 (.755) |

Against b1 at the end: +.003 on the instrument's spectra (.849 against .846, inside the noise of 1,831 molecules), -.017 on all spectra (.778 against .795). The emphasis
makes the model learn the instrument's spectra sooner (.792 against .765 at step 24,000) and ends at the same place; the large model had already learnt them without
it. So b1e is a second model of the same quality with other weights, not a better one. Packaged as private dataset `menoobedrosian/exp031-scorer-b1e` (5 files at the
root; model and config downloaded again and hashed: equal). Not a hidden score.

**Second dead-GPU node (11-18 19:54 UTC).** b1e's third piece (394290) landed on gpu01, where b1 had trained all afternoon, and failed the CUDA check after 3 s
(GPU at bus 5D:00.0 listed by `nvidia-smi`, driver initialisation fails). The job excluded gpu01 and resubmitted itself as 394291, which started on gpu03 24 seconds
later and finished the run: the check added after the gpu02 incident did its job, no hand needed. Other users' single-GPU jobs fail on gpu01 in the same way since
about 19:53 UTC (`sacct -a -N gpu01`). Not reported to anyone (messages to others need the user's go-ahead).

**l1e finished (11-19 04:46 UTC).** The public architecture (2.96 M parameters) with the instrument emphasis, 120,000 steps on CPU.

| step | 24,000 | 40,000 | 56,000 | 72,000 | 88,000 | 104,000 | 112,000 (kept) | 120,000 |
|---|---|---|---|---|---|---|---|---|
| l1e, all spectra, MRR@25 | .610 | .660 | .677 | .687 | .697 | .700 | .703 | .702 |
| l1e, enveda-180 spectra (top-1) | .708 | .760 | .776 | .784 | .789 | .788 | .791 (.685) | .789 (.682) |

Flat from about step 88,000. The model of the public size ends .055 to .09 below the large one on the same molecules (.791 against .846 / .849 on the instrument's
spectra, .703 against .795 on all), so on our diagnostic the size is worth more than the schedule or the emphasis. Packaged as private dataset
`menoobedrosian/exp031-scorer-l1e` (flat; model and config downloaded again and hashed: equal). Not a hidden score.

**l1c finished (11-19 05:22 UTC).** The public architecture with our schedule, no emphasis: .635 / .676 / .699 / .711 / .722 / .726 on all spectra at steps 24,000 /
40,000 / 56,000 / 72,000 / 88,000 / 116,000 (kept), .780 on enveda-180 spectra. Against l1e: +.023 on all spectra, -.011 on the instrument's. Private dataset
`menoobedrosian/exp031-scorer-l1c` (flat, bytes verified).

**First hidden reading (11-19): SCB1 .470 (-.022), NEUO .471 (-.021).** Our model in the long-trained model's place loses as much as dropping the weak public model
from the average. What was checked the same morning:

1. *The model works inside the notebook.* On the 48 replay molecules (bench molecules with known answers; the pipeline's real 25 finalists; the answer is among them
   for 27, so the ceiling is .563) the notebook's own scoring gives, as MRR of the answer among the 25: public 16-epoch model .191, long-trained v80 .247, b1 .289,
   b1e .302, l1e .276; N1b's average .231, SCB1's average .243; the pipeline's own order .411. So b1 is not broken or mis-packaged. All five models have trained on
   these molecules, so this is no quality estimate.
2. *The diagnostic is far easier than the task in the chain.* Even on molecules it has trained on, b1 puts the answer first among the real finalists in 10 of 27
   cases, while its diagnostic reads top-1 .694 on molecules it has never seen. The diagnostic's 256 candidates are same-formula / nearest-mass structures among the
   273,833 training molecules; the chain's finalists are the closest PubChem isomers the pipeline could find. A diagnostic of .795 against .660 therefore says little
   about what the scorer does in the chain, where it is a weak voter beside the pipeline's order.
3. *The public chain's own record of the neural layer* (`consensus.py` presets): no neural term .465, neural rank fusion .466, the leader-safe consensus .468. The
   whole layer was worth +.003 when it was added, yet exchanging the scorer now costs .021: the later layers (cell 25: `0.75 / (3 + neural rank)` and the constants
   beside it) were set on the public score with exactly this neural order in place.
4. *Equivalent models do not give the same order.* In the replay a twin of v80 (below) changes the neural top candidate for 17 of 48 molecules (b1 25, b1e 20,
   l1c 18, l1e 17, NEUO 19).

Two explanations remain, and the public score of one more of our models cannot tell them apart: (A) the base holds about .02 that belongs to this exact neural
order on these 130 public molecules, so any other scorer, better or not, reads about .47; (B) the public pair is really the better scorer for the hidden molecules.
**The twins decide it (11-20):** V80B and V80L put the public v80 run's own checkpoints of its 90 % run (epoch 52, diagnostic .660, and epoch 56, .658; files in the
mounted v80 dataset, hashes verified on Kaggle) in the place of its refit model (52 epochs on all identities). Same recipe, same size, same average, no training of
ours. Twins near .47 = (A): scorer quality cannot be read against .492, .492 itself overstates the chain by about .02, and the private score of every fork of the
public chain (ours included) is likely lower than its public one. Twins near .49 = (B): the scorer line ends unless a model is trained on the chain's real task
(PubChem-isomer finalists as negatives).

**Reading rule** = the experiment's: every trained model gets one hidden reading in place of v80 (`0.5*z(public) + 0.5*z(new)`); >= .500 stack, .493-.499 keep,
<= .492 drop. NEUO (the private model alone) reads on 11-19 whether the weak public half of the average costs anything.

## Queue (not built)

- Library lookup across adducts (ammonium and water-loss queries against protonated references). The visible test set has 9 of 400 molecules without a core adduct,
  so the ceiling is small.
- **Mirror weight on the current chain, first in the queue** (EXP024 read +.001 / +.003 / +.008 at weights .5 / 1 / 2 on B0; EXP027 read +.001 at weight 2 on A0). The only own idea in 96 submissions that beat its own base more than once. N1b carries A0's frozen pipeline unchanged (same FROZEN_SHA256 28133fd2…), so EXP027's port (`experiments/exp027/scripts/build_mw2.py`) applies to the pipeline part; the driver cells need N1b's anchors. Read weights 2 and 4.
- Overlay: 3 matched peaks instead of 4; no protection of pipeline library matches.
- Stacks of whatever reads above .492.
