"""
Rule-Based Stress and Disease Indicator System
No ML model required - uses agricultural science thresholds
"""
import numpy as np
from typing import Dict, List, Any, Optional


class StressIndicator:
    """
    Analyzes vegetation and thermal data to detect crop stress and potential diseases.
    Based on agricultural research thresholds, not deep learning.
    """
    
    def __init__(self):
        # VARI thresholds from agricultural literature
        self.vari_excellent = 0.35
        self.vari_good = 0.25
        self.vari_fair = 0.15
        self.vari_poor = 0.05
        
        # CWSI (Crop Water Stress Index) thresholds
        self.cwsi_no_stress = 0.2
        self.cwsi_mild = 0.4
        self.cwsi_moderate = 0.6
        self.cwsi_severe = 0.8
    
    def analyze_field(
        self,
        vari_mean: float,
        vari_std: float,
        vari_min: float,
        vari_max: float,
        vegetation_ratio: float,
        cwsi: Optional[float] = None,
        canopy_temp: Optional[float] = None,
        ambient_temp: Optional[float] = 25.0
    ) -> Dict[str, Any]:
        """
        Comprehensive field health analysis.
        
        Args:
            vari_mean: Mean VARI across field
            vari_std: Standard deviation of VARI
            vari_min: Minimum VARI value
            vari_max: Maximum VARI value
            vegetation_ratio: Percentage of pixels with VARI > 0
            cwsi: Crop Water Stress Index (optional)
            canopy_temp: Canopy temperature °C (optional)
            ambient_temp: Ambient temperature °C (optional)
        
        Returns:
            Dictionary with health score, indicators, and recommendations
        """
        indicators = []
        risk_score = 0
        
        # 1. Overall Health Assessment
        health_category = self._categorize_health(vari_mean)
        base_health_score = self._calculate_health_score(vari_mean, vegetation_ratio)
        
        # 2. Vegetation Vigor Analysis
        if vari_mean < self.vari_poor:
            indicators.append({
                "type": "Critical Vegetation Stress",
                "severity": "critical",
                "confidence": 0.90,
                "description": "Severely low vegetation index indicates crop failure risk",
                "possible_causes": ["Severe drought", "Disease outbreak", "Nutrient deficiency", "Pest damage"],
                "recommendation": "URGENT: Immediate field inspection and intervention required",
                "priority": 1
            })
            risk_score += 50
        elif vari_mean < self.vari_fair:
            indicators.append({
                "type": "Significant Vegetation Stress",
                "severity": "high",
                "confidence": 0.85,
                "description": "Below-normal vegetation health detected",
                "possible_causes": ["Water stress", "Early-stage disease", "Nutrient deficiency"],
                "recommendation": "Inspect field within 48 hours, consider irrigation and testing",
                "priority": 2
            })
            risk_score += 35
        elif vari_mean < self.vari_good:
            indicators.append({
                "type": "Moderate Vegetation Stress",
                "severity": "medium",
                "confidence": 0.75,
                "description": "Suboptimal vegetation health",
                "possible_causes": ["Mild water stress", "Nutrient imbalance", "Growth stage variation"],
                "recommendation": "Monitor closely, consider preventive measures",
                "priority": 3
            })
            risk_score += 20
        
        # 3. Spatial Variation Analysis (Disease Detection Proxy)
        variation_coefficient = vari_std / vari_mean if vari_mean > 0 else 0
        
        if variation_coefficient > 0.5:
            indicators.append({
                "type": "High Spatial Variability",
                "severity": "medium",
                "confidence": 0.80,
                "description": "Patchy growth pattern suggests localized issues",
                "possible_causes": [
                    "Fungal disease (rust, blight)",
                    "Pest infestation patterns",
                    "Soil heterogeneity",
                    "Irrigation inconsistency"
                ],
                "recommendation": "Scout stressed zones for disease symptoms or pest presence",
                "priority": 2
            })
            risk_score += 25
        elif variation_coefficient > 0.35:
            indicators.append({
                "type": "Moderate Spatial Variability",
                "severity": "low",
                "confidence": 0.70,
                "description": "Some variation in vegetation health across field",
                "possible_causes": ["Natural growth variation", "Minor soil differences"],
                "recommendation": "Normal variation, continue regular monitoring",
                "priority": 4
            })
            risk_score += 10
        
        # 4. Coverage Analysis
        if vegetation_ratio < 0.3:
            indicators.append({
                "type": "Low Vegetation Coverage",
                "severity": "high",
                "confidence": 0.85,
                "description": f"Only {vegetation_ratio*100:.1f}% of field shows active vegetation",
                "possible_causes": ["Poor germination", "Severe stress", "Bare soil exposure"],
                "recommendation": "Investigate cause of poor coverage, consider replanting if early season",
                "priority": 2
            })
            risk_score += 30
        
        # 5. Water Stress Analysis (if thermal data available)
        if cwsi is not None:
            if cwsi > self.cwsi_severe:
                indicators.append({
                    "type": "Severe Water Stress",
                    "severity": "critical",
                    "confidence": 0.90,
                    "description": f"CWSI of {cwsi:.2f} indicates severe water deficit",
                    "possible_causes": ["Inadequate irrigation", "Drought", "Root damage"],
                    "recommendation": "URGENT: Irrigate immediately to prevent permanent damage",
                    "priority": 1
                })
                risk_score += 40
            elif cwsi > self.cwsi_moderate:
                indicators.append({
                    "type": "Moderate Water Stress",
                    "severity": "medium",
                    "confidence": 0.85,
                    "description": f"CWSI of {cwsi:.2f} indicates water stress",
                    "possible_causes": ["Insufficient irrigation", "High evapotranspiration"],
                    "recommendation": "Increase irrigation frequency within 24 hours",
                    "priority": 2
                })
                risk_score += 25
            elif cwsi > self.cwsi_mild:
                indicators.append({
                    "type": "Mild Water Stress",
                    "severity": "low",
                    "confidence": 0.75,
                    "description": f"CWSI of {cwsi:.2f} shows early signs of water stress",
                    "possible_causes": ["Timing between irrigations", "Hot weather"],
                    "recommendation": "Monitor closely, plan next irrigation cycle",
                    "priority": 3
                })
                risk_score += 15
        
        # 6. Temperature Stress
        if canopy_temp is not None and ambient_temp is not None:
            temp_diff = canopy_temp - ambient_temp
            
            if canopy_temp > 38:
                indicators.append({
                    "type": "Heat Stress",
                    "severity": "high",
                    "confidence": 0.80,
                    "description": f"Canopy temperature of {canopy_temp:.1f}°C indicates heat stress",
                    "possible_causes": ["High ambient temperature", "Water stress", "Poor transpiration"],
                    "recommendation": "Provide shade if possible, ensure adequate water",
                    "priority": 2
                })
                risk_score += 20
            
            if temp_diff > 5:
                indicators.append({
                    "type": "Poor Transpiration",
                    "severity": "medium",
                    "confidence": 0.75,
                    "description": f"Canopy {temp_diff:.1f}°C warmer than air suggests reduced transpiration",
                    "possible_causes": ["Stomatal closure", "Water stress", "Disease affecting leaves"],
                    "recommendation": "Check soil moisture and leaf health",
                    "priority": 3
                })
                risk_score += 15
        
        # Calculate final health score (0-100, higher is better)
        final_health_score = max(0, base_health_score - (risk_score * 0.3))
        
        # Overall risk level
        if risk_score > 60:
            risk_level = "Critical"
        elif risk_score > 40:
            risk_level = "High"
        elif risk_score > 20:
            risk_level = "Medium"
        else:
            risk_level = "Low"
        
        # Sort indicators by priority
        indicators.sort(key=lambda x: x["priority"])
        
        return {
            "health_score": round(final_health_score, 1),
            "health_category": health_category,
            "risk_score": min(risk_score, 100),
            "risk_level": risk_level,
            "indicators": indicators,
            "summary": self._generate_summary(health_category, risk_level, len(indicators)),
            "action_required": risk_score > 40,
            "urgent": risk_score > 60
        }
    
    def _categorize_health(self, vari_mean: float) -> str:
        """Categorize overall health based on VARI."""
        if vari_mean >= self.vari_excellent:
            return "Excellent"
        elif vari_mean >= self.vari_good:
            return "Good"
        elif vari_mean >= self.vari_fair:
            return "Fair"
        elif vari_mean >= self.vari_poor:
            return "Poor"
        else:
            return "Critical"
    
    def _calculate_health_score(self, vari_mean: float, vegetation_ratio: float) -> float:
        """Calculate 0-100 health score."""
        # Normalize VARI (assuming max realistic VARI is 0.5)
        vari_score = min(vari_mean / 0.5, 1.0) * 70
        
        # Coverage contribution
        coverage_score = vegetation_ratio * 30
        
        return vari_score + coverage_score
    
    def _generate_summary(self, health_category: str, risk_level: str, num_indicators: int) -> str:
        """Generate human-readable summary."""
        if risk_level == "Critical":
            return f"Field health is {health_category} with CRITICAL issues detected. Immediate action required."
        elif risk_level == "High":
            return f"Field health is {health_category} with significant concerns. Action recommended within 48 hours."
        elif risk_level == "Medium":
            return f"Field health is {health_category} with some areas needing attention. Monitor closely."
        else:
            return f"Field health is {health_category}. Continue normal management practices."


# Example usage
if __name__ == "__main__":
    indicator = StressIndicator()
    
    # Test case: Stressed field with water deficit
    result = indicator.analyze_field(
        vari_mean=0.12,
        vari_std=0.08,
        vari_min=0.02,
        vari_max=0.35,
        vegetation_ratio=0.65,
        cwsi=0.72,
        canopy_temp=36.5,
        ambient_temp=28.0
    )
    
    import json
    print(json.dumps(result, indent=2))
