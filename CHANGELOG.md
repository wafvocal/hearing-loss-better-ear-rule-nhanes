# Changelog

Changes to this project are listed below in the format of [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## Unreleased

### Added

- Draft analysis plan, with a decision table, measurement rules and a review record
- Pilot scripts for the 2011-12 data, including checks for curved effects and starting level
- Data loader that keeps the confirmation answers closed until the plan is recorded
- Tested package for hearing scores, survey tables, the survey-weighted model, the ear-weight tests and the decision table
- Simulations that report how often each conclusion is reached when the truth is known
- Check of the survey model against the R `survey` package on every push
- Record of every setting and figure with its source
- Second review, which rechecks the first and adds new findings
- Test of whether frustration rises below 25 dB, with its own decision table and simulations
- Hearing at 4 to 8 kHz for each ear
- Question on how well the score predicts frustration, with a pilot trial and simulations
- Question on when surveys can tell one scoring formula from another
- Build plan with work stages, acceptance checks and extensions
- Page of earlier studies, with seven added, including a 1998 proposal to change both the start and the ear weight
- Third review, which checks draft 0.5 for its statistics, hearing science, code and figures
- Simulated setting that matches the pilot on both questions, with versions at half the effect and with more or less frustration overall
- Check of how often random error in high-tone hearing weakens the adjusted version
- Simulation of picking a formula on a later survey and by cross-validation, with the regret of each pick
- Interval for the share of the challenger's improvement that the score keeps
- Counts of people at each step in all three surveys, in one results file
- Four more studies of difficulty at low hearing levels, one on repeat testing, and a second finding from Lutman 1987
- Second versions of the error measure and the join, written with different methods and compared with the package on every push
- Second count of the sample and of every model value in SQL, which agrees with the package on 302 figures, including the count of known values of each input
- Table of how well a score above zero marks frustrated adults in the pilot, with hit and miss rates and intervals
- Simulated settings with no link at all, larger recording errors, effects that differ by cutoff, and more frustration in the later survey
- Cost of a wrong formula pick, and the chance that a pick is right
- Audit of the second day, covering data, statistics, writing and code
- Checks that stop a run on repeated people, unknown people or unexpected values
- Record of each run, with its code version, settings, counts and checksums
- Invented version of the three surveys, used to test the path from file to conclusion
- Table of the people left at each step, from the survey files to each analysis
- Third version of the main test, adding noise exposure, race and Hispanic origin, education and interview language, and a check that also adds depression
- Recalibrated prediction gain, with each model's cutoffs refitted on the later survey by cross-fitting
- Simulated settings in which high tones act through a form the adjusted version lacks
- Test of equal slopes across the cutoffs, Korn-Graubard intervals and a glossary in the plan
- Full review of the repository from seven angles
- Prediction module in the package, with the trained models in one file and a check of predicted against reported shares
- Test that compares the plan's tables with the stored results, and one that checks every code name and file on the settings page
- Simulation of the false alarms of every version of the main test
- Code that scores a later survey for question 2 and returns the conclusion from its decision table
- Korn-Graubard intervals for shares, with the NCHS reliability rules
- Comparison of 30 scoring formulas on the pilot, with the best of them judged on people who had no part in picking it
- Formula module in the package, with an interval for every simulated rate
- Checks for leakage and imbalance, with weights for people left out and a log score
- Run guide in the README, and the system, folder, workers and threads in each run record

### Changed

- Adjusted version of the main test, now a second main result, and the tests on 2015-16 in a fixed order
- Prediction simulations, which now train on an invented pilot in every run and decide on the recalibrated gain
- Analysis group, which now leaves out answers given by someone else
- No-response readings, which now get 5 dB above the loudest level recorded at that tone
- Cross-validation folds, which now spread the units of each stratum over different folds
- Pilot comparison, which now uses one joint distance over its four figures
- Screening table, which now speaks of false positives and false negatives
- Simulations, which now use at most four processes with one thread each
- Conclusion for a link found before adjustment only, which said that the formula misses frustration and now says that frustration rises below 25 dB before adjustment
- Pilot shares in the plan now all use survey weights and carry intervals; the 30% and 22% quoted for a 15 dB start were unweighted, and are 36% and 23% with weights
- Build plan now gives the lock its own tested stage and reruns the simulations with package code before the tag
- Code lines now stay within 78 characters, and comments and docstrings within 72, inside the limits of PEP 8
- Ear weight is now reported as a range of allowed weights, and its test and decision table are gone
- Decision tables now refer to the whole interval, and each says which survey and version it means
- Conclusions of the main test now speak of a link that remains after adjustment, where they used to name a cause
- Code review and a full rehearsal now come before the plan is tagged
- Main test now lets the AMA score follow a curve
- Ear weights are now estimated with a model that allows any starting level
- Main question is now whether frustration begins below 25 dB, in place of the ear weight
- Plan now asks what the score misses, in three questions, with the zero-score test still the main one
- Combined surveys now use Welch-Satterthwaite degrees of freedom
- Ruling out a worse-ear share of 0.35 is now reported as that alone, where it used to read as support for 5:1

### Fixed

- Statement that noise exposure was not measured
- Grouping used to refit the cutoffs, which changed with the order of the rows in the file
- SQL check, which read refused and unknown answers as no and could not tell a gap from a zero
- Lock, which a copied file beside a lock with invented values could open
- Check for careless reads, which missed whole-file reads through pyreadstat
- Stratum, respondent-number and hearing-column checks, which let implausible values pass
- Downloads, which left a broken file that was never fetched again
- Tests that could not fail or allowed several times their nominal error rate
- Ear-weight code, which still described the test the plan dropped
- Two run records that were older than their code
- Second count, which compared group sizes and missed errors in the values the models use
- Three pilot scripts that loaded whole questionnaires, closed answers included
- Lock on the confirmation answers, which a file holding the plan alone, or a lock from another folder, could have opened
- Run records, which lost a finished run when a package was absent and missed edits made during a run
- Failed fits of the adjusted version, which were left out of the stored simulation results
- Statement that most runs with no effect end as inconclusive, which described tinnitus-only settings
- Table of survey sizes in the plan, which counted everyone due a hearing test as tested; 629 of the 4,500 people in the pilot have a blank hearing record
- Claim that prediction favors equal ears under a true 5:1 rule, which came from high-tone hearing in the simulated setting
- Chance of a prediction claim, given as 43%, then 29%, and now 17%
- Effect described as half the pilot's, which was 72% of it
- Prediction check, which counted a missing answer as "never" and skipped a stratum with one sampling unit; no quoted figure was affected
- Descriptions of two earlier studies, and the stated purpose of the 1979 formula
- Pilot intervals, which were too narrow
- Data loader, which a renamed file could have bypassed
- Two rows of the decision table that could give a confident wrong conclusion
- Pilot value for the flexible test, reported as 2.07, then 1.12, and now 1.13
- Nine unknown answers on tinnitus or hearing devices that were counted as no (the commit message says seven)
- Simulation runner, which could record more runs than it did when the count was uneven
- Count of possible cross-hearing in 2017-2020, reported as 83, then 82, and now 78
