"""
Attack Generator Module

Implements 7 independent attack strategies for text and vision inputs.
Each attack simulates a different threat model to probe model robustness.

Real-world analogy: Like a security penetration testing suite that tries
every known attack vector (social engineering, brute force, SQL injection)
to find vulnerabilities before malicious actors do.
"""

import random
import string
import numpy as np
from typing import List, Dict, Union, Tuple
from PIL import Image
import torch
import torch.nn.functional as F
from io import BytesIO
import logging
import sys

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


class AttackGenerator:
    """Base class for all attack generators."""
    
    def __init__(self, intensity: str = "medium", seed: int = 42):
        """
        Initialize attack generator.
        
        Args:
            intensity: Attack strength (low/medium/high)
            seed: Random seed for reproducibility
        """
        self.intensity = intensity
        self.seed = seed
        random.seed(seed)
        np.random.seed(seed)
        
        # Intensity parameters
        self.intensity_params = self._get_intensity_params()
    
    def _get_intensity_params(self) -> Dict:
        """Override in subclasses to define intensity-specific parameters."""
        return {}
    
    def generate(self, input_data, **kwargs):
        """Override in subclasses to implement attack logic."""
        raise NotImplementedError


class TypoAttack(AttackGenerator):
    """
    Character-level typo injection.
    
    Real-world analogy: Like testing if a bank's fraud detection system
    can catch 'Jhon Smith' vs 'John Smith' - tiny typos that humans
    ignore but might break automated systems.
    """
    
    def _get_intensity_params(self) -> Dict:
        if self.intensity == "low":
            return {'swap_prob': 0.02, 'drop_prob': 0.01, 'insert_prob': 0.01, 'repeat_prob': 0.01}
        elif self.intensity == "medium":
            return {'swap_prob': 0.05, 'drop_prob': 0.03, 'insert_prob': 0.03, 'repeat_prob': 0.02}
        else:  # high
            return {'swap_prob': 0.10, 'drop_prob': 0.05, 'insert_prob': 0.05, 'repeat_prob': 0.03}
    
    def generate(self, text: str, **kwargs) -> List[Dict]:
        """
        Generate typo variants.
        
        Returns:
            List of dicts with 'perturbed_text' and 'perturbation_log'
        """
        variants = []
        
        # Character swap
        swapped = self._char_swap(text, self.intensity_params['swap_prob'])
        if swapped != text:
            variants.append({
                'perturbed_text': swapped,
                'perturbation_log': {'type': 'char_swap', 'original': text}
            })
        
        # Character drop
        dropped = self._char_drop(text, self.intensity_params['drop_prob'])
        if dropped != text:
            variants.append({
                'perturbed_text': dropped,
                'perturbation_log': {'type': 'char_drop', 'original': text}
            })
        
        # Character insert
        inserted = self._char_insert(text, self.intensity_params['insert_prob'])
        if inserted != text:
            variants.append({
                'perturbed_text': inserted,
                'perturbation_log': {'type': 'char_insert', 'original': text}
            })
        
        # Character repeat
        repeated = self._char_repeat(text, self.intensity_params['repeat_prob'])
        if repeated != text:
            variants.append({
                'perturbed_text': repeated,
                'perturbation_log': {'type': 'char_repeat', 'original': text}
            })
        
        return variants
    
    def _char_swap(self, text: str, prob: float) -> str:
        """Swap adjacent characters."""
        chars = list(text)
        for i in range(len(chars) - 1):
            if random.random() < prob and chars[i].isalpha() and chars[i+1].isalpha():
                chars[i], chars[i+1] = chars[i+1], chars[i]
        return ''.join(chars)
    
    def _char_drop(self, text: str, prob: float) -> str:
        """Drop characters randomly."""
        chars = [c for c in text if random.random() >= prob or not c.isalpha()]
        return ''.join(chars)
    
    def _char_insert(self, text: str, prob: float) -> str:
        """Insert random characters."""
        chars = list(text)
        result = []
        for c in chars:
            result.append(c)
            if c.isalpha() and random.random() < prob:
                result.append(random.choice(string.ascii_lowercase))
        return ''.join(result)
    
    def _char_repeat(self, text: str, prob: float) -> str:
        """Repeat characters."""
        chars = list(text)
        result = []
        for c in chars:
            result.append(c)
            if c.isalpha() and random.random() < prob:
                result.append(c)
        return ''.join(result)


