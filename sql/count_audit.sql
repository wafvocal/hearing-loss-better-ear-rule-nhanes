-- Counts the sample a second time, straight from the survey files.
--
-- The package counts the same people in Python. These DuckDB queries
-- apply the rules in docs/ANALYSIS_PLAN.md and docs/NUMBERS.md again, so
-- a counting error in one version shows up as a difference. A rule that
-- both versions misread would pass.
--
-- DuckDB lets a column defined in a SELECT be used later in the same
-- SELECT, and several queries below rely on that.
--
-- scripts/audit_counts.py fills four tables before this script runs:
--   person (survey, id, status, weight, stratum, unit, age, sex, proxy)
--   answer (survey, id, device, tinnitus, infections, frustration)
--   listed (survey, id)                        people in the hearing file
--   reading (survey, id, name, code)           one row per filled cell of
--                                              the 28 columns in use
-- Frustration is filled for the pilot only, while the answers are closed.

-- The ages tested, which differ between the surveys.
CREATE TABLE survey_rule AS
FROM (VALUES
    ('2011-12', 20, 69),
    ('2015-16', 20, 69),
    ('2017-20', 70, 80)
) AS t (survey, youngest, oldest);

-- A person who hears nothing at a tone gets a level 5 dB above the
-- loudest one recorded at that tone in the survey.
CREATE TABLE no_response AS
FROM (VALUES
    ('2011-12', 0.5, 110), ('2011-12', 1.0, 110), ('2011-12', 2.0, 125),
    ('2011-12', 3.0, 125), ('2011-12', 4.0, 125), ('2011-12', 6.0, 125),
    ('2011-12', 8.0, 115),
    ('2015-16', 0.5, 115), ('2015-16', 1.0, 125), ('2015-16', 2.0, 125),
    ('2015-16', 3.0, 125), ('2015-16', 4.0, 125), ('2015-16', 6.0, 125),
    ('2015-16', 8.0, 115),
    ('2017-20', 0.5, 110), ('2017-20', 1.0, 110), ('2017-20', 2.0, 115),
    ('2017-20', 3.0, 115), ('2017-20', 4.0, 115), ('2017-20', 6.0, 110),
    ('2017-20', 8.0, 100)
) AS t (survey, khz, db);

-- The seven tones, the code of each in the column names, and the gap
-- between the ears in dB at which the survey required a retest.
CREATE TABLE tone AS
FROM (VALUES
    (0.5, '500', '5C', 25),
    (1.0, '1K1', '1K1', 25),
    (2.0, '2K', '2K', 40),
    (3.0, '3K', '3K', 40),
    (4.0, '4K', '4K', 40),
    (6.0, '6K', '6K', 40),
    (8.0, '8K', '8K', 40)
) AS t (khz, first_code, retest_code, retest_gap);

-- One row per person, tone and ear. Code 888 means no level was obtained
-- and code 666 means the person gave no response.
CREATE VIEW threshold AS
WITH decibel AS (
    SELECT
        r.survey,
        r.id,
        r.name,
        CASE r.code
            WHEN 888 THEN NULL
            WHEN 666 THEN n.db
            ELSE r.code
        END AS db
    FROM reading AS r
    -- The tone code sits between the four-letter prefix and the ear.
    JOIN tone AS t
        ON substr(r.name, 5, length(r.name) - 5)
        IN (t.first_code, t.retest_code)
    JOIN no_response AS n ON n.survey = r.survey AND n.khz = t.khz
)
SELECT
    p.survey,
    p.id,
    side.ear,
    t.khz,
    t.retest_gap,
    f.db AS first_db,
    a.db AS retest_db,
    coalesce(a.db, f.db) AS db
FROM person AS p
CROSS JOIN tone AS t
CROSS JOIN (VALUES ('R'), ('L')) AS side (ear)
LEFT JOIN decibel AS f
    ON f.survey = p.survey AND f.id = p.id
    AND f.name = 'AUXU' || t.first_code || side.ear
LEFT JOIN decibel AS a
    ON a.survey = p.survey AND a.id = p.id
    AND a.name = 'AUXR' || t.retest_code || side.ear;

-- One row per person and ear. An average needs a level at every tone.
CREATE VIEW ear_level AS
SELECT
    survey,
    id,
    ear,
    CASE WHEN count(db) FILTER (khz <= 3) = 4
        THEN sum(db) FILTER (khz <= 3) / 4.0 END AS low_tones,
    CASE WHEN count(db) FILTER (khz >= 4) = 3
        THEN sum(db) FILTER (khz >= 4) / 3.0 END AS high_tones
FROM threshold
GROUP BY ALL;

