"""
Adversarial Robustness Probe (adv_probe)

A production-grade tool for systematic stress-testing of NLP and vision models
against adversarial inputs. Measures robustness degradation, identifies failure
patterns, and provides actionable remediation guidance.

Modules:
    - loader: Model loading and inference hooks
    - attack_generator: Seven attack types (typo, paraphrase, noise, etc.)
    - robustness_scorer: Flip rate, confidence degradation, consistency metrics
    - failure_analyzer: Pattern clustering, decision boundary detection
    - visualizer: Radar charts, heatmaps, stability curves
    - report_generator: Self-contained HTML reports
    - cli: Command-line interface
"""

__version__ = "1.0.0"
__all__ = [
    "loader",
    "attack_generator",
    "robustness_scorer",
    "failure_analyzer",
    "visualizer",
    "report_generator",
    "cli"
]