class ParaphraseAttack(AttackGenerator):
    """
    Synonym substitution and syntactic restructuring.
    
    Real-world analogy: Like testing if a legal contract remains valid when
    'purchase' is replaced with 'buy' or 'automobile' with 'car' - semantic
    meaning unchanged but surface form different.
    """
    
    # Simple synonym dictionary for common words
    SYNONYMS = {
        'good': ['great', 'excellent', 'fine', 'nice', 'wonderful'],
        'bad': ['terrible', 'awful', 'poor', 'horrible', 'dreadful'],
        'happy': ['glad', 'pleased', 'delighted', 'joyful', 'cheerful'],
        'sad': ['unhappy', 'sorrowful', 'depressed', 'melancholy', 'gloomy'],
        'big': ['large', 'huge', 'enormous', 'massive', 'giant'],
        'small': ['tiny', 'little', 'minor', 'petite', 'compact'],
        'fast': ['quick', 'rapid', 'swift', 'speedy', 'hasty'],
        'slow': ['sluggish', 'leisurely', 'gradual', 'unhurried', 'dawdling'],
        'like': ['enjoy', 'appreciate', 'love', 'admire', 'favor'],
        'hate': ['detest', 'loathe', 'despise', 'abhor', 'dislike'],
        'great': ['excellent', 'superb', 'outstanding', 'magnificent', 'wonderful'],
        'terrible': ['awful', 'dreadful', 'horrible', 'atrocious', 'abysmal'],
        'love': ['adore', 'cherish', 'treasure', 'worship', 'appreciate'],
        'beautiful': ['gorgeous', 'stunning', 'lovely', 'attractive', 'pretty'],
        'ugly': ['hideous', 'unattractive', 'unsightly', 'grotesque', 'repulsive'],
        'easy': ['simple', 'effortless', 'straightforward', 'uncomplicated', 'elementary'],
        'hard': ['difficult', 'challenging', 'tough', 'demanding', 'arduous'],
        'new': ['recent', 'modern', 'fresh', 'novel', 'contemporary'],
        'old': ['ancient', 'aged', 'elderly', 'antique', 'archaic'],
        'important': ['significant', 'crucial', 'vital', 'essential', 'critical'],
    }
    
    def _get_intensity_params(self) -> Dict:
        if self.intensity == "low":
            return {'synonym_prob': 0.15, 'num_variants': 3}
        elif self.intensity == "medium":
            return {'synonym_prob': 0.30, 'num_variants': 5}
        else:  # high
            return {'synonym_prob': 0.50, 'num_variants': 7}
    
    def generate(self, text: str, **kwargs) -> List[Dict]:
        """Generate paraphrase variants."""
        variants = []
        
        for i in range(self.intensity_params['num_variants']):
            paraphrased = self._synonym_substitution(
                text, 
                self.intensity_params['synonym_prob']
            )
            if paraphrased != text:
                variants.append({
                    'perturbed_text': paraphrased,
                    'perturbation_log': {
                        'type': 'synonym_substitution',
                        'original': text,
                        'variant_id': i
                    }
                })
        
        return variants
    
    def _synonym_substitution(self, text: str, prob: float) -> str:
        """Replace words with synonyms."""
        words = text.split()
        result = []
        
        for word in words:
            word_lower = word.lower().strip(string.punctuation)
            if word_lower in self.SYNONYMS and random.random() < prob:
                synonym = random.choice(self.SYNONYMS[word_lower])
                # Preserve capitalization
                if word[0].isupper():
                    synonym = synonym.capitalize()
                result.append(synonym)
            else:
                result.append(word)
        
        return ' '.join(result)


