# Data

This project uses nine public files from the National Health and Nutrition Examination Survey, published by the US National Center for Health Statistics. They stay on the local computer and out of the repository.

Running `uv run python scripts/download_data.py` fetches them into `data/nhanes` and checks each one against the checksum in [docs/data_files.json](../docs/data_files.json).

Every script repeats the checksum test before it starts. It then stops if a person is repeated, if a file lists someone outside the demographics file, or if a column holds a value missing from its list in [checks.py](../src/ear_rule/checks.py).

| Survey | Demographics | Hearing questions | Hearing tests |
|---|---|---|---|
| 2011-12 | DEMO_G | AUQ_G | AUX_G |
| 2015-16 | DEMO_I | AUQ_I | AUX_I |
| 2017-March 2020 | P_DEMO | P_AUQ | P_AUX |
