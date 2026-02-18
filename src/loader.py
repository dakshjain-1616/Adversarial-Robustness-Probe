"""
Model and Data Loading Module

This module provides unified interfaces for loading HuggingFace text classifiers
and torchvision image classifiers, with hooks to capture intermediate outputs
for robustness analysis.

Real-world analogy: Like a quality control station that not only tests products
but also records HOW they were tested - capturing every internal decision point
to understand WHERE trust breaks down under stress.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from torchvision import models, transforms
from PIL import Image
import numpy as np
from typing import Dict, List, Tuple, Optional, Union
import logging
import sys

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


class ModelWrapper:
    """
    Unified wrapper for HuggingFace and Torchvision models with output hooks.
    
    Real-world analogy: Like a diagnostic medical device that not only gives
    a final diagnosis but records heart rate, blood pressure, and breathing
    at every step - so when something goes wrong, we know exactly where.
    """
    
    def __init__(
        self,
        model_name: str,
        task: str,
        modality: str = "text",
        device: Optional[str] = None
    ):
        """
        Initialize model wrapper with hooks.
        
        Args:
            model_name: HuggingFace model name or torchvision model name
            task: Task type (sentiment, nli, ner, classification, image_classification)
            modality: 'text' or 'vision'
            device: Device to load model on (auto-detected if None)
        """
        self.model_name = model_name
        self.task = task
        self.modality = modality
        
        # Auto-detect device
        if device is None:
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        else:
            self.device = torch.device(device)
        
        logger.info(f"Loading {modality} model: {model_name} on {self.device}")
        
        # Storage for hooked outputs
        self.logits = None
        self.probabilities = None
        self.top_k_preds = None
        
        # Load model and tokenizer/transforms
        if modality == "text":
            self._load_text_model()
        elif modality == "vision":
            self._load_vision_model()
        else:
            raise ValueError(f"Unknown modality: {modality}")
        
        # Register hooks
        self._register_hooks()
        
        logger.info(f"Model loaded successfully. Parameters: {self._count_parameters()}M")
    
    def _load_text_model(self):
        """Load HuggingFace text classifier."""
        try:
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            self.model = AutoModelForSequenceClassification.from_pretrained(
                self.model_name,
                output_hidden_states=True
            )
            self.model.to(self.device)
            self.model.eval()
            
            # Get label mapping
            if hasattr(self.model.config, 'id2label'):
                self.id2label = self.model.config.id2label
            else:
                # Default mapping
                num_labels = self.model.config.num_labels
                self.id2label = {i: f"LABEL_{i}" for i in range(num_labels)}
            
        except Exception as e:
            logger.error(f"Failed to load text model: {e}")
            raise
    
    def _load_vision_model(self):
        """Load torchvision image classifier."""
        try:
            # Get model from torchvision
            if self.model_name.lower() == "resnet18":
                self.model = models.resnet18(weights=models.ResNet18_Weights.IMAGENET1K_V1)
            elif self.model_name.lower() == "resnet50":
                self.model = models.resnet50(weights=models.ResNet50_Weights.IMAGENET1K_V1)
            elif self.model_name.lower() == "vgg16":
                self.model = models.vgg16(weights=models.VGG16_Weights.IMAGENET1K_V1)
            elif self.model_name.lower() == "efficientnet_b0":
                self.model = models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.IMAGENET1K_V1)
            else:
                raise ValueError(f"Unknown vision model: {self.model_name}")
            
            self.model.to(self.device)
            self.model.eval()
            
            # Standard ImageNet transforms
            self.transform = transforms.Compose([
                transforms.Resize(256),
                transforms.CenterCrop(224),
                transforms.ToTensor(),
                transforms.Normalize(mean=[0.485, 0.456, 0.406],
                                   std=[0.229, 0.224, 0.225])
            ])
            
            # ImageNet label mapping (simplified for now)
            self.id2label = {i: f"CLASS_{i}" for i in range(1000)}
            
        except Exception as e:
            logger.error(f"Failed to load vision model: {e}")
            raise
    
    def _register_hooks(self):
        """
        Register forward hooks to capture logits.
        
        Real-world analogy: Like installing security cameras at every checkpoint
        in a facility - so when an intruder gets through, we can review exactly
        which gates failed and why.
        """
        def hook_fn(module, input, output):
            # Capture raw logits before final activation
            if isinstance(output, tuple):
                self.logits = output[0].detach().cpu()
            else:
                self.logits = output.detach().cpu()
        
        # Register hook on the final layer
        if self.modality == "text":
            # HuggingFace models output logits in .logits attribute
            # Hook is not strictly necessary but kept for consistency
            pass
        elif self.modality == "vision":
            # For torchvision models, hook the final layer
            if hasattr(self.model, 'fc'):  # ResNet, VGG
                self.model.fc.register_forward_hook(hook_fn)
            elif hasattr(self.model, 'classifier'):  # EfficientNet
                if isinstance(self.model.classifier, nn.Sequential):
                    self.model.classifier[-1].register_forward_hook(hook_fn)
                else:
                    self.model.classifier.register_forward_hook(hook_fn)
    
    def _count_parameters(self) -> float:
        """Count trainable parameters in millions."""
        return sum(p.numel() for p in self.model.parameters() if p.requires_grad) / 1e6
    
    def predict_text(
        self,
        texts: Union[str, List[str]],
        batch_size: int = 16
    ) -> List[Dict]:
        """
        Predict on text inputs with batching.
        
        Real-world analogy: Like a loan approval system that processes applications
        in batches but records EVERY intermediate calculation - so when an approval
        goes wrong, auditors can trace exactly which factor caused the decision.
        
        Args:
            texts: Single text or list of texts
            batch_size: Batch size for inference
            
        Returns:
            List of prediction dictionaries containing:
                - logits: raw model outputs
                - probabilities: softmax probabilities
                - top_5: top 5 predictions with labels and confidences
                - predicted_label: top-1 prediction label
                - confidence: top-1 confidence
        """
        if isinstance(texts, str):
            texts = [texts]
        
        all_results = []
        
        # Process in batches to avoid OOM
        for i in range(0, len(texts), batch_size):
            batch_texts = texts[i:i + batch_size]
            
            # Tokenize
            inputs = self.tokenizer(
                batch_texts,
                padding=True,
                truncation=True,
                max_length=512,
                return_tensors="pt"
            )
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            # Inference
            with torch.no_grad():
                outputs = self.model(**inputs)
                logits = outputs.logits.cpu()
                probs = F.softmax(logits, dim=-1)
            
            # Process each example in batch
            for j in range(len(batch_texts)):
                example_logits = logits[j].numpy()
                example_probs = probs[j].numpy()
                
                # Top-5 predictions
                top5_indices = np.argsort(example_probs)[-5:][::-1]
                top5 = [
                    {
                        'label': self.id2label.get(idx, f"LABEL_{idx}"),
                        'confidence': float(example_probs[idx])
                    }
                    for idx in top5_indices
                ]
                
                all_results.append({
                    'logits': example_logits,
                    'probabilities': example_probs,
                    'top_5': top5,
                    'predicted_label': top5[0]['label'],
                    'confidence': top5[0]['confidence']
                })
        
        return all_results
    
    def predict_image(
        self,
        images: Union[str, Image.Image, List[Union[str, Image.Image]]],
        batch_size: int = 16
    ) -> List[Dict]:
        """
        Predict on image inputs with batching.
        
        Args:
            images: Single image path/PIL Image or list
            batch_size: Batch size for inference
            
        Returns:
            List of prediction dictionaries (same format as predict_text)
        """
        if not isinstance(images, list):
            images = [images]
        
        # Load and transform images
        image_tensors = []
        for img in images:
            if isinstance(img, str):
                img = Image.open(img).convert('RGB')
            elif isinstance(img, np.ndarray):
                img = Image.fromarray(img)
            image_tensors.append(self.transform(img))
        
        all_results = []
        
        # Process in batches
        for i in range(0, len(image_tensors), batch_size):
            batch_tensors = image_tensors[i:i + batch_size]
            batch = torch.stack(batch_tensors).to(self.device)
            
            # Inference
            with torch.no_grad():
                logits = self.model(batch).cpu()
                probs = F.softmax(logits, dim=-1)
            
            # Process each example in batch
            for j in range(len(batch_tensors)):
                example_logits = logits[j].numpy()
                example_probs = probs[j].numpy()
                
                # Top-5 predictions
                top5_indices = np.argsort(example_probs)[-5:][::-1]
                top5 = [
                    {
                        'label': self.id2label.get(idx, f"CLASS_{idx}"),
                        'confidence': float(example_probs[idx])
                    }
                    for idx in top5_indices
                ]
                
                all_results.append({
                    'logits': example_logits,
                    'probabilities': example_probs,
                    'top_5': top5,
                    'predicted_label': top5[0]['label'],
                    'confidence': top5[0]['confidence']
                })
        
        return all_results
    
    def predict(
        self,
        inputs: Union[str, List[str], Image.Image, List[Image.Image]],
        batch_size: int = 16
    ) -> List[Dict]:
        """
        Unified prediction interface.
        
        Real-world analogy: Like a universal translator that works for any language
        but keeps a detailed audit log - so when translation fails, linguists can
        identify whether it was grammar, vocabulary, or cultural context that broke.
        """
        if self.modality == "text":
            return self.predict_text(inputs, batch_size)
        elif self.modality == "vision":
            return self.predict_image(inputs, batch_size)
        else:
            raise ValueError(f"Unknown modality: {self.modality}")


class DataLoader:
    """
    Unified data loader for text and image inputs.
    
    Real-world analogy: Like a document scanner that can handle any format
    (PDF, Word, images) but always outputs a standardized format for analysis -
    ensuring consistency in what gets tested.
    """
    
    @staticmethod
    def load_text_file(filepath: str) -> List[str]:
        """Load text from .txt file (one example per line)."""
        with open(filepath, 'r', encoding='utf-8') as f:
            texts = [line.strip() for line in f if line.strip()]
        logger.info(f"Loaded {len(texts)} text examples from {filepath}")
        return texts
    
    @staticmethod
    def load_csv_file(filepath: str, text_column: str = 'text') -> List[str]:
        """Load text from .csv file."""
        import pandas as pd
        df = pd.read_csv(filepath)
        if text_column not in df.columns:
            raise ValueError(f"Column '{text_column}' not found. Available: {df.columns.tolist()}")
        texts = df[text_column].astype(str).tolist()
        logger.info(f"Loaded {len(texts)} text examples from {filepath}")
        return texts
    
    @staticmethod
    def load_image_folder(folder_path: str) -> List[Tuple[str, str]]:
        """
        Load images from folder structure: class_name/image.jpg
        
        Returns:
            List of (image_path, class_label) tuples
        """
        import os
        from pathlib import Path
        
        folder = Path(folder_path)
        images = []
        
        for class_folder in folder.iterdir():
            if class_folder.is_dir():
                class_name = class_folder.name
                for img_file in class_folder.glob('*'):
                    if img_file.suffix.lower() in ['.jpg', '.jpeg', '.png', '.bmp']:
                        images.append((str(img_file), class_name))
        
        logger.info(f"Loaded {len(images)} images from {folder_path}")
        return images
    
    @staticmethod
    def load_data(
        filepath: str,
        modality: str = "text",
        text_column: str = 'text'
    ) -> Union[List[str], List[Tuple[str, str]]]:
        """
        Unified data loading interface.
        
        Args:
            filepath: Path to data file or folder
            modality: 'text' or 'vision'
            text_column: Column name for CSV files
            
        Returns:
            List of texts or list of (image_path, label) tuples
        """
        if modality == "text":
            if filepath.endswith('.txt'):
                return DataLoader.load_text_file(filepath)
            elif filepath.endswith('.csv'):
                return DataLoader.load_csv_file(filepath, text_column)
            else:
                raise ValueError(f"Unsupported text file format: {filepath}")
        elif modality == "vision":
            return DataLoader.load_image_folder(filepath)
        else:
            raise ValueError(f"Unknown modality: {modality}")
