# Decisions in force

| Date | Decision | Reason |
|---|---|---|
| 2027-01-02 | Approve the changes of draft 0.7, with a third version of the main test, the adjusted version as a second main result, and a prediction claim that rests on refitted cutoffs | The author chose these three options after a full review of the repository; the license stays undecided for now |
| 2027-01-02 | Add a third version of the main test with noise exposure, race and Hispanic origin, education and interview language | NHANES measured them in all three surveys, and the plan had wrongly said that noise exposure was not measured |
| 2027-01-02 | Report the adjusted odds ratio as a second main result with its interval | The main test passes in 78% to 83% of simulated runs when only tinnitus and high tones matter, so the adjusted version carries the information about the formula's own tones |
| 2027-01-02 | Let a prediction claim rest on the gain after refitting each model's cutoffs on 2015-16 | A shift in overall frustration between the surveys moved the share of runs with a gain from 13% to 60% in simulations, and from 27% to 47% after refitting |
| 2027-01-02 | Train the prediction models on an invented pilot in every simulated run | Scoring models trained on the real pilot against a different invented truth understated false claims |
| 2027-01-02 | Leave answers given by someone else out of every analysis | Another person cannot report how often someone feels frustrated |
| 2027-01-02 | Give a no-response reading 5 dB above the loudest level recorded at that tone | One level for the whole survey put 8 kHz at 115 dB in 2017-2020, where the audiometer reached 95 dB |
| 2027-01-02 | Report a test of equal slopes across the cutoffs beside every main result | The pilot odds ratio runs from 1.58 for ever frustrated to 5.06 for always frustrated |
| 2027-01-02 | Give no ear-weight range for both surveys together | The two surveys describe different age groups, so a combined range would describe neither |
| 2027-01-02 | Base the weights for people left out on background and the general hearing rating, in place of device use and tinnitus | Adults without a complete hearing test differ from the rest in interview language, noise exposure and depression, and hardly in device use or tinnitus. Depression stays in a labeled check, because half of these adults lack a score and adding it multiplies a few weights by up to 5.1 |
| 2027-01-02 | Report every result of question 2 with refitted cutoffs, and the models as trained beside it | One rule for all results leaves no choice to make after the answers are seen |
| 2027-01-02 | Store the grouping in which the cutoffs are refitted | The same seed gave another grouping when the rows were in another order |
| 2027-01-02 | State the gain at each cutoff beside any claim on prediction, and check it with a log score | More than half of the error measure comes from "ever" against "never", so a gain could hide a loss at the rare strong answers |
| 2027-01-02 | Add the PHQ-9 depression score as a labeled check, apart from the third version | Low mood can follow from hearing trouble as well as cause frustration, so holding it constant could remove part of a real effect |
| 2027-01-02 | Approve draft 0.6 of the analysis plan for the work on the pilot and on invented answers | The three questions, both decision tables and the build stages were read and accepted. The tag and the confirmation answers wait for a second approval after the code review and the rehearsal |
| 2027-01-02 | Describe a link found before adjustment as a link, without saying that the formula misses frustration | In simulations the main test passes in 78% to 83% of runs when high tones explain the whole link. The tests and the order of the rows are unchanged |
| 2027-01-02 | Report a prediction gain as a percentage of the score's error in the same sentence as the claim | The gain in the pilot is under 1% of that error, so a claim alone could sound larger than it is |
| 2027-01-02 | Report the ear weight as a range of allowed weights, without a pass or fail | The test ended inconclusive in most simulated settings, and no result of it changes the other two questions |
| 2027-01-02 | Review the code and rehearse the full run before the plan is tagged | An error found after the answers open can no longer be fixed without affecting the result |
| 2027-01-02 | Lock the models, code, packages and data files together with the plan | A lock on the plan alone would leave room to change the analysis |
| 2027-01-02 | Judge the chance of success with a simulated setting that matches the pilot on both questions | The setting used in draft 0.5 matched the pilot on one question only |
| 2027-01-02 | Add a second count of the sample in SQL to the core study | It checks the data steps independently, and it covers a skill the core lacked |
| 2027-01-02 | Ask what the score misses, in three questions: frustration at a score of zero, prediction, and telling formulas apart | One theme joins inference, prediction and simulation, and each answer limits the claims of the others |
| 2027-01-02 | Keep the zero-score test as the main question | In the simulated setting that matches the pilot, it passes in 98% of runs, and the prediction claim appears in 17% |
| 2027-01-02 | Train prediction models on the pilot and score 2015-16 once | The pilot results were already seen, so only new data give a fair test |
| 2027-01-02 | Claim a gain in prediction only if the main test and its adjusted version both pass, tested in that order | A fixed order keeps the chance of any false claim on 2015-16 at 2.5%. It replaces the rule that needed the main test alone, and it lowers the chance of a claim from 33% to 17% in the setting that matches the pilot |
| 2027-01-02 | Score the 2017-2020 survey as a description only | Its adults are older than those in the training data, and the challenger's gain is above zero there in 17% of simulated runs without any effect of hearing |
| 2027-01-02 | Keep richer models, data tables, model packaging and a claim checker as extensions | The core study must be finished and explained first |
| 2027-01-02 | Make the start of frustration below 25 dB the main question, in place of the ear weight | The ear-weight test seldom reaches a firm conclusion, and the pilot shows a link below 25 dB before adjustment (odds ratio 1.63, 1.35 to 1.97) |
| 2027-01-02 | Test only adults with an AMA score of zero | The formula treats them as identical, so the test needs no assumption about hearing loss above 25 dB |
| 2027-01-02 | Give each survey its own conclusion on the main question | Age, period, equipment and question order differ together between the two surveys |
| 2027-01-02 | Repeat the main test with tinnitus and 4 to 8 kHz hearing held constant | Either one can produce frustration in people the formula scores as zero |
| 2027-01-02 | Describe the noise, whisper and general hearing questions without testing them | Three questions are enough for the time available, and the general ratings were already seen |
| 2027-01-02 | Take the range of ear weights from the flexible model | The score model misled when frustration started below 25 dB, the pattern the pilot supports |
| 2027-01-01 | Let the AMA score follow a curve in every test | The straight-line version rejected a true 5:1 rule in 60% to 94% of simulations with a curved effect, in a run made before results were stored (first review) |
| 2027-01-01 | Report the range of shares the data allow | The pilot allows shares from 0.08 to 0.91, or 0.06 to 0.92 with tinnitus held constant |
| 2027-01-01 | Treat the whisper question as a comparison | It differs from the frustration question in setting, wording and answer format |
| 2027-01-01 | Drop the Bayesian model | It lacked defined priors and answered no stated question |
| 2027-01-01 | Keep the plan in this repository as its only record | The project is for learning, and the commit history dates each version |
| 2027-01-01 | Cite paywalled papers from their abstracts only | Full texts are unavailable to the project |
