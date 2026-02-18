"""
Failure Analysis Module

Identifies patterns, decision boundaries, and vulnerability rankings.

Real-world analogy: Like a forensic investigation after a security breach -
not just knowing THAT the system failed, but WHERE, WHY, and which weaknesses
are most exploitable.
"""

import numpy as np
from typing import List, Dict, Tuple, Optional
from collections import defaultdict, Counter
import json
import logging
import sys

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


class FailureAnalyzer:
    """Analyzes failure patterns and decision boundaries."""
    
    def __init__(self, taxonomy_path: str = None):
        """
        Initialize failure analyzer.
        
        Args:
            taxonomy_path: Path to failure taxonomy JSON
        """
        self.taxonomy = self._load_taxonomy(taxonomy_path)
    
    def _load_taxonomy(self, path: Optional[str]) -> Dict:
        """Load failure taxonomy from JSON file."""
        if path is None:
            path = "/root/AdversarialRobustnessProbe/src/failure_taxonomy.json"
        
        try:
            with open(path, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load taxonomy from {path}: {e}")
            return {'failure_modes': []}
    
    def find_failure_patterns(
        self,
        clean_predictions: List[Dict],
        adversarial_predictions_by_attack: Dict[str, List[Dict]],
        attack_logs: Dict[str, List[Dict]],
        inputs: List[str]
    ) -> Dict:
        """
        Cluster failures by attack type and input region, apply taxonomy labels.
        
        Real-world analogy: Like epidemiologists tracking disease outbreaks -
        identifying which populations (attack types) and locations (input regions)
        show infection patterns, then diagnosing the underlying cause.
        
        Args:
            clean_predictions: Predictions from clean inputs
            adversarial_predictions_by_attack: Dict mapping attack_type -> predictions
            attack_logs: Dict mapping attack_type -> perturbation logs
            inputs: Original input texts
            
        Returns:
            Dict containing:
                - failure_clusters: Grouped failures by pattern
                - taxonomy_labels: Applied failure mode labels
                - vulnerable_regions: Text regions most susceptible
        """
        failures_by_attack = defaultdict(list)
        
        # Collect all failures
        for attack_type, adv_preds in adversarial_predictions_by_attack.items():
            for i, (clean, adv) in enumerate(zip(clean_predictions, adv_preds)):
                if clean['predicted_label'] != adv['predicted_label']:
                    failures_by_attack[attack_type].append({
                        'input_idx': i,
                        'input_text': inputs[i] if i < len(inputs) else "",
                        'clean_label': clean['predicted_label'],
                        'adv_label': adv['predicted_label'],
                        'clean_conf': clean['confidence'],
                        'adv_conf': adv['confidence'],
                        'attack_log': attack_logs.get(attack_type, [{}])[i] if attack_logs else {}
                    })
        
        # Apply taxonomy labels based on attack patterns
        taxonomy_labels = self._apply_taxonomy_labels(failures_by_attack)
        
        # Identify vulnerable regions (for text inputs)
        vulnerable_regions = self._identify_vulnerable_regions(
            failures_by_attack,
            inputs
        )
        
        logger.info(f"Found {sum(len(v) for v in failures_by_attack.values())} failures across {len(failures_by_attack)} attack types")
        
        return {
            'failures_by_attack': dict(failures_by_attack),
            'taxonomy_labels': taxonomy_labels,
            'vulnerable_regions': vulnerable_regions
        }
    
    def _apply_taxonomy_labels(self, failures_by_attack: Dict) -> Dict:
        """
        Apply failure mode labels from taxonomy.
        
        Real-world analogy: Like medical diagnosis - matching symptoms
        (failure patterns) to known conditions (taxonomy categories).
        """
        labels = {}
        
        for attack_type, failures in failures_by_attack.items():
            # Rule-based taxonomy assignment
            if attack_type == 'character_noise':
                if any('homoglyph' in f.get('attack_log', {}).get('type', '') for f in failures):
                    labels[attack_type] = 'tokenizer_boundary_sensitivity'
            elif attack_type == 'structural':
                if any('prefix' in f.get('attack_log', {}).get('type', '') for f in failures):
                    labels[attack_type] = 'prefix_dominance'
            elif attack_type == 'paraphrase':
                labels[attack_type] = 'surface_form_dependency'
            elif attack_type == 'deletion':
                labels[attack_type] = 'entity_name_sensitivity'
            elif attack_type == 'semantic_drift':
                labels[attack_type] = 'semantic_drift_instability'
            elif attack_type == 'pixel_noise':
                labels[attack_type] = 'pixel_noise_fragility'
            else:
                labels[attack_type] = 'position_anchored_reasoning'
        
        return labels
    
    def _identify_vulnerable_regions(
        self,
        failures_by_attack: Dict,
        inputs: List[str]
    ) -> Dict:
        """Identify which parts of inputs are most vulnerable."""
        regions = {
            'prefix': 0,
            'suffix': 0,
            'middle': 0,
            'entire': 0
        }
        
        for attack_type, failures in failures_by_attack.items():
            for failure in failures:
                log = failure.get('attack_log', {})
                if 'prefix' in log.get('type', ''):
                    regions['prefix'] += 1
                elif 'suffix' in log.get('type', ''):
                    regions['suffix'] += 1
                else:
                    regions['entire'] += 1
        
        return regions
    
    def locate_decision_boundary(
        self,
        model_wrapper,
        input_text: str,
        attack_generator,
        clean_prediction: Dict,
        intensity_range: Tuple[str, str, str] = ('low', 'medium', 'high')
    ) -> Dict:
        """
        Binary search for minimum attack intensity causing flip.
        
        Real-world analogy: Like stress-testing a bridge to find the EXACT
        weight that causes structural failure - not just knowing it breaks,
        but the precise breaking point.
        
        Args:
            model_wrapper: Model wrapper for predictions
            input_text: Original input text
            attack_generator: Attack generator instance
            clean_prediction: Clean prediction dict
            intensity_range: Tuple of intensity levels to test
            
        Returns:
            Dict containing:
                - boundary_intensity: Minimum intensity causing flip
                - boundary_prediction: Prediction at boundary
                - search_path: Intensities tested during search
        """
        clean_label = clean_prediction['predicted_label']
        search_path = []
        
        # Test each intensity level
        for intensity in intensity_range:
            attack_generator.intensity = intensity
            attack_generator.intensity_params = attack_generator._get_intensity_params()
            
            variants = attack_generator.generate(input_text)
            if not variants:
                continue
            
            # Test first variant
            perturbed = variants[0]['perturbed_text']
            pred = model_wrapper.predict([perturbed])[0]
            
            search_path.append({
                'intensity': intensity,
                'prediction': pred['predicted_label'],
                'confidence': pred['confidence'],
                'flipped': pred['predicted_label'] != clean_label
            })
            
            # If flip found, this is the boundary
            if pred['predicted_label'] != clean_label:
                logger.info(f"Decision boundary found at intensity: {intensity}")
                return {
                    'boundary_intensity': intensity,
                    'boundary_prediction': pred,
                    'search_path': search_path
                }
        
        # No flip found
        logger.info("No decision boundary found within tested intensities")
        return {
            'boundary_intensity': None,
            'boundary_prediction': None,
            'search_path': search_path
        }
    
    def compare_attack_vectors(
        self,
        per_attack_scores: Dict
    ) -> List[Dict]:
        """
        Rank all attacks by severity to produce Vulnerability Leaderboard.
        
        Real-world analogy: Like a security audit report ranking threats
        from most to least dangerous - helping defenders prioritize
        which vulnerabilities to fix first.
        
        Args:
            per_attack_scores: Dict from compute_robustness_scores
            
        Returns:
            Sorted list of attack rankings with severity scores
        """
        rankings = []
        
        for attack_type, scores in per_attack_scores.items():
            severity = scores['severity']['severity_score']
            flip_rate = scores['severity']['flip_rate']
            conf_deg = scores['severity']['conf_degradation']
            
            rankings.append({
                'attack_type': attack_type,
                'severity_score': severity,
                'flip_rate': flip_rate,
                'confidence_degradation': conf_deg,
                'classification': scores['severity']['classification'],
                'rank': 0  # Will be assigned after sorting
            })
        
        # Sort by severity (descending)
        rankings.sort(key=lambda x: x['severity_score'], reverse=True)
        
        # Assign ranks
        for i, attack in enumerate(rankings):
            attack['rank'] = i + 1
        
        logger.info(f"\n{'='*60}")
        logger.info("VULNERABILITY LEADERBOARD")
        logger.info(f"{'='*60}")
        for attack in rankings:
            logger.info(f"{attack['rank']}. {attack['attack_type']}: {attack['severity_score']:.3f} ({attack['classification']})")
        
        return rankings
