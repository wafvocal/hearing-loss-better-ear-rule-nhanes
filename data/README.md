# Data

This project uses twelve public files from the National Health and Nutrition Examination Survey, published by the US National Center for Health Statistics. They stay on the local computer and out of the repository.

Running `uv run python scripts/download_data.py` fetches them into `data/nhanes` and checks each one against the checksum in [docs/data_files.json](../docs/data_files.json).

The sample is counted twice from these files. The package counts it in Python, and [count_audit.sql](../sql/count_audit.sql) counts it again with DuckDB, using settings typed again from the analysis plan. For every value the models use, such as hearing levels, sex and survey weights, both versions also count the known values and add them up twice, once weighted by respondent number. They agree on all 296 figures that need no closed answer, and some of these repeat the same count under two names.

Two limits remain for this check. The questionnaires of the later surveys pass through the same locked reader in both versions. Both versions also come from the same author, so a rule misread in the plan would pass. The comparison needs the survey files, so it runs on the author's computer, while the automated checks on GitHub use invented files.

Every script in `scripts/` that writes results repeats the checksum test before it starts. It then stops if a person is repeated, if a file lists someone outside the demographics file, or if a column holds a value missing from its list in [checks.py](../src/ear_rule/checks.py).

| Survey | Demographics | Hearing questions | Hearing tests | Depression |
|---|---|---|---|---|
| 2011-12 | DEMO_G | AUQ_G | AUX_G | DPQ_G |
| 2015-16 | DEMO_I | AUQ_I | AUX_I | DPQ_I |
| 2017-March 2020 | P_DEMO | P_AUQ | P_AUX | P_DPQ |
