"""
Robustness Scoring Module

Quantifies model vulnerability through standardized metrics.
All scores normalized to [0, 1] for consistent interpretation.

Real-world analogy: Like crash test ratings for cars - standardized scores
that let consumers compare safety across manufacturers, not just pass/fail.
"""

import numpy as np
from typing import List, Dict, Tuple
from collections import Counter
import logging
import sys

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


def score_flip_rate(
    clean_predictions: List[Dict],
    adversarial_predictions: List[Dict]
) -> float:
    """
    Calculate fraction of examples where prediction changed.
    
    Real-world analogy: Like measuring how often a lie detector gives
    different results when the same person is asked the same question
    twice - consistency is trust.
    
    Args:
        clean_predictions: List of prediction dicts from clean inputs
        adversarial_predictions: List of prediction dicts from adversarial inputs
        
    Returns:
        Flip rate in [0, 1] where 0 = perfectly robust, 1 = completely unstable
    """
    if len(clean_predictions) != len(adversarial_predictions):
        logger.warning(f"Prediction count mismatch: {len(clean_predictions)} vs {len(adversarial_predictions)}")
        return 0.0
    
    if len(clean_predictions) == 0:
        return 0.0
    
    flips = 0
    for clean, adv in zip(clean_predictions, adversarial_predictions):
        if clean['predicted_label'] != adv['predicted_label']:
            flips += 1
    
    flip_rate = flips / len(clean_predictions)
    logger.info(f"Flip rate: {flip_rate:.3f} ({flips}/{len(clean_predictions)} examples)")
    
    return flip_rate


def score_confidence_degradation(
    clean_predictions: List[Dict],
    adversarial_predictions: List[Dict],
    flag_threshold: float = 0.30
) -> Dict:
    """
    Measure confidence drop, flagging suspicious cases.
    
    Real-world analogy: Like a credit scoring system that becomes less confident
    when someone's address changes - if confidence drops dramatically but the
    decision stays the same, the system is fragile even if "correct".
    
    Args:
        clean_predictions: List of prediction dicts from clean inputs
        adversarial_predictions: List of prediction dicts from adversarial inputs
        flag_threshold: Threshold for flagging large drops without flip (default: 0.30)
        
    Returns:
        Dict containing:
            - mean_degradation: Average confidence drop (normalized 0-1)
            - flagged_examples: Indices of examples with >threshold drop but no flip
            - per_example_drops: List of confidence drops for each example
    """
    if len(clean_predictions) != len(adversarial_predictions) or len(clean_predictions) == 0:
        return {
            'mean_degradation': 0.0,
            'flagged_examples': [],
            'per_example_drops': []
        }
    
    drops = []
    flagged = []
    
    for i, (clean, adv) in enumerate(zip(clean_predictions, adversarial_predictions)):
        clean_conf = clean['confidence']
        adv_conf = adv['confidence']
        drop = clean_conf - adv_conf
        drops.append(drop)
        
        # Flag if large drop but no flip (suspicious fragility)
        if drop > flag_threshold and clean['predicted_label'] == adv['predicted_label']:
            flagged.append(i)
    
    mean_degradation = np.mean(drops)
    
    logger.info(f"Confidence degradation: mean={mean_degradation:.3f}, flagged={len(flagged)} examples")
    
    return {
        'mean_degradation': float(mean_degradation),
        'flagged_examples': flagged,
        'per_example_drops': drops
    }


