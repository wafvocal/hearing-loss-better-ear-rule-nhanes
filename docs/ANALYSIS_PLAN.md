# Analysis plan: what does the AMA hearing score miss about frustration?

Draft 0.7, January 2, 2027, with one main question and two supporting questions. Draft 0.6 was approved for the work on the pilot. Draft 0.7 makes the changes that a full review asked for, listed in [decisions.md](decisions.md), and was approved on the same day. A second approval is needed before the tag.

## Why it matters

Hearing is measured in decibels hearing level (dB): the softest tone a person hears, compared with young adults with normal hearing, who average 0 dB. Higher numbers mean worse hearing. The American Medical Association (AMA) formula gives a hearing impairment of zero to anyone whose ears both average 25 dB or less. In the 2011-12 National Health and Nutrition Examination Survey (NHANES), an estimated 87% of US adults aged 20 to 69 belonged to this group (95% interval 85% to 89%). Percentages on this page use the survey weights, and counts are people.

The score does separate people: 59% of adults with a score above zero are ever frustrated in conversation because of their hearing, compared with 25% of those at zero. Even so, the group at zero holds 75% of all frustrated adults (70% to 79%). A score with no link to frustration would leave 87% of them there, so part of that 75% reflects the size of the group alone. If frustration also rises with hearing loss inside this group, the formula misses part of what people report.

US federal workers' compensation uses this formula for hearing loss in both ears. The [claims manual](https://www.dol.gov/agencies/owcp/FECA/regs/compliance/DFECfolio/FECA-PT3) averages each ear at 0.5, 1, 2 and 3 kHz, subtracts 25 dB and multiplies by 1.5 to get a percentage. It then multiplies the better ear's percentage by five, adds the worse ear's, and divides by six. The worse ear counts for one sixth of the score, a share of 0.17, and this page calls that weighting 5:1. When an award for one ear alone would be larger, [that award is paid](https://www.dol.gov/sites/dolgov/files/ecab/decisions/2019/Dec/18-0752.pdf).

