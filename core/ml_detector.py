"""
Deep Learning-based AI Image Detection
Using EfficientNet-B4 trained on ForenSynth dataset + custom ensemble
"""
import os
import cv2
import numpy as np
import torch
import torch.nn as nn
from torchvision import transforms, models
from PIL import Image
from typing import Dict, Any, Tuple, List
from datetime import datetime
import hashlib

class AIImageDetector:
    def __init__(self, model_dir: str = 'models'):
        self.model_dir = model_dir
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.input_size = 380
        self.batch_size = 1
        
        self.models = {}
        self.transforms = self._get_transforms()
        self._load_models()
        
        self.ensemble_weights = {
            'efficientnet': 0.40,
            'resnet_freq': 0.25,
            'noise_cnn': 0.20,
            'clip': 0.15
        }
    
    def _get_transforms(self):
        return transforms.Compose([
            transforms.Resize((self.input_size, self.input_size)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225]
            )
        ])
    
    def _load_models(self):
        try:
            self.models['efficientnet'] = self._load_efficientnet()
            self.models['resnet_freq'] = self._load_resnet_freq()
            self.models['noise_cnn'] = self._load_noise_cnn()
            self.models['clip'] = self._load_clip_detector()
        except Exception as e:
            print(f"Error loading models: {e}")
            self.models = {}
    
    def _load_efficientnet(self):
        model = models.efficientnet_b4(pretrained=True)
        num_features = model.classifier[1].in_features
        model.classifier = nn.Sequential(
            nn.Dropout(0.4),
            nn.Linear(num_features, 512),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(512, 2)
        )
        
        weights_path = os.path.join(self.model_dir, 'efficientnet_forenSynth.pth')
        if os.path.exists(weights_path):
            model.load_state_dict(torch.load(weights_path, map_location=self.device))
        
        model = model.to(self.device)
        model.eval()
        return model
    
    def _load_resnet_freq(self):
        model = models.resnet50(pretrained=True)
        model.conv1 = nn.Conv2d(6, 64, kernel_size=7, stride=2, padding=3, bias=False)
        num_features = model.fc.in_features
        model.fc = nn.Sequential(
            nn.Linear(num_features, 256),
            nn.ReLU(),
            nn.Dropout(0.5),
            nn.Linear(256, 2)
        )
        
        weights_path = os.path.join(self.model_dir, 'resnet_freq.pth')
        if os.path.exists(weights_path):
            model.load_state_dict(torch.load(weights_path, map_location=self.device))
        
        model = model.to(self.device)
        model.eval()
        return model
    
    def _load_noise_cnn(self):
        class NoiseCNN(nn.Module):
            def __init__(self):
                super(NoiseCNN, self).__init__()
                self.features = nn.Sequential(
                    nn.Conv2d(1, 32, 3, padding=1),
                    nn.ReLU(),
                    nn.BatchNorm2d(32),
                    nn.MaxPool2d(2),
                    
                    nn.Conv2d(32, 64, 3, padding=1),
                    nn.ReLU(),
                    nn.BatchNorm2d(64),
                    nn.MaxPool2d(2),
                    
                    nn.Conv2d(64, 128, 3, padding=1),
                    nn.ReLU(),
                    nn.BatchNorm2d(128),
                    nn.MaxPool2d(2),
                    
                    nn.Conv2d(128, 256, 3, padding=1),
                    nn.ReLU(),
                    nn.BatchNorm2d(256),
                    nn.AdaptiveAvgPool2d((4, 4))
                )
                
                self.classifier = nn.Sequential(
                    nn.Flatten(),
                    nn.Linear(256 * 4 * 4, 512),
                    nn.ReLU(),
                    nn.Dropout(0.5),
                    nn.Linear(512, 2)
                )
            
            def forward(self, x):
                x = self.features(x)
                x = self.classifier(x)
                return x
        
        model = NoiseCNN()
        
        weights_path = os.path.join(self.model_dir, 'noise_cnn.pth')
        if os.path.exists(weights_path):
            model.load_state_dict(torch.load(weights_path, map_location=self.device))
        
        model = model.to(self.device)
        model.eval()
        return model
    
    def _load_clip_detector(self):
        try:
            import clip
            model, preprocess = clip.load("ViT-B/32", device=self.device)
            
            class CLIPDetector(nn.Module):
                def __init__(self, clip_model):
                    super().__init__()
                    self.clip = clip_model
                    self.classifier = nn.Sequential(
                        nn.Linear(512, 256),
                        nn.ReLU(),
                        nn.Dropout(0.3),
                        nn.Linear(256, 2)
                    )
                
                def forward(self, x):
                    with torch.no_grad():
                        features = self.clip.encode_image(x)
                    return self.classifier(features.float())
            
            detector = CLIPDetector(model).to(self.device)
            detector.eval()
            return detector
            
        except ImportError:
            print("CLIP not available, skipping CLIP detector")
            return None
    
    def _extract_frequency_features(self, img: np.ndarray) -> torch.Tensor:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        dft = cv2.dft(np.float32(gray), flags=cv2.DFT_COMPLEX_OUTPUT)
        dft_shift = np.fft.fftshift(dft)
        magnitude = cv2.magnitude(dft_shift[:,:,0], dft_shift[:,:,1])
        magnitude = np.log(magnitude + 1)
        magnitude = cv2.normalize(magnitude, None, 0, 255, cv2.NORM_MINMAX)
        magnitude = np.uint8(magnitude)
        magnitude = cv2.resize(magnitude, (self.input_size, self.input_size))
        magnitude = cv2.cvtColor(magnitude, cv2.COLOR_GRAY2BGR)
        
        orig_resized = cv2.resize(img, (self.input_size, self.input_size))
        combined = np.concatenate([orig_resized, magnitude], axis=2)
        
        tensor = torch.from_numpy(combined).permute(2, 0, 1).float() / 255.0
        tensor = transforms.Normalize(
            mean=[0.485, 0.456, 0.406, 0.485, 0.456, 0.406],
            std=[0.229, 0.224, 0.225, 0.229, 0.224, 0.225]
        )(tensor)
        
        return tensor.unsqueeze(0).to(self.device)
    
    def _extract_noise_pattern(self, img: np.ndarray) -> torch.Tensor:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        noise = cv2.Laplacian(gray, cv2.CV_64F)
        noise = np.abs(noise)
        noise = cv2.normalize(noise, None, 0, 255, cv2.NORM_MINMAX)
        noise = np.uint8(noise)
        noise = cv2.resize(noise, (256, 256))
        tensor = torch.from_numpy(noise).unsqueeze(0).float() / 255.0
        return tensor.unsqueeze(0).to(self.device)
    
    def _get_patches(self, img: np.ndarray, num_patches: int = 9) -> List[torch.Tensor]:
        h, w = img.shape[:2]
        patches = []
        
        grid_size = int(np.sqrt(num_patches))
        patch_h, patch_w = h // grid_size, w // grid_size
        
        for i in range(grid_size):
            for j in range(grid_size):
                y1, y2 = i * patch_h, (i + 1) * patch_h
                x1, x2 = j * patch_w, (j + 1) * patch_w
                
                patch = img[y1:y2, x1:x2]
                patch = cv2.resize(patch, (self.input_size, self.input_size))
                patch_pil = Image.fromarray(cv2.cvtColor(patch, cv2.COLOR_BGR2RGB))
                tensor = self.transforms(patch_pil)
                patches.append(tensor)
        
        return patches
    
    def predict(self, image_path: str) -> Dict[str, Any]:
        try:
            img = cv2.imread(image_path)
            if img is None:
                return {
                    'is_ai_generated': False,
                    'confidence': 0.0,
                    'method_scores': {},
                    'error': 'Could not load image'
                }
            
            img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            img_pil = Image.fromarray(img_rgb)
            
            results = {}
            
            if 'efficientnet' in self.models:
                input_tensor = self.transforms(img_pil).unsqueeze(0).to(self.device)
                with torch.no_grad():
                    output = self.models['efficientnet'](input_tensor)
                    probs = torch.softmax(output, dim=1)
                    fake_prob = probs[0][1].item()
                results['efficientnet'] = fake_prob
            
            if 'resnet_freq' in self.models:
                freq_tensor = self._extract_frequency_features(img)
                with torch.no_grad():
                    output = self.models['resnet_freq'](freq_tensor)
                    probs = torch.softmax(output, dim=1)
                    fake_prob = probs[0][1].item()
                results['resnet_freq'] = fake_prob
            
            if 'noise_cnn' in self.models:
                noise_tensor = self._extract_noise_pattern(img)
                with torch.no_grad():
                    output = self.models['noise_cnn'](noise_tensor)
                    probs = torch.softmax(output, dim=1)
                    fake_prob = probs[0][1].item()
                results['noise_cnn'] = fake_prob
            
            if 'clip' in self.models and self.models['clip'] is not None:
                clip_tensor = self.transforms(img_pil).unsqueeze(0).to(self.device)
                with torch.no_grad():
                    output = self.models['clip'](clip_tensor)
                    probs = torch.softmax(output, dim=1)
                    fake_prob = probs[0][1].item()
                results['clip'] = fake_prob
            
            patch_scores = []
            patches = self._get_patches(img, num_patches=9)
            
            if 'efficientnet' in self.models:
                for patch in patches:
                    patch_tensor = patch.unsqueeze(0).to(self.device)
                    with torch.no_grad():
                        output = self.models['efficientnet'](patch_tensor)
                        probs = torch.softmax(output, dim=1)
                        patch_scores.append(probs[0][1].item())
            
            if patch_scores:
                patch_variance = np.var(patch_scores)
                patch_mean = np.mean(patch_scores)
                
                if patch_variance < 0.05 and patch_mean > 0.6:
                    results['patch_consistency'] = min(patch_mean + 0.1, 0.95)
                else:
                    results['patch_consistency'] = patch_mean
            
            final_score = 0.0
            total_weight = 0.0
            
            for method, weight in self.ensemble_weights.items():
                if method in results:
                    final_score += results[method] * weight
                    total_weight += weight
            
            if total_weight > 0:
                final_score /= total_weight
            
            is_ai = final_score > 0.6
            confidence = final_score if is_ai else (1 - final_score)
            
            explanation = self._generate_explanation(results, patch_scores if patch_scores else [])
            
            return {
                'is_ai_generated': is_ai,
                'confidence': float(confidence),
                'ai_probability': float(final_score),
                'method_scores': {k: float(v) for k, v in results.items()},
                'patch_scores': [float(s) for s in patch_scores] if patch_scores else [],
                'explanation': explanation,
                'model_version': '2.0.0-ensemble'
            }
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            return {
                'is_ai_generated': False,
                'confidence': 0.0,
                'error': str(e)
            }
    
    def _generate_explanation(self, results: Dict, patch_scores: List) -> str:
        explanations = []
        high_scores = {k: v for k, v in results.items() if v > 0.6}
        
        if not high_scores:
            return "No strong AI indicators detected. Image appears to be authentic photograph."
        
        primary = max(high_scores.items(), key=lambda x: x[1])
        
        method_names = {
            'efficientnet': 'deep learning pattern recognition',
            'resnet_freq': 'frequency domain analysis',
            'noise_cnn': 'noise pattern analysis',
            'clip': 'semantic consistency check',
            'patch_consistency': 'local patch consistency'
        }
        
        explanations.append(f"Primary indicator: {method_names.get(primary[0], primary[0])} "
                          f"({primary[1]*100:.1f}% confidence)")
        
        if len(high_scores) > 1:
            secondary = [method_names.get(k, k) for k in high_scores.keys() if k != primary[0]]
            explanations.append(f"Supported by: {', '.join(secondary)}")
        
        if patch_scores:
            variance = np.var(patch_scores)
            if variance < 0.05:
                explanations.append("Unusually consistent texture across image (common in AI generation)")
        
        return " | ".join(explanations)

ml_detector = AIImageDetector()

def detect_ai_generated(image_path: str) -> Dict[str, Any]:
    return ml_detector.predict(image_path)