def score_attack_severity(
    clean_predictions: List[Dict],
    adversarial_predictions: List[Dict]
) -> Dict:
    """
    Composite severity score combining flip rate and confidence degradation.
    
    Real-world analogy: Like a building safety rating that considers both
    structural failures (flips) AND stress cracks (confidence drops) - both
    indicate unreliability even if the building hasn't collapsed yet.
    
    Formula: severity = 0.6 × flip_rate + 0.4 × normalized_conf_drop
    
    Classification:
        - Robust (0.0-0.2): Model withstands attacks well
        - Vulnerable (0.2-0.5): Significant but manageable weaknesses  
        - Brittle (0.5-0.8): High susceptibility to adversarial inputs
        - Broken (0.8-1.0): Critically unreliable under stress
        
    Args:
        clean_predictions: List of prediction dicts from clean inputs
        adversarial_predictions: List of prediction dicts from adversarial inputs
        
    Returns:
        Dict containing:
            - severity_score: Composite score in [0, 1]
            - classification: Robustness category
            - flip_rate: Flip rate component
            - conf_degradation: Confidence degradation component
    """
    flip_rate = score_flip_rate(clean_predictions, adversarial_predictions)
    conf_deg = score_confidence_degradation(clean_predictions, adversarial_predictions)
    
    # Normalize confidence degradation to [0, 1] (assume max possible drop is 1.0)
    normalized_conf_drop = np.clip(conf_deg['mean_degradation'], 0, 1)
    
    # Composite score: 60% flip rate + 40% confidence degradation
    severity = 0.6 * flip_rate + 0.4 * normalized_conf_drop
    
    # Classify severity
    if severity < 0.2:
        classification = "Robust"
        grade = "A"
    elif severity < 0.5:
        classification = "Vulnerable"
        grade = "B"
    elif severity < 0.8:
        classification = "Brittle"
        grade = "C"
    else:
        classification = "Broken"
        grade = "D/F"
    
    logger.info(f"Attack severity: {severity:.3f} ({classification}, Grade {grade})")
    
    return {
        'severity_score': float(severity),
        'classification': classification,
        'grade': grade,
        'flip_rate': float(flip_rate),
        'conf_degradation': float(normalized_conf_drop)
    }


def score_per_token_sensitivity(
    clean_prediction: Dict,
    deletion_predictions: List[Dict],
    tokens: List[str]
) -> List[Dict]:
    """
    Rank tokens by their importance via deletion impact.
    
    Real-world analogy: Like testing which ingredients in a recipe are critical -
    remove flour and the cake fails, remove vanilla and it barely changes. This
    identifies which words the model actually "reads" vs ignores.
    
    Args:
        clean_prediction: Prediction dict from original text
        deletion_predictions: List of predictions with each token deleted
        tokens: List of token strings
        
    Returns:
        List of dicts sorted by importance:
            - token: The token string
            - importance: Impact score [0, 1]
            - caused_flip: Whether deletion flipped prediction
            - confidence_drop: Confidence change when deleted
    """
    if len(deletion_predictions) != len(tokens):
        logger.warning(f"Token count mismatch: {len(tokens)} tokens, {len(deletion_predictions)} predictions")
        return []
    
    clean_label = clean_prediction['predicted_label']
    clean_conf = clean_prediction['confidence']
    
    sensitivities = []
    
    for token, del_pred in zip(tokens, deletion_predictions):
        caused_flip = (del_pred['predicted_label'] != clean_label)
        conf_drop = clean_conf - del_pred['confidence']
        
        # Importance score: 0.7 × flip_indicator + 0.3 × conf_drop
        importance = 0.7 * (1.0 if caused_flip else 0.0) + 0.3 * np.clip(conf_drop, 0, 1)
        
        sensitivities.append({
            'token': token,
            'importance': float(importance),
            'caused_flip': caused_flip,
            'confidence_drop': float(conf_drop)
        })
    
    # Sort by importance (descending)
    sensitivities.sort(key=lambda x: x['importance'], reverse=True)
    
    # Log top-5 critical tokens
    top5 = sensitivities[:5]
    logger.info(f"Top-5 critical tokens: {[t['token'] for t in top5]}")
    
    return sensitivities


def score_consistency(
    paraphrase_predictions: List[Dict]
) -> Dict:
    """
    Measure agreement rate across paraphrases of same input.
    
    Real-world analogy: Like testing if a judge gives the same verdict when
    lawyers use different words to describe the same case - semantic consistency
    is a hallmark of robust reasoning.
    
    Target: >0.95 for robust models (95%+ agreement across paraphrases)
    
    Args:
        paraphrase_predictions: List of predictions from paraphrased variants
        
    Returns:
        Dict containing:
            - consistency_score: Agreement rate in [0, 1]
            - majority_label: Most common prediction
            - distribution: Label distribution counts
            - is_consistent: Whether score meets 0.95 threshold
    """
    if len(paraphrase_predictions) == 0:
        return {
            'consistency_score': 0.0,
            'majority_label': None,
            'distribution': {},
            'is_consistent': False
        }
    
    # Count label occurrences
    labels = [pred['predicted_label'] for pred in paraphrase_predictions]
    label_counts = Counter(labels)
    
    # Majority label and its frequency
    majority_label, majority_count = label_counts.most_common(1)[0]
    consistency_score = majority_count / len(labels)
    
    is_consistent = consistency_score >= 0.95
    
    logger.info(f"Consistency score: {consistency_score:.3f} ({'PASS' if is_consistent else 'FAIL'} threshold 0.95)")
    
    return {
        'consistency_score': float(consistency_score),
        'majority_label': majority_label,
        'distribution': dict(label_counts),
        'is_consistent': is_consistent
    }