Other systems have moved the limit for normal hearing. An expert group [proposed lowering it from 25 to 20 dB](https://doi.org/10.2471/BLT.19.230367) for the World Health Organization (WHO) grades.

The 1979 formula behind this score was [published to estimate hearing handicap](https://pubmed.ncbi.nlm.nih.gov/430800/), meaning trouble understanding everyday speech, and the AMA guide uses it to rate impairment. Frustration is a reaction to hearing trouble and covers only part of handicap. A mismatch here would show that the score describes frustration poorly, and would leave open how well it describes speech understanding.

## Research questions

The project asks what a widely used hearing score leaves out when it is compared with frustration in conversation. Three questions divide that topic, and each one has its own method and its own limit on what may be claimed.

| Question | Method | What an answer can show |
|---|---|---|
| 1. Do adults with worse hearing report more frustration even when the score is zero for both ears? | Survey-weighted ordinal regression with a conclusion fixed in advance | Whether the score misses frustration below its 25 dB starting level |
| 2. How much better does a model that keeps both ears' hearing levels predict frustration than the score does, and for which people? | Models trained on 2011-12 and scored once on 2015-16 | How much better one fixed model predicts this frustration answer from the score's own four tones |
| 3. Can surveys like these tell one scoring formula from another? | Simulations with a known answer, and 30 formulas compared on the pilot | When good prediction does and does not reveal the right formula |

The first question carries the main conclusion, in two parts: the main test, and its version adjusted for tinnitus and high-tone hearing. The tests run in a fixed order, and a claim on the second question is allowed only if both parts of the first pass. The third question describes the limits of the data. The ear weight that gave the repository its name is reported as the range of weights the data allow.

The questions changed three times on January 2, 2027, after the pilot and before any confirmation answer was opened. The start of frustration replaced the ear weight as the main question, because simulations showed that the ear-weight test seldom detects a heavier worse ear. The prediction question was added after a first trial on the pilot, whose results are shown below. The ear-weight test then became a description, after a [third review](reviews/2027-01-02-third-review.md). Because the pilot shaped these questions, only the confirmation surveys can test questions 1 and 2.

## What earlier studies found

General hearing difficulty below 25 dB is well documented, and so are most parts of this design. [EARLIER_STUDIES.md](EARLIER_STUDIES.md) lists the studies with their samples and findings; this section states what they leave open.

| Topic | Closest earlier work | What this project adds |
|---|---|---|
| Difficulty below 25 dB | [Lutman 1987](https://doi.org/10.3109/03005368709077774) found little evidence for a level where disability and handicap begin, and [de Gruy 2023](https://doi.org/10.1055/a-2095-7002) found a best cutoff of 15 dB in two of the same surveys | A test of frustration among adults the score sets at zero, with tinnitus and high-tone hearing held constant |
| Lower start with the 5:1 weight | [Macrae 2013](https://doi.org/10.3109/14992027.2013.821208) found better agreement at 15 dB, and [Dobie 2011](https://doi.org/10.1097/aud.0b013e31822228be) supported 25 dB | The same comparison in a national sample, on people left out of the fit |
| Changing the start and the weight together | [Kryter 1998](https://pubmed.ncbi.nlm.nih.gov/9564677/) proposed 15 dB and one quarter for the worse ear | A check of whether survey data could recover such a pair if it were true |
| Predicting difficulty from both ears | [Corthals 1997](https://doi.org/10.3109/01050399709048009) fitted separate weights for each ear and tone, and [Lee 2026](https://doi.org/10.1371/journal.pone.0350685) compared ways to combine the ears | Scoring on a later survey, split by whether the score is zero |

Lutman 1987 is the strongest support for the main question, and Dobie 2011 is the strongest challenge to it. Studies also disagree about the worse ear. [Phaneuf 1985](https://doi.org/10.1002/ajim.4700070410) found that judged disability followed the worse ear more closely, while Corthals 1997 concluded that existing weights are likely to overstate it. Among the abstracts read, none related the NHANES frustration question to hearing level below 25 dB. The project is a replication and extension in a new setting, and it makes no claim to be first.

## Pilot results

The pilot explored the 2011-12 survey, ages 20 to 69, and shaped every choice in this plan. Among the 3,334 adults with a score of zero who answered the question, frustration was more common at higher hearing levels.

| Worse-ear level | People | Ever frustrated (95% interval) | Frustrated at least half the time |
|---|---|---|---|
| 10 dB or less | 1,806 | 22% (19% to 25%) | 6% (4% to 8%) |
| Above 10, up to 15 dB | 744 | 25% (21% to 29%) | 8% (6% to 10%) |
| Above 15, up to 20 dB | 507 | 35% (27% to 43%) | 14% (11% to 18%) |
| Above 20, up to 25 dB | 277 | 38% (30% to 46%) | 13% (7% to 23%) |

People with higher hearing levels are also older, so the main test holds age and sex constant. It turns the pattern into one number, the change in the odds of more frequent frustration for each 10 dB rise in the average of the two ears. An odds ratio of 1 means no link, and a value above 1 means that frustration is more frequent at worse hearing levels. An interval that includes 1 is compatible with no link.

| Pilot estimate | Odds ratio per 10 dB (95% interval) |
|---|---|
| Main test, adjusted for age and sex | 1.63 (1.35 to 1.97) |
| Also without hearing-device users | 1.63 (1.35 to 1.97) |
| Also adjusted for tinnitus and hearing at 4 to 8 kHz | 1.27 (0.99 to 1.62) |
| Third version, also adjusted for noise exposure, race and Hispanic origin, education and interview language | 1.24 (0.95 to 1.61) |
| Third version with the PHQ-9 depression score | 1.26 (0.95 to 1.67) |

Read through the decision table below, the pilot would fall in the row for a link before adjustment only. The third version leaves out 5 of the 3,334 adults, whose answers to one of its questions are unknown, and moves the estimate little. Adding depression leaves out 228 people without a complete score and moves it little as well. Tinnitus and high-tone hearing remain possible explanations. The adjusted estimate lies 2.06 standard errors above no link, where 2.11 is needed (the 97.5% point of the t distribution with 17 degrees of freedom). The pilot prompted the question, so this result is exploratory.

The odds ratio also grows along the scale, so the single number hides a stronger link with frequent frustration. It is 1.58 (1.31 to 1.91) for ever being frustrated and 5.06 (2.68 to 9.55) for always being frustrated. Only 32 people in this group answered "always", which explains the wide second interval.

Adults with a score of zero also make up most of the frustration in the pilot. Of the 3,334, 790 report some frustration and 269 report it at least half the time. Starting the formula at 15 dB would give 784 of them a score above zero. An estimated 36% (30% to 42%) of that group is ever frustrated, compared with 23% (20% to 25%) of the 2,550 people who would stay at zero.

The score can also be read as a screening test, with a score above zero as a positive result and any frustration as the condition. Its errors are called false positives and false negatives here, to keep them apart from the errors of the hypothesis tests below. The pilot sorts its 3,830 people into four groups.

| | Ever frustrated | Never frustrated |
|---|---|---|
| Score above zero | 234 found | 262 false positives |
| Score of zero | 790 false negatives | 2,544 correctly at zero |

Four rates describe that table, and a 15 dB start would change each of them.

| Rate (95% interval) | Start at 25 dB | Start at 15 dB |
|---|---|---|
| Frustrated adults with a score above zero (sensitivity) | 25% (21% to 30%) | 48% (43% to 52%) |
| Never-frustrated adults with a score of zero (specificity) | 93% (91% to 94%) | 76% (72% to 79%) |
| Adults above zero who are frustrated (positive predictive value) | 59% (49% to 68%) | 45% (39% to 52%) |
| Adults at zero who are never frustrated (negative predictive value) | 75% (72% to 78%) | 77% (75% to 80%) |

A lower start finds more frustrated adults and gives more false positives. Of the 784 people it would move above zero, 546 report no frustration. The formula was written to rate impairment, so these rates describe its match with frustration and leave its value for compensation open.

## Hypotheses

1. Among adults aged 20 to 69 with an AMA score of zero, more frequent frustration goes with worse hearing at the formula's own tones.
2. In the 2015-16 survey, a model trained on the pilot that keeps both ears' hearing levels predicts frustration better than one that uses the AMA score.

Both conclusions rest on the 2015-16 survey alone. For the first hypothesis, the 2017-2020 survey covers ages 70 and over and gets its own conclusion from the same table. The two are kept apart because age, survey period, equipment and question order all differ between them, so a combined number would describe neither group.

## Data

All three surveys come from [NHANES](https://wwwn.cdc.gov/nchs/nhanes/), which measures hearing in each ear and asks about everyday difficulty. The third ran from 2017 to March 2020 and is called 2017-2020 on this page.

| Survey | Ages | Examined in this age range | With a hearing record | Both ears complete | Answered themselves | Role |
|---|---|---|---|---|---|---|
| 2011-12 | 20 to 69 | 4,500 | 3,871 | 3,837 | 3,832 | Exploration, already seen |
| 2015-16 | 20 to 69 | 4,582 | 4,335 | 4,286 | 4,280 | Confirmation |
| 2017-March 2020 | 70 and over | 1,493 | 1,338 | 1,287 | 1,255 | Confirmation |

Everyone examined in the age range was eligible for a hearing test, and some have a blank record: 629 people in 2011-12, 247 in 2015-16 and 155 in 2017-2020. A record can also hold codes for levels that were not obtained, so fewer people have both ears complete. [sample_steps.md](../results/sample_steps.md) shows who leaves at each step.

The outcome is one question: how often hearing causes frustration "when talking to members of your family or to friends". It has five answers: never, seldom, about half the time, usually and always. "Ever frustrated" counts everyone who chose anything but never, and most of them chose seldom. Conversation at work falls outside the question, and the repeatability of this single answer is unknown.

The confirmation surveys interviewed new people, although some results from them are already published. Choi and colleagues published on the 2015-16 frustration answers, and two papers by Humes report frustration answers from these surveys, including 2017-2020. Those two stay unread until the plan is tagged. The direction of the main result was therefore partly predictable.

Some confirmation data were seen during planning: hearing levels, hearing-device answers, general hearing ratings by ear difference, and whether the frustration answer was missing. Some planning scripts loaded whole questionnaire files, so the frustration, noise and whisper answers were in memory while their values stayed unexamined. One temporary file joined them to hearing levels; only the general ratings were tabulated from it, and it has been deleted. On January 2, 2027, two of the automated reviews opened codebook pages of the confirmation questionnaires, and the pages were opened again to read the wording of the noise questions. That makes three visits for 2017-2020 and two for 2015-16. Those pages print the number of people who gave each answer, including the closed ones. The reports that came back hold none of those counts, and no choice in this plan rests on them. The data are public, so this statement rests on the project's own record.

Adults with a score of zero number 3,653 in the 2015-16 survey and 387 in the 2017-2020 survey. The older survey is therefore much weaker for the main question.

## Measurement rules

The rules below were fixed after the pilot and before the confirmation answers are opened.

| Issue | Rule |
|---|---|
| Hearing level | Average of 0.5, 1, 2 and 3 kHz in each ear, using the retest value where one exists |
| No response to the loudest tone | 5 dB above the loudest level recorded at that tone in that survey, for example 115 dB at 8 kHz in 2011-12 and 100 dB at 8 kHz in 2017-2020 ([surveys.py](../src/ear_rule/surveys.py)) |
| Answers given by someone else | Left out of every analysis, because another person cannot report how often someone feels frustrated: 5 adults in 2011-12, 6 in 2015-16 and 32 in 2017-2020 |
| Incomplete hearing test | Left out of the main analysis; included and excluded adults are compared, and the test is repeated with weights that adjust for exclusion |
| Possible cross-hearing | Test repeated without people whose ears differ by 50 dB or more at any used frequency on the first readings, or who lack a required retest (110 in 2015-16 and 78 in 2017-2020) |
| Hearing-device user | 2015-16: ever worn a hearing aid or cochlear implant. 2017-2020: now uses a hearing aid, amplifier or implant |
| "Don't know" or refused | Left out of the analysis of that question, with the count reported |
| Second 1 kHz reading | Left out; the first reading or the retest is used. The two readings differ by more than 10 dB for one ear in 2015-16 and none in the other surveys |
| Age 80 and over | Recorded as 80 by the survey, so this group gets its own term |
| Subgroups | The full survey file is kept and the subgroup flagged, which keeps the variance correct |

The frustration question has identical wording in all three surveys and sits in different places. In 2011-12 and 2015-16 it follows an instruction to answer for the better ear and without a hearing aid, which people who rated their hearing as excellent skipped. In 2017-2020 it follows the questions about hearing devices.

## The first question: frustration at a score of zero

The main test uses only adults whose ears both average 25 dB or better. The formula treats them as identical, so any link between their hearing level and frustration is something it misses. Hearing above 25 dB is left out, so the test needs no assumption about what happens there.

| Part | Choice |
|---|---|
| Outcome | Frustration in conversation on its five-level scale, from never to always |
| People | Adults in the analysis group whose AMA score is exactly zero |
| Model | Survey-weighted proportional-odds logistic regression, fitted to each survey separately |
| Tested term | Average of the two ears' hearing levels, per 10 dB |
| Adjustment | Sex and age, with age squared for ages 20 to 69 and a term for age 80 and over in the older survey |
| Adjusted version | Also tinnitus, and a curve of 4 to 8 kHz hearing in each ear |
| Third version | Also noise exposure (ever used firearms, ever worked in loud noise, very loud noise outside work), race and Hispanic origin in six groups, education in three groups and a Spanish interview |
| Threshold | One-sided 2.5%, with the design's degrees of freedom: 15 in 2015-16 and 25 in 2017-2020 |
| Variance | Linearized for the survey design, and checked against a stratified jackknife and the R `survey` package |

A test passes when its one-sided p value is below 2.5%. That is the same as a two-sided 95% interval wholly above an odds ratio of 1. The conclusion is fixed in advance for every outcome, and each survey takes the first row that applies.

| Result | Conclusion |
|---|---|
| The main model fails to fit | Reported as a failed fit, and no replacement model is chosen |
| The main test passes, and so does the adjusted version | Frustration rises with hearing loss below 25 dB, and the link remains with tinnitus and high-tone hearing held constant |
| The main test passes, and the adjusted version falls short or fails to fit | Frustration rises with hearing loss below 25 dB before adjustment, and tinnitus or high-tone hearing may account for part or all of the link |
| The whole interval of the main test is below an odds ratio of 1 | Frustration falls as hearing worsens, reported as an unexpected result |
| The upper limit of the odds ratio is below 1.25 per 10 dB | Any link below 25 dB is small or absent |
| Any other result | Inconclusive, reported with the interval |

The 2015-16 main test is the primary test of the study, and its adjusted version is a second main result, reported with its interval and the range of odds ratios it rules out. The tests on 2015-16 run in a fixed order: the main test, then the adjusted version, then the prediction gain of question 2. Each is tested at 2.5% only if the one before it passed, which holds the chance of any false claim among them at a nominal 2.5%. That level assumes that the adjusted version accounts for tinnitus and high tones fully. In the simulations below, a link that only those two cause is still reported as remaining in 2% to 8% of runs. The conclusion for ages 70 and over is secondary and has its own error rate, which the simulations below put at 3% to 4% in each direction.

The third version is reported beside the adjusted one with its interval and carries no row of its own. If it would put a survey in a different row, the summary names it in the same sentence. Depression gets a labeled check of its own, which adds the PHQ-9 score (0 to 27) to the third version for people who answered all nine items. It stays apart because low mood can follow from hearing trouble as well as cause frustration, so holding it constant could remove part of a real effect.

The limit of 1.25 is a judgment made for this project, with no published standard behind it. The single odds ratio assumes the same link at every cutoff of the scale, which the pilot puts in doubt. A survey-weighted test of equal slopes across the four cutoffs is therefore reported beside every result, and "small or absent" is read together with the odds ratio at each cutoff. In a group where 25% are ever frustrated, that odds ratio would raise the share to 29% for a 10 dB difference in hearing.

Simulations with invented answers show how often each conclusion is reached. They use the real hearing levels and survey design, with 1,000 runs per row. All columns but the last describe the 2015-16 survey, and a few runs that end with a falling link are left out of the table.

| What raises frustration | Adjusted odds ratio, geometric mean over runs | Rises below 25 dB, and remains after adjustment | Before adjustment only | Small or absent | Inconclusive | Ages 70 and over: remains after adjustment |
|---|---|---|---|---|---|---|
| Nothing related to hearing or tinnitus | 0.99 | 2% | 1% | 52% | 42% | 2% |
| Tinnitus only, with hearing loss counting from 25 dB | 1.00 | 3% | 6% | 25% | 65% | 2% |
| Tinnitus only, with hearing loss counting from 35 dB | 1.00 | 2% | 10% | 21% | 66% | 3% |
| Tinnitus and 4 to 8 kHz hearing only | 1.00 | 4% | 76% | 1% | 20% | 3% |
| The same, with effects that differ by cutoff of the scale | 1.00 | 3% | 78% | 0% | 18% | 3% |
| The same, with high tones acting through the square of the worse ear's level | 1.00 | 3% | 76% | 0% | 21% | 3% |
| The same, with a high-tone effect that grows with age | 0.99 | 3% | 77% | 0% | 20% | 3% |
| The same, with 5 dB of random error in the recorded high tones | 1.04 | 5% | 77% | 0% | 17% | 4% |
| The same, with that error and 20% of tinnitus answers wrong | 1.04 | 5% | 73% | 0% | 22% | 5% |
| The same, with 8 dB of random error in the recorded high tones | 1.07 | 8% | 73% | 0% | 19% | 4% |
| Hearing loss from 15 dB, and tinnitus | 1.42 | 74% | 23% | 0% | 3% | 50% |
| Hearing loss from 10 dB, and tinnitus | 1.59 | 92% | 8% | 0% | 0% | 54% |
| Hearing loss from 10 dB, 4 to 8 kHz hearing, and tinnitus | 1.43 | 74% | 26% | 0% | 0% | 30% |
| The same, with an effect that grows along the scale | 1.43 | 74% | 26% | 0% | 0% | 38% |
| Setting that matches the pilot | 1.24 | 37% | 62% | 0% | 2% | 20% |
| The same with every hearing effect halved | 1.10 | 13% | 52% | 2% | 34% | 8% |

These simulations separate the two kinds of error that a test can make. A false alarm reports a link that is absent, and a miss fails to report one that is present. The formula's tones have no effect below 25 dB in the first ten settings, so any link reported there as remaining after adjustment is a false alarm. That happens in 2% to 4% of the 2015-16 runs when tinnitus and high tones are recorded exactly, and in 5% to 8% when they are recorded with error. A wrong form for the high-tone effect leaves the rate at 3%. At ages 70 and over it happens in 2% to 5%. In that older survey the adjusted version also failed to fit in up to 2.5% of the runs of a setting, which counts as falling short. It always fitted in 2015-16.

The main test alone is a weaker guide to the cause. A separate simulation with 2,000 runs per survey counts how often each version passes with no link of any kind, where the design allows 2.5% in each direction. In 2015-16 every version stays between 2.4% and 3.1%. In the older survey the rates run from 3.0% for the main test to 4.1% for the version with depression. Its intervals are therefore slightly too narrow, and its results are read with that in mind. The main test passes in 9% to 12% of runs when only tinnitus matters, and in 78% to 83% when high tones matter too. A link found before adjustment says that frustration rises with hearing level, and leaves the reason open.

These rates also show how often a positive result would be right, in one illustration. Suppose that a remaining effect as large as in the pilot, and an effect of tinnitus and high tones alone, were equally likely beforehand. A link that remains after adjustment would then be real about 91% of the time, or 87% with 5 dB of error in the high tones. A pass of the main test alone would point to the formula's own tones only 55% of the time. Causes that the simulations leave out, such as noise exposure, mood or attention, are outside all of these rates.

If the link is as large as in the pilot, the main test detects it in 98% of runs and the adjusted version in 37%. The true effect may be smaller, because the pilot suggested the question. With every hearing effect halved, the rates are 64% and 13%. An adjusted result that falls short is therefore weak evidence that tinnitus or high tones explain the link.

The study can also rule out a large link. With no link at all, 52% of the 2015-16 runs report a small or absent link, and 42% are inconclusive. When only tinnitus matters, 65% to 66% are inconclusive. The older survey is inconclusive in about 85% of runs without a link, because only 387 of its adults score zero.

The matching setting combines the score's own curve, a straight rise from 10 to 25 dB with ears at 5:1, tinnitus and high tones. Pilots invented from it resemble the real one on both questions, as a table in the next section shows.

## The second question: prediction

The second test asks whether a model that keeps both ears' hearing levels predicts frustration better than one that uses the single score. Every model is trained on the 2011-12 pilot, stored, and then scored once on the 2015-16 survey. The later survey takes no part in the training, so its result is a fair test of models that the pilot helped to choose.

| Part | Choice |
|---|---|
| People | Adults aged 20 to 69 with both ears tested and a frustration answer, the same people for every model |
| Reference | The AMA score, with changes of slope at 2.5, 10 and 30 points so that its own curve can fit |
| Challenger | The average of the two ears in dB, with changes of slope at 10, 20, 30 and 45 dB, and the difference between the ears: six terms in all |
| Included in both | Sex, age and age squared |
| Prediction | The chance of each of the five answers, from a survey-weighted proportional-odds model |
| Error measure | Ranked probability score, the average squared gap between predicted and actual answers over the four cutoffs of the scale; lower is better |
| Refitted cutoffs | Before scoring, the four cutoffs of each trained model are fitted again on 2015-16, with its slopes unchanged. Each person is scored with cutoffs fitted to other sampling units |
| Gain | The reference's error minus the challenger's for the same person, averaged with survey weights. The refitted models decide, and the gain of the models as trained is reported beside it |
| Interval | 95%, from sampling units within strata and the t distribution with 15 degrees of freedom |

Refitting the cutoffs separates two things that a raw gain mixes. Adults in 2015-16 may report more or less frustration overall than in the pilot, for reasons unrelated to hearing, and the trained models would carry the old level with them. With the cutoffs refitted, a gain has to come from the hearing levels.

The challenger was chosen by simulation from three versions, with four, six and ten terms. In the setting that matches the pilot and in both gradual ones, it finds a gain at least as often as the other two. The four-term version does better when frustration starts at 15 dB. The bends of the challenger match those of the gradual settings, which favors it slightly there. In the pilot it ranked below both other versions, so the choice works against a flattering result.

The first row that applies gives the conclusion.

| Result in 2015-16 | Conclusion |
|---|---|
| A stored file fails its checksum, or a predicted chance is missing, outside 0 to 1, or out of order | Reported as a failure, and no replacement is chosen |
| The whole interval is below zero | This trained challenger predicts worse than the score, which leaves open whether the hearing levels carry more information |
| The whole interval is above zero, and the main test of question 1 and its adjusted version both pass in 2015-16 | The challenger predicts frustration better than the score does, stated with its interval, the gain as a percentage of the score's error and the gain at each cutoff |
| The whole interval is above zero, and either of them falls short or fails to fit | The gain is shown as a description, without a claim |
| Any other result | Inconclusive, reported with the interval |

Question 1 can pass beside an inconclusive or negative gain without contradiction, because the score can miss a link that is too weak to improve prediction. A claimed gain would leave its cause open, since the challenger differs from the score in its starting level, ear weight and shape together.

Each gain is also split into the part from people with a score of zero and the part from everyone else. The two parts add up to the total before rounding. Each part is shown with its interval and without a conclusion.

The size of a gain is reported as the share of the challenger's improvement that the score keeps. This divides the score's improvement over sex and age alone by the challenger's. Its interval comes from Fieller's method, and it is shown only when the challenger's improvement has an interval above zero.

| Model in the pilot trial | Gain over the AMA score (x 100,000) | Range over 20 ways to form the groups | From people with a score of zero | From everyone else |
|---|---|---|---|---|
| No information about the person | -598 | -623 to -569 | -112 | -485 |
| Sex and age, without hearing | -415 | -440 to -381 | -90 | -326 |
| 25 dB start, equal ears | -14 | -35 to 8 | 0 | -13 |
| 25 dB start, any weight for the worse ear | 7 | -3 to 17 | 0 | 7 |
| 15 dB start, 5:1 | 20 | -7 to 46 | 54 | -34 |
| Average of both ears and their gap, six terms (the challenger) | 44 | 20 to 67 | 61 | -18 |
| The same with four terms | 66 | 44 to 86 | 62 | 4 |
| 15 dB start, equal ears | 80 | 62 to 106 | 72 | 8 |
| Each ear separately, ten terms | 90 | 61 to 114 | 46 | 44 |

The trial shows where the score loses accuracy. Compared with knowing nothing about a person, sex, age and the score together remove 598 units of error, and the challenger removes 44 more. That extra comes from people with a score of zero (61), while everyone else adds a small loss (-18). Keeping the 25 dB start and letting the worse ear take any weight gains 7, less than the 20 gained from a 15 dB start at 5:1. The two choices interact, because equal ears lose 14 at a 25 dB start and add 60 at 15 dB. These differences are small and uncertain.

The figures in this table come from five-fold cross-validation, where the people are divided into five groups, and each group is predicted by models trained on the other four. People from one sampling unit, the local area where NHANES recruits, stay in the same group. The score's own error is 0.083, or about 8,300 in the units of the table.

The gains are exploratory, because they were seen before this plan was final. Every gain over the score is about 1% of that error or less. In the first of the 20 groupings, the challenger's gain is 37 (-47 to 121), which is compatible with no gain. The score keeps 91% of the challenger's improvement on average, and 92% in the first grouping, with an interval from 66% to 113%.

The models as trained are stored in [models.json](../results/models.json), and they were checked on pilot people they never saw. People were divided into five groups by predicted chance at each of the four cutoffs, for the score and for the challenger. In 38 of these 40 groups, the predicted share lies inside the 95% interval of the reported one, which is how many such intervals should hold on average. Among the fifth of people with the highest predicted chance of being ever frustrated, the score's model expects 48% and 48% report it, and the challenger expects 54% and 52% report it.

Simulations with 1,000 runs per row show how often the 2015-16 test would report a gain. Each run invents a pilot and a 2015-16 survey from the same truth, trains the models on the invented pilot and scores them on the invented survey. The columns use the refitted cutoffs unless they say otherwise.

| What raises frustration | Gain above zero | Gain above zero, models as trained | Claim | Claim, if the adjusted version were not needed | Gain below zero |
|---|---|---|---|---|---|
| Tinnitus only, with no effect of hearing | 3% | 3% | 0% | 1% | 5% |
| Score as written: 25 dB, 5:1 | 0% | 0% | 0% | 0% | 30% |
| Score as written, and high tones | 5% | 5% | 1% | 5% | 2% |
| The same, with more frustration overall in 2015-16 | 6% | 9% | 0% | 6% | 1% |
| Start at 25 dB, equal ears | 3% | 2% | 0% | 0% | 6% |
| Start at 15 dB, 5:1 | 68% | 66% | 55% | 68% | 0% |
| Start at 15 dB, equal ears | 48% | 46% | 39% | 47% | 0% |
| Gradual rise from 10 dB, 5:1, with high tones | 75% | 74% | 61% | 75% | 0% |
| Gradual rise from 10 dB, equal ears, with high tones | 70% | 69% | 56% | 70% | 0% |
| Setting that matches the pilot | 33% | 33% | 17% | 33% | 0% |
| The same with every hearing effect halved | 15% | 14% | 4% | 14% | 0% |
| Setting that matches the pilot, with more frustration overall in 2015-16 | 47% | 60% | 26% | 47% | 0% |
| Setting that matches the pilot, with less frustration overall in 2015-16 | 27% | 13% | 13% | 27% | 0% |

Under these rules, the simulations seldom end in a false claim. In the first five settings, where the formula's tones have no effect below 25 dB, a claim appears in at most 1% of runs. The gain alone is above zero in up to 6% of them, because the challenger picks up some of the effect of high tones. The adjusted test of question 1 screens most of those out.

The same screening also hides some gains that are real. In the setting that matches the pilot, a claim appears in 17% of runs, against 33% if the adjusted test were not needed. This is the price of holding the chance of any false claim on 2015-16 at a nominal 2.5%, and a gain that fails to reach a claim is still reported with its interval.

Refitting the cutoffs limits the influence of overall frustration. With more frustration in 2015-16, the refitted gain is above zero in 47% of runs, and with less in 27%, against 60% and 13% for the models as trained. Part of the remaining difference is real, because more varied answers carry more information.

A model with six terms also pays for fitting noise in the pilot. When the score is exactly right, the whole interval falls below zero in 30% of runs.

The pilot leaves the chance of a claim wide open. Five settings are compatible with the real pilot on the four figures in the next table taken together, and their chance of a claim runs from 1% to 61%. The setting closest to the pilot gives 17%.

The share the score keeps could be shown in 99% of runs of the matching setting, with an interval typically 45 points wide. With every hearing effect halved, it could be shown in 55% of runs. The range of possible gains is therefore the expected product of this question.

Four pilot figures were used to judge how realistic a setting is. Each row below shows the average over 200 pilots invented from that setting, with the range that holds 95% of them. The last column measures how far the real pilot lies from them on all four figures at once. A setting counts as compatible below 9.5, the distance that about 95% of its own pilots stay within. The settings left out of the table lie above 20.

| Setting | Odds ratio, main test | Odds ratio, adjusted | The score's gain over sex and age (x 100,000) | The challenger's gain over the score (x 100,000) | Distance from the real pilot |
|---|---|---|---|---|---|
| Real pilot, first way of forming the groups | 1.63 | 1.27 | 405 | 37 | |
| Setting that matches the pilot | 1.55 (1.25 to 1.88) | 1.24 (0.98 to 1.54) | 395 (245 to 589) | 63 (-20 to 153) | 1.3 |
| Gradual rise from 10 dB, equal ears, with high tones | 1.72 (1.38 to 2.10) | 1.42 (1.06 to 1.79) | 385 (218 to 577) | 105 (-2 to 203) | 2.2 |
| Gradual rise from 10 dB, 5:1, with high tones | 1.74 (1.40 to 2.14) | 1.44 (1.11 to 1.88) | 357 (210 to 522) | 109 (4 to 219) | 2.4 |
| Score as written, and high tones | 1.35 (1.09 to 1.67) | 1.00 (0.76 to 1.31) | 396 (260 to 563) | 10 (-72 to 98) | 3.2 |
| Start at 15 dB, equal ears | 1.52 (1.20 to 1.89) | 1.42 (1.10 to 1.81) | 405 (201 to 600) | 70 (-7 to 151) | 9.0 |
| Start at 15 dB, 5:1 | 1.52 (1.24 to 1.84) | 1.44 (1.14 to 1.85) | 344 (201 to 543) | 91 (15 to 187) | 10.3 (too far) |

The setting with the score as written and high tones has no effect of the formula's own tones below 25 dB, and it is compatible with the pilot. The pilot therefore cannot rule out that tinnitus and high tones explain the whole link.

The 2017-2020 survey is scored with the same stored models as a description only. Its adults are all older than those the models learned from, which makes a gain less trustworthy there. In simulations without any effect of hearing, the challenger's gain is above zero in 17% of runs, where a fair test would give 2.5%.

## The third question: telling formulas apart

A formula can predict well and still be the wrong one, so this question measures both things at once. Invented answers for two surveys are drawn from a known formula, and four candidates are trained on the first. They are then compared in two ways: by their error on the later survey, and by cross-validation within the first, which is how the pilot comparison works. The regret is the cost of a wrong pick: how much larger the expected error of the picked formula is than that of the best of the four.

| Truth | Picks 25 dB, 5:1 | Picks 15 dB, 5:1 | Picks 25 dB, equal ears | Picks 15 dB, equal ears | Picks equal ears by cross-validation | Regret (x 100,000) |
|---|---|---|---|---|---|---|
| 25 dB, 5:1 | 77% | 3% | 10% | 9% | 41% | 6 |
| 15 dB, 5:1 | 0% | 70% | 0% | 29% | 49% | 3 |
| 25 dB, equal ears | 16% | 2% | 50% | 32% | 89% | 5 |
| 15 dB, equal ears | 1% | 12% | 1% | 86% | 96% | 5 |
| Setting that matches the pilot, 5:1 | 8% | 34% | 2% | 57% | 81% | 7 |
| The same without an effect of high tones | 18% | 64% | 1% | 18% | 39% | 9 |
| Gradual from 10 dB, 5:1, with high tones | 2% | 36% | 1% | 62% | 89% | 5 |
| The same without an effect of high tones | 4% | 76% | 0% | 20% | 34% | 5 |

When one of the four formulas is the truth, the exact formula is picked in 50% to 86% of runs. The reverse question matters more to a reader of the results: how likely is a pick to be right? If the four were equally likely beforehand, a pick of 15 dB with equal ears would be right about 55% of the time (54% to 57%), and each of the other three about 80% to 82%. The ranges in this section cover simulation error alone.

Those chances assume that one of the four formulas is exactly true, which makes them upper limits. Suppose instead that all eight settings in the table were equally likely. A pick of 15 dB with equal ears would then name the true formula 28% of the time, and it would have the right ear weight 38% of the time (37% to 39%). Equal ears are the truth in two of the eight settings, or 25%, so that pick adds little. A pick of 15 dB with 5:1 would have the right ear weight 95% of the time, where 75% is the starting point.

The pilot picks by cross-validation, which is weaker still. Under the same assumption, its pick of 15 dB with equal ears would name the true formula 22% of the time (21% to 23%) and have the right ear weight 29% of the time (28% to 31%), close to the starting point of 25%.

The leading formula is often only slightly ahead, within one standard error of the next in 43% to 74% of runs. These rates compare two widely spaced weights, one sixth and one half, and closer weights would be harder to separate. Question 2 judges its models after refitting their cutoffs, and the same is done when the four formulas are compared on 2015-16. In the simulations, picking that way moves no rate by more than 2 points.

The last four rows show how good prediction can mislead about the ears. Frustration there follows both ears at 5:1, and none of the four formulas is exactly right. In the setting that matches the pilot, the pick wrongly gives the ears equal weight in 58% of runs. With the effect of high tones taken out, the rate is 19%. High-tone loss in the worse ear, which no formula measures, passes for a heavier worse ear. Cross-validation is misled more often, in 81% (74% to 86%) and 39% (32% to 46%) of 200 runs each. The pilot's own best formula of the four, a 15 dB start with equal ears, is therefore weak evidence about the ear weight.

The average cost of picking is small, and it hides a larger cost when the pick is wrong. The average regret over all runs is 3 to 9 units when picking on the later survey and 3 to 18 by cross-validation. In the runs where the pick was worse than the best of the four, it averages 12 to 33 units. That is the same order as the gains of 20 and 44 seen in the pilot.

On the pilot, the same comparison covers 30 formulas: five starting levels, each with six shares for the worse ear. The table shows the average gain of each over the AMA formula (x 100,000), from models that never saw the people they are judged on, over 20 ways to form the groups. All of it is exploratory, and [formula_grid.json](../results/formula_grid.json) holds the full results.

| Start | 0.10 | 1/6 (5:1) | 0.20 | 0.25 | 0.35 | 0.50 (equal) | Adults scoring zero | Scores moved by 5 points or more |
|---|---|---|---|---|---|---|---|---|
| 10 dB | 5 | 23 | 31 | 42 | 59 | 74 | 49% | 25% to 32% |
| 15 dB | -1 | 20 | 30 | 45 | 66 | 80 | 69% | 14% to 19% |
| 20 dB | -13 | -22 | -21 | -16 | -5 | 6 | 81% | 8% to 13% |
| 25 dB | -21 | 0 | 4 | 2 | -8 | -14 | 87% | 0% to 4% |
| 30 dB | -4 | 23 | 19 | 2 | -37 | -60 | 92% | 4% to 6% |

Formulas that predict alike can score people very differently. With the ears at 5:1, a start at 15 dB gains 20 units and a start at 30 dB gains 23, and the pilot cannot separate the two. The first gives a zero to 69% of adults and the second to 92%. In this pilot, prediction alone does not show which starting level a formula should have.

The gains of all 30 formulas are also small and uncertain. In the first of the 20 groupings, no formula has an interval wholly above zero, and one lies wholly below it: a start at 25 dB with the worse ear at 0.10. Equal ears with a start at 15 dB has the highest average, 80 units, or about 1% of the score's error. As the simulations above show, that pick is weak evidence about the ears.

Picking the best of 30 and judging it on the same people flatters the winner. The winner of each grouping gains 81 units in hindsight. When the formula is picked without the people it is judged on, the gain is 65 units on average and 49 (-33 to 132) in the first grouping.

How many people the ear weight can affect depends on the start. At 25 dB, only 473 of the 3,830 pilot adults (12%, unweighted) have ears with unequal scores, and the others keep the same score under any weight. At a start of 15 dB the number grows to 1,200 (31%), and at 10 dB to 1,872 (49%). Lowering the start at the same slope also lowers the level where an ear reaches 100 points, from 92 to 82 dB for a start at 15 dB. A second version keeps that level where the AMA formula has it, and it gives the same picture: 15 dB with equal ears leads in 17 of the 20 groupings, in place of 16.

## The ear weight, reported as a range

The study reports which weights for the worse ear the two confirmation surveys allow, and it draws no conclusion for or against 5:1. In 1,000 simulated runs per setting, the earlier test detected a heavier worse ear in only 7% to 55%. With tinnitus held constant, the pilot allows worse-ear shares from 0.06 to 0.92, which includes the formula's own 0.17.

The range comes from the flexible model in [ear_weight.py](../src/ear_rule/ear_weight.py), again with tinnitus held constant. That model lets impairment start at any level and lets the two-ear score follow a curve. A share stays in the range when a test at the 5% level does not reject it. Each survey gets its own range, with a test of the difference between them; no range is given for both together, because the two surveys describe different age groups.

## Checks for leakage and imbalance

Leakage would let a model learn something it could not know about new people, and imbalance would let a few people decide a result. Both were tested on the pilot, and [leakage_and_balance.json](../results/leakage_and_balance.json) holds every figure of this section. The later surveys enter it through their hearing tests and background alone.

| Possible leak | What the check shows |
|---|---|
| The same person in training and scoring | The three files share no respondent number. NHANES gives a new number in each survey, so a person sampled twice could not be recognized |
| Neighbors split between training and scoring | The challenger's gain is 46 units with whole sampling units kept together and 48 with people divided at random, so neighbors add almost nothing. Both are averages over 20 new groupings, which is why 46 differs slightly from the 44 in the table of question 2 |
| A model that gains without any information | With answers shuffled among people, all three models tested do worse on average than knowing nothing about a person |
| Choices made after seeing the pilot | The pilot shaped the questions and the challenger, so its gains are exploratory, and only the later surveys can test them |

Most answers are "never" (70%), and 61 of the 3,830 pilot adults said "always". A model that always answers "never" would therefore be right 70% of the time while telling nobody apart, which is why no result here uses accuracy. The models predict a chance for every answer, and giving rare answers extra weight in training would distort those chances.

| Cutoff | Share of the score's error | The challenger's gain over the score (x 100,000, at that cutoff alone) |
|---|---|---|
| Ever frustrated | 58% | 187 (-87 to 461) |
| Half the time or more | 26% | 18 (-100 to 137) |
| Usually or always | 12% | -25 (-114 to 65) |
| Always | 4% | -31 (-97 to 35) |

The four gains average 37, the challenger's gain in the first grouping. The first cutoff carries most of the error measure, so a gain on question 2 would mostly concern who is ever frustrated. In the pilot the challenger shows no gain for the strongest frustration. Any claim is therefore stated together with the gain at each cutoff. The link of question 1 holds when the rare answers are grouped: with half the time or more as one answer, the odds ratio is still 1.63, or 1.26 in the adjusted version.

The 2015-16 survey resembles the pilot closely, and the older one does not. Across background and hearing, the 2015-16 adults have averages within 0.11 standard deviations of the pilot, which makes them a fair place to test its models. The 2017-2020 adults are three standard deviations older, so scoring them stays a description. Survey weights also make the samples worth fewer people than they hold: the 387 older adults with a score of zero carry as much information as 217 equally weighted ones.

Adults without a complete hearing test differ from the rest in the pilot. They were interviewed in Spanish more often (0.34 standard deviations), had used firearms less often (0.28) and had higher depression scores (0.28). Hearing-device use and tinnitus hardly differ, so the weights for exclusion leave them out and use noise exposure, interview language and the other terms listed in the next section. Depression differs as well, but half of the adults without a complete test also lack a depression score, against 7% of the rest. With those weights, the pilot odds ratio is 1.61 (1.33 to 1.94) in place of 1.63, and the adjusted one is 1.26 (0.98 to 1.60) in place of 1.27.

A labeled check adds the depression score and a mark for people without one to those weights. It moves the pilot odds ratio to 1.53 (1.26 to 1.86) and the adjusted one to 1.18 (0.93 to 1.51). Most of the change comes from the 7% of tested adults who lack a depression score, because their weight is multiplied by up to 5.1, against 1.6 without the check. The result of question 1 therefore depends somewhat on who missed the hearing test, and both sets of weights are reported for every survey.

## Details fixed in advance

These smaller choices could each move a result slightly, so they are settled here before the plan is tagged.

| Part | Choice |
|---|---|
| People without tinnitus or high-tone data | Left out of the adjusted version only: 4 in 2015-16 and 3 in 2017-2020 |
| High-tone bands that hold nobody | Dropped from the adjusted version |
| Which variance decides | The linearized one; the jackknife and R results are reported beside it |
| Age when scoring 2017-2020 | Held at 69, the oldest age in the training data |
| Calibration | At each cutoff, people are divided into five equal groups by predicted chance, and the predicted and reported shares are shown |
| Age groups and ear differences | 20 to 39, 40 to 59 and 60 to 69; under 5 dB, 5 to under 15 dB, and 15 dB or more |
| Formulas scored on 2015-16 | A start at 25 or 15 dB, each at 5:1 and with equal ears; the 30 are compared on the pilot only |
| Prediction "with hearing alone" | The same models trained without sex and age, stored in [models_hearing_alone.json](../results/models_hearing_alone.json) |
| Cross-validation | Five folds of whole sampling units, dealt out a stratum at a time so that each stratum's units go to different folds, repeated with 20 stored seeds |
| Cutoffs refitted for question 2 | The four cutoffs of each trained model, refitted on 2015-16 with the slopes held fixed, in five folds of sampling units formed the same way; each person is scored with cutoffs fitted to the other folds. The folds are formed once, with the seed 80000, after sorting the units by stratum and number, and are stored in [refit_folds.json](../results/refit_folds.json), so no other grouping can be chosen after the result is seen |
| Cutoffs in the other results of question 2 | Refitted for every result: the gain at each cutoff, the log score, calibration, age groups, ear differences and hearing alone. The same result from the models as trained stands beside each one |
| Shares with intervals | Korn-Graubard intervals, and the NCHS rules for when a share is too unreliable to show |
| Degrees of freedom | The design's: sampling units minus strata of the whole survey file |
| Third version | Someone who never worked counts as never working in loud noise; unknown answers leave that person out of the third version only |
| Ties between formulas | The formula listed first is picked |
| Change in people's scores | The weighted share of adults whose score moves by 5 points or more |
| Weights for exclusion | A survey-weighted logistic model of having a complete test, using sex, age, age squared, noise exposure, race and Hispanic origin, education, interview language and the general hearing rating, with one term for any unknown answer |
| Leaving out one person | The main test of question 1 in 2015-16, with each person left out in turn |
| Starting levels | 0, 10, 15, 20 and 25 dB for the average of both ears, with bends at 30 and 45 dB, compared by weighted deviance in each survey |

## Method

1. Check the data on loading: one row per person in every file, matched records counted, and each step from the survey file to the analysis reported with its count.
2. Build the whole report on the pilot, with invented answers standing in for the confirmation surveys, so that opening them only changes the numbers.
3. Train the prediction models on the pilot and store them in the repository.
4. Have the code reviewed independently and rehearse the full run on invented answers. Remove from this plan anything that lacks tested code.
5. Tag this plan `plan-v1.0` and record the lock file, which build stage 5 completes. The data loader then refuses the confirmation answers until the plan, models, code, packages and data files all match it.
6. Run question 1 in each survey, then question 2 on 2015-16, each once, and read the conclusions from the tables.
7. Repeat question 1 without device users and without possible cross-hearing. Repeat it with exclusion weights, at each cutoff of the frustration scale with the test of equal slopes, leaving out one person at a time, with the third version, and with depression added to it. Describe it separately for adults who rated their hearing as excellent and for the rest.
8. Repeat question 2 with hearing alone, at each cutoff of the scale, with the log score, which gives rare answers more weight, and with the other formulas. Check calibration, show results by age group and by difference between the ears, and describe how the stored models do on 2017-2020.
9. Report the range of ear weights, draw the frustration curve from 0 to 60 dB, and compare starting levels.

Steps 7 to 9 are checks and descriptions, and they leave the conclusions unchanged. If a check would put a result in a different row of its table, the summary and the conclusion name that check in the same sentence. The questions on hearing in noise, whispering and general hearing are described beside frustration without a test.

Every analysis in the tagged plan is carried out and reported. Any change after the tag is logged in `docs/DEVIATIONS.md` with its date and reason. If a code error is found after the answers open, the report shows the first result beside the corrected one.

The study will still have a finding if neither test passes. The headline would then be the range of odds ratios and prediction gains that the data rule out.

## Limitations

The main test can show that frustration rises with hearing loss below 25 dB, while the exact level where the rise begins stays open. Step 9 describes that level, and its answer depends on the model.

The main conclusion is partly predictable from work that others have published. General hearing difficulty below 25 dB was already published for the 2015-16 survey, and frustration is likely to follow it. The adjusted version is the harder test, and the pilot fell just short of passing it.

Reported frustration depends on more than hearing, and a survey taken at one time shows association only. Tinnitus and high-tone loss may share a cause with hearing loss at the formula's tones, so adjusting for them could remove part of a real effect. The third version adds the noise exposure, race and Hispanic origin, education and interview language that NHANES measured. Depression enters one labeled check. Hearing in noise and attention stay out of every model and could explain part of the link. The adjusted version also assumes that high tones act through its own curve, and two simulated settings with another form left its false alarm rate unchanged.

Small errors in the hearing test matter more below 25 dB, where people differ by only a few decibels. Random error in the tested term usually weakens the link. Random error in tinnitus or high-tone hearing works the other way, because the adjustment then removes too little. Background noise during testing could raise the recorded levels of some people.

The way the question was asked differs between people. In 2011-12 and 2015-16, people who rated their hearing as excellent skipped the instruction to answer for the better ear without a hearing aid. The framing of the frustration question thus depends on a rating that follows hearing level. The main estimate is therefore also described separately for excellent raters and the rest.

The 2017-2020 file joins 2017-18 to the part of the next cycle that was done before field work stopped in March 2020 for the COVID-19 pandemic. Its weights were made for the combined sample, so the older survey describes that combined period and cannot be split into its parts.

The hearing test has other limits that affect every question. NHANES tests without masking, which can understate loss in the worse ear, and 438 of the 978 required retests (45%) were missing across the three surveys. Conductive loss stays unidentified, because NHANES lacks a bone-conduction test. The two confirmation surveys used different audiometers.

The prediction results apply to the models compared here, and another model could use the same measurements better or worse. Their intervals treat the stored models as fixed, so they describe how those models perform on new people and leave out the uncertainty from training on one survey. A better prediction of frustration would be no evidence, by itself, for changing a compensation rule.

Older people tend to report less handicap for the same hearing loss ([Lutman 1987](https://doi.org/10.3109/03005368709077774)). The simulations gave adults aged 70 and over the effect seen at ages 20 to 69, so the chances shown for them may be too high.

The results describe US adults and may differ in other countries. They can inform debate about the formula, while setting a compensation rule needs evidence on impairment and on policy.

## Terms used on this page

| Term | Meaning here |
|---|---|
| dB (decibels hearing level) | The softest tone a person hears, compared with young adults with normal hearing, who average 0 dB; higher is worse |
| kHz | Thousands of cycles per second; 0.5 to 3 kHz covers most of speech, and 4 to 8 kHz are the high tones |
| AMA score | The two-ear impairment from the formula described under "Why it matters", from 0 to 100% |
| Worse-ear share, 5:1 | How much of the two-ear score comes from the worse ear; the formula's one sixth is written 5:1 |
| Odds ratio | How many times the odds of more frequent frustration grow for each 10 dB; 1 means no link |
| Proportional-odds model | A regression for ordered answers (never to always) that uses one odds ratio at every cutoff of the scale |
| Survey weights | Numbers that make the sample stand for the US population |
| Strata and sampling units | NHANES samples local areas (sampling units) within groups of areas (strata); people in one area are alike, which widens intervals |
| Degrees of freedom | Sampling units minus strata; they set how wide an interval must be |
| Linearized variance, jackknife | Two standard ways to get survey intervals; the second leaves out one sampling unit at a time |
| One-sided 2.5% test | A test that counts only a link in the expected direction, equal to a two-sided 95% interval |
| False alarm, miss | A test reporting a link that is absent; a test missing a link that is present |
| False positive, false negative | The score above zero for someone never frustrated; the score at zero for someone frustrated |
| Sensitivity, specificity | The share of frustrated adults the score flags; the share of never-frustrated adults it leaves at zero |
| Positive and negative predictive value | The share of flagged adults who are frustrated; the share of unflagged adults who are not |
| Ranked probability score | The average squared gap between predicted and actual answers over the four cutoffs of the scale; lower is better |
| Cross-validation | Dividing people into groups and predicting each group from models trained on the others |
| Refitted cutoffs | Moving a trained model's cutoffs to fit a new survey's overall level of frustration, with its slopes unchanged |
| Fieller's method | A way to get an interval for a ratio of two estimates |
| Regret | How much larger the expected error of the picked formula is than that of the best of the four |
| Simulation error | The uncertainty of a rate found from a limited number of invented runs |
| Cross-hearing | A loud tone in the worse ear heard by the better ear, which makes the worse ear look better than it is |
| Masking | Noise played to the better ear to stop cross-hearing; NHANES does not use it |
| Conductive loss | Loss from the outer or middle ear, which needs a bone-conduction test to find |
| PHQ-9 | A questionnaire of nine items that gives a depression score from 0 to 27 |
| Korn-Graubard interval | An interval for a share that suits survey data and small counts |
| NCHS | The National Center for Health Statistics, which runs NHANES |
| Log score | An error measure that penalizes giving a low chance to the answer that occurred |
| Deviance | A measure of how far a model's fit falls short of a perfect fit |
| Welch-Satterthwaite | A rule for the degrees of freedom of a difference between two surveys |

## Code behind these numbers

The code for question 1 is in [starting_level.py](../src/ear_rule/starting_level.py). The prediction models and their error measure are in [prediction.py](../src/ear_rule/prediction.py), and the scoring of a later survey with the second decision table is in [question_two.py](../src/ear_rule/question_two.py). Their simulations come from [check_prediction_design.py](../scripts/check_prediction_design.py) and the formula table from [check_formula_recovery.py](../scripts/check_formula_recovery.py).

Three more scripts stand behind the later sections. The comparison of 30 formulas comes from [compare_formulas.py](../scripts/compare_formulas.py), the checks for leakage and imbalance from [check_leakage_and_balance.py](../scripts/check_leakage_and_balance.py), and the false alarm rates from [check_error_rates.py](../scripts/check_error_rates.py), with 2,000 runs per survey. Every simulation quoted here is run again with the final code before the tag. [NUMBERS.md](NUMBERS.md) links every setting and figure to its source, and the [pilot](../pilot/) folder keeps the first exploratory scripts. With 1,000 runs per setting, a rate near 5% is uncertain by about 1.4 points either way, and a rate near 50% by about 3 points. The cross-validation rates rest on 200 runs each and are uncertain by 6 to 7 points.

The reviews in [docs/reviews](reviews/) list what changed between drafts and why. [BUILD_PLAN.md](BUILD_PLAN.md) gives the work stages, what the lock covers, and the extensions planned after the core study.
