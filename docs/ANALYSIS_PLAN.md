# Analysis plan: what does the AMA hearing score miss about frustration?

Draft 0.5, 2 January 2027, with one main question, two supporting questions, and awaiting approval.

## Why it matters

The American Medical Association (AMA) formula gives a hearing impairment of zero to anyone whose ears both average 25 dB or better. In the 2011-12 National Health and Nutrition Examination Survey (NHANES), 87% of adults aged 20 to 69 belonged to this group. So did 75% of the adults who were ever frustrated in conversation because of their hearing. If frustration already rises with hearing loss inside this group, the formula misses part of what people report.

US federal workers' compensation uses this formula for hearing loss in both ears. The [claims manual](https://www.dol.gov/agencies/owcp/FECA/regs/compliance/DFECfolio/FECA-PT3) averages each ear at 0.5, 1, 2 and 3 kHz, subtracts 25 dB and multiplies by 1.5 to get a percentage. It then multiplies the better ear's percentage by five, adds the worse ear's, and divides by six. When an award for one ear alone would be larger, [that award is paid](https://www.dol.gov/sites/dolgov/files/ecab/decisions/2019/Dec/18-0752.pdf).

Other systems have moved the limit for normal hearing. An expert group [proposed lowering it from 25 to 20 dB](https://doi.org/10.2471/BLT.19.230367) for the World Health Organization (WHO) grades, and noted that people between 15 and 20 dB may have problems.

The formula was written to rate impairment, and this project compares it with frustration, which is closer to handicap. A [1981 report](https://www.asha.org/policy/RP1981-00022/) from the American Speech-Language-Hearing Association separates the two. A mismatch here would show that the score describes frustration poorly. It would leave open whether the score serves its stated purpose.

## Research questions

The project asks what a widely used hearing score leaves out when it is compared with frustration in conversation. Three questions take that apart, and each one has its own method and its own limit on what may be claimed.

| Question | Method | What an answer can show |
|---|---|---|
| 1. Do adults with worse hearing report more frustration even when the score is zero for both ears? | Survey-weighted ordinal regression with a conclusion fixed in advance | Whether the score misses frustration below its 25 dB starting level |
| 2. How much better can frustration be predicted from both ears' hearing levels than from the score, and for which people? | A model trained on 2011-12 and scored once on 2015-16 | How much useful information the score discards, for the models compared |
| 3. Can surveys like these tell one scoring formula from another, including the 5:1 ear weight? | Simulations with a known answer, and a test of the ear weight | When good prediction does and does not reveal the right formula |

The first question carries the main conclusion, and the second is tested only if the first one passes. This order limits false claims about prediction, which appeared in at most 1% of simulated runs when the score was right or hearing had no effect. The third describes the limits of the data, and its ear-weight conclusion supports the other two.

The questions changed twice on 2 January 2027, after the pilot and before any confirmation answer was opened. The start of frustration replaced the ear weight as the main question, because simulations showed that the ear-weight test detects a heavier worse ear in only 4% to 55% of runs. The prediction question was then added after a first trial on the pilot, whose results are shown below. Only the confirmation surveys can therefore test questions 1 and 2.

## What earlier studies found

General hearing difficulty below 25 dB is already established, and so are most parts of this design. [EARLIER_STUDIES.md](EARLIER_STUDIES.md) lists the studies with their samples and findings; this section states what they leave open.

| Topic | Closest earlier work | What this project adds |
|---|---|---|
| Difficulty below 25 dB | [de Gruy 2023](https://doi.org/10.1055/a-2095-7002) found a best cutoff of 15 dB in two of the same surveys | A test of frustration among adults the score sets at zero, with tinnitus and high-tone hearing held constant |
| Lower start with the 5:1 weight | [Macrae 2013](https://doi.org/10.3109/14992027.2013.821208) found better agreement at 15 dB, and [Dobie 2011](https://doi.org/10.1097/aud.0b013e31822228be) supported 25 dB | The same comparison in a national sample, on people left out of the fit |
| Changing the start and the weight together | [Kryter 1998](https://pubmed.ncbi.nlm.nih.gov/9564677/) proposed 15 dB and one quarter for the worse ear | A check of whether survey data could recover such a pair if it were true |
| Predicting difficulty from both ears | [Corthals 1997](https://doi.org/10.3109/01050399709048009) fitted separate weights for each ear and tone | Ordered predictions scored on a later survey, split by whether the score is zero |

Studies disagree about the worse ear, which is a reason to report a range. [Phaneuf 1985](https://doi.org/10.1002/ajim.4700070410) found that judged disability followed the worse ear more closely, while Corthals 1997 concluded that existing weights overstate it. The project is a replication and extension in a new setting, and it makes no claim to be first.

## Pilot results

The pilot explored the 2011-12 survey, ages 20 to 69, and shaped every choice in this plan. Among the 3,337 adults with a score of zero who answered the question, frustration was more common at higher hearing levels.

| Worse-ear level | People | Ever frustrated | Frustrated at least half the time |
|---|---|---|---|
| 10 dB or better | 1,808 | 22% | 6% |
| Above 10, up to 15 dB | 744 | 25% | 8% |
| Above 15, up to 20 dB | 507 | 35% | 14% |
| Above 20, up to 25 dB | 278 | 38% | 13% |

The main test turns this pattern into one number, the change in the odds of more frequent frustration for each 10 dB of two-ear hearing loss.

| Pilot estimate | Odds ratio per 10 dB (95% interval) |
|---|---|
| Main test, adjusted for age and sex | 1.63 (1.35 to 1.97) |
| Also without hearing-device users | 1.63 (1.35 to 1.97) |
| Also adjusted for tinnitus and hearing at 4 to 8 kHz | 1.27 (0.99 to 1.62) |

Under the decision table below, the pilot shows that the formula misses frustration and leaves the cause open. The adjusted estimate has a test statistic of 2.04, where 2.11 is needed. The odds ratio also grows along the scale, from 1.58 for ever being frustrated to 5.06 for always being frustrated, so the single number hides a stronger link with frequent frustration. Only 32 people in this group answered "always", which makes the last figure uncertain.

Adults with a score of zero also make up most of the frustration in the pilot. Of the 3,337, 790 report some frustration and 269 report it at least half the time. Starting the formula at 15 dB would give 785 of them a score above zero, including 238 of the 790.

The ear-weight pilot gives a weaker result, where a value of 2.11 is needed to pass.

| Pilot test statistic for the ear weight | Score test | Flexible test |
|---|---|---|
| All respondents (3,835) | 2.20 | 1.12 |
| Without hearing-device users | 2.27 | 0.63 |
| Adjusted for tinnitus | 1.82 | 0.65 |
| Adjusted for tinnitus and ear infections | 1.34 | 0.61 |
| Without possible cross-hearing | 4.25 | 1.30 |

The pilot allows worse-ear shares from 0.18 to 0.99 in the score test and from 0.08 to 0.99 in the flexible test. With tinnitus held constant, both ranges include the formula's own 0.17. Leaving out a single person moves the first value in the table between 1.79 and 2.64.

## Hypotheses

1. Among adults aged 20 to 69 with an AMA score of zero, more frequent frustration goes with worse hearing at the formula's own tones.
2. In the 2015-16 survey, a model that keeps both ears' hearing levels predicts frustration better than the AMA score does.
3. The worse ear deserves more than one sixth of the weight, whatever the starting level and shape of the effect.

The main conclusion rests on the 2015-16 survey alone. For the first hypothesis, the 2017-2020 survey covers ages 70 and over and gets its own conclusion from the same table. The two are kept apart because age, survey period, equipment and question order all differ between them, so a combined number would describe neither group.

## Data

All three surveys come from [NHANES](https://wwwn.cdc.gov/nchs/nhanes/), which measures hearing in each ear and asks about everyday difficulty.

| Survey | Ages | Tested | Both ears complete | Role |
|---|---|---|---|---|
| 2011-12 | 20 to 69 | 4,500 | 3,837 | Exploration, already seen |
| 2015-16 | 20 to 69 | 4,582 | 4,286 | Confirmation |
| 2017-March 2020 | 70 and over | 1,493 | 1,287 | Confirmation |

The confirmation data are independent of the pilot only in part, because Choi and colleagues already published on the 2015-16 frustration answers. The direction of that result was therefore partly predictable. The 2017-2020 survey covers adults aged 70 and over, an age group new to this project.

Some confirmation data were seen during planning: hearing levels, hearing-device answers, general hearing ratings by ear difference, and whether the frustration answer was missing. Some planning scripts loaded whole questionnaire files, so the frustration, noise and whisper answers were in memory while their values stayed unexamined. One temporary file joined them to hearing levels; only the general ratings were tabulated from it, and it has been deleted. The data are public, so this statement rests on the project's own record.

Adults with a score of zero number 3,657 in the 2015-16 survey and 392 in the 2017-2020 survey. The older survey is therefore much weaker for the main question.

## Measurement rules

The rules below were fixed after the pilot and before the confirmation answers are opened.

| Issue | Rule |
|---|---|
| Hearing level | Average of 0.5, 1, 2 and 3 kHz in each ear, using the retest value where one exists |
| No response to the loudest tone | 125 dB in 2011-12 and 2015-16, 115 dB in 2017-2020, which is 5 dB above the highest recorded level |
| Incomplete hearing test | Left out of the main analysis; included and excluded adults are compared, and the test is repeated with weights that adjust for exclusion |
| Possible cross-hearing | Test repeated without people whose ears differ by 50 dB or more at any used frequency, or who lack a required retest (112 in 2015-16 and 82 in 2017-2020) |
| Hearing-device user | 2015-16: ever worn a hearing aid or cochlear implant. 2017-2020: now uses a hearing aid, amplifier or implant |
| "Don't know" or refused | Left out of the analysis of that question, with the count reported |
| Age 80 and over | Recorded as 80 by the survey, so this group gets its own term |
| Subgroups | The full survey file is kept and the subgroup flagged, which keeps the variance correct |

The frustration question has identical wording in all three surveys and sits in different places. In 2015-16 it closely follows an instruction to answer for the better ear and without a hearing aid, given to everyone who rated their hearing below excellent. In 2017-2020 it follows the questions about hearing devices. The earlier instruction could lower the worse-ear share, which is one reason the surveys are compared before they are combined.

## The first question: frustration at a score of zero

The main test uses only adults whose ears both average 25 dB or better. The formula treats them as identical, so any link between their hearing level and frustration is something it misses. Hearing above 25 dB is left out, which means the test needs no assumption about what happens there.

| Part | Choice |
|---|---|
| Outcome | Frustration in conversation on its five-level scale, from never to always |
| People | Adults in the analysis group whose AMA score is exactly zero |
| Model | Survey-weighted proportional-odds logistic regression, fitted to each survey separately |
| Tested term | Average of the two ears' hearing levels, per 10 dB |
| Adjustment | Sex and age, with age squared for ages 20 to 69 and a term for age 80 and over in the older survey |
| Adjusted version | Also tinnitus, and a curve of 4 to 8 kHz hearing in each ear |
| Threshold | One-sided 2.5%, with 15 degrees of freedom in 2015-16 and 25 in 2017-2020 |
| Variance | Linearized for the survey design, and checked against a stratified jackknife and the R `survey` package |

The conclusion is fixed in advance for every outcome. Each survey takes the first row that applies.

| Result | Conclusion |
|---|---|
| The main model fails to fit | Reported as a failed fit, and no replacement model is chosen |
| The main test passes, and so does the adjusted version | Frustration begins to rise below 25 dB, beyond what tinnitus and high-tone hearing explain |
| The main test passes alone | The formula misses frustration among adults it scores as zero, and the cause stays open |
| The main test points the other way | Frustration falls as hearing worsens, reported as an unexpected result |
| The upper limit of the odds ratio is below 1.25 per 10 dB | Any effect below 25 dB is small or absent |
| Any other result | Inconclusive, reported with the interval |

The limit of 1.25 is a judgment made for this project, with no published standard behind it. In a group where 25% are ever frustrated, that odds ratio would raise the share to 29% for a 10 dB difference in hearing.

Simulations with invented answers show how often each conclusion is reached. They use the real hearing levels and survey design, with 1,000 runs per row. All columns but the last describe the 2015-16 survey.

| What raises frustration | Typical adjusted odds ratio | Begins below 25 dB | Cause open | Small or absent | Inconclusive | Ages 70 and over: begins below 25 dB |
|---|---|---|---|---|---|---|
| Tinnitus only, with hearing loss counting from 25 dB | 1.00 | 2% | 9% | 26% | 63% | 2% |
| Tinnitus only, with hearing loss counting from 35 dB | 1.00 | 2% | 11% | 21% | 65% | 2% |
| Tinnitus and 4 to 8 kHz hearing only | 1.00 | 3% | 75% | 0% | 22% | 4% |
| Hearing loss from 15 dB, and tinnitus | 1.13 | 17% | 29% | 3% | 51% | 13% |
| Hearing loss from 10 dB, and tinnitus | 1.57 | 90% | 10% | 0% | 0% | 53% |
| Hearing loss from 10 dB, 4 to 8 kHz hearing, and tinnitus | 1.42 | 74% | 26% | 0% | 0% | 38% |
| The same, with an effect that grows along the scale | 1.43 | 71% | 29% | 0% | 0% | 35% |
| The same at 70% strength, as in the pilot | 1.27 | 46% | 50% | 0% | 5% | 20% |
| The same at 50% strength | 1.18 | 26% | 56% | 0% | 18% | 11% |

The false alarm rate stays low in every setting where hearing at the formula's tones has no effect below 25 dB. The test then names that hearing as a cause in 2% to 3% of runs in 2015-16. At ages 70 and over, the rate is 2% to 4%. The main test alone would pass far more often there, because tinnitus and high-tone loss also raise frustration, and this is why the adjusted version decides the cause.

The chance of naming a cause is close to even. With an effect the size of the pilot's, the main test passes in 95% of runs and the adjusted version in 46%. If the true effect is half the pilot's, which is possible because the pilot suggested the question, these rates fall to 81% and 26%. The study is thus likely to show that the formula misses frustration if it does, and it may leave the cause open. When there is no effect, most runs end as inconclusive, because one survey is too small to rule out a modest effect. Older adults were given the effect seen at ages 20 to 69, so their figures are less certain.

## The second question: prediction

The second test asks whether keeping both ears' hearing levels predicts frustration better than the single score does. Every model is trained on the 2011-12 pilot, stored, and then scored once on the 2015-16 survey. The later survey takes no part in the training, so its result is a fair test of models that the pilot helped to choose.

| Part | Choice |
|---|---|
| People | Adults aged 20 to 69 with both ears tested and a frustration answer, the same people for every model |
| Reference | The AMA score, with bends at 2.5, 10 and 30 points so that its own curve can fit |
| Challenger | The average of the two ears in dB, with bends at 10, 20, 30 and 45 dB, and the difference between the ears: six terms in all |
| Included in both | Sex, age and age squared |
| Prediction | The chance of each of the five answers, from a survey-weighted proportional-odds model |
| Error measure | Ranked probability score, the average squared gap between predicted and actual answers over the four cutoffs of the scale; lower is better |
| Gain | The reference's error minus the challenger's for the same person, averaged with survey weights |
| Threshold | One-sided 2.5% with 15 degrees of freedom, with the standard error taken from sampling units |

The challenger was chosen by simulation from three versions. It found a real gain most often in the three settings with a gradual rise, and a four-term version did slightly better in the two settings that start at 15 dB. In the pilot it ranked below both others, so the choice works against a flattering result.

| Result in 2015-16 | Conclusion |
|---|---|
| A model fails to fit, or a prediction is invalid | Reported as a failure, and no replacement is chosen |
| Question 1 passes and the gain is above zero | Keeping both ears' levels predicts frustration better than the score does |
| The gain is above zero and question 1 fails | The gain is shown as a description, without a claim |
| The gain is below zero | The score predicts better than the more detailed model |
| Any other result | Inconclusive, reported with the range of gains the data allow |

Each gain is then split into the part from people with a score of zero and the part from everyone else. The two parts add up to the total exactly, and the code checks this. Every ear weight gives the people in the first group a score of zero, so a gain among them must come from something else.

The size of a gain is reported as the share of hearing's predictive value that the score keeps. This compares the score's improvement over sex and age alone with the challenger's, and it is shown only when the challenger's improvement is clearly above zero. In the first pilot trial the score kept 90% of it.

| Model in the pilot trial | Gain over the AMA score (x 100,000) | Range over 20 ways to form the groups |
|---|---|---|
| Sex and age, without hearing | -418 | -446 to -389 |
| 25 dB start, equal ears | -17 | -52 to 7 |
| 15 dB start, 5:1 | 20 | -14 to 37 |
| Average of both ears and their gap, six terms (the challenger) | 45 | 13 to 68 |
| The same with four terms | 63 | 27 to 88 |
| 15 dB start, equal ears | 76 | 37 to 103 |
| Each ear separately, ten terms | 84 | 61 to 107 |

These pilot figures come from five-fold cross-validation that keeps each sampling unit in one fold, and the score's own error is 0.083. They are exploratory, because they were seen before this plan was final. The gains are about 1% of the error or less, and the challenger's first estimate, 0.00056 with a standard error of 0.00036, is compatible with no gain.

Simulations with 1,000 runs per row show how often the 2015-16 test would report a gain.

| What raises frustration | Challenger beats the score | Question 1 passes too | Formula starting at 15 dB beats the score |
|---|---|---|---|
| Tinnitus only, with no effect of hearing | 3% | 1% | 6% |
| Score as written: 25 dB, 5:1 | 0% | 0% | 0% |
| Start at 15 dB, 5:1 | 19% | 13% | 20% |
| Start at 25 dB, equal ears | 2% | 0% | 0% |
| Start at 15 dB, equal ears | 21% | 14% | 4% |
| Gradual rise from 10 dB, 5:1, with high tones | 71% | 71% | 27% |
| The same at 70% strength, as in the pilot | 43% | 43% | 20% |
| Gradual rise from 10 dB, equal ears, with high tones | 65% | 65% | 18% |

The test almost never reports a gain that is absent, and it often misses a gain that is there. With an effect the size of the pilot's, the challenger wins in 43% of runs, so an inconclusive result is slightly more likely than a claim. If frustration truly started at 15 dB, the rate would be 19%. The range of possible gains is therefore the expected product of this question.

The 2017-2020 survey is scored with the same stored models as a description only. Its adults are all older than those the models learned from, and in simulations the challenger appeared to win in 19% of runs where hearing had no effect at all.

## The third question: telling formulas apart

A formula can predict well and still be the wrong one, so this question measures both things at once. Invented answers are drawn from a known formula, every candidate is fitted, and the run records which one predicts best. Two results are reported for each setting: how often the right formula is picked, and the regret, which is the error added by picking another. The first is shown here, and the regret is added when the tested code is built.

| True formula | Picks 25 dB, 5:1 | Picks 15 dB, 5:1 | Picks 25 dB, equal ears | Picks 15 dB, equal ears |
|---|---|---|---|---|
| 25 dB, 5:1 | 78% | 3% | 9% | 10% |
| 15 dB, 5:1 | 10% | 76% | 1% | 13% |
| 25 dB, equal ears | 16% | 2% | 47% | 35% |
| 15 dB, equal ears | 5% | 12% | 17% | 66% |
| Gradual from 10 dB, 5:1 | 2% | 34% | 2% | 62% |
| The same at 70% strength | 6% | 37% | 4% | 53% |
| Gradual from 10 dB, equal ears | 1% | 14% | 3% | 82% |

When one of the four formulas is the truth, the picked formula has the right start in 63% to 89% of runs and the right weight in 81% to 86%. The exact pair is found less often, in 47% to 78%. These rates compare two widely spaced weights, one sixth and one half, and closer weights would be harder to separate.

The last three rows show how good prediction can mislead. Frustration there rises gradually from 10 dB, so none of the four formulas is right. With ears that truly count 5:1, the pick gives them equal weight in 64% of runs at full strength and 57% at the pilot's strength. The pilot's own best formula of the four, a 15 dB start with equal ears, is therefore weak evidence about the ear weight.

On the pilot, the same comparison covers starting levels of 10, 15, 20, 25 and 30 dB with worse-ear shares of 0.10, 1/6, 0.20, 0.25, 0.35 and 0.50. The result is one exploratory figure of prediction error beside how much each formula changes people's scores. Only 475 of the 3,835 pilot adults have ears with unequal scores, so changing the weight alone leaves 88% of scores as they are. Lowering the start at the same slope also lowers the level where a score reaches 100, from 92 to 82 dB, and a second version keeps that level fixed.

### The ear-weight test

The ear-weight test asks whether the worse ear deserves more weight than the formula gives it. Two models answer two different questions, and only the first one decides the conclusion about the weight.

| Test | What it assumes | What it can show |
|---|---|---|
| Flexible test | The two ears count 5:1 at every level, with straight segments that bend at 10, 20, 30 and 45 dB | The weight differs from 5:1 |
| Score test | The two ears count 5:1 and impairment starts at 25 dB, with any curve after that | The formula misses information in the worse ear, for whatever reason |

Both use the outcome, adjustments and threshold of the main test, for all adults in the analysis group. Each adds the two-ear score as segments that change slope at 2.5, 10 and 30 points. The tested term is the worse ear's level above 10 dB in the flexible test and its own impairment score in the score test.

The two survey estimates are always shown beside each other, with their difference and its interval. Their precision-weighted average decides the conclusion, with Welch-Satterthwaite degrees of freedom. This average summarizes one shared effect, if there is one, and it describes no single national population.

The first row that applies gives the conclusion, and all rows use the flexible test.

| Result | Conclusion |
|---|---|
| The two surveys differ from each other (two-sided 5%) | Each survey is reported alone |
| The worse-ear term is above zero for everyone, after adjusting for tinnitus, and also without hearing-device users | The worse ear counts for more than the one sixth the formula gives it |
| It is above zero for everyone but fails one of those two checks | The worse ear may count for more, and tinnitus or device users could explain the result |
| It is below zero, before and after adjusting for tinnitus | The worse ear counts for less than one sixth |
| After adjusting for tinnitus, a worse-ear share of 0.35 is ruled out and one sixth is allowed | The data speak against a share of 0.35, and the full range of allowed shares is shown |
| Any other result | Inconclusive, reported with the range of shares the data allow |

Simulations with 1,000 runs per row show how often each conclusion is reached when tinnitus adds to frustration.

| True worse-ear share | How frustration rises | Counts for more | More, unconfirmed | Counts for less | 0.35 ruled out | Surveys differ | Inconclusive |
|---|---|---|---|---|---|---|---|
| 0.17 (5:1) | Straight line in the AMA score | 1% | 4% | 2% | 18% | 6% | 69% |
| 0.17 (5:1) | Curve in the AMA score | 1% | 7% | 1% | 1% | 6% | 85% |
| 0.17 (5:1) | Curve that starts at 10 dB | 1% | 5% | 1% | 9% | 6% | 79% |
| 0.35 | Straight line in the AMA score | 6% | 17% | 0% | 4% | 6% | 66% |
| 0.35 | Curve in the AMA score | 4% | 13% | 0% | 2% | 7% | 73% |
| 0.35 | Curve that starts at 10 dB | 8% | 13% | 0% | 3% | 9% | 67% |
| 0.50 | Straight line in the AMA score | 15% | 31% | 0% | 0% | 6% | 48% |
| 0.50 | Curve in the AMA score | 11% | 19% | 0% | 1% | 6% | 63% |
| 0.50 | Curve that starts at 10 dB | 23% | 17% | 0% | 1% | 11% | 48% |
| 0.75 | Straight line in the AMA score | 29% | 40% | 0% | 0% | 6% | 26% |
| 0.75 | Curve in the AMA score | 20% | 24% | 0% | 1% | 5% | 50% |
| 0.75 | Curve that starts at 10 dB | 55% | 16% | 0% | 0% | 13% | 16% |

An inconclusive ending is the most common result in all but two of the 20 settings tested, and each wrong firm conclusion appeared in at most 6% of runs. The expected product of this test is a range of allowed shares. Older adults were given the effect seen at ages 20 to 69, so the true figures may differ.

Earlier drafts gave the decision to weaker tests, and the [second review](reviews/2027-01-02-second-review.md) shows how those failed.

## Method

1. Check the data on loading: one row per person in every file, matched records counted, and each step from tested to analyzed reported with its count.
2. Build the whole report on the pilot, with invented answers standing in for the confirmation surveys, so that opening them only changes the numbers.
3. Train the prediction models on the pilot and store them with a checksum in the repository.
4. Tag this plan `plan-v1.0` in the public repository before the confirmation answers are opened. The data loader refuses those answers until the recorded plan matches the file.
5. Run question 1 in each survey, then question 2 on 2015-16, then the ear-weight test, each once, and read the conclusions from the tables.
6. Repeat question 1 without device users, without possible cross-hearing and without people whose answers came from someone else. Repeat it with exclusion weights, at each cutoff of the frustration scale, and leaving out one person at a time.
7. Repeat question 2 with hearing alone, at each cutoff of the scale, and with the other formulas. Check calibration at each cutoff, and show results by age group and by difference between the ears with their counts.
8. Draw the frustration curve from 0 to 60 dB and compare starting levels of 0, 10, 15, 20 and 25 dB by how well each fits.

Steps 6 to 8 are checks and descriptions, and they leave the conclusions unchanged. The questions on hearing in noise, whispering and general hearing are described beside frustration without a test. Any change after the tag is logged with its date and reason.

## Limitations

The main test can show that frustration rises with hearing loss below 25 dB, and it cannot place the exact level where the rise begins. Step 8 describes that level, and its answer depends on the model.

The main conclusion is partly predictable from work that others have published. General hearing difficulty below 25 dB was already published for the 2015-16 survey, and frustration is likely to follow it. The adjusted version is the harder test, and the pilot fell just short of passing it.

Reported frustration depends on more than hearing, and a survey taken at one time shows association only. Tinnitus and high-tone loss may share a cause with hearing loss at the formula's tones, so adjusting for them could remove part of a real effect. Hearing in noise, attention and mood were left out of the model and could explain part of the link.

Small errors in the hearing test matter more below 25 dB, where people differ by only a few decibels. Random error of this kind usually weakens the link. Background noise during testing could raise the recorded levels of some people.

The hearing test has other limits that affect both questions. NHANES tests without masking, which can understate loss in the worse ear, and 45% of required retests were missing across the three surveys. Conductive loss stays unidentified, because NHANES lacks a bone-conduction test. The two confirmation surveys used different audiometers.

The prediction results apply to the models compared here, and another model could use the same measurements better or worse. Their intervals treat the stored models as fixed, so they describe how those models perform on new people and leave out the uncertainty from training on one survey. A better prediction of frustration would be no evidence, by itself, for changing a compensation rule.

The ear weight is tangled with the level where impairment starts and with the shape of the effect, and the two ears are strongly correlated. This limits the ear-weight test to large differences; 4:1 and 5:1 will look alike. In the two surveys of adults aged 20 to 69, only 23 people had a worse ear at 80 dB or more and a better ear under 35 dB.

The results describe US adults and may differ for the Philippines. They can inform debate about the formula, while setting a compensation rule needs evidence on impairment and on policy.

## Code behind these numbers

Question 1 is in [starting_level.py](../src/ear_rule/starting_level.py) and the ear-weight test in [ear_weight.py](../src/ear_rule/ear_weight.py). The prediction figures come from [check_prediction_design.py](../scripts/check_prediction_design.py), which the tested package code will replace before the plan is tagged. [NUMBERS.md](NUMBERS.md) links every setting and figure to its source, and the [pilot](../pilot/) folder keeps the first exploratory scripts. With 1,000 runs per setting, a rate near 5% is uncertain by about 1.4 points either way.

The reviews in [docs/reviews](reviews/) list what changed between drafts and why. [BUILD_PLAN.md](BUILD_PLAN.md) gives the work stages and the extensions planned after the core study.