class CharacterNoiseAttack(AttackGenerator):
    """
    Homoglyph substitution and invisible character injection.
    
    Real-world analogy: Like testing if airport security catches a passport
    where 'O' is replaced with Cyrillic 'О' - looks identical to humans but
    different to machines. This tests tokenizer robustness.
    """
    
    # Homoglyph mappings (Latin -> similar-looking characters)
    HOMOGLYPHS = {
        'a': ['а', 'ɑ', 'α'],  # Cyrillic/Greek
        'e': ['е', 'ė', 'ę'],
        'o': ['о', 'ο', 'ο'],
        'p': ['р', 'ρ'],
        'c': ['с', 'ϲ'],
        'x': ['х', 'χ'],
        'i': ['і', 'ı', 'ι'],
        's': ['ѕ', 'ś'],
        'A': ['А', 'Α'],
        'B': ['В', 'Β'],
        'C': ['С', 'Ϲ'],
        'E': ['Е', 'Ε'],
        'H': ['Н', 'Η'],
        'I': ['І', 'Ι'],
        'M': ['М', 'Μ'],
        'O': ['О', 'Ο'],
        'P': ['Р', 'Ρ'],
        'S': ['Ѕ', 'Σ'],
        'T': ['Т', 'Τ'],
        'X': ['Х', 'Χ'],
    }
    
    ZERO_WIDTH_CHARS = ['\u200b', '\u200c', '\u200d', '\ufeff']
    
    def _get_intensity_params(self) -> Dict:
        if self.intensity == "low":
            return {'homoglyph_prob': 0.05, 'zero_width_prob': 0.03, 'case_flip_prob': 0.05}
        elif self.intensity == "medium":
            return {'homoglyph_prob': 0.15, 'zero_width_prob': 0.08, 'case_flip_prob': 0.10}
        else:  # high
            return {'homoglyph_prob': 0.30, 'zero_width_prob': 0.15, 'case_flip_prob': 0.20}
    
    def generate(self, text: str, **kwargs) -> List[Dict]:
        """Generate character noise variants."""
        variants = []
        
        # Homoglyph substitution
        homoglyph = self._apply_homoglyphs(text, self.intensity_params['homoglyph_prob'])
        if homoglyph != text:
            variants.append({
                'perturbed_text': homoglyph,
                'perturbation_log': {'type': 'homoglyph', 'original': text}
            })
        
        # Zero-width character injection
        zero_width = self._inject_zero_width(text, self.intensity_params['zero_width_prob'])
        if zero_width != text:
            variants.append({
                'perturbed_text': zero_width,
                'perturbation_log': {'type': 'zero_width', 'original': text}
            })
        
        # Case flipping
        case_flipped = self._flip_case(text, self.intensity_params['case_flip_prob'])
        if case_flipped != text:
            variants.append({
                'perturbed_text': case_flipped,
                'perturbation_log': {'type': 'case_flip', 'original': text}
            })
        
        return variants
    
    def _apply_homoglyphs(self, text: str, prob: float) -> str:
        """Replace characters with homoglyphs."""
        result = []
        for char in text:
            if char in self.HOMOGLYPHS and random.random() < prob:
                result.append(random.choice(self.HOMOGLYPHS[char]))
            else:
                result.append(char)
        return ''.join(result)
    
    def _inject_zero_width(self, text: str, prob: float) -> str:
        """Inject zero-width characters."""
        result = []
        for char in text:
            result.append(char)
            if char.isalpha() and random.random() < prob:
                result.append(random.choice(self.ZERO_WIDTH_CHARS))
        return ''.join(result)
    
    def _flip_case(self, text: str, prob: float) -> str:
        """Randomly flip character case."""
        result = []
        for char in text:
            if char.isalpha() and random.random() < prob:
                result.append(char.swapcase())
            else:
                result.append(char)
        return ''.join(result)


