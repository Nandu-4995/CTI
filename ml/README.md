# Machine Learning workspace

Layout used by the training pipeline (Phase 3+):

```
ml/
├── datasets/        # CIC-IDS2017 / CSE-CIC-IDS2018 CSVs (git-ignored)
├── preprocessing/   # cleaning, dedup, encoding, feature selection
├── training/        # RF + XGBoost training entrypoints
├── evaluation/      # metrics, confusion matrices, reports
├── explainability/  # SHAP explainer wrappers
└── models/          # serialized artifacts + metadata (git-ignored)
```

## Datasets

Download **CIC-IDS2017** or **CSE-CIC-IDS2018** from the
[CIC website](https://www.unb.ca/cic/datasets/ids-2017.html) and place the
CSV files in `ml/datasets/`. They are ignored by git (large binary-ish data).

Training commands, feature schemas, and evaluation reports are documented in
`docs/ml-pipeline.md` (Phase 3).
