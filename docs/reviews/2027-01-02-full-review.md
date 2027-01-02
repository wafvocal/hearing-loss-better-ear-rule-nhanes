# Full review of the repository

January 2, 2027, after the audit of the second day. Seven automated reviews, run separately from each other, read every file from one professional angle each. They covered the methods, the NHANES files, prediction, the simulations and the source of every number, the code and tests, the prose, and the research design as a whole. Each finding below was checked against the files before anything changed. None of the reviews read the closed answers from the survey files, and two of them opened codebook pages that print counts of those answers, as described below.

## Methods and research design

| Finding | Evidence | Change |
|---|---|---|
| The plan said noise exposure was not measured | The pilot and both confirmation questionnaires ask about firearms, loud noise at work and very loud noise outside work | A third version of the main test adds noise exposure, race and Hispanic origin, education and interview language, and a labeled check adds the PHQ-9 depression score |
| The main test says little about the formula's own tones | It passes in 77% to 80% of simulated runs when only tinnitus and high tones matter, and the adjusted version passes in 37% of runs of the setting that matches the pilot | The adjusted odds ratio becomes a second main result with its interval |
| Several tests shared the error rate loosely | The adjusted version and question 2 each kept 2.5%, so a false claim could approach 5% | The tests on 2015-16 run in a fixed order: main, adjusted, then prediction |
| Answers given by someone else were in every analysis | 5, 6 and 32 adults with both ears complete had a proxy respondent | They are left out; the survey design keeps them for the variance |
| The proportional-odds assumption had no check | The pilot odds ratio runs from 1.58 at the first cutoff to 5.06 at the last | A test of equal slopes is reported beside every main result |
| A pooled ear-weight range contradicted the plan's own rule | The plan keeps the two surveys apart because they describe different age groups | The pooled range is dropped |
| The question's framing depends on the general hearing rating, and the 2017-2020 file spans the pandemic break | The codebooks show both | Both are stated as limitations, and the main estimate is described by rating |
| The README used wording the plan forbids | It said the pilot shows the formula missing frustration, for a link found before adjustment only | Reworded |

The reviews made two suggestions that were not taken. An outside registry for the plan was left out because the author decided earlier that the repository is the project's only record. Moving question 3 to an appendix was left for the report stage.

## Prediction and simulations

| Finding | Evidence | Change |
|---|---|---|
| The null settings of question 2 scored models trained on the real pilot against another truth | A consistent design changed the expected gain in several settings | Each run now invents a pilot from the same truth and retrains every model |
| A shift in overall frustration could create or hide a prediction claim | The claim rate moved from 29% to 8% or 58% with a shift of 0.4 in log odds | The claim rests on the gain after refitting each model's cutoffs on 2015-16 by cross-fitting |
| The pilot comparison was fragile | One setting passed by 0.001 on one figure, and the real figures averaged 20 groupings while the invented ones used one | One joint distance over the four figures, with the real pilot's first grouping |
| "Chance a pick is right" assumed one formula was exactly true | Four of the eight settings have no true formula | The chance among all eight settings, and the chance that the pick's ear weight is right, are reported too |
| The adjusted version's false alarm rates assumed the right form | The invented answers used the same high-tone curve as the model | Two settings with high tones acting through another form |
| Folds ignored the strata | Some strata fell wholly in one fold, and fold sizes varied | Units are dealt out a stratum at a time |
| Two run records were older than their code | The ear-weight simulations and the pilot record came from earlier commits | Every result was run again from one commit |
| The test for ages 70 and over passes more often than 2.5% with no link | 40 of 1,000 runs | The plan states 3% to 4%, from a larger simulation |

## Data

| Finding | Evidence | Change |
|---|---|---|
| The SQL check could not tell a missing answer from a zero | Refused and unknown tinnitus answers were "no" in SQL and gaps in Python, and both versions agreed on every figure | Both versions count the known values of every model input; the SQL leaves those answers as gaps |
| A no-response reading got one level for the whole survey | 8 kHz was set to 115 dB in 2017-2020, where the audiometer reached 95 dB | 5 dB above the loudest level recorded at each tone |
| Strata, respondent numbers and hearing columns were loosely checked | Any stratum up to 999 passed, and otoscopy columns counted as levels | Strict ranges and an explicit list |
| A broken download was never fetched again | Files were written straight to their final name | A temporary name, a timeout and a row check |

The reviews confirmed the rest of the data layer against the CDC documentation: the ages tested, the exam weights, the retest rule, the codes and every checksum.

## Code and tests

| Finding | Evidence | Change |
|---|---|---|
| The simulations used twelve processes on this computer | The pool size was the core count minus four | At most four, with one thread each |
| A copied file beside a lock with invented values opened the closed answers | A test with invented files showed it | A closed column opens only for the project's own, unchanged file |
| The check for careless reads missed whole-file reads through pyreadstat | Four kinds of call went unnoticed | Every reader in every Python file is checked |
| Some tests could not fail, or allowed four times the nominal error rate | Five planted errors survived | Tighter bounds and tests for the surviving errors |
| Error settings were tied to list positions | A world listed four times was told apart by its position | Each error setting sits beside its world |

The scripts were tested only in part, about half of their lines. The prediction code has since moved into the package, and stage 4 moves the formula code.

## Writing

The prose was checked for unexplained terms, claims stronger than their evidence, clipped openings and inconsistent names. The plan now has a glossary, defines decibels hearing level correctly, uses American dates, and keeps "false alarm" for errors of the tests and "false positive" for the screening table. Three phrases on the earlier-studies page were softened, two review lines were corrected, and seven sources found in a later check are listed as not yet read.

## Second check of the changes

The changes above were checked again on the same day, and the check found faults in them.

| Finding | Evidence | Change |
|---|---|---|
| The fixed order of tests makes a prediction claim harder | In the setting that matches the pilot, the chance of a claim falls from 33% to 17% | Kept, because it holds the chance of any false claim at 2.5%, and stated in the plan |
| The grouping used to refit the cutoffs was left open | Another random grouping could have been chosen after the result was seen | One grouping and its seed are named in the plan |
| Figures in the text had gone stale | The range of ear weights the pilot allows and the counts of possible cross-hearing still included answers given by someone else | Corrected, and a test now compares the plan's tables with the stored results |
| The Python 3.11 job tested on 3.12 | The file that pins 3.12 applied to every job | Each job sets its own version |
| Run records gave a folder path on the author's computer | The full path was written to four public files | Records name the project folder alone |
| The older survey raises slightly too many false alarms | In 2,000 runs without a link, 3.0% to 4.1% in each direction, against 2.5% by design and 2.4% to 3.1% in 2015-16 | A stored simulation measures it for every version, and the plan states it |

## Contact with the closed answers

The codebook pages of the confirmation questionnaires print how many people gave each answer, including the closed ones. Two of the reviews opened them to check which questions were asked, and a third visit read the wording of the noise questions. That makes three visits to the 2017-2020 page and two to the 2015-16 page. The reports that came back hold none of those counts. The plan records this beside the earlier contacts, and these pages stay closed from here until the plan is tagged.

## Left open

| Point | Reason |
|---|---|
| A license | The author has not chosen one yet |
| Tests for the remaining scripts | Stage 4 moves the formula code into the package |
| The full lock | Stage 5 |
