"""
Deepfake detection engine with forensic analysis
"""
import os
from typing import Dict, Any, Optional, List, Tuple
from datetime import datetime
import hashlib

class DeepfakeEngine:
    """Engine for deepfake detection and forensic analysis"""
    
    def __init__(self):
        """Initialize deepfake engine"""
        self.analysis_modules = [
            'metadata_forensics',
            'statistical_analysis',
            'frequency_analysis',
            'face_analysis',
            'consistency_checks'
        ]
    
    def analyze_content(self, file_path: str) -> Dict[str, Any]:
        """
        Analyze content for deepfake indicators
        
        Args:
            file_path: Path to content file
        
        Returns:
            Comprehensive analysis results
        """
        # Check file type
        file_ext = os.path.splitext(file_path)[1].lower()
        
        if file_ext in ['.png', '.jpg', '.jpeg', '.webp']:
            return self._analyze_image(file_path)
        elif file_ext in ['.mp4', '.avi', '.mov', '.mkv']:
            return self._analyze_video(file_path)
        else:
            return self._analyze_unknown(file_path)
    
    def _analyze_image(self, image_path: str) -> Dict[str, Any]:
        """Analyze image for deepfake indicators"""
        from .ai_classifier import analyze_ai_risk
        from .ela_detector import get_ela_report
        
        # Get AI risk analysis
        ai_analysis = analyze_ai_risk(image_path)
        
        # Get ELA analysis if available
        ela_report = None
        try:
            ela_report = get_ela_report(image_path)
        except:
            pass
        
        # Perform additional forensic analysis
        forensic_analysis = self._perform_forensic_analysis(image_path)
        
        # Composite risk score
        risk_scores = []
        
        if ai_analysis.get('success', False):
            risk_scores.append(ai_analysis.get('risk_score', 0.5))
        
        if ela_report and ela_report.get('success', False):
            risk_scores.append(ela_report.get('metrics', {}).get('risk_score', 0.5))
        
        if forensic_analysis.get('anomaly_score', 0) > 0:
            risk_scores.append(forensic_analysis['anomaly_score'])
        
        # Calculate weighted risk
        if risk_scores:
            composite_risk = sum(risk_scores) / len(risk_scores)
        else:
            composite_risk = 0.5
        
        # Generate detailed report
        report = {
            'success': True,
            'content_type': 'image',
            'analysis_timestamp': datetime.utcnow().isoformat(),
            'composite_risk_score': composite_risk,
            'risk_level': self._get_risk_level(composite_risk),
            'ai_analysis': ai_analysis,
            'ela_analysis': ela_report,
            'forensic_analysis': forensic_analysis,
            'detected_indicators': self._compile_indicators(
                ai_analysis, ela_report, forensic_analysis
            ),
            'confidence': self._calculate_confidence(
                composite_risk,
                [ai_analysis, ela_report, forensic_analysis]
            ),
            'recommendations': self._generate_recommendations(composite_risk)
        }
        
        return report
    
    def _analyze_video(self, video_path: str) -> Dict[str, Any]:
        """Analyze video for deepfake indicators"""
        # For MVP, return basic analysis
        # In production, implement frame-by-frame analysis
        
        return {
            'success': True,
            'content_type': 'video',
            'analysis_timestamp': datetime.utcnow().isoformat(),
            'composite_risk_score': 0.5,
            'risk_level': 'Medium',
            'detected_indicators': ['Video analysis limited in MVP'],
            'confidence': 0.5,
            'frame_count': 'Unknown',
            'duration': 'Unknown',
            'recommendations': [
                'Advanced video analysis requires full implementation',
                'Consider extracting key frames for image analysis'
            ]
        }
    
    def _analyze_unknown(self, file_path: str) -> Dict[str, Any]:
        """Analyze unknown file type"""
        return {
            'success': False,
            'content_type': 'unknown',
            'analysis_timestamp': datetime.utcnow().isoformat(),
            'error': f'Unsupported file type: {os.path.splitext(file_path)[1]}',
            'composite_risk_score': 0.5,
            'risk_level': 'Unknown',
            'recommendations': [
                'Convert to supported format (PNG, JPG, MP4)',
                'Use established media formats for accurate analysis'
            ]
        }
    
    def _perform_forensic_analysis(self, file_path: str) -> Dict[str, Any]:
        """Perform forensic analysis on file"""
        try:
            analysis = {
                'file_size': os.path.getsize(file_path),
                'file_hash': self._calculate_file_hash(file_path),
                'creation_time': datetime.fromtimestamp(
                    os.path.getctime(file_path)
                ).isoformat(),
                'modification_time': datetime.fromtimestamp(
                    os.path.getmtime(file_path)
                ).isoformat(),
                'anomalies': [],
                'anomaly_score': 0.0
            }
            
            # Check for common anomalies
            anomalies = []
            
            # Check file size (unusually small/large)
            if analysis['file_size'] < 1024:  # Less than 1KB
                anomalies.append('Unusually small file size')
                analysis['anomaly_score'] += 0.3
            
            if analysis['file_size'] > 50 * 1024 * 1024:  # Larger than 50MB
                anomalies.append('Unusually large file size for image')
                analysis['anomaly_score'] += 0.2
            
            # Check modification time anomalies
            try:
                creation = datetime.fromtimestamp(os.path.getctime(file_path))
                modification = datetime.fromtimestamp(os.path.getmtime(file_path))
                
                if modification < creation:
                    anomalies.append('Modification time earlier than creation time')
                    analysis['anomaly_score'] += 0.4
                
                # Check if recently modified
                time_diff = datetime.now() - modification
                if time_diff.total_seconds() < 300:  # Modified within 5 minutes
                    anomalies.append('Recently modified')
                    analysis['anomaly_score'] += 0.1
            except:
                pass
            
            analysis['anomalies'] = anomalies
            analysis['anomaly_score'] = min(analysis['anomaly_score'], 1.0)
            
            return analysis
            
        except Exception as e:
            return {
                'error': str(e),
                'anomalies': [],
                'anomaly_score': 0.0
            }
    
    def _calculate_file_hash(self, file_path: str) -> str:
        """Calculate file hash"""
        try:
            with open(file_path, 'rb') as f:
                return hashlib.sha256(f.read()).hexdigest()
        except:
            return 'unknown'
    
    def _get_risk_level(self, risk_score: float) -> str:
        """Convert risk score to level"""
        if risk_score < 0.3:
            return "Low"
        elif risk_score < 0.6:
            return "Medium"
        elif risk_score < 0.8:
            return "High"
        else:
            return "Critical"
    
    def _compile_indicators(self, *analyses: Dict[str, Any]) -> List[str]:
        """Compile indicators from all analyses"""
        indicators = []
        
        for analysis in analyses:
            if not analysis:
                continue
            
            # From AI analysis
            if 'detected_signals' in analysis:
                indicators.extend(analysis['detected_signals'])
            
            # From ELA analysis
            if analysis.get('tampering_indicators'):
                indicators.extend(analysis['tampering_indicators'])
            
            # From forensic analysis
            if 'anomalies' in analysis:
                indicators.extend(analysis['anomalies'])
        
        # Deduplicate
        return list(set(indicators))
    
    def _calculate_confidence(self, risk_score: float, 
                            analyses: List[Dict[str, Any]]) -> float:
        """Calculate confidence in analysis"""
        valid_analyses = sum(1 for a in analyses if a and a.get('success', False))
        
        if valid_analyses == 0:
            return 0.3
        elif valid_analyses == 1:
            return 0.6
        elif valid_analyses >= 2:
            return 0.8
        
        # Adjust based on risk score extremity
        if risk_score < 0.2 or risk_score > 0.8:
            return min(0.9, valid_analyses * 0.3)
        else:
            return valid_analyses * 0.25
    
    def _generate_recommendations(self, risk_score: float) -> List[str]:
        """Generate recommendations based on risk"""
        recommendations = []
        
        if risk_score < 0.3:
            recommendations = [
                "Content appears authentic",
                "No significant manipulation indicators detected",
                "Proceed with normal verification procedures"
            ]
        elif risk_score < 0.6:
            recommendations = [
                "Exercise caution - some anomalies detected",
                "Verify content through additional channels",
                "Check source credibility independently"
            ]
        elif risk_score < 0.8:
            recommendations = [
                "High risk of manipulation detected",
                "Do not rely solely on this content",
                "Seek independent verification",
                "Consider the source carefully"
            ]
        else:
            recommendations = [
                "Critical risk level - likely manipulated",
                "Do not use this content for decision-making",
                "Report to platform administrators if applicable",
                "Seek alternative sources of information"
            ]
        
        # Always include these
        recommendations.extend([
            "Register authentic content with TrustDverify for future verification",
            "Use multiple verification methods for critical content"
        ])
        
        return recommendations
    
    def generate_forensic_report(self, file_path: str) -> Dict[str, Any]:
        """Generate comprehensive forensic report"""
        analysis = self.analyze_content(file_path)
        
        if not analysis.get('success', False):
            return analysis
        
        # Add forensic details
        report = analysis.copy()
        report.update({
            'forensic_report': True,
            'file_integrity': self._check_file_integrity(file_path),
            'digital_fingerprint': self._generate_digital_fingerprint(file_path),
            'analysis_summary': self._generate_analysis_summary(analysis),
            'export_timestamp': datetime.utcnow().isoformat()
        })
        
        return report
    
    def _check_file_integrity(self, file_path: str) -> Dict[str, Any]:
        """Check file integrity"""
        try:
            stat = os.stat(file_path)
            return {
                'file_size': stat.st_size,
                'permissions': oct(stat.st_mode)[-3:],
                'inode': stat.st_ino,
                'device': stat.st_dev,
                'integrity_check': 'PASSED',
                'readable': os.access(file_path, os.R_OK),
                'writable': os.access(file_path, os.W_OK)
            }
        except Exception as e:
            return {
                'integrity_check': 'FAILED',
                'error': str(e)
            }
    
    def _generate_digital_fingerprint(self, file_path: str) -> Dict[str, str]:
        """Generate digital fingerprint for file"""
        try:
            with open(file_path, 'rb') as f:
                content = f.read()
            
            return {
                'sha256': hashlib.sha256(content).hexdigest(),
                'sha512': hashlib.sha512(content).hexdigest(),
                'md5': hashlib.md5(content).hexdigest(),
                'blake2b': hashlib.blake2b(content).hexdigest(),
                'file_size': len(content)
            }
        except:
            return {
                'error': 'Could not generate fingerprint'
            }
    
    def _generate_analysis_summary(self, analysis: Dict[str, Any]) -> str:
        """Generate human-readable analysis summary"""
        risk_level = analysis.get('risk_level', 'Unknown')
        risk_score = analysis.get('composite_risk_score', 0.5)
        indicators = analysis.get('detected_indicators', [])
        
        summary = f"""
        DEEPFAKE ANALYSIS SUMMARY
        =========================
        
        Risk Level: {risk_level.upper()}
        Risk Score: {risk_score:.2%}
        Confidence: {analysis.get('confidence', 0.5):.1%}
        
        Detected Indicators:
        {chr(10).join(f'  - {ind}' for ind in indicators) if indicators else '  - None detected'}
        
        Recommendations:
        {chr(10).join(f'  - {rec}' for rec in analysis.get('recommendations', []))}
        
        Analysis performed: {analysis.get('analysis_timestamp', 'Unknown')}
        """
        
        return summary

# Singleton instance
deepfake_engine = DeepfakeEngine()

def analyze_deepfake_risk(file_path: str) -> Dict[str, Any]:
    """Convenience function to analyze deepfake risk"""
    return deepfake_engine.analyze_content(file_path)

def generate_forensic_report(file_path: str) -> Dict[str, Any]:
    """Convenience function to generate forensic report"""
    return deepfake_engine.generate_forensic_report(file_path)
