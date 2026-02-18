# Adversarial Probe

A systematic stress-testing tool for NLP and vision models against adversarial inputs. Built by [NEO](https://heyneo.so/).

---

## Overview

ML models that perform well on clean benchmarks often fail unpredictably on minor input variations — typos, paraphrasing, pixel noise, or deliberate perturbations. adv_probe helps you find those failures before they reach production.

It runs models through 7 attack types, measures how often predictions flip, identifies which tokens or pixels are most responsible, and produces a reproducible HTML report you can share with engineering or compliance teams.

Supports NLP models via HuggingFace and vision models via torchvision. All inference is local — no external API calls after the initial model download.

---

## Installation

```bash
git clone https://github.com/your-org/AdversarialRobustnessProbe.git
cd AdversarialRobustnessProbe
pip install -r requirements.txt

# Or install as a package
pip install .
```

Requires Python 3.8+. GPU recommended; CPU supported.

---

## Usage

```bash
# Test a sentiment model against typos
python src/cli.py \
  --model distilbert-base-uncased-finetuned-sst-2-english \
  --task sentiment \
  --input data/sentiment_examples.txt \
  --attacks typo \
  --intensity medium \
  --output reports/sentiment_typo_report.html

# Test an image classifier against pixel noise
python src/cli.py \
  --model resnet18 \
  --task image_classification \
  --input data/images/ \
  --attacks pixel_noise \
  --intensity medium \
  --output reports/resnet_fgsm_report.html \
  --modality vision

# Full multi-attack analysis with explanations and decision boundary localization
python src/cli.py \
  --model distilbert-base-uncased-finetuned-sst-2-english \
  --task sentiment \
  --input data/sentiment_examples.txt \
  --attacks all \
  --intensity medium \
  --output reports/comprehensive_report.html \
  --explain \
  --causal \
  --seed 42
```

---

## CLI Reference

| Flag | Default | Description |
|------|---------|-------------|
| `--model` | required | HuggingFace model name or local path |
| `--task` | required | `sentiment`, `nli`, `ner`, `classification`, `image_classification` |
| `--input` | required | Path to `.txt`, `.csv`, or image folder |
| `--attacks` | `all` | Comma-separated attack types or `all` |
| `--intensity` | `medium` | `low`, `medium`, or `high` |
| `--output` | `report.html` | Output path (`.html`) |
| `--explain` | `False` | Add plain-English failure explanations to the report |
| `--causal` | `False` | Run decision boundary localization (slower) |
| `--compare` | `None` | Second model path/name for side-by-side benchmarking |
| `--modality` | `text` | `text` or `vision` |
| `--seed` | `42` | Random seed for reproducibility |

---

## Attack Types

**Text**

| Attack | What it does |
|--------|-------------|
| Typo | Character swaps, drops, insertions, repeats |
| Paraphrase | Synonym substitution, syntactic restructuring, register shifts |
| Character Noise | Homoglyphs, zero-width characters, case flipping |
| Deletion | Token/sentence deletion, entity masking, stopword-only variants |
| Semantic Drift | Incremental word-level perturbations with confidence tracking |
| Structural | Prefix/suffix injection, label word injection, context flooding |

**Vision**

| Attack | What it does |
|--------|-------------|
| Pixel Noise | FGSM (ε=0.01/0.05/0.1), Gaussian noise, JPEG artifacts, occlusions, color jitter |

---

## Robustness Grades

Grades are based on the flip rate — the proportion of inputs where the model's prediction changes under attack.

| Grade | Flip Rate | Interpretation |
|-------|-----------|----------------|
| A | 0.0 – 0.2 | Model withstands attacks well |
| B | 0.2 – 0.5 | Significant but manageable weaknesses |
| C | 0.5 – 0.8 | High susceptibility to adversarial inputs |
| D/F | 0.8 – 1.0 | Critically unreliable under stress |

---

## Output

- `report.html` — self-contained interactive report with radar charts, heatmaps, and an attack success matrix
- `attack_log.jsonl` — exact perturbations applied to each input, for reproducibility and auditing

Batch inference handles 100+ examples × 7 attacks in under 10 minutes on CPU, under 5 minutes on GPU.

---

## Common Use Cases

**Security red teaming** — test content moderation models against homoglyphs and character substitutions before deployment.

**Model selection** — compare robustness profiles of candidate models with `--compare` to make evidence-based decisions.

**Regulatory compliance** — generate reproducible, auditable reports with plain-English explanations for FDA, financial, or legal review.

**CI/CD regression testing** — catch robustness degradation during model updates using the `--compare` flag in your pipeline.

**Pre-deployment risk assessment** — quantify worst-case failure rates and identify high-risk input patterns with `--causal`.

For 15+ detailed usage scenarios, see [examples.md](examples.md).

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Model fails to load | Verify the HuggingFace model name or check that the local path exists |
| Out of memory | Reduce batch size in `src/loader.py` or use a smaller dataset sample |
| No prediction flips | Increase `--intensity` or try different attack types |
| Report doesn't render | Open in a modern browser (Chrome, Firefox, Safari) |

---

## Contributing

Bug fixes, new attack types, and feature enhancements are welcome. Please open an issue or pull request.

---

## License

MIT — see LICENSE for details.

---

Built by [NEO](https://heyneo.so/)