-- One row per person, with the better and worse ear. An AMA score needs
-- both ears: 1.5 points per dB above 25 dB, from 0 to 100 points.
CREATE VIEW both_ears AS
SELECT
    survey,
    id,
    CASE WHEN count(low_tones) = 2 THEN min(low_tones) END AS better,
    CASE WHEN count(low_tones) = 2 THEN max(low_tones) END AS worse,
    CASE WHEN count(high_tones) = 2 THEN min(high_tones) END AS high_better,
    CASE WHEN count(high_tones) = 2 THEN max(high_tones) END AS high_worse,
    -- least() and greatest() skip NULL, so a missing level needs a CASE.
    CASE WHEN better IS NOT NULL
        THEN least(greatest(1.5 * (better - 25), 0), 100)
    END AS better_points,
    CASE WHEN worse IS NOT NULL
        THEN least(greatest(1.5 * (worse - 25), 0), 100)
    END AS worse_points,
    (5 * better_points + worse_points) / 6 AS ama_score
FROM ear_level
GROUP BY ALL;

-- One row per person, tone and ear at the four tones of the formula,
-- with the retest rule applied to the first readings.
CREATE VIEW retest AS
SELECT
    mine.survey,
    mine.id,
    mine.first_db - other.first_db AS gap,
    coalesce(gap >= mine.retest_gap, false) AS required,
    required AND mine.retest_db IS NULL AS absent
FROM threshold AS mine
JOIN threshold AS other
    ON other.survey = mine.survey AND other.id = mine.id
    AND other.khz = mine.khz AND other.ear <> mine.ear
WHERE mine.khz <= 3;

-- One row per respondent, with every property that a count needs.
CREATE TABLE study AS
WITH retests AS (
    SELECT
        survey,
        id,
        count(*) FILTER (required) AS required,
        count(*) FILTER (absent) AS absent,
        coalesce(max(gap), 0) >= 50 AS wide_gap
    FROM retest
    GROUP BY ALL
),
recorded AS (
    SELECT DISTINCT survey, id FROM reading
)
SELECT
    p.survey,
    p.id,
    p.weight,
    p.stratum,
    p.unit,
    p.age,
    p.sex = 1 AS male,
    p.status = 2 AS examined,
    examined AND p.age BETWEEN s.youngest AND s.oldest AS in_age_range,
    in_age_range AND l.id IS NOT NULL AS due,
    in_age_range AND r.id IS NOT NULL AS tested,
    in_age_range AND e.worse IS NOT NULL AS complete,
    -- Someone else's answers cannot report a person's frustration.
    complete AND p.proxy IS DISTINCT FROM 1 AS included,
    included AND e.ama_score = 0 AS score_zero,
    e.better,
    e.worse,
    e.better_points <> e.worse_points AS unequal,
    e.high_better,
    e.high_worse,
    e.high_worse IS NOT NULL AS high_tones_known,
    coalesce(a.tinnitus IN (1, 2), false) AS tinnitus_known,
    coalesce(a.device = 1, false) AS device_user,
    a.device IS DISTINCT FROM 2 AS device_or_unknown,
    -- Yes or no; refused and unknown answers become gaps.
    CASE WHEN a.tinnitus IN (1, 2) THEN a.tinnitus = 1 END AS tinnitus,
    CASE WHEN a.infections IN (1, 2) THEN a.infections = 1 END
        AS infections,
    t.required,
    t.absent,
    t.wide_gap,
    -- From 0 (never) to 4 (always). Refused and unknown become gaps.
    CASE WHEN a.frustration BETWEEN 1 AND 5
        THEN 5 - a.frustration END AS frustration
FROM person AS p
JOIN survey_rule AS s USING (survey)
LEFT JOIN answer AS a USING (survey, id)
LEFT JOIN listed AS l USING (survey, id)
LEFT JOIN recorded AS r USING (survey, id)
LEFT JOIN both_ears AS e USING (survey, id)
LEFT JOIN retests AS t USING (survey, id);

-- The people left at each step. Each count includes the ones after it.
CREATE VIEW steps AS
SELECT
    survey,
    count(*) AS in_survey_file,
    count(*) FILTER (examined) AS examined,
    count(*) FILTER (in_age_range) AS in_age_range,
    count(*) FILTER (tested) AS tested,
    count(*) FILTER (complete) AS both_ears_complete,
    count(*) FILTER (included) AS own_answers,
    count(*) FILTER (score_zero) AS score_zero,
    count(*) FILTER (score_zero AND frustration IS NOT NULL) AS question_1,
    count(*) FILTER (
        score_zero AND frustration IS NOT NULL
        AND tinnitus_known AND high_tones_known
    ) AS question_1_adjusted,
    count(*) FILTER (included AND frustration IS NOT NULL) AS question_2
FROM study
GROUP BY survey;