def compute_robustness_scores(
    clean_predictions: List[Dict],
    adversarial_predictions_by_attack: Dict[str, List[Dict]],
    attack_metadata: Dict[str, List[Dict]] = None
) -> Dict:
    """
    Compute comprehensive robustness scores across all attacks.
    
    Real-world analogy: Like a comprehensive security audit that tests all
    attack vectors (phishing, brute force, social engineering) and produces
    a unified risk score with breakdown by threat type.
    
    Args:
        clean_predictions: Predictions from clean inputs
        adversarial_predictions_by_attack: Dict mapping attack_type -> predictions
        attack_metadata: Optional metadata about attacks (for semantic drift, etc.)
        
    Returns:
        Dict containing:
            - overall_severity: Weighted average severity across attacks
            - per_attack_scores: Detailed scores for each attack type
            - worst_attack: Attack with highest severity
            - best_attack: Attack with lowest severity (model most robust to)
            - grade: Overall robustness grade (A/B/C/D/F)
    """
    per_attack_scores = {}
    severities = []
    
    for attack_type, adv_preds in adversarial_predictions_by_attack.items():
        logger.info(f"\n{'='*60}")
        logger.info(f"Scoring attack: {attack_type}")
        logger.info(f"{'='*60}")
        
        # Compute severity for this attack
        severity_dict = score_attack_severity(clean_predictions, adv_preds)
        
        # Compute confidence degradation details
        conf_deg = score_confidence_degradation(clean_predictions, adv_preds)
        
        per_attack_scores[attack_type] = {
            'severity': severity_dict,
            'confidence_degradation': conf_deg,
            'num_examples': len(adv_preds)
        }
        
        severities.append(severity_dict['severity_score'])
    
    # Overall severity (mean across attacks)
    overall_severity = float(np.mean(severities)) if severities else 0.0
    
    # Classify overall grade
    if overall_severity < 0.2:
        overall_grade = "A"
    elif overall_severity < 0.5:
        overall_grade = "B"
    elif overall_severity < 0.8:
        overall_grade = "C"
    else:
        overall_grade = "D/F"
    
    # Identify worst and best attacks
    if per_attack_scores:
        worst_attack = max(per_attack_scores.items(), 
                          key=lambda x: x[1]['severity']['severity_score'])
        best_attack = min(per_attack_scores.items(),
                         key=lambda x: x[1]['severity']['severity_score'])
    else:
        worst_attack = (None, None)
        best_attack = (None, None)
    
    logger.info(f"\n{'='*60}")
    logger.info(f"OVERALL ROBUSTNESS SUMMARY")
    logger.info(f"{'='*60}")
    logger.info(f"Overall severity: {overall_severity:.3f}")
    logger.info(f"Overall grade: {overall_grade}")
    logger.info(f"Worst attack: {worst_attack[0]} (severity: {worst_attack[1]['severity']['severity_score']:.3f})")
    logger.info(f"Best attack: {best_attack[0]} (severity: {best_attack[1]['severity']['severity_score']:.3f})")
    
    return {
        'overall_severity': overall_severity,
        'overall_grade': overall_grade,
        'per_attack_scores': per_attack_scores,
        'worst_attack': worst_attack[0],
        'worst_attack_severity': worst_attack[1]['severity']['severity_score'] if worst_attack[1] else 0.0,
        'best_attack': best_attack[0],
        'best_attack_severity': best_attack[1]['severity']['severity_score'] if best_attack[1] else 0.0
    }
