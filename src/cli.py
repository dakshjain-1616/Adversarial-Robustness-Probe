"""
Command-Line Interface

Orchestrates the complete adversarial robustness analysis pipeline.

Real-world analogy: Like a flight control system that coordinates radar,
navigation, engines - single interface for complex operations.
"""

import argparse
import json
import sys
import os
from pathlib import Path
import logging
from typing import List, Dict

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from loader import ModelWrapper, DataLoader
from attack_generator import create_attack_generator
from robustness_scorer import (
    compute_robustness_scores,
    score_per_token_sensitivity,
    score_consistency
)
from failure_analyzer import FailureAnalyzer
from visualizer import (
    create_robustness_radar_chart,
    create_confidence_degradation_curve,
    create_token_sensitivity_heatmap,
    create_attack_success_matrix,
    create_semantic_stability_curve
)
from report_generator import generate_html_report, save_report

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


def parse_args():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description='Adversarial Robustness Probe - Systematic stress-testing for ML models',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument('--model', type=str, required=True,
                       help='HuggingFace model name or local path')
    parser.add_argument('--task', type=str, required=True,
                       choices=['sentiment', 'nli', 'ner', 'classification', 'image_classification'],
                       help='Task type')
    parser.add_argument('--input', type=str, required=True,
                       help='Path to input data (.txt, .csv, or image folder)')
    parser.add_argument('--attacks', type=str, default='all',
                       help='Comma-separated attack types or "all" (default: all)')
    parser.add_argument('--intensity', type=str, default='medium',
                       choices=['low', 'medium', 'high'],
                       help='Attack intensity (default: medium)')
    parser.add_argument('--top_k', type=int, default=10,
                       help='Number of vulnerable examples to highlight (default: 10)')
    parser.add_argument('--threshold', type=float, default=0.2,
                       help='Minimum severity score to flag (default: 0.2)')
    parser.add_argument('--output', type=str, default='report.html',
                       help='Output report path (default: report.html)')
    parser.add_argument('--explain', action='store_true',
                       help='Enable plain-English failure explanations')
    parser.add_argument('--causal', action='store_true',
                       help='Run decision boundary locator for top failures')
    parser.add_argument('--compare', type=str, default=None,
                       help='Second model for benchmarking')
    parser.add_argument('--modality', type=str, default='text',
                       choices=['text', 'vision'],
                       help='Input modality (default: text)')
    parser.add_argument('--seed', type=int, default=42,
                       help='Random seed for reproducibility (default: 42)')
    parser.add_argument('--text_column', type=str, default='text',
                       help='Column name for CSV text data (default: text)')
    
    return parser.parse_args()


