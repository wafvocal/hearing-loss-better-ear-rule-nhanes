# Analysis plan: testing the 5:1 better-ear rule against reported hearing difficulty

Draft 0.2, 1 January 2027, revised after review and awaiting approval.

## Why it matters

Hearing in the worse ear receives little weight in common summaries of hearing loss. The World Health Organization grade in use in 2018 relied on the better ear alone, so a person with profound loss in one ear could be graded as having no impairment ([Vermiglio 2018](https://doi.org/10.3766/jaaa.17034)). The American Medical Association (AMA) formula counts both ears and weights the better one five times as heavily, which fixes the worse ear's share at one sixth, or 0.17.

US federal workers' compensation uses this formula for hearing loss in both ears. The [claims manual](https://www.dol.gov/agencies/owcp/FECA/regs/compliance/DFECfolio/FECA-PT3) averages each ear at 0.5, 1, 2 and 3 kHz, subtracts 25 dB and multiplies by 1.5 to get a percentage. It then multiplies the better ear's percentage by five, adds the worse ear's, and divides by six. When an award for one ear alone would be larger, [that award is paid](https://www.dol.gov/sites/dolgov/files/ecab/decisions/2019/Dec/18-0752.pdf).

The formula was written to rate impairment, and this project compares it with frustration, which is closer to handicap. A [1981 report](https://www.asha.org/policy/RP1981-00022/) from the American Speech-Language-Hearing Association separates the two and asks for studies of ear weighting. A mismatch here would show that the score describes frustration poorly. It would leave open whether the score serves its stated purpose.

## Research question

Does the AMA score capture what the worse ear adds to reported frustration, and if it falls short, is the 5:1 weight the reason?

The first half can be tested well with the data available. The second half is harder, because a score can also fall short if impairment starts at a different level or rises in a curve.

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

The current tests give a weaker and more mixed pilot result, where a value of 2.11 is needed to pass.

| Pilot test statistic for frustration | AMA-score test | Shape check |
|---|---|---|
| All respondents (3,835) | 2.21 | 2.07 |
| Without hearing-device users (3,784) | 2.30 | 1.21 |
| Adjusted for tinnitus | 1.72 | 1.24 |
| Adjusted for tinnitus and ear infections | 1.33 | 1.10 |

Under the decision table, the pilot would support only the narrower conclusion that the formula misses information in the worse ear. In the AMA-score test, the pilot data are compatible with worse-ear shares from 0.18 to 0.98.

## Hypotheses

1. The primary hypothesis is that the worse ear adds information about frustration beyond the AMA score, in the direction of a larger worse-ear share.
2. The secondary hypothesis is that the worse ear also adds information for hearing in noise and for the general hearing rating. These two tests use the Holm correction. The noise question was reworded in 2017-2020, so its test uses 2015-16 alone (15 degrees of freedom) and the later survey is described separately. General ratings in both surveys were seen during planning, so that test is weaker evidence.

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
| Possible cross-hearing | Test repeated without people whose ears differ by 50 dB or more at any used frequency, or who lack a required retest (112 in 2015-16 and 83 in 2017-2020) |
| Hearing-device user | 2015-16: ever worn a hearing aid or cochlear implant. 2017-2020: now uses a hearing aid, amplifier or implant |
| "Don't know" or refused | Left out of the analysis of that question, with the count reported |
| Subgroups | The full survey file is kept and the subgroup flagged, which keeps the variance correct |

The frustration question has identical wording in all three surveys and sits in different places. In 2015-16 it closely follows an instruction to answer for the better ear and without a hearing aid, given to everyone who rated their hearing below excellent. In 2017-2020 it follows the questions about hearing devices. The earlier instruction could lower the worse-ear share, which is one reason the surveys are compared before they are combined.

## The primary test

The primary test asks whether the worse ear adds information about frustration once the AMA score is known. If the formula describes frustration correctly, the score already holds everything the worse ear contributes, whatever the shape of the relationship.

| Part | Choice |
|---|---|
| Outcome | Frustration in conversation on its five-level scale, from never to always |
| Model | Survey-weighted ordinal logistic regression, fitted to each survey separately |
| AMA score | The two-ear score as a curve: straight segments that change slope at 2.5, 10 and 30 points |
| Tested term | The worse ear's own impairment score |
| Adjustment | Sex and age, with age squared added for ages 20 to 69 |
| Combination | Inverse-variance average of the two worse-ear coefficients |
| Threshold | One-sided 2.5%, with 40 degrees of freedom (15 in 2015-16 and 25 in 2017-2020) |
| Variance | Linearized for the survey design, and checked against a stratified jackknife |

Draft 0.1 used a straight line for the AMA score, which made the test unreliable. In simulations where 5:1 was true, it gave false positives in 4% of runs for a straight-line effect and in 60% to 94% for curved ones. The current test gave 3% to 5% in the same settings, which is slightly above the 2.5% target.

Power was simulated with the real hearing levels and survey design. Each figure is the chance of passing the test both with and without hearing-device users, from 160 runs.

| True worse-ear share | Straight-line effect | Curved effect fitted to the pilot |
|---|---|---|
| 0.35 | 50% | 28% |
| 0.49 | 93% | 44% |

## How the result will be read

The conclusion is fixed in advance for every outcome. The first row that applies gives the conclusion, and "passes" means the primary test meets its threshold.

| Result | Conclusion |
|---|---|
| The two surveys differ from each other (two-sided 5%) | Each survey is reported alone, and no national conclusion is drawn |
| The test passes with and without hearing-device users, after adjusting for tinnitus, and in the shape check | The worse ear counts for more than the one sixth the formula gives it |
| The test passes with and without device users but fails the tinnitus adjustment or the shape check | The formula misses information in the worse ear; the weight, the starting level or ear disease could explain it |
| The test passes only with device users, or only without them | The result depends on device users and is unconfirmed |
| The worse-ear coefficient is below zero (one-sided 2.5%) | The worse ear counts for less than one sixth |
| The test fails, and a worse-ear share of 0.35 is ruled out | The data are consistent with 5:1, and a share of 0.35 or more is unlikely |
| Any other result | Inconclusive, reported with the range of shares the data allow |

The shape check repeats the test while letting frustration rise in any pattern within each ear, so that a different starting level can no longer pass for a different weight. Its power is lower, at 32% to 77% for a share of 0.49. Its false positives stayed at or below 10% in eight of nine simulated settings and reached 16% in the ninth.

Support for 5:1 is harder to obtain than evidence against it. If 5:1 is true, the study would rule out a share of 0.35 in 64% of runs for a straight-line effect and 24% for a curved one. A failed test alone will therefore be called inconclusive.

## Method

1. Tag this plan `plan-v1.0` in the public repository before the confirmation answers are opened. The data loader refuses those answers until the recorded plan matches the file.
2. Apply the measurement rules and publish a table of who was included and excluded.
3. Run the primary test once for all respondents and once without hearing-device users.
4. Run the named checks: tinnitus, the shape check, possible cross-hearing and exclusion weights. Ear infections are added for 2015-16, the only confirmation survey that asked about them.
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

The [pilot](../pilot/) folder holds the exploratory scripts behind every pilot and simulation figure above, with the command for each. Most simulation cells used 120 to 200 runs, so a false-positive rate near 3% is uncertain by about 3 points either way.

The [plan review](reviews/2027-01-01-plan-review.md) lists what changed between drafts and why.
