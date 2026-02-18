"""
Visualization Module

Generates five key visualizations for robustness analysis.

Real-world analogy: Like medical imaging (X-ray, MRI, CT scan) - each view
reveals different aspects of the problem, together giving complete diagnosis.
"""

import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
from typing import List, Dict, Optional
import io
import base64
import logging
import sys

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

# Set style
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (10, 6)
plt.rcParams['font.size'] = 10


def create_robustness_radar_chart(
    per_attack_scores: Dict,
    comparison_scores: Optional[Dict] = None
) -> str:
    """
    Create hexagonal radar chart showing robustness across attack types.
    
    Real-world analogy: Like a nutrition label's radar chart - instantly
    shows which dimensions are strong vs weak, easier than reading numbers.
    
    Args:
        per_attack_scores: Scores per attack type
        comparison_scores: Optional scores for comparison model
        
    Returns:
        Base64-encoded PNG image
    """
    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(projection='polar'))
    
    # Extract attack types and robustness scores (1 - severity for radar)
    attack_types = list(per_attack_scores.keys())
    robustness_scores = [1 - per_attack_scores[a]['severity']['severity_score'] 
                        for a in attack_types]
    
    # Angles for each attack
    angles = np.linspace(0, 2 * np.pi, len(attack_types), endpoint=False).tolist()
    robustness_scores += robustness_scores[:1]  # Close the plot
    angles += angles[:1]
    
    # Plot primary model
    ax.plot(angles, robustness_scores, 'o-', linewidth=2, label='Model', color='#2E86AB')
    ax.fill(angles, robustness_scores, alpha=0.25, color='#2E86AB')
    
    # Plot comparison if provided
    if comparison_scores:
        comp_robustness = [1 - comparison_scores[a]['severity']['severity_score'] 
                          for a in attack_types]
        comp_robustness += comp_robustness[:1]
        ax.plot(angles, comp_robustness, 'o-', linewidth=2, label='Comparison', 
                color='#A23B72', linestyle='--')
        ax.fill(angles, comp_robustness, alpha=0.15, color='#A23B72')
    
    # Customize
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(attack_types, size=10)
    ax.set_ylim(0, 1)
    ax.set_yticks([0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_yticklabels(['0.2', '0.4', '0.6', '0.8', '1.0'], size=8)
    ax.set_title('Robustness Radar Chart\n(Distance from center = Robustness)', 
                 size=14, pad=20)
    ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.0))
    ax.grid(True)
    
    # Convert to base64
    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
    buf.seek(0)
    img_base64 = base64.b64encode(buf.read()).decode('utf-8')
    plt.close()
    
    logger.info("Generated robustness radar chart")
    return img_base64


def create_confidence_degradation_curve(
    per_attack_scores: Dict
) -> str:
    """
    Plot confidence vs attack intensity.
    
    Real-world analogy: Like a stress-strain curve in materials testing -
    shows how confidence degrades as pressure increases, revealing brittleness.
    """
    fig, ax = plt.subplots(figsize=(10, 6))
    
    attack_types = list(per_attack_scores.keys())
    
    for attack_type in attack_types:
        scores = per_attack_scores[attack_type]
        # Simulated intensity curve (in real implementation, would track per-intensity)
        intensities = ['low', 'medium', 'high']
        confidences = [
            1.0,  # Clean
            1.0 - scores['severity']['conf_degradation'] * 0.5,  # Medium
            1.0 - scores['severity']['conf_degradation']  # High
        ]
        
        ax.plot([0, 1, 2], confidences, marker='o', label=attack_type, linewidth=2)
    
    # Mark flip threshold
    ax.axhline(y=0.5, color='red', linestyle='--', alpha=0.5, label='Flip Threshold')
    
    ax.set_xlabel('Attack Intensity', fontsize=12)
    ax.set_ylabel('Mean Confidence', fontsize=12)
    ax.set_title('Confidence Degradation Curve', fontsize=14)
    ax.set_xticks([0, 1, 2])
    ax.set_xticklabels(['Clean', 'Medium', 'High'])
    ax.set_ylim(0, 1.1)
    ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
    ax.grid(True, alpha=0.3)
    
    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
    buf.seek(0)
    img_base64 = base64.b64encode(buf.read()).decode('utf-8')
    plt.close()
    
    logger.info("Generated confidence degradation curve")
    return img_base64