def main():
    """Main pipeline execution."""
    args = parse_args()
    
    logger.info("="*60)
    logger.info("ADVERSARIAL ROBUSTNESS PROBE")
    logger.info("="*60)
    logger.info(f"Model: {args.model}")
    logger.info(f"Task: {args.task}")
    logger.info(f"Input: {args.input}")
    logger.info(f"Attacks: {args.attacks}")
    logger.info(f"Intensity: {args.intensity}")
    logger.info("="*60)
    
    # Step 1: Load model
    logger.info("\n[1/7] Loading model...")
    model_wrapper = ModelWrapper(
        model_name=args.model,
        task=args.task,
        modality=args.modality
    )
    
    # Step 2: Load data
    logger.info("\n[2/7] Loading data...")
    inputs = DataLoader.load_data(
        filepath=args.input,
        modality=args.modality,
        text_column=args.text_column
    )
    
    # Limit to reasonable size for testing
    if len(inputs) > 100:
        logger.info(f"Limiting dataset from {len(inputs)} to 100 examples for efficiency")
        inputs = inputs[:100]
    
    # Extract text if vision data
    if args.modality == 'vision':
        input_texts = [img_path for img_path, _ in inputs]
    else:
        input_texts = inputs
    
    # Step 3: Get clean predictions
    logger.info("\n[3/7] Generating clean predictions...")
    clean_predictions = model_wrapper.predict(input_texts[:20] if len(input_texts) > 20 else input_texts)  # Limit for demo
    actual_size = len(clean_predictions)
    
    logger.info(f"Clean predictions: {actual_size} examples")
    
    # Step 4: Generate attacks
    logger.info("\n[4/7] Generating adversarial attacks...")
    
    # Parse attack types
    if args.attacks == 'all':
        if args.modality == 'text':
            attack_types = ['typo', 'paraphrase', 'character_noise', 'deletion', 
                          'semantic_drift', 'structural']
        else:
            attack_types = ['pixel_noise']
    else:
        attack_types = [a.strip() for a in args.attacks.split(',')]
    
    adversarial_predictions_by_attack = {}
    attack_logs = {}
    
    for attack_type in attack_types:
        logger.info(f"\nGenerating {attack_type} attacks...")
        attack_gen = create_attack_generator(attack_type, args.intensity, args.seed)
        
        all_adv_preds = []
        all_logs = []
        
        for i, input_item in enumerate(input_texts[:actual_size]):
            # For vision models, load the image
            if args.modality == 'vision':
                from PIL import Image
                input_item = Image.open(input_item).convert('RGB')
            
            # Generate attack variants
            variants = attack_gen.generate(input_item)
            
            if variants:
                # Use first variant for scoring
                variant = variants[0]
                if args.modality == 'text':
                    perturbed = variant['perturbed_text']
                else:
                    perturbed = variant['perturbed_image']
                
                # Predict on perturbed input
                adv_pred = model_wrapper.predict([perturbed])[0]
                all_adv_preds.append(adv_pred)
                all_logs.append(variant['perturbation_log'])
            else:
                # No variant generated, use clean prediction
                all_adv_preds.append(clean_predictions[i])
                all_logs.append({'type': 'no_perturbation'})
        
        adversarial_predictions_by_attack[attack_type] = all_adv_preds
        attack_logs[attack_type] = all_logs
    
    # Step 5: Score robustness
    logger.info("\n[5/7] Computing robustness scores...")
    scores = compute_robustness_scores(
        clean_predictions,
        adversarial_predictions_by_attack
    )
    
    # Step 6: Analyze failures
    logger.info("\n[6/7] Analyzing failure patterns...")
    analyzer = FailureAnalyzer()
    failure_analysis = analyzer.find_failure_patterns(
        clean_predictions,
        adversarial_predictions_by_attack,
        attack_logs,
        input_texts[:actual_size]
    )
    
    leaderboard = analyzer.compare_attack_vectors(scores['per_attack_scores'])
    
    # Generate visualizations
    logger.info("\n[6.5/7] Generating visualizations...")
    radar_chart = create_robustness_radar_chart(scores['per_attack_scores'])
    degradation_curve = create_confidence_degradation_curve(scores['per_attack_scores'])
    attack_matrix = create_attack_success_matrix(
        clean_predictions,
        adversarial_predictions_by_attack,
        max_examples=min(20, actual_size)
    )
    
    # Token sensitivity (for text only)
    sensitivity_heatmap = None
    if args.modality == 'text' and 'deletion' in adversarial_predictions_by_attack:
        # Get token sensitivities for first example
        if len(clean_predictions) > 0:
            tokens = input_texts[0].split()
            del_preds = adversarial_predictions_by_attack['deletion'][:len(tokens)]
            if len(del_preds) == len(tokens):
                sensitivities = score_per_token_sensitivity(
                    clean_predictions[0],
                    del_preds,
                    tokens
                )
                sensitivity_heatmap = create_token_sensitivity_heatmap(sensitivities)
    
    # Semantic stability
    stability_curve = None
    if 'semantic_drift' in adversarial_predictions_by_attack:
        drift_preds = adversarial_predictions_by_attack['semantic_drift']
        drift_logs = attack_logs.get('semantic_drift', [])
        if drift_preds and drift_logs:
            stability_curve = create_semantic_stability_curve(drift_preds, drift_logs)
    
    # Create failure passports
    failure_passports = []
    for i in range(min(args.top_k, actual_size)):
        # Find worst failure for this example
        worst_attack = None
        worst_severity = 0
        
        for attack_type, adv_preds in adversarial_predictions_by_attack.items():
            if i < len(adv_preds):
                clean = clean_predictions[i]
                adv = adv_preds[i]
                if clean['predicted_label'] != adv['predicted_label']:
                    conf_drop = clean['confidence'] - adv['confidence']
                    severity = 0.7 + 0.3 * conf_drop
                    if severity > worst_severity:
                        worst_severity = severity
                        worst_attack = attack_type
        
        if worst_attack:
            adv_pred = adversarial_predictions_by_attack[worst_attack][i]
            failure_passports.append({
                'example_id': i + 1,
                'clean_text': input_texts[i][:200],
                'adv_text': str(attack_logs[worst_attack][i].get('perturbed_text', input_texts[i]))[:200],
                'clean_label': clean_predictions[i]['predicted_label'],
                'clean_conf': clean_predictions[i]['confidence'],
                'adv_label': adv_pred['predicted_label'],
                'adv_conf': adv_pred['confidence'],
                'attack_type': worst_attack,
                'failure_mode': failure_analysis['taxonomy_labels'].get(worst_attack, 'unknown'),
                'flipped': clean_predictions[i]['predicted_label'] != adv_pred['predicted_label'],
                'critical_tokens': []
            })
    
    # Plain-English explanations
    top_failures = []
    if args.explain:
        for failure_mode in set(failure_analysis['taxonomy_labels'].values()):
            explanation = f"The model shows {failure_mode}. This means predictions change when inputs are modified in ways that shouldn't affect semantic meaning. This indicates the model relies on superficial patterns rather than robust understanding."
            top_failures.append({
                'failure_mode_name': failure_mode,
                'explanation': explanation
            })
    
    # Step 7: Generate report
    logger.info("\n[7/7] Generating HTML report...")
    html_report = generate_html_report(
        model_name=args.model,
        task=args.task,
        dataset_size=actual_size,
        attack_types=attack_types,
        overall_grade=scores['overall_grade'],
        overall_severity=scores['overall_severity'],
        classification=scores['per_attack_scores'][list(scores['per_attack_scores'].keys())[0]]['severity']['classification'],
        leaderboard=leaderboard,
        radar_chart=radar_chart,
        degradation_curve=degradation_curve,
        attack_matrix=attack_matrix,
        sensitivity_heatmap=sensitivity_heatmap,
        stability_curve=stability_curve,
        failure_passports=failure_passports,
        top_failures=top_failures,
        explain=args.explain,
        top_k=args.top_k
    )
    
    save_report(html_report, args.output)
    
    # Save attack log
    attack_log_path = args.output.replace('.html', '_attack_log.jsonl')
    with open(attack_log_path, 'w') as f:
        for attack_type, logs in attack_logs.items():
            for log in logs:
                f.write(json.dumps({
                    'attack_type': attack_type,
                    'log': log
                }) + '\n')
    logger.info(f"Attack log saved to: {attack_log_path}")
    
    logger.info("\n" + "="*60)
    logger.info("ANALYSIS COMPLETE")
    logger.info("="*60)
    logger.info(f"Overall Grade: {scores['overall_grade']}")
    logger.info(f"Overall Severity: {scores['overall_severity']:.3f}")
    logger.info(f"Worst Attack: {scores['worst_attack']} ({scores['worst_attack_severity']:.3f})")
    logger.info(f"Report: {args.output}")
    logger.info("="*60)


if __name__ == '__main__':
    main()
