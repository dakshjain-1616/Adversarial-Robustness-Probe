# Usage Examples for Adversarial Robustness Probe

This document provides comprehensive examples for using `adv_probe` across different scenarios, models, and attack types.

---

## Table of Contents
1. [Text Classification Examples](#text-classification-examples)
2. [Natural Language Inference (NLI) Examples](#natural-language-inference-nli-examples)
3. [Named Entity Recognition (NER) Examples](#named-entity-recognition-ner-examples)
4. [Image Classification Examples](#image-classification-examples)
5. [Multi-Attack Analysis](#multi-attack-analysis)
6. [Comparative Model Benchmarking](#comparative-model-benchmarking)
7. [Advanced Configurations](#advanced-configurations)

---

## Text Classification Examples

### Example 1: Basic Sentiment Analysis with Typo Attack

Test a sentiment model's robustness against common typing errors.

```bash
python src/cli.py \
  --model distilbert-base-uncased-finetuned-sst-2-english \
  --task sentiment \
  --input data/sentiment_examples.txt \
  --attacks typo \
  --intensity medium \
  --output reports/sentiment_typo_report.html
```

**What to Expect:**
- Flip rate typically > 0.15 (typos change predictions in 15%+ of cases)
- Critical tokens like "not", "great", "terrible" will be highlighted
- Robustness grade: C-D range

**Use Case:** Evaluate if your sentiment classifier can handle user-generated content with typos (social media, reviews).

---

### Example 2: Sentiment Analysis with Character Noise Attack

Test robustness against homoglyphs and zero-width character injections.

```bash
python src/cli.py \
  --model distilbert-base-uncased-finetuned-sst-2-english \
  --task sentiment \
  --input data/sentiment_examples.txt \
  --attacks character_noise \
  --intensity high \
  --output reports/sentiment_homoglyph_report.html \
  --explain
```

**What to Expect:**
- Flip rate typically > 0.50 (highly effective attack)
- Tokenizer-boundary sensitivity failure mode detected
- Plain-English explanations for each failure

**Use Case:** Critical for security-sensitive applications where adversaries might use homoglyphs to evade detection.

---

### Example 3: Sentiment Analysis - Paraphrase Consistency

Evaluate if a model gives consistent predictions across paraphrased inputs.

```bash
python src/cli.py \
  --model distilbert-base-uncased-finetuned-sst-2-english \
  --task sentiment \
  --input data/sentiment_examples.txt \
  --attacks paraphrase \
  --intensity medium \
  --output reports/sentiment_paraphrase_report.html \
  --top_k 15
```

**What to Expect:**
- Consistency score typically < 0.80
- Formal/informal register shifts dominate failures
- Top 15 most inconsistent examples flagged

**Use Case:** Ensure your model isn't overfitting to specific phrasings and can generalize across writing styles.

---

## Natural Language Inference (NLI) Examples

### Example 4: NLI Model with Structural Attack

Test if prefix injection can manipulate NLI predictions.

```bash
python src/cli.py \
  --model bert-base-uncased-mnli \
  --task nli \
  --input data/nli_examples.csv \
  --attacks structural \
  --intensity high \
  --output reports/nli_structural_report.html \
  --explain \
  --causal
```

**What to Expect:**
- Flip rate typically > 0.30 (prefix injection highly effective)
- Prefix dominance failure mode detected
- Decision boundary analysis shows minimum attack intensity needed

**Use Case:** Critical for production NLI systems where adversaries might craft misleading contexts.

---

### Example 5: NLI Model with Semantic Drift Attack

Track confidence degradation as semantic meaning gradually shifts.

```bash
python src/cli.py \
  --model bert-base-uncased-mnli \
  --task nli \
  --input data/nli_examples.csv \
  --attacks semantic_drift \
  --intensity medium \
  --output reports/nli_semantic_drift_report.html \
  --top_k 5
```

**What to Expect:**
- Stability curve breaks before semantic distance = 0.4
- Top 5 most unstable examples visualized
- Tipping points identified per example

**Use Case:** Understand at what point semantic changes cause model confidence to collapse.

---

## Named Entity Recognition (NER) Examples

### Example 6: NER Model with Deletion Attack

Test entity extraction robustness when tokens are deleted.

```bash
python src/cli.py \
  --model dslim/bert-base-NER \
  --task ner \
  --input data/ner_examples.txt \
  --attacks deletion \
  --intensity medium \
  --output reports/ner_deletion_report.html \
  --explain
```

**What to Expect:**
- Entity masking variants highlight critical context dependencies
- Token sensitivity heatmaps show which words are critical for entity detection
- Stopword-only variants test robustness to content removal

**Use Case:** Evaluate if your NER system can handle incomplete or noisy text inputs.

---

### Example 7: NER Model - Comprehensive Multi-Attack Test

```bash
python src/cli.py \
  --model dslim/bert-base-NER \
  --task ner \
  --input data/ner_examples.txt \
  --attacks typo,deletion,character_noise \
  --intensity medium \
  --output reports/ner_multi_attack_report.html \
  --top_k 20 \
  --threshold 0.15
```

**What to Expect:**
- Vulnerability leaderboard ranking typo, deletion, and character noise attacks
- 20 most vulnerable examples highlighted
- Only failures with severity > 0.15 flagged

**Use Case:** Get a comprehensive robustness profile with multiple realistic attack vectors.

---

## Image Classification Examples

### Example 8: Image Classification with FGSM Attack

Test vision model robustness against gradient-based adversarial examples.

```bash
python src/cli.py \
  --model resnet18 \
  --task image_classification \
  --input data/images/ \
  --attacks pixel_noise \
  --intensity medium \
  --output reports/resnet_fgsm_report.html \
  --modality vision
```

**What to Expect:**
- Flip rate typically > 0.40 with FGSM ε=0.05
- Attack success matrix shows per-class vulnerabilities
- Robustness grade: D-F range

**Use Case:** Essential for security-critical vision applications (autonomous vehicles, medical imaging).

---

### Example 9: Image Classification with Multiple Pixel Attacks

```bash
python src/cli.py \
  --model resnet50 \
  --task image_classification \
  --input data/imagenet_mini/ \
  --attacks pixel_noise \
  --intensity high \
  --output reports/resnet50_pixel_attacks_report.html \
  --modality vision \
  --top_k 25
```

**What to Expect:**
- Tests FGSM, Gaussian noise, JPEG artifacts, occlusions, and color jitter
- Top 25 most vulnerable images highlighted
- Comparative severity scores across attack types

**Use Case:** Comprehensive robustness assessment for production vision models.

---

## Multi-Attack Analysis

### Example 10: Complete Robustness Profile (All Attacks)

Run all 7 attack types to generate a comprehensive robustness report.

```bash
python src/cli.py \
  --model distilbert-base-uncased-finetuned-sst-2-english \
  --task sentiment \
  --input data/sentiment_examples.txt \
  --attacks all \
  --intensity medium \
  --output reports/comprehensive_report.html \
  --explain \
  --causal \
  --top_k 10 \
  --seed 42
```

**What to Expect:**
- Robustness radar chart showing weaknesses across all attack vectors
- Vulnerability leaderboard ranking all 7 attacks by severity
- Decision boundary analysis for top-10 failures
- Reproducible results with fixed seed
- `attack_log.jsonl` saved for inspection

**Use Case:** Full due diligence before deploying a model to production.

---

### Example 11: Targeted Attack Combination

Focus on the most realistic attack vectors for a specific use case.

```bash
python src/cli.py \
  --model roberta-base-sentiment \
  --task sentiment \
  --input data/user_reviews.csv \
  --attacks typo,paraphrase,deletion \
  --intensity low \
  --output reports/realistic_attacks_report.html \
  --threshold 0.1 \
  --top_k 50
```

**What to Expect:**
- Lower intensity simulates natural user variations (not adversarial)
- 50 most sensitive examples identified
- Lower threshold (0.1) flags even minor vulnerabilities

**Use Case:** Quality assurance for customer-facing applications with organic user inputs.

---

## Comparative Model Benchmarking

### Example 12: Compare Two Models on Same Dataset

Benchmark your model against a baseline or competing architecture.

```bash
python src/cli.py \
  --model distilbert-base-uncased-finetuned-sst-2-english \
  --compare roberta-base-sentiment \
  --task sentiment \
  --input data/sentiment_examples.txt \
  --attacks all \
  --intensity medium \
  --output reports/model_comparison_report.html \
  --explain
```

**What to Expect:**
- Side-by-side robustness radar charts
- Comparative vulnerability leaderboards
- Differential failure analysis (attacks that work on Model A but not B)
- Plain-English explanations of comparative weaknesses

**Use Case:** Model selection for deployment - choose the more robust architecture.

---

## Advanced Configurations

### Example 13: High-Threshold Security Audit

Only flag critical vulnerabilities for security review.

```bash
python src/cli.py \
  --model bert-base-uncased-classification \
  --task classification \
  --input data/security_critical_inputs.txt \
  --attacks structural,character_noise,semantic_drift \
  --intensity high \
  --threshold 0.5 \
  --top_k 5 \
  --output reports/security_audit_report.html \
  --explain \
  --causal
```

**What to Expect:**
- Only severe failures (severity > 0.5) reported
- Top 5 most critical vulnerabilities with decision boundaries
- Focused on attacks relevant to adversarial manipulation

**Use Case:** Pre-deployment security audit for high-stakes applications.

---

### Example 14: Low-Intensity Regression Testing

Catch regressions in robustness during model updates.

```bash
python src/cli.py \
  --model my_model_v2 \
  --task sentiment \
  --input data/robustness_test_suite.txt \
  --attacks all \
  --intensity low \
  --output reports/regression_test_v2.html \
  --seed 42
```

**What to Expect:**
- Low intensity provides stable baseline for comparison across versions
- Fixed seed ensures reproducible results
- Compare against previous version's report to detect regressions

**Use Case:** CI/CD robustness testing - ensure model updates don't degrade robustness.

---

### Example 15: Minimal Report for Quick Checks

Fast robustness spot-check during development.

```bash
python src/cli.py \
  --model distilbert-base-uncased-finetuned-sst-2-english \
  --task sentiment \
  --input data/small_sample.txt \
  --attacks typo \
  --intensity medium \
  --output reports/quick_check.html \
  --top_k 3
```

**What to Expect:**
- Fast execution on small sample
- Only 3 failures highlighted
- Single attack type for quick iteration

**Use Case:** Rapid prototyping and debugging during model development.

---

## Input Format Examples

### Text File Format (.txt)

```
This movie was absolutely fantastic!
The service was terrible and slow.
I'm not sure if I liked it or not.
```

One example per line. Works for sentiment, classification, and NER tasks.

---

### CSV File Format (.csv)

```csv
text,label
"This product exceeded expectations",positive
"Worst purchase I've ever made",negative
"It's okay, nothing special",neutral
```

Specify text column with `--text_column text` flag if needed.

---

### Image Folder Structure

```
data/images/
├── cat/
│   ├── cat001.jpg
│   ├── cat002.jpg
├── dog/
│   ├── dog001.jpg
│   ├── dog002.jpg
```

Folder names represent class labels.

---

## Tips for Effective Testing

1. **Start Small**: Use `--attacks typo` with a small dataset to validate setup
2. **Use Seeds**: Always set `--seed 42` for reproducible experiments
3. **Enable Explanations**: Add `--explain` for stakeholder-friendly reports
4. **Intensity Mapping**:
   - `low`: Subtle perturbations (natural variations)
   - `medium`: Moderate attacks (realistic adversarial)
   - `high`: Aggressive attacks (stress testing)
4. **Causal Analysis**: Add `--causal` only for top failures (computationally expensive)
5. **Compare Baselines**: Use `--compare` to justify model selection decisions

---

## Troubleshooting

**Issue**: Model fails to load
- **Solution**: Ensure HuggingFace model name is correct or path exists

**Issue**: Out of memory errors
- **Solution**: Reduce batch size in loader.py or use smaller sample dataset

**Issue**: No flips detected
- **Solution**: Increase `--intensity` or try different attack types

**Issue**: Report doesn't render
- **Solution**: Open HTML in modern browser (Chrome, Firefox, Safari)

---

## Citation

If you use these examples in your research or testing, please cite the tool:

```
@software{adv_probe2024,
  title={Adversarial Robustness Probe: Systematic Stress-Testing for ML Models},
  author={AdversarialRobustnessProbe Contributors},
  year={2024}
}
```
