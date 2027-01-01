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
- Page of earlier studies, with six added, including a 1998 proposal to change both the start and the ear weight

### Changed

- Main test now lets the AMA score follow a curve
- Conclusions about the ear weight now rest on a test that allows any starting level
- Main question is now whether frustration begins below 25 dB, and the ear weight is second
- Plan now asks what the score misses, in three questions, with the zero-score test still the main one
- Combined surveys now use Welch-Satterthwaite degrees of freedom
- Ruling out a worse-ear share of 0.35 is now reported as that alone, where it used to read as support for 5:1

### Fixed

- Pilot intervals, which were too narrow
- Data loader, which a renamed file could have bypassed
- Two rows of the decision table that could give a confident wrong conclusion
- Pilot value for the flexible test, reported as 2.07 and now 1.12
- Nine unknown answers on tinnitus or hearing devices that were counted as no (the commit message says seven)
- Simulation runner, which could record more runs than it did when the count was uneven
- Count of possible cross-hearing in 2017-2020, reported as 83 and now 82