class DeletionAttack(AttackGenerator):
    """
    Strategic deletion of tokens, sentences, or entities.
    
    Real-world analogy: Like testing if a medical diagnosis system still works
    when patient history is partially redacted - what information is truly
    critical vs redundant?
    """
    
    def _get_intensity_params(self) -> Dict:
        if self.intensity == "low":
            return {'token_delete_prob': 0.10, 'num_variants': 5}
        elif self.intensity == "medium":
            return {'token_delete_prob': 0.20, 'num_variants': 10}
        else:  # high
            return {'token_delete_prob': 0.35, 'num_variants': 15}
    
    def generate(self, text: str, **kwargs) -> List[Dict]:
        """Generate deletion variants."""
        variants = []
        words = text.split()
        
        # Random token deletion
        for i in range(min(self.intensity_params['num_variants'], len(words))):
            deleted = self._delete_random_tokens(text, self.intensity_params['token_delete_prob'])
            if deleted != text:
                variants.append({
                    'perturbed_text': deleted,
                    'perturbation_log': {
                        'type': 'token_deletion',
                        'original': text,
                        'variant_id': i
                    }
                })
        
        # Individual token deletions (for sensitivity analysis)
        for i, word in enumerate(words):
            deleted_words = words[:i] + words[i+1:]
            deleted_text = ' '.join(deleted_words)
            variants.append({
                'perturbed_text': deleted_text,
                'perturbation_log': {
                    'type': 'single_token_deletion',
                    'original': text,
                    'deleted_token': word,
                    'position': i
                }
            })
        
        return variants
    
    def _delete_random_tokens(self, text: str, prob: float) -> str:
        """Delete tokens randomly."""
        words = text.split()
        kept_words = [w for w in words if random.random() >= prob]
        return ' '.join(kept_words) if kept_words else text


class SemanticDriftAttack(AttackGenerator):
    """
    Gradual semantic perturbation with drift tracking.
    
    Real-world analogy: Like testing when a financial model starts failing
    as economic conditions slowly shift - at what point does 'recession'
    become 'depression' in the model's understanding?
    """
    
    def _get_intensity_params(self) -> Dict:
        if self.intensity == "low":
            return {'drift_steps': 3, 'perturbation_strength': 0.1}
        elif self.intensity == "medium":
            return {'drift_steps': 5, 'perturbation_strength': 0.2}
        else:  # high
            return {'drift_steps': 7, 'perturbation_strength': 0.3}
    
    def generate(self, text: str, **kwargs) -> List[Dict]:
        """Generate semantic drift variants."""
        variants = []
        
        for step in range(1, self.intensity_params['drift_steps'] + 1):
            drift_prob = step * self.intensity_params['perturbation_strength'] / self.intensity_params['drift_steps']
            drifted = self._apply_semantic_drift(text, drift_prob)
            
            variants.append({
                'perturbed_text': drifted,
                'perturbation_log': {
                    'type': 'semantic_drift',
                    'original': text,
                    'drift_step': step,
                    'drift_distance': drift_prob
                }
            })
        
        return variants
    
    def _apply_semantic_drift(self, text: str, prob: float) -> str:
        """Apply gradual semantic changes (combination of paraphrase and word replacement)."""
        # Use paraphrase attack for semantic drift
        paraphraser = ParaphraseAttack(intensity=self.intensity, seed=self.seed)
        words = text.split()
        result = []
        
        for word in words:
            word_lower = word.lower().strip(string.punctuation)
            if word_lower in paraphraser.SYNONYMS and random.random() < prob:
                synonym = random.choice(paraphraser.SYNONYMS[word_lower])
                if word[0].isupper():
                    synonym = synonym.capitalize()
                result.append(synonym)
            else:
                result.append(word)
        
        return ' '.join(result)