-- The counts behind the plan's rules, among the analysis group (both
-- ears complete, answered themselves) unless the name says otherwise.
CREATE VIEW surveys AS
SELECT
    survey,
    count(*) FILTER (examined) AS examined,
    count(*) FILTER (due) AS due_a_hearing_test,
    count(*) FILTER (complete) AS both_ears_complete,
    count(*) FILTER (included) AS in_analysis_group,
    count(*) FILTER (score_zero) AS score_zero,
    count(*) FILTER (included AND unequal) AS ears_with_unequal_scores,
    count(*) FILTER (included AND (wide_gap OR absent > 0))
        AS possible_cross_hearing,
    count(*) FILTER (included AND worse >= 80 AND better < 35)
        AS worse_ear_80_or_more_and_better_under_35,
    count(*) FILTER (included AND device_user) AS hearing_device_users,
    count(*) FILTER (included AND NOT tinnitus_known) AS tinnitus_unknown,
    count(*) FILTER (included AND NOT high_tones_known)
        AS high_tones_incomplete,
    count(*) FILTER (
        score_zero AND NOT (tinnitus_known AND high_tones_known)
    ) AS score_zero_lost_to_the_adjusted_version,
    sum(required) FILTER (included)::BIGINT AS retests_called_for,
    sum(absent) FILTER (included)::BIGINT AS retests_absent
FROM study
GROUP BY survey;

-- Totals of every value the models use, in the whole analysis group and
-- among people with a score of zero. The second total multiplies each
-- value by the respondent number, so a value that belongs to someone
-- else changes it even when the plain total stays the same.
CREATE VIEW model_inputs AS
WITH value AS (
    UNPIVOT (
        SELECT
            survey,
            id,
            score_zero,
            weight,
            stratum::DOUBLE AS stratum,
            unit::DOUBLE AS unit,
            age::DOUBLE AS age,
            male::INTEGER::DOUBLE AS male,
            better,
            worse,
            high_better,
            high_worse,
            tinnitus::INTEGER::DOUBLE AS tinnitus,
            infections::INTEGER::DOUBLE AS infections,
            device_or_unknown::INTEGER::DOUBLE AS device_or_unknown,
            frustration::DOUBLE AS frustration
        FROM study
        WHERE included
    )
    ON COLUMNS(* EXCLUDE (survey, id, score_zero))
    INTO NAME variable VALUE amount
),
grouped AS (
    SELECT 'in_analysis_group' AS people, * FROM value
    UNION ALL
    SELECT 'score_zero' AS people, * FROM value WHERE score_zero
)
SELECT
    survey,
    people,
    variable,
    -- The gaps were dropped above, so this counts the known values.
    count(amount) AS known,
    sum(amount) AS total,
    sum(amount * id) AS total_by_respondent
FROM grouped
GROUP BY ALL;

-- The pilot's analysis group with a frustration answer.
CREATE VIEW answered AS
FROM study
WHERE survey = '2011-12' AND included AND frustration IS NOT NULL;

CREATE VIEW pilot_answers AS
SELECT
    count(*) AS answered,
    count(*) FILTER (frustration = 0) AS "answered: never",
    count(*) FILTER (frustration = 1) AS "answered: seldom",
    count(*) FILTER (frustration = 2) AS "answered: about half the time",
    count(*) FILTER (frustration = 3) AS "answered: usually",
    count(*) FILTER (frustration = 4) AS "answered: always",
    count(*) FILTER (unequal) AS ears_with_unequal_scores,
    count(*) FILTER (score_zero) AS score_zero,
    count(*) FILTER (score_zero AND frustration >= 1)
        AS score_zero_ever_frustrated,
    count(*) FILTER (score_zero AND frustration >= 2)
        AS score_zero_half_the_time_or_more,
    count(*) FILTER (score_zero AND frustration = 4) AS score_zero_always,
    count(*) FILTER (score_zero AND worse > 15)
        AS above_zero_with_a_15_db_start,
    count(*) FILTER (score_zero AND worse > 15 AND frustration >= 1)
        AS above_zero_with_a_15_db_start_ever_frustrated
FROM answered;

-- Shares of the US population that the pilot represents, from the
-- survey weights.
CREATE VIEW pilot_weighted_shares AS
SELECT
    sum(weight) FILTER (score_zero) / sum(weight) AS score_zero,
    sum(weight) FILTER (score_zero AND frustration >= 1)
        / sum(weight) FILTER (score_zero) AS ever_frustrated_if_score_zero,
    sum(weight) FILTER (NOT score_zero AND frustration >= 1)
        / sum(weight) FILTER (NOT score_zero)
        AS ever_frustrated_if_score_positive,
    sum(weight) FILTER (score_zero AND frustration >= 2)
        / sum(weight) FILTER (score_zero)
        AS half_the_time_or_more_if_score_zero,
    sum(weight) FILTER (NOT score_zero AND frustration >= 2)
        / sum(weight) FILTER (NOT score_zero)
        AS half_the_time_or_more_if_score_positive,
    sum(weight) FILTER (score_zero AND frustration >= 1)
        / sum(weight) FILTER (frustration >= 1)
        AS score_zero_if_ever_frustrated,
    sum(weight) FILTER (score_zero AND frustration >= 2)
        / sum(weight) FILTER (frustration >= 2)
        AS score_zero_if_frustrated_half_the_time_or_more
FROM answered;
