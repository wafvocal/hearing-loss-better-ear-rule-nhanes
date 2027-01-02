# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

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
- Test of whether frustration begins below 25 dB, with its own decision table and simulations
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
- Instructions, starter files and tests for two functions that the author writes alone
- Second count of the sample in SQL, which agrees with the package on 80 counts and shares
- Checks that stop a run on repeated people, unknown people or unexpected values
- Record of each run, with its code version, settings, counts and checksums
- Invented version of the three surveys, used to test the path from file to conclusion
- Table of the people left at each step, from the survey files to each analysis

### Changed

- Code lines now stay under 79 characters, and comments and docstrings under 73, as PEP 8 recommends
- Ear weight is now reported as a range of allowed weights, and its test and decision table are gone
- Prediction simulations now score the models trained on the real pilot, where they used to train on invented answers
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

- Table of survey sizes in the plan, which counted everyone due a hearing test as tested; 629 of the 4,500 people in the pilot have a blank hearing record
- Claim that prediction favors equal ears under a true 5:1 rule, which came from high-tone hearing in the simulated setting
- Chance of a prediction claim, given as 43% and now 29%
- Effect described as half the pilot's, which was 72% of it
- Prediction check, which counted a missing answer as "never" and skipped a stratum with one sampling unit; no quoted figure was affected
- Descriptions of two earlier studies, and the stated purpose of the 1979 formula
- Pilot intervals, which were too narrow
- Data loader, which a renamed file could have bypassed
- Two rows of the decision table that could give a confident wrong conclusion
- Pilot value for the flexible test, reported as 2.07 and now 1.12
- Nine unknown answers on tinnitus or hearing devices that were counted as no (the commit message says seven)
- Simulation runner, which could record more runs than it did when the count was uneven
- Count of possible cross-hearing in 2017-2020, reported as 83 and now 82