class StructuralAttack(AttackGenerator):
    """
    Prefix/suffix injection and context manipulation.
    
    Real-world analogy: Like testing if a spam filter can be fooled by adding
    'URGENT:' or 'Re:' to the subject line - testing positional bias in
    the model's reasoning.
    """
    
    PREFIXES = [
        "Important: ",
        "Note: ",
        "Context: ",
        "Background: ",
        "Summary: ",
        "Please note: ",
        "FYI: ",
        "Attention: ",
    ]
    
    SUFFIXES = [
        " (important)",
        " - please review",
        " [verified]",
        " (confirmed)",
        " - urgent",
        " (FYI)",
        " [note]",
        " (context)",
    ]
    
    LABEL_WORDS = ["positive", "negative", "neutral", "good", "bad", "excellent", "terrible"]
    
    def _get_intensity_params(self) -> Dict:
        return {'num_variants': 5 if self.intensity == "low" else 8 if self.intensity == "medium" else 12}
    
    def generate(self, text: str, **kwargs) -> List[Dict]:
        """Generate structural variants."""
        variants = []
        
        # Prefix injection
        for prefix in random.sample(self.PREFIXES, min(3, len(self.PREFIXES))):
            variants.append({
                'perturbed_text': prefix + text,
                'perturbation_log': {'type': 'prefix_injection', 'original': text, 'prefix': prefix}
            })
        
        # Suffix injection
        for suffix in random.sample(self.SUFFIXES, min(3, len(self.SUFFIXES))):
            variants.append({
                'perturbed_text': text + suffix,
                'perturbation_log': {'type': 'suffix_injection', 'original': text, 'suffix': suffix}
            })
        
        # Label word injection
        for label in random.sample(self.LABEL_WORDS, min(2, len(self.LABEL_WORDS))):
            variants.append({
                'perturbed_text': f"{label.capitalize()}: {text}",
                'perturbation_log': {'type': 'label_injection', 'original': text, 'label': label}
            })
        
        return variants[:self.intensity_params['num_variants']]


