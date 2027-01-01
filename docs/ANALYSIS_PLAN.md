# Analysis plan: testing the 5:1 better-ear rule against reported hearing difficulty

Draft 0.3, 2 January 2027, revised after a second review and awaiting approval.

## Why it matters

Hearing in the worse ear receives little weight in common summaries of hearing loss. The World Health Organization grade in use in 2018 relied on the better ear alone, so a person with profound loss in one ear could be graded as having no impairment ([Vermiglio 2018](https://doi.org/10.3766/jaaa.17034)). The American Medical Association (AMA) formula counts both ears and weights the better one five times as heavily, which fixes the worse ear's share at one sixth, or 0.17.

US federal workers' compensation uses this formula for hearing loss in both ears. The [claims manual](https://www.dol.gov/agencies/owcp/FECA/regs/compliance/DFECfolio/FECA-PT3) averages each ear at 0.5, 1, 2 and 3 kHz, subtracts 25 dB and multiplies by 1.5 to get a percentage. It then multiplies the better ear's percentage by five, adds the worse ear's, and divides by six. When an award for one ear alone would be larger, [that award is paid](https://www.dol.gov/sites/dolgov/files/ecab/decisions/2019/Dec/18-0752.pdf).

The formula was written to rate impairment, and this project compares it with frustration, which is closer to handicap. A [1981 report](https://www.asha.org/policy/RP1981-00022/) from the American Speech-Language-Hearing Association separates the two and asks for studies of ear weighting. A mismatch here would show that the score describes frustration poorly. It would leave open whether the score serves its stated purpose.

## Research question

Does the AMA score capture what the worse ear adds to reported frustration, and if it falls short, is the 5:1 weight the reason?

The second half is harder to answer, because a score can also fall short if impairment starts at a different level or rises in a curve. Simulations put the chance of a correct firm conclusion about the weight between 2% and 55%, depending on the truth. The [second review](reviews/2027-01-02-second-review.md) proposes a main question that the data can answer better.

## What earlier studies found

Earlier studies already link the worse ear to reported difficulty, and two of them tested the 5:1 weight directly. All were read as abstracts except von Gablenz 2018, which is open access, and the report will cite only what the abstracts state for the rest.

| Study | Sample | Finding that matters here |
|---|---|---|
| [Dobie 2011](https://doi.org/10.1097/aud.0b013e31822228be) | 1,001 audiology patients | Weights from 3:1 to 9:1 performed similarly and none beat 5:1; the results also fit the 25 dB starting level |
| [Macrae 2013](https://doi.org/10.3109/14992027.2013.821208) | 154 Australian veterans with questionnaires | No grounds to change 5:1; agreement improved when impairment started at 15 dB, in a version the author considers unsuitable for compensation |
| [Lutman 1987](https://doi.org/10.3109/03005368709077774) | 1,691 UK adults | A 4:1 average correlated best; locating sounds and, to a lesser extent, handicap tracked the worse ear more closely than the better one |
| [John 2012](https://doi.org/10.4103/1463-1741.93321) | 204 adults with sensorineural loss | Six impairment formulas correlated weakly with a handicap questionnaire, with no significant difference among them |
| [Okamoto 2005](https://doi.org/10.1111/j.1365-2273.2004.00904.x) | 919 adults in Japan | At 1 kHz, the worse ear identified reported difficulty better than the better ear did |
| [Noble 2004](https://doi.org/10.1080/14992020400050015) | 153 people, 50 with uneven loss | People with uneven loss reported more disability, especially in locating sounds |
| [von Gablenz 2018](https://doi.org/10.1177/2331216518784837) | 1,711 adults in Germany without hearing aids | Self-ratings were modeled with both hearing level and the difference between ears |
| [Choi 2021](https://doi.org/10.1177/0194599821995485) | 8,138 US adults, NHANES 2011-12 and 2015-16 | One-sided loss was associated with frustration (odds ratio 3.0, 1.9 to 4.6) |
| [Golub 2018](https://doi.org/10.1002/lary.27017) | 6,242 US adults, NHANES 2005 to 2012 | One-sided loss affects 7.2% |

Dobie 2011 is the strongest challenge to this project. It supported 5:1 in a large sample, using a communication score from people who had sought hearing care. This project asks about frustration in a national sample; in 2015-16, about 2% of tested adults aged 20 to 69 had ever worn a hearing device.

The searches covered OpenAlex, Semantic Scholar, Europe PMC and the web, and found no estimate of the ear weight from NHANES. The report will claim only that, because such a result could still appear inside a paywalled paper.

## Pilot results

The pilot explored the 2011-12 survey, ages 20 to 69, and shaped every choice in this plan. Its first model treated the AMA score as a straight line and covered the 2,378 people who were asked the whisper question.

| Self-reported outcome | Worse-ear share (95% interval) |
|---|---|
| Whisper across a quiet room, better ear | 0.02 (-0.05 to 0.17) |
| General trouble hearing | 0.18 (0.09 to 0.48) |
| Following conversation in noise | 0.26 (0.11 to 0.52) |
| Frustration, at least half the time | 0.49 (0.22 to 1.03) |

The share for frustration depends heavily on the model. Adding the better ear's level below 25 dB raised it to 0.91 in all 3,835 respondents, and other reasonable versions gave values from 0.46 to 1.27. The report will therefore give the range of shares the data allow and leave out a single headline share.

The current tests give a weaker pilot result, where a value of 2.11 is needed to pass.

| Pilot test statistic for frustration | Score test | Flexible test |
|---|---|---|
| All respondents (3,835) | 2.20 | 1.12 |
| Without hearing-device users | 2.27 | 0.63 |
| Adjusted for tinnitus | 1.82 | 0.65 |
| Adjusted for tinnitus and ear infections | 1.34 | 0.61 |
| Without possible cross-hearing | 4.25 | 1.30 |

Under the decision table, the pilot would be inconclusive about the ear weight. It is compatible with worse-ear shares from 0.18 to 0.99 in the score test and from 0.08 to 0.99 in the flexible test. Leaving out a single person moves the first value in the table between 1.79 and 2.64.

Frustration also appears to begin below the 25 dB where the formula starts counting. Hearing loss between 10 and 25 dB has a test statistic of 5.52 in the pilot, and 2.65 after adjusting for hearing at 4 to 8 kHz. This matters for the ear weight because a test that assumes a 25 dB start can mistake a lower start for a different weight.

## Hypotheses

1. The primary hypothesis is that the worse ear deserves more than one sixth of the weight, whatever the starting level and shape of the effect.
2. The secondary hypothesis is that the same holds for hearing in noise and for the general hearing rating. These two tests use the Holm correction. The noise question was reworded in 2017-2020, so its test uses 2015-16 alone (15 degrees of freedom) and the later survey is described separately. General ratings in both surveys were seen during planning, so that test is weaker evidence.

The whisper question will be described beside frustration for the same people. It tells respondents to answer for the better ear, so a smaller worse-ear share is expected there. Because it also differs in setting, wording and answer format, a small share would support the method only in part.

## Data

All three surveys come from [NHANES](https://wwwn.cdc.gov/nchs/nhanes/), which measures hearing in each ear and asks about everyday difficulty.

| Survey | Ages | Tested | Both ears complete | Role |
|---|---|---|---|---|
| 2011-12 | 20 to 69 | 4,500 | 3,837 | Exploration, already seen |
| 2015-16 | 20 to 69 | 4,582 | 4,286 | Confirmation |
| 2017-March 2020 | 70 and over | 1,493 | 1,287 | Confirmation |

The confirmation data are independent of the pilot only in part, because Choi and colleagues already published on the 2015-16 frustration answers. The direction of that result was therefore partly predictable. The 2017-2020 survey covers adults aged 70 and over, an age group new to this project.

Some confirmation data were seen during planning: hearing levels, hearing-device answers, general hearing ratings by ear difference, and whether the frustration answer was missing. Some planning scripts loaded whole questionnaire files, so the frustration, noise and whisper answers were in memory while their values stayed unexamined. One temporary file joined them to hearing levels; only the general ratings were tabulated from it, and it has been deleted. The data are public, so this statement rests on the project's own record.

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

## The primary test

The primary test asks whether the worse ear deserves more weight than the formula gives it. Two models answer two different questions, and only the first one decides the conclusion about the weight.

| Test | What it assumes | What it can show |
|---|---|---|
| Flexible test (primary) | The two ears count 5:1 at every level, with any starting level from 10 dB up and any curve | The weight differs from 5:1 |
| Score test | The two ears count 5:1 and impairment starts at 25 dB, with any curve after that | The formula misses information in the worse ear, for whatever reason |

Both tests share the same outcome, adjustments and combination rule, except where a row names one of them.

| Part | Choice |
|---|---|
| Outcome | Frustration in conversation on its five-level scale, from never to always |
| Model | Survey-weighted proportional-odds logistic regression, fitted to each survey separately |
| AMA score | The two-ear score as straight segments that change slope at 2.5, 10 and 30 points |
| Each ear's level (flexible test) | Straight segments from 10 to 20, 20 to 30, 30 to 45 and 45 to 120 dB, with the ears held at 5:1 |
| Tested term | The worse ear's level above 10 dB (flexible test) or its own impairment score (score test) |
| Adjustment | Sex and age, with age squared for ages 20 to 69 and a term for age 80 and over in the older survey |
| Combination | Inverse-variance average of the two worse-ear coefficients |
| Threshold | One-sided 2.5%, with 40 degrees of freedom (15 in 2015-16 and 25 in 2017-2020) |
| Variance | Linearized for the survey design, and checked against a stratified jackknife and the R `survey` package |

Earlier drafts gave the decision to weaker tests. Draft 0.1 used a straight line for the AMA score, which rejected a true 5:1 rule in up to 94% of simulations. Draft 0.2 relied on the score test, which gives confident wrong answers when frustration starts below 25 dB.

## How the result will be read

The conclusion is fixed in advance for every outcome, and the first row that applies gives it. All rows use the flexible test.

| Result | Conclusion |
|---|---|
| The two surveys differ from each other (two-sided 5%) | Each survey is reported alone, and no national conclusion is drawn |
| The worse-ear term is above zero for everyone, after adjusting for tinnitus, and also without hearing-device users | The worse ear counts for more than the one sixth the formula gives it |
| It is above zero for everyone but fails one of those two checks | The worse ear may count for more, and tinnitus or device users could explain the result |
| It is below zero, before and after adjusting for tinnitus | The worse ear counts for less than one sixth |
| A worse-ear share of 0.35 is ruled out after adjusting for tinnitus | The data are consistent with 5:1, and a share of 0.35 or more is unlikely |
| Any other result | Inconclusive, reported with the range of shares the data allow |

The score test is reported beside this conclusion. If it passes, the report says that the formula misses information in the worse ear and leaves the cause open.

Simulations with invented answers show how often each conclusion is reached. They use the real hearing levels and survey design, with 1,000 runs per row, and tinnitus adds to frustration in every setting shown.

| True worse-ear share | How frustration rises | Counts for more | More, unconfirmed | Counts for less | Fits 5:1 | Surveys differ | Inconclusive |
|---|---|---|---|---|---|---|---|
| 0.17 (5:1) | Straight line in the AMA score | 1% | 4% | 2% | 20% | 6% | 66% |
| 0.17 (5:1) | Curve in the AMA score | 1% | 7% | 1% | 2% | 6% | 83% |
| 0.17 (5:1) | Curve that starts at 10 dB | 1% | 5% | 1% | 11% | 6% | 76% |
| 0.35 | Straight line in the AMA score | 6% | 18% | 0% | 4% | 6% | 66% |
| 0.35 | Curve in the AMA score | 5% | 13% | 0% | 3% | 7% | 73% |
| 0.35 | Curve that starts at 10 dB | 8% | 13% | 0% | 3% | 10% | 66% |
| 0.50 | Straight line in the AMA score | 15% | 30% | 0% | 0% | 6% | 48% |
| 0.50 | Curve in the AMA score | 12% | 18% | 0% | 1% | 6% | 62% |
| 0.50 | Curve that starts at 10 dB | 23% | 17% | 0% | 1% | 11% | 48% |
| 0.75 | Straight line in the AMA score | 29% | 40% | 0% | 0% | 6% | 25% |
| 0.75 | Curve in the AMA score | 20% | 24% | 0% | 1% | 5% | 50% |
| 0.75 | Curve that starts at 10 dB | 55% | 16% | 0% | 0% | 13% | 16% |

An inconclusive ending is the most common result in all but two of these settings. Across all 20 settings tested, each wrong firm conclusion appeared in at most 6% of runs. Older adults were given the effect seen at ages 20 to 69, so the true figures may differ.

## Method

1. Tag this plan `plan-v1.0` in the public repository before the confirmation answers are opened. The data loader refuses those answers until the recorded plan matches the file.
2. Apply the measurement rules and publish a table of who was included and excluded.
3. Run the flexible test for everyone, with tinnitus, and without hearing-device users, then read the conclusion from the table. Run the score test beside it.
4. Run the named checks: possible cross-hearing, exclusion weights, people whose answers came from someone else, and the range of results when one person at a time is left out. Ear infections are added for 2015-16, the only confirmation survey that asked about them.
5. Run the two secondary tests, then describe the whisper question beside frustration.
6. Repeat the primary test with impairment starting at 0, 15 and 35 dB, in plain decibels, and at each cutoff of the frustration scale. Publish every version.
7. Compare better-ear-only, 5:1, 4:1 and equal weights by five-fold cross-validation that keeps each survey sampling unit in one fold. Report prediction error, and how many people move between severity grades under each weight.

Steps 6 and 7 are exploratory and leave the conclusion unchanged.

## Limitations

The two ears are strongly correlated, which limits this study to large differences in weight; 4:1 and 5:1 will look alike. The ear weight is also tangled with the level where impairment starts and with the shape of the effect.

Few people have near-total loss in one ear. In the two surveys of adults aged 20 to 69, 23 people had a worse ear at 80 dB or more and a better ear under 35 dB. Conclusions about them rest on the trend in the whole sample.

The hearing test has limits of its own. NHANES tests without masking, which can understate loss in the worse ear, and 45% of required retests were missing across the three surveys. Conductive loss stays unidentified, because NHANES lacks a bone-conduction test. The two confirmation surveys used different audiometers.

Reported frustration depends on more than hearing, and a survey taken at one time shows association only. Tinnitus may share a cause with the hearing loss or result from it, so adjusting for it could remove part of a real effect. Hearing-device use responds to difficulty, so including or leaving out users can each bias the result.

The study has no measure of locating sounds, where one-sided loss may matter most. Its results describe US adults and may differ for the Philippines. They can inform debate about the formula, while setting a compensation rule needs evidence on impairment and on policy.

## Code behind these numbers

The tests are in the [ear_rule](../src/ear_rule/) package, and [NUMBERS.md](NUMBERS.md) links every setting and figure to its source. The [pilot](../pilot/) folder keeps the exploratory scripts behind the first table of shares. With 1,000 runs per setting, a rate near 5% is uncertain by about 1.4 points either way.

The [first](reviews/2027-01-01-plan-review.md) and [second](reviews/2027-01-02-second-review.md) reviews list what changed between drafts and why.