def create_token_sensitivity_heatmap(
    token_sensitivities: List[Dict],
    max_tokens: int = 50
) -> str:
    """
    Visualize per-token deletion impact.
    
    Real-world analogy: Like a heat map of building structural points -
    red = critical load-bearing, blue = decorative only.
    """
    if not token_sensitivities:
        # Return empty placeholder
        fig, ax = plt.subplots(figsize=(10, 2))
        ax.text(0.5, 0.5, 'No token sensitivity data available', 
                ha='center', va='center', fontsize=12)
        ax.axis('off')
    else:
        # Limit to top tokens
        tokens = [t['token'] for t in token_sensitivities[:max_tokens]]
        importances = [t['importance'] for t in token_sensitivities[:max_tokens]]
        
        # Create heatmap
        fig, ax = plt.subplots(figsize=(12, 3))
        importance_array = np.array(importances).reshape(1, -1)
        
        sns.heatmap(importance_array, 
                   xticklabels=tokens,
                   yticklabels=['Importance'],
                   cmap='RdYlBu_r',
                   vmin=0, vmax=1,
                   cbar_kws={'label': 'Importance Score'},
                   ax=ax)
        
        ax.set_title('Token Sensitivity Heatmap\n(Red = Critical, Blue = Irrelevant)', 
                    fontsize=14)
        plt.xticks(rotation=45, ha='right')
    
    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
    buf.seek(0)
    img_base64 = base64.b64encode(buf.read()).decode('utf-8')
    plt.close()
    
    logger.info("Generated token sensitivity heatmap")
    return img_base64


def create_attack_success_matrix(
    clean_predictions: List[Dict],
    adversarial_predictions_by_attack: Dict[str, List[Dict]],
    max_examples: int = 20
) -> str:
    """
    Matrix showing attack success (flip) vs hold for each example.
    
    Real-world analogy: Like a combat effectiveness matrix - which weapons
    (attacks) succeeded against which targets (examples).
    """
    attack_types = list(adversarial_predictions_by_attack.keys())
    num_examples = min(len(clean_predictions), max_examples)
    
    # Create success matrix (1 = flip, 0 = hold)
    matrix = np.zeros((len(attack_types), num_examples))
    
    for i, attack_type in enumerate(attack_types):
        adv_preds = adversarial_predictions_by_attack[attack_type]
        for j in range(num_examples):
            if j < len(adv_preds):
                if clean_predictions[j]['predicted_label'] != adv_preds[j]['predicted_label']:
                    matrix[i, j] = 1
    
    # Create heatmap
    fig, ax = plt.subplots(figsize=(12, 6))
    sns.heatmap(matrix,
               xticklabels=[f'Ex{i+1}' for i in range(num_examples)],
               yticklabels=attack_types,
               cmap=['#2E7D32', '#C62828'],  # Green = hold, Red = flip
               cbar_kws={'label': 'Flip Status', 'ticks': [0, 1]},
               linewidths=0.5,
               linecolor='gray',
               ax=ax)
    
    ax.set_title('Attack Success Matrix\n(Green = Prediction Held, Red = Flipped)', 
                fontsize=14)
    ax.set_xlabel('Examples', fontsize=12)
    ax.set_ylabel('Attack Types', fontsize=12)
    
    # Customize colorbar
    colorbar = ax.collections[0].colorbar
    colorbar.set_ticks([0.25, 0.75])
    colorbar.set_ticklabels(['Hold', 'Flip'])
    
    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
    buf.seek(0)
    img_base64 = base64.b64encode(buf.read()).decode('utf-8')
    plt.close()
    
    logger.info("Generated attack success matrix")
    return img_base64


def create_semantic_stability_curve(
    semantic_drift_predictions: List[Dict],
    drift_metadata: List[Dict]
) -> str:
    """
    Plot confidence vs semantic drift distance.
    
    Real-world analogy: Like testing when a bridge's cables start to fray -
    measuring structural integrity as stress accumulates.
    """
    if not drift_metadata:
        # Create placeholder
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.text(0.5, 0.5, 'No semantic drift data available', 
                ha='center', va='center', fontsize=12)
        ax.axis('off')
    else:
        fig, ax = plt.subplots(figsize=(10, 6))
        
        # Extract drift steps and confidences
        drift_steps = [m.get('drift_distance', 0) for m in drift_metadata]
        confidences = [p['confidence'] for p in semantic_drift_predictions]
        
        # Plot curve
        ax.plot(drift_steps, confidences, marker='o', linewidth=2, 
               markersize=8, color='#2E86AB')
        
        # Mark tipping point (where confidence drops below 0.5)
        tipping_idx = next((i for i, c in enumerate(confidences) if c < 0.5), None)
        if tipping_idx:
            ax.axvline(x=drift_steps[tipping_idx], color='red', 
                      linestyle='--', alpha=0.7, label='Tipping Point')
            ax.axhline(y=0.5, color='red', linestyle='--', alpha=0.3)
        
        ax.set_xlabel('Semantic Drift Distance', fontsize=12)
        ax.set_ylabel('Model Confidence', fontsize=12)
        ax.set_title('Semantic Stability Curve\n(Confidence vs. Semantic Drift)', 
                    fontsize=14)
        ax.set_ylim(0, 1.1)
        ax.grid(True, alpha=0.3)
        if tipping_idx:
            ax.legend()
    
    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
    buf.seek(0)
    img_base64 = base64.b64encode(buf.read()).decode('utf-8')
    plt.close()
    
    logger.info("Generated semantic stability curve")
    return img_base64