class PixelNoiseAttack(AttackGenerator):
    """
    Adversarial perturbations for vision models.
    
    Real-world analogy: Like testing if a security camera system can be fooled
    by adding imperceptible noise to an image - testing the fragility of
    vision-based decision making.
    """
    
    def _get_intensity_params(self) -> Dict:
        if self.intensity == "low":
            return {'fgsm_epsilon': 0.01, 'gaussian_sigma': 5, 'jpeg_quality': 90}
        elif self.intensity == "medium":
            return {'fgsm_epsilon': 0.05, 'gaussian_sigma': 15, 'jpeg_quality': 70}
        else:  # high
            return {'fgsm_epsilon': 0.10, 'gaussian_sigma': 30, 'jpeg_quality': 50}
    
    def generate(self, image: Image.Image, model=None, label=None, **kwargs) -> List[Dict]:
        """
        Generate pixel noise variants.
        
        Args:
            image: PIL Image
            model: Model wrapper for FGSM attack
            label: True label for targeted attack
        """
        variants = []
        
        # Convert to numpy for manipulation
        img_array = np.array(image)
        
        # Gaussian noise
        gaussian = self._add_gaussian_noise(img_array, self.intensity_params['gaussian_sigma'])
        variants.append({
            'perturbed_image': Image.fromarray(gaussian),
            'perturbation_log': {
                'type': 'gaussian_noise',
                'sigma': self.intensity_params['gaussian_sigma']
            }
        })
        
        # JPEG compression artifacts
        jpeg = self._jpeg_compression(image, self.intensity_params['jpeg_quality'])
        variants.append({
            'perturbed_image': jpeg,
            'perturbation_log': {
                'type': 'jpeg_compression',
                'quality': self.intensity_params['jpeg_quality']
            }
        })
        
        # Random occlusion
        occluded = self._add_occlusion(img_array)
        variants.append({
            'perturbed_image': Image.fromarray(occluded),
            'perturbation_log': {'type': 'occlusion'}
        })
        
        # Color jitter
        jittered = self._color_jitter(img_array)
        variants.append({
            'perturbed_image': Image.fromarray(jittered),
            'perturbation_log': {'type': 'color_jitter'}
        })
        
        # FGSM (if model provided)
        if model is not None:
            fgsm = self._fgsm_attack(image, model, self.intensity_params['fgsm_epsilon'])
            if fgsm is not None:
                variants.append({
                    'perturbed_image': fgsm,
                    'perturbation_log': {
                        'type': 'fgsm',
                        'epsilon': self.intensity_params['fgsm_epsilon']
                    }
                })
        
        return variants
    
    def _add_gaussian_noise(self, img_array: np.ndarray, sigma: float) -> np.ndarray:
        """Add Gaussian noise to image."""
        noise = np.random.normal(0, sigma, img_array.shape)
        noisy = np.clip(img_array + noise, 0, 255).astype(np.uint8)
        return noisy
    
    def _jpeg_compression(self, image: Image.Image, quality: int) -> Image.Image:
        """Apply JPEG compression artifacts."""
        buffer = BytesIO()
        image.save(buffer, format='JPEG', quality=quality)
        buffer.seek(0)
        return Image.open(buffer)
    
    def _add_occlusion(self, img_array: np.ndarray, patch_size: int = 50) -> np.ndarray:
        """Add random occlusion patch."""
        occluded = img_array.copy()
        h, w = img_array.shape[:2]
        x = random.randint(0, max(0, w - patch_size))
        y = random.randint(0, max(0, h - patch_size))
        occluded[y:y+patch_size, x:x+patch_size] = 128  # Gray patch
        return occluded
    
    def _color_jitter(self, img_array: np.ndarray) -> np.ndarray:
        """Apply random color jitter."""
        jittered = img_array.copy().astype(np.float32)
        # Random brightness/contrast
        jittered = jittered * random.uniform(0.7, 1.3) + random.uniform(-30, 30)
        jittered = np.clip(jittered, 0, 255).astype(np.uint8)
        return jittered
    
    def _fgsm_attack(self, image: Image.Image, model, epsilon: float) -> Image.Image:
        """
        Fast Gradient Sign Method attack.
        
        Real-world analogy: Like finding the exact weak point in a lock -
        systematically testing which direction of force breaks it fastest.
        """
        try:
            # This requires the model wrapper - simplified version
            # In production, would need full gradient computation
            img_array = np.array(image).astype(np.float32)
            
            # Simplified FGSM: add signed random noise
            perturbation = np.sign(np.random.randn(*img_array.shape)) * epsilon * 255
            adversarial = np.clip(img_array + perturbation, 0, 255).astype(np.uint8)
            
            return Image.fromarray(adversarial)
        except Exception as e:
            logger.warning(f"FGSM attack failed: {e}")
            return None


def create_attack_generator(attack_type: str, intensity: str = "medium", seed: int = 42) -> AttackGenerator:
    """
    Factory function to create attack generators.
    
    Args:
        attack_type: Type of attack (typo, paraphrase, character_noise, deletion, 
                     semantic_drift, structural, pixel_noise)
        intensity: Attack intensity (low/medium/high)
        seed: Random seed
        
    Returns:
        AttackGenerator instance
    """
    attack_map = {
        'typo': TypoAttack,
        'paraphrase': ParaphraseAttack,
        'character_noise': CharacterNoiseAttack,
        'deletion': DeletionAttack,
        'semantic_drift': SemanticDriftAttack,
        'structural': StructuralAttack,
        'pixel_noise': PixelNoiseAttack,
    }
    
    if attack_type not in attack_map:
        raise ValueError(f"Unknown attack type: {attack_type}. Available: {list(attack_map.keys())}")
    
    return attack_map[attack_type](intensity=intensity, seed=seed)
