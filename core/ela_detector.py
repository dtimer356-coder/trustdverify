"""
Error Level Analysis (ELA) for image forensic analysis
"""
import os
from PIL import Image
import numpy as np
from typing import Optional, Tuple, Dict, List, Any
import cv2

class ELADetector:
    def __init__(self, quality: int = 90):
        self.quality = quality
    
    def analyze_image(self, image_path: str, output_dir: str = 'static/ela_results') -> Optional[str]:
        try:
            os.makedirs(output_dir, exist_ok=True)
            filename = os.path.basename(image_path)
            name, ext = os.path.splitext(filename)
            output_path = os.path.join(output_dir, f"{name}_ela.jpg")
            
            original = Image.open(image_path)
            if original.mode != 'RGB':
                original = original.convert('RGB')
            
            temp_path = os.path.join(output_dir, f"{name}_temp.jpg")
            original.save(temp_path, 'JPEG', quality=self.quality)
            
            compressed = Image.open(temp_path)
            orig_array = np.array(original, dtype=np.float32)
            comp_array = np.array(compressed, dtype=np.float32)
            
            ela_array = np.abs(orig_array - comp_array)
            ela_max = ela_array.max()
            if ela_max > 0:
                ela_array = (ela_array / ela_max) * 255
            
            ela_image = Image.fromarray(ela_array.astype(np.uint8))
            ela_image = self.apply_colormap(ela_array)
            ela_image.save(output_path, 'JPEG', quality=95)
            
            if os.path.exists(temp_path):
                os.remove(temp_path)
            
            return output_path
            
        except Exception as e:
            print(f"ELA analysis error: {e}")
            return None
    
    def apply_colormap(self, ela_array: np.ndarray) -> Image.Image:
        try:
            normalized = (ela_array / ela_array.max() * 255).astype(np.uint8)
            
            try:
                colored = cv2.applyColorMap(normalized, cv2.COLORMAP_JET)
                return Image.fromarray(cv2.cvtColor(colored, cv2.COLOR_BGR2RGB))
            except ImportError:
                heatmap = np.zeros((*normalized.shape[:2], 3), dtype=np.uint8)
                mask_low = normalized < 128
                mask_high = normalized >= 128
                
                heatmap[mask_low] = np.array([
                    normalized[mask_low] * 2,
                    normalized[mask_low] * 2,
                    255 - normalized[mask_low]
                ]).T
                
                norm_high = (normalized[mask_high] - 128) * 2
                heatmap[mask_high] = np.array([
                    255 - norm_high,
                    255 - norm_high,
                    norm_high
                ]).T
                
                return Image.fromarray(heatmap)
                
        except Exception as e:
            print(f"Colormap error: {e}")
            return Image.fromarray(normalized)
    
    def analyze_ela_patterns(self, ela_image_path: str) -> Dict[str, float]:
        try:
            ela_img = Image.open(ela_image_path)
            ela_array = np.array(ela_img)
            
            if len(ela_array.shape) == 3:
                gray = np.mean(ela_array, axis=2).astype(np.uint8)
            else:
                gray = ela_array
            
            metrics = {
                'mean_intensity': float(np.mean(gray)),
                'std_intensity': float(np.std(gray)),
                'max_intensity': float(np.max(gray)),
                'min_intensity': float(np.min(gray)),
                'edge_score': 0.0,
                'uniformity_score': 0.0
            }
            
            try:
                edges = cv2.Canny(gray, 50, 150)
                metrics['edge_score'] = float(np.sum(edges > 0) / edges.size)
            except:
                pass
            
            histogram = np.histogram(gray, bins=256, range=(0, 255))[0]
            histogram = histogram / histogram.sum()
            metrics['uniformity_score'] = float(1 - np.std(histogram))
            
            risk_factors = []
            if metrics['edge_score'] > 0.1:
                risk_factors.append(1.0)
            if metrics['std_intensity'] > 50:
                risk_factors.append(0.8)
            
            if risk_factors:
                metrics['risk_score'] = min(sum(risk_factors) / len(risk_factors), 1.0)
            else:
                metrics['risk_score'] = 0.2
            
            return metrics
            
        except Exception as e:
            print(f"ELA pattern analysis error: {e}")
            return {
                'mean_intensity': 0.0,
                'std_intensity': 0.0,
                'risk_score': 0.5,
                'error': str(e)
            }
    
    def generate_ela_report(self, image_path: str, output_dir: str = 'static/ela_results') -> Dict[str, Any]:
        ela_path = self.analyze_image(image_path, output_dir)
        
        if not ela_path:
            return {
                'success': False,
                'error': 'Could not generate ELA analysis'
            }
        
        patterns = self.analyze_ela_patterns(ela_path)
        risk_score = patterns.get('risk_score', 0.5)
        
        if risk_score < 0.3:
            risk_level = "Low"
            risk_color = "#00FF00"
        elif risk_score < 0.7:
            risk_level = "Medium"
            risk_color = "#FFFF00"
        else:
            risk_level = "High"
            risk_color = "#FF0000"
        
        report = {
            'success': True,
            'ela_image_path': ela_path,
            'ela_image_url': f"/{ela_path}",
            'metrics': patterns,
            'risk_assessment': {
                'score': risk_score,
                'level': risk_level,
                'color': risk_color,
                'interpretation': self.interpret_ela_risk(risk_score, patterns)
            },
            'tampering_indicators': self.detect_tampering_indicators(patterns)
        }
        
        return report
    
    def interpret_ela_risk(self, risk_score: float, metrics: Dict[str, float]) -> str:
        uniformity = metrics.get('uniformity_score', 0)
        
        if uniformity > 0.95 and risk_score < 0.3:
            return "Image shows uniform compression typical of social media platforms (WhatsApp, Instagram) or AI-generated content. Manual editing unlikely."
        
        if risk_score < 0.3:
            return "Consistent error levels - no signs of manual editing detected."
        elif risk_score < 0.7:
            return "Moderate inconsistencies - possible multiple saves or light editing."
        else:
            return "Significant inconsistencies - possible copy-paste or heavy editing detected."
    
    def detect_tampering_indicators(self, metrics: Dict[str, float]) -> List[str]:
        indicators = []
        
        if metrics.get('edge_score', 0) > 0.15:
            indicators.append("High edge concentration in ELA (possible copy-move)")
        
        if metrics.get('std_intensity', 0) > 60:
            indicators.append("Uneven error level distribution")
        
        if metrics.get('uniformity_score', 0) > 0.9:
            indicators.append("Unnaturally uniform error levels")
        
        return indicators

ela_detector = ELADetector()

def generate_ela_image(image_path: str, file_id: str = None) -> Optional[str]:
    if file_id:
        output_dir = f'static/ela_results/{file_id}'
    else:
        output_dir = 'static/ela_results'
    
    return ela_detector.analyze_image(image_path, output_dir)

def get_ela_report(image_path: str) -> Dict[str, Any]:
    return ela_detector.generate_ela_report(image_path)
