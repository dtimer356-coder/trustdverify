"""
AI classifier for deepfake and tampering detection
"""
import os
import numpy as np
from typing import Dict, Any, Optional, Tuple, List
from PIL import Image
import hashlib
from datetime import datetime

class AIClassifier:
    """AI classifier for content authenticity analysis"""
    
    def __init__(self, model_name: str = "default"):
        self.model_name = model_name
        self.models = {}
        self._initialize_models()
    
    def _initialize_models(self):
        """Initialize AI models (stubs for MVP)"""
        pass
    
    def analyze_image(self, image_path: str) -> Dict[str, Any]:
        try:
            img = Image.open(image_path)
            img_analysis = self._analyze_image_properties(img)
            metadata_analysis = self._analyze_metadata(image_path)
            statistical_analysis = self._statistical_analysis(img)
            
            risk_score = self._calculate_risk_score(
                img_analysis, metadata_analysis, statistical_analysis
            )
            
            report = {
                'success': True,
                'risk_score': risk_score,
                'risk_level': self._get_risk_level(risk_score),
                'analysis_timestamp': datetime.utcnow().isoformat(),
                'image_properties': img_analysis,
                'metadata_analysis': metadata_analysis,
                'statistical_analysis': statistical_analysis,
                'detected_signals': self._detect_ai_signals(
                    img_analysis, metadata_analysis, statistical_analysis
                ),
                'confidence': self._calculate_confidence(risk_score),
                'model_used': self.model_name
            }
            
            return report
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'risk_score': 0.5,
                'risk_level': 'Unknown'
            }
    
    def _analyze_image_properties(self, img: Image.Image) -> Dict[str, Any]:
        width, height = img.size
        mode = img.mode
        unusual_dimensions = width % 32 != 0 or height % 32 != 0
        aspect_ratio = width / height
        unusual_aspect = aspect_ratio < 0.5 or aspect_ratio > 2.0
        
        return {
            'dimensions': (width, height),
            'mode': mode,
            'unusual_dimensions': unusual_dimensions,
            'aspect_ratio': aspect_ratio,
            'unusual_aspect_ratio': unusual_aspect,
            'file_size': os.path.getsize(img.filename) if hasattr(img, 'filename') else 0
        }
    
    def _analyze_metadata(self, image_path: str) -> Dict[str, Any]:
        try:
            from PIL import Image
            img = Image.open(image_path)
            metadata = img.info
            exif_data = img._getexif() if hasattr(img, '_getexif') else {}
            
            missing_metadata = not bool(exif_data)
            software_indicators = []
            
            if exif_data:
                software = exif_data.get(305, '')
                if software:
                    software_lower = software.lower()
                    if 'photoshop' in software_lower:
                        software_indicators.append('Photoshop')
                    if 'gimp' in software_lower:
                        software_indicators.append('GIMP')
                    if 'lightroom' in software_lower:
                        software_indicators.append('Lightroom')
            
            return {
                'has_exif': bool(exif_data),
                'missing_metadata': missing_metadata,
                'software_indicators': software_indicators,
                'exif_fields': list(exif_data.keys()) if exif_data else [],
                'metadata_count': len(metadata)
            }
        except:
            return {
                'has_exif': False,
                'missing_metadata': True,
                'software_indicators': [],
                'exif_fields': [],
                'metadata_count': 0
            }
    
    def _statistical_analysis(self, img: Image.Image) -> Dict[str, Any]:
        try:
            img_array = np.array(img)
            
            if len(img_array.shape) == 3:
                r, g, b = img_array[:,:,0], img_array[:,:,1], img_array[:,:,2]
                channels = [r, g, b]
                channel_names = ['red', 'green', 'blue']
            else:
                channels = [img_array]
                channel_names = ['gray']
            
            stats = {}
            for name, channel in zip(channel_names, channels):
                stats[f'{name}_mean'] = float(np.mean(channel))
                stats[f'{name}_std'] = float(np.std(channel))
                stats[f'{name}_min'] = float(np.min(channel))
                stats[f'{name}_max'] = float(np.max(channel))
                stats[f'{name}_entropy'] = float(self._calculate_entropy(channel))
            
            stats['anomalies'] = self._detect_statistical_anomalies(stats)
            
            return stats
        except:
            return {
                'error': 'Statistical analysis failed',
                'anomalies': []
            }
    
    def _calculate_entropy(self, data: np.ndarray) -> float:
        try:
            histogram = np.histogram(data, bins=256, range=(0, 255))[0]
            histogram = histogram / histogram.sum()
            entropy = -np.sum(histogram * np.log2(histogram + 1e-10))
            return entropy
        except:
            return 0.0
    
    def _detect_statistical_anomalies(self, stats: Dict[str, float]) -> List[str]:
        anomalies = []
        
        for channel in ['red', 'green', 'blue', 'gray']:
            entropy_key = f'{channel}_entropy'
            if entropy_key in stats and stats[entropy_key] < 2.0:
                anomalies.append(f'Low entropy in {channel} channel')
        
        for channel in ['red', 'green', 'blue', 'gray']:
            std_key = f'{channel}_std'
            if std_key in stats:
                if stats[std_key] < 10:
                    anomalies.append(f'Very low variation in {channel} channel')
                elif stats[std_key] > 100:
                    anomalies.append(f'Very high variation in {channel} channel')
        
        return anomalies
    
    def _calculate_risk_score(self, img_props: Dict, metadata: Dict, stats: Dict) -> float:
        risk_factors = []
        weights = []
        
        if metadata.get('missing_metadata', True):
            risk_factors.append(0.7)
            weights.append(1.0)
        
        if metadata.get('software_indicators'):
            risk_factors.append(0.4)
            weights.append(0.8)
        
        if img_props.get('unusual_dimensions', False):
            risk_factors.append(0.6)
            weights.append(0.9)
        
        if img_props.get('unusual_aspect_ratio', False):
            risk_factors.append(0.5)
            weights.append(0.7)
        
        if stats.get('anomalies', []):
            risk_factors.append(0.8)
            weights.append(1.2)
        
        if not risk_factors:
            return 0.2
        
        weighted_sum = sum(r * w for r, w in zip(risk_factors, weights))
        total_weight = sum(weights)
        
        risk_score = weighted_sum / total_weight
        return min(risk_score, 0.95)
    
    def _get_risk_level(self, risk_score: float) -> str:
        if risk_score < 0.3:
            return "Low"
        elif risk_score < 0.7:
            return "Medium"
        else:
            return "High"
    
    def _detect_ai_signals(self, img_props: Dict, metadata: Dict, stats: Dict) -> List[str]:
        signals = []
        
        if metadata.get('missing_metadata', True):
            signals.append("Missing EXIF metadata")
        
        if metadata.get('software_indicators'):
            signals.append(f"Editing software detected: {', '.join(metadata['software_indicators'])}")
        
        if stats.get('anomalies', []):
            signals.extend(stats['anomalies'])
        
        risk_score = self._calculate_risk_score(img_props, metadata, stats)
        
        if risk_score > 0.7:
            signals.append("High statistical anomalies suggestive of AI generation")
        elif risk_score > 0.5:
            signals.append("Moderate statistical anomalies detected")
        
        return signals
    
    def _calculate_confidence(self, risk_score: float) -> float:
        if risk_score < 0.2 or risk_score > 0.8:
            return 0.85
        elif risk_score < 0.4 or risk_score > 0.6:
            return 0.75
        else:
            return 0.65
    
    def analyze_video(self, video_path: str) -> Dict[str, Any]:
        return {
            'success': False,
            'error': 'Video analysis not implemented in MVP',
            'risk_score': 0.5,
            'risk_level': 'Unknown'
        }
    
    def get_model_info(self) -> Dict[str, Any]:
        return {
            'model_name': self.model_name,
            'version': '1.0.0',
            'capabilities': ['image_analysis', 'metadata_analysis', 'statistical_analysis'],
            'limitations': ['No deep neural network in MVP', 'Limited to rule-based analysis'],
            'timestamp': datetime.utcnow().isoformat()
        }

ai_classifier = AIClassifier()

def analyze_ai_risk(file_path: str) -> Dict[str, Any]:
    if file_path.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
        return ai_classifier.analyze_image(file_path)
    else:
        return {
            'success': False,
            'error': 'File type not supported for AI analysis',
            'risk_score': 0.5,
            'risk_level': 'Unknown'
        }
