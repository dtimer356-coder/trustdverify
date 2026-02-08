"""
Advanced Forensic Analyzer - State of the Art Detection
Combines multiple techniques for maximum accuracy
"""
import os
import cv2
import numpy as np
from PIL import Image, ExifTags
from typing import Dict, List, Tuple, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import hashlib
import json

from .ml_detector import detect_ai_generated

@dataclass
class ForensicReport:
    is_authentic: bool
    confidence: float
    manipulation_type: str
    manipulated_regions: List[Dict[str, Any]]
    analysis_methods: Dict[str, Any]
    recommendations: List[str]

class ForensicAnalyzer:
    def __init__(self):
        self.methods = {
            'ela': self._analyze_ela,
            'noise': self._analyze_noise,
            'cfa': self._analyze_cfa,
            'copy_move': self._analyze_copy_move,
            'splicing': self._analyze_splicing,
            'ai_generated': self._analyze_ai_generated,
            'metadata': self._analyze_metadata
        }
    
    def analyze(self, image_path: str) -> ForensicReport:
        img = cv2.imread(image_path)
        if img is None:
            return ForensicReport(
                is_authentic=False,
                confidence=0.0,
                manipulation_type="ERROR",
                manipulated_regions=[],
                analysis_methods={},
                recommendations=["Could not load image"]
            )
        
        results = {}
        manipulated_regions = []
        
        for method_name, method_func in self.methods.items():
            try:
                result = method_func(img, image_path)
                results[method_name] = result
                
                if result.get('regions'):
                    manipulated_regions.extend(result['regions'])
                    
            except Exception as e:
                results[method_name] = {'error': str(e)}
        
        is_authentic, confidence, manipulation_type = self._calculate_verdict(results)
        heatmap_path = self._generate_heatmap(img, manipulated_regions, image_path)
        
        return ForensicReport(
            is_authentic=is_authentic,
            confidence=confidence,
            manipulation_type=manipulation_type,
            manipulated_regions=manipulated_regions,
            analysis_methods=results,
            recommendations=self._generate_recommendations(results, is_authentic)
        )
    
    def _analyze_ela(self, img: np.ndarray, image_path: str) -> Dict[str, Any]:
        try:
            temp_path = f"/tmp/ela_temp_{hashlib.md5(image_path.encode()).hexdigest()}.jpg"
            qualities = [90, 85, 80]
            ela_maps = []
            
            for quality in qualities:
                cv2.imwrite(temp_path, img, [cv2.IMWRITE_JPEG_QUALITY, quality])
                compressed = cv2.imread(temp_path)
                ela = cv2.absdiff(img, compressed)
                ela_maps.append(ela)
            
            combined_ela = np.max(ela_maps, axis=0)
            gray = cv2.cvtColor(combined_ela, cv2.COLOR_BGR2GRAY)
            _, thresh = cv2.threshold(gray, 30, 255, cv2.THRESH_BINARY)
            
            contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            regions = []
            total_area = img.shape[0] * img.shape[1]
            
            for cnt in contours:
                area = cv2.contourArea(cnt)
                if area > 1000:
                    x, y, w, h = cv2.boundingRect(cnt)
                    regions.append({
                        'type': 'ela_anomaly',
                        'x': int(x), 'y': int(y),
                        'width': int(w), 'height': int(h),
                        'confidence': min(area / total_area * 100, 100),
                        'description': 'Compression inconsistency detected'
                    })
            
            ela_score = np.mean(gray) / 255.0
            risk_score = min(len(regions) * 0.1 + ela_score, 1.0)
            
            if os.path.exists(temp_path):
                os.remove(temp_path)
            
            return {
                'score': float(risk_score),
                'regions': regions,
                'ela_score': float(ela_score),
                'num_anomalies': len(regions),
                'interpretation': self._interpret_ela(risk_score, len(regions))
            }
            
        except Exception as e:
            return {'error': str(e), 'score': 0.5, 'regions': []}
    
    def _analyze_noise(self, img: np.ndarray, image_path: str) -> Dict[str, Any]:
        try:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            noise = cv2.Laplacian(gray, cv2.CV_64F)
            noise = np.abs(noise)
            
            block_size = 64
            h, w = gray.shape
            regions = []
            
            for y in range(0, h - block_size, block_size):
                for x in range(0, w - block_size, block_size):
                    block = noise[y:y+block_size, x:x+block_size]
                    block_std = np.std(block)
                    
                    if block_std < 2 or block_std > 50:
                        regions.append({
                            'type': 'noise_anomaly',
                            'x': x, 'y': y,
                            'width': block_size, 'height': block_size,
                            'confidence': min(abs(block_std - 10) * 2, 100),
                            'description': f'Unnatural noise pattern (std={block_std:.2f})'
                        })
            
            noise_std = np.std(noise)
            noise_score = 0.0 if 5 < noise_std < 20 else 0.7
            
            return {
                'score': float(noise_score),
                'regions': regions[:10],
                'noise_std': float(noise_std),
                'interpretation': 'Natural noise' if noise_score < 0.5 else 'Unnatural noise detected'
            }
            
        except Exception as e:
            return {'error': str(e), 'score': 0.5, 'regions': []}
    
    def _analyze_cfa(self, img: np.ndarray, image_path: str) -> Dict[str, Any]:
        try:
            b, g, r = cv2.split(img)
            f_g = np.fft.fft2(g)
            fshift = np.fft.fftshift(f_g)
            magnitude = np.abs(fshift)
            peaks = np.sum(magnitude > np.mean(magnitude) * 3)
            
            cfa_score = 0.3 if peaks > 100 else 0.8
            
            return {
                'score': float(cfa_score),
                'regions': [],
                'cfa_detected': peaks > 100,
                'interpretation': 'Camera CFA detected' if peaks > 100 else 'No CFA artifacts - possibly rendered'
            }
            
        except Exception as e:
            return {'error': str(e), 'score': 0.5, 'regions': []}
    
    def _analyze_copy_move(self, img: np.ndarray, image_path: str) -> Dict[str, Any]:
        try:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            orb = cv2.ORB_create(nfeatures=5000)
            kp, des = orb.detectAndCompute(gray, None)
            
            if des is None or len(kp) < 10:
                return {'score': 0.0, 'regions': [], 'interpretation': 'No features to analyze'}
            
            bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)
            matches = bf.knnMatch(des, des, k=2)
            
            regions = []
            good_matches = []
            
            for match_pair in matches:
                if len(match_pair) == 2:
                    m, n = match_pair
                    if m.distance < 0.7 * n.distance and m.queryIdx != m.trainIdx:
                        pt1 = kp[m.queryIdx].pt
                        pt2 = kp[m.trainIdx].pt
                        dist = np.sqrt((pt1[0] - pt2[0])**2 + (pt1[1] - pt2[1])**2)
                        
                        if dist > 50:
                            good_matches.append((pt1, pt2))
            
            if len(good_matches) > 10:
                pts1 = np.array([m[0] for m in good_matches])
                
                from scipy.cluster.hierarchy import fclusterdata
                if len(pts1) > 5:
                    clusters = fclusterdata(pts1, t=100, criterion='distance')
                    
                    for cluster_id in np.unique(clusters):
                        cluster_pts = pts1[clusters == cluster_id]
                        if len(cluster_pts) > 5:
                            x, y, w, h = cv2.boundingRect(cluster_pts.astype(np.int32))
                            regions.append({
                                'type': 'copy_move',
                                'x': int(x), 'y': int(y),
                                'width': int(w), 'height': int(h),
                                'confidence': min(len(cluster_pts) * 5, 100),
                                'description': f'Copy-move detected ({len(cluster_pts)} matches)'
                            })
            
            copy_move_score = min(len(regions) * 0.3, 1.0)
            
            return {
                'score': float(copy_move_score),
                'regions': regions,
                'num_matches': len(good_matches),
                'interpretation': 'Copy-move detected' if regions else 'No copy-move found'
            }
            
        except Exception as e:
            return {'error': str(e), 'score': 0.0, 'regions': []}
    
    def _analyze_splicing(self, img: np.ndarray, image_path: str) -> Dict[str, Any]:
        try:
            edges = cv2.Canny(img, 50, 150)
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            blur_map = np.zeros_like(gray, dtype=float)
            
            window = 15
            for y in range(window, gray.shape[0] - window):
                for x in range(window, gray.shape[1] - window):
                    local_var = np.var(gray[y-window:y+window, x-window:x+window])
                    blur_map[y, x] = local_var
            
            mean_blur = np.mean(blur_map)
            std_blur = np.std(blur_map)
            anomalies = np.abs(blur_map - mean_blur) > 2 * std_blur
            
            num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(anomalies.astype(np.uint8))
            
            regions = []
            for i in range(1, num_labels):
                x, y, w, h, area = stats[i]
                if area > 500:
                    regions.append({
                        'type': 'splicing_boundary',
                        'x': int(x), 'y': int(y),
                        'width': int(w), 'height': int(h),
                        'confidence': min(area / 1000, 100),
                        'description': 'Unnatural boundary detected'
                    })
            
            splicing_score = min(len(regions) * 0.2, 1.0)
            
            return {
                'score': float(splicing_score),
                'regions': regions,
                'interpretation': 'Splicing suspected' if regions else 'No splicing detected'
            }
            
        except Exception as e:
            return {'error': str(e), 'score': 0.0, 'regions': []}
    
    def _analyze_ai_generated(self, img: np.ndarray, image_path: str) -> Dict[str, Any]:
        try:
            ml_result = detect_ai_generated(image_path)
            
            if 'error' not in ml_result and ml_result.get('confidence', 0) > 0.5:
                return {
                    'score': float(ml_result['ai_probability']),
                    'is_ai_generated': ml_result['is_ai_generated'],
                    'confidence': float(ml_result['confidence']),
                    'method': 'deep_learning',
                    'model_scores': ml_result.get('method_scores', {}),
                    'explanation': ml_result.get('explanation', ''),
                    'regions': [],
                    'interpretation': 'AI-generated (ML)' if ml_result['is_ai_generated'] else 'Authentic (ML)'
                }
            
            return self._analyze_ai_heuristic(img, image_path)
            
        except Exception as e:
            return self._analyze_ai_heuristic(img, image_path)
    
    def _analyze_ai_heuristic(self, img: np.ndarray, image_path: str) -> Dict[str, Any]:
        scores = {}
        
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        f = np.fft.fft2(gray)
        fshift = np.fft.fftshift(f)
        magnitude = np.abs(fshift)
        
        high_freq = magnitude[magnitude.shape[0]//2-50:magnitude.shape[0]//2+50, 
                             magnitude.shape[1]//2-50:magnitude.shape[1]//2+50]
        freq_score = np.std(high_freq) / np.mean(high_freq)
        scores['gan_artifacts'] = 1.0 if freq_score > 2.0 else 0.0
        
        ai_score = np.mean(list(scores.values()))
        
        return {
            'score': float(ai_score),
            'is_ai_generated': ai_score > 0.6,
            'confidence': 0.5,
            'method': 'heuristic',
            'regions': [],
            'interpretation': 'Likely AI-generated (heuristic)' if ai_score > 0.6 else 'Likely authentic (heuristic)'
        }
    
    def _analyze_metadata(self, img: np.ndarray, image_path: str) -> Dict[str, Any]:
        try:
            pil_img = Image.open(image_path)
            exif = pil_img._getexif() or {}
            
            findings = []
            risk_score = 0.0
            
            software = exif.get(0x0131, '')
            if software:
                editors = ['photoshop', 'gimp', 'lightroom', 'canva', 'picsart']
                if any(ed in software.lower() for ed in editors):
                    findings.append(f'Edited with: {software}')
                    risk_score += 0.3
            
            quality = exif.get(0x5010, 100)
            if quality < 90:
                findings.append(f'Low JPEG quality: {quality}%')
                risk_score += 0.2
            
            if not exif:
                findings.append('No EXIF metadata')
                risk_score += 0.4
            
            date_original = exif.get(0x9003)
            date_digitized = exif.get(0x9004)
            if date_original and date_digitized and date_original != date_digitized:
                findings.append('Timestamp inconsistency')
                risk_score += 0.3
            
            return {
                'score': min(risk_score, 1.0),
                'regions': [],
                'findings': findings,
                'exif_data': {ExifTags.TAGS.get(k, k): str(v) for k, v in list(exif.items())[:20]},
                'interpretation': 'Metadata clean' if not findings else '; '.join(findings)
            }
            
        except Exception as e:
            return {'error': str(e), 'score': 0.5, 'regions': [], 'findings': []}
    
    def _calculate_verdict(self, results: Dict[str, Any]) -> Tuple[bool, float, str]:
        weights = {
            'ela': 0.25,
            'noise': 0.15,
            'cfa': 0.10,
            'copy_move': 0.20,
            'splicing': 0.15,
            'ai_generated': 0.10,
            'metadata': 0.05
        }
        
        total_score = 0
        total_weight = 0
        
        for method, weight in weights.items():
            if method in results and 'score' in results[method]:
                total_score += results[method]['score'] * weight
                total_weight += weight
        
        if total_weight == 0:
            return False, 0.0, "ERROR"
        
        final_score = total_score / total_weight
        
        if final_score < 0.2:
            return True, 1.0 - final_score, "AUTHENTIC"
        elif final_score < 0.4:
            return True, 1.0 - final_score, "LIKELY_AUTHENTIC"
        elif final_score < 0.6:
            return False, 0.5, "UNCERTAIN"
        elif final_score < 0.8:
            return False, final_score, "LIKELY_MANIPULATED"
        else:
            return False, final_score, "MANIPULATED"
    
    def _generate_heatmap(self, img: np.ndarray, regions: List[Dict], image_path: str) -> str:
        try:
            heatmap = img.copy()
            
            colors = {
                'ela_anomaly': (0, 255, 255),
                'noise_anomaly': (255, 0, 255),
                'copy_move': (0, 0, 255),
                'splicing_boundary': (0, 165, 255),
                'ai_generated': (128, 0, 128)
            }
            
            for region in regions:
                x, y = region['x'], region['y']
                w, h = region['width'], region['height']
                color = colors.get(region['type'], (0, 255, 0))
                confidence = region.get('confidence', 50)
                thickness = max(1, int(confidence / 20))
                
                cv2.rectangle(heatmap, (x, y), (x+w, y+h), color, thickness)
                cv2.putText(heatmap, f"{region['type']}: {confidence:.0f}%", 
                           (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
            
            output_path = f"static/forensic_results/{os.path.basename(image_path)}_heatmap.jpg"
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            cv2.imwrite(output_path, heatmap)
            
            return f"/{output_path}"
            
        except Exception as e:
            return ""
    
    def _generate_recommendations(self, results: Dict[str, Any], is_authentic: bool) -> List[str]:
        recommendations = []
        
        if is_authentic:
            recommendations.append("✓ Image appears authentic based on forensic analysis")
        else:
            if results.get('copy_move', {}).get('regions'):
                recommendations.append("⚠ Copy-move manipulation detected - check cloned regions")
            
            if results.get('ela', {}).get('score', 0) > 0.5:
                recommendations.append("⚠ Compression inconsistencies found - possible editing")
            
            if results.get('ai_generated', {}).get('score', 0) > 0.6:
                recommendations.append("⚠ Characteristics of AI-generated image detected")
            
            if not recommendations:
                recommendations.append("⚠ Some anomalies detected - manual review recommended")
        
        recommendations.append("ℹ For legal purposes, consult a certified forensic expert")
        
        return recommendations
    
    def _interpret_ela(self, score: float, num_regions: int) -> str:
        if score < 0.2:
            return "Consistent compression - no editing detected"
        elif score < 0.5:
            return f"Minor inconsistencies ({num_regions} regions) - possible light editing"
        else:
            return f"Significant inconsistencies ({num_regions} regions) - editing likely"

forensic_analyzer = ForensicAnalyzer()

def analyze_forensic(image_path: str) -> Dict[str, Any]:
    report = forensic_analyzer.analyze(image_path)
    return {
        'is_authentic': report.is_authentic,
        'confidence': report.confidence,
        'manipulation_type': report.manipulation_type,
        'manipulated_regions': report.manipulated_regions,
        'analysis_methods': report.analysis_methods,
        'recommendations': report.recommendations,
        'heatmap_url': report.manipulated_regions[0].get('heatmap', '') if report.manipulated_regions else ''
    }
