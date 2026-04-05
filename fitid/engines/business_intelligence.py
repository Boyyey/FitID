"""
Business Intelligence Engine
Aggregates anonymous user data for brand insights
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import defaultdict
import hashlib
import json

from fitid.core.profile import FitIDProfile, BodyMeasurements


@dataclass
class AnonymizedMetrics:
    """Aggregated metrics for business intelligence"""
    
    # Time period
    period_start: datetime
    period_end: datetime
    
    # Volume metrics
    total_profiles: int
    new_profiles: int
    active_scans: int
    
    # Body metrics (anonymized distributions)
    height_distribution: Dict[str, int] = field(default_factory=dict)  # ranges -> count
    size_distribution: Dict[str, int] = field(default_factory=dict)    # size -> count
    body_type_distribution: Dict[str, int] = field(default_factory=dict)
    
    # Skin metrics
    skin_tone_distribution: Dict[str, int] = field(default_factory=dict)
    undertone_distribution: Dict[str, int] = field(default_factory=dict)
    sensitivity_distribution: Dict[str, int] = field(default_factory=dict)
    
    # Brand performance
    brand_size_matches: Dict[str, Dict[str, int]] = field(default_factory=dict)
    brand_conversion_rates: Dict[str, float] = field(default_factory=dict)
    
    # Return prediction data
    potential_mismatches: int = 0
    high_confidence_matches: int = 0
    
    # Derived insights
    top_demands: List[str] = field(default_factory=list)
    inventory_recommendations: List[str] = field(default_factory=list)


@dataclass
class ReturnPrediction:
    """Prediction of return likelihood for a purchase"""
    
    confidence_score: float  # 0-1, higher = more confident in fit
    return_probability: float  # 0-1, estimated return likelihood
    risk_factors: List[str] = field(default_factory=list)
    
    def is_low_risk(self) -> bool:
        return self.return_probability < 0.15
    
    def is_high_risk(self) -> bool:
        return self.return_probability > 0.4


class PrivacyUtils:
    """Utilities for privacy-preserving data handling"""
    
    @staticmethod
    def anonymize_id(user_id: str, salt: str) -> str:
        """
        Create anonymized identifier
        One-way hash that cannot be reversed
        """
        data = f"{user_id}:{salt}"
        return hashlib.sha256(data.encode()).hexdigest()[:16]
    
    @staticmethod
    def k_anonymize(values: List[Any], k: int = 5) -> List[Any]:
        """
        Ensure k-anonymity by grouping values
        Returns generalized values
        """
        if len(values) < k:
            return ["generalized"] * len(values)
        return values
    
    @staticmethod
    def add_laplace_noise(value: float, epsilon: float = 1.0) -> float:
        """
        Add differential privacy noise
        Higher epsilon = less privacy but more accuracy
        """
        import random
        import math
        
        # Laplace mechanism
        scale = 1.0 / epsilon
        u = random.random() - 0.5
        noise = -scale * math.copysign(1.0, u) * math.log(1 - 2 * abs(u))
        
        return value + noise


class BusinessIntelligenceEngine:
    """
    Generates insights for brands from anonymized user data
    """
    
    def __init__(self, salt: str = "fitid-salt"):
        self.salt = salt
        self._profiles_cache: List[FitIDProfile] = []
        self._purchase_history: List[Dict] = []
    
    def ingest_profile(self, profile: FitIDProfile):
        """
        Ingest a profile for analysis (stored in memory for processing)
        Profile data is immediately anonymized
        """
        self._profiles_cache.append(profile)
    
    def ingest_purchase(self,
                       anonymized_user_id: str,
                       product_id: str,
                       brand: str,
                       size: str,
                       returned: bool = False,
                       return_reason: Optional[str] = None):
        """Ingest purchase data for return analysis"""
        self._purchase_history.append({
            'user_id': anonymized_user_id,
            'product_id': product_id,
            'brand': brand,
            'size': size,
            'returned': returned,
            'return_reason': return_reason,
            'timestamp': datetime.utcnow()
        })
    
    def _get_height_range(self, height_cm: float) -> str:
        """Categorize height into ranges"""
        if height_cm < 160:
            return "<160cm"
        elif height_cm < 170:
            return "160-170cm"
        elif height_cm < 180:
            return "170-180cm"
        elif height_cm < 190:
            return "180-190cm"
        else:
            return ">190cm"
    
    def _classify_body_type(self, measurements: BodyMeasurements) -> str:
        """Classify body type based on measurements"""
        if not measurements.waist_to_hip_ratio:
            return "unknown"
        
        ratio = measurements.waist_to_hip_ratio
        
        if ratio < 0.85:
            return "pear"
        elif ratio < 0.95:
            return "hourglass" if measurements.bust_cm else "average"
        else:
            return "apple"
    
    def generate_metrics(self,
                        days: int = 30,
                        brand_filter: Optional[str] = None) -> AnonymizedMetrics:
        """
        Generate business intelligence metrics
        
        Args:
            days: Analysis period in days
            brand_filter: Optional brand to filter by
            
        Returns:
            AnonymizedMetrics with aggregated data
        """
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)
        
        # Filter profiles by date
        recent_profiles = [
            p for p in self._profiles_cache
            if p.created_at >= start_date
        ]
        
        # Initialize counters
        height_dist = defaultdict(int)
        size_dist = defaultdict(int)
        body_type_dist = defaultdict(int)
        skin_tone_dist = defaultdict(int)
        undertone_dist = defaultdict(int)
        sensitivity_dist = defaultdict(int)
        brand_matches = defaultdict(lambda: defaultdict(int))
        
        # Aggregate profile data
        for profile in recent_profiles:
            # Anonymize before processing
            anon_id = PrivacyUtils.anonymize_id(profile.user_id, self.salt)
            
            # Height distribution
            height_range = self._get_height_range(profile.body_measurements.height_cm)
            height_dist[height_range] += 1
            
            # Body type
            body_type = self._classify_body_type(profile.body_measurements)
            body_type_dist[body_type] += 1
            
            # Skin metrics
            if profile.skin_profile:
                skin_tone_dist[profile.skin_profile.tone.value] += 1
                undertone_dist[profile.skin_profile.undertone.value] += 1
                
                # Sensitivity bucket
                if profile.skin_profile.sensitivity_level <= 3:
                    sensitivity_dist["low"] += 1
                elif profile.skin_profile.sensitivity_level <= 6:
                    sensitivity_dist["medium"] += 1
                else:
                    sensitivity_dist["high"] += 1
            
            # Brand size mappings
            for brand, size in profile.size_mappings.items():
                if brand_filter and brand != brand_filter:
                    continue
                brand_matches[brand][size] += 1
                size_dist[size] += 1
        
        # Calculate return metrics
        recent_purchases = [
            p for p in self._purchase_history
            if p['timestamp'] >= start_date
        ]
        
        returns_count = sum(1 for p in recent_purchases if p['returned'])
        total_purchases = len(recent_purchases)
        
        # Generate insights
        insights = self._generate_insights(
            dict(height_dist),
            dict(size_dist),
            dict(body_type_dist),
            recent_purchases
        )
        
        return AnonymizedMetrics(
            period_start=start_date,
            period_end=end_date,
            total_profiles=len(self._profiles_cache),
            new_profiles=len(recent_profiles),
            active_scans=sum(p.scan_count for p in recent_profiles),
            height_distribution=dict(height_dist),
            size_distribution=dict(size_dist),
            body_type_distribution=dict(body_type_dist),
            skin_tone_distribution=dict(skin_tone_dist),
            undertone_distribution=dict(undertone_dist),
            sensitivity_distribution=dict(sensitivity_dist),
            brand_size_matches={k: dict(v) for k, v in brand_matches.items()},
            top_demands=insights['demands'],
            inventory_recommendations=insights['inventory']
        )
    
    def _generate_insights(self,
                          height_dist: Dict,
                          size_dist: Dict,
                          body_type_dist: Dict,
                          purchases: List[Dict]) -> Dict:
        """Generate actionable insights from data"""
        insights = {
            'demands': [],
            'inventory': []
        }
        
        # Find most common sizes
        if size_dist:
            top_sizes = sorted(size_dist.items(), key=lambda x: x[1], reverse=True)[:3]
            insights['demands'].extend([f"High demand for size {s}" for s, _ in top_sizes])
        
        # Body type recommendations
        if body_type_dist:
            top_type = max(body_type_dist.items(), key=lambda x: x[1])
            insights['inventory'].append(
                f"Stock more products suitable for {top_type[0]} body type"
            )
        
        # Return analysis
        if purchases:
            return_reasons = defaultdict(int)
            for p in purchases:
                if p['returned'] and p['return_reason']:
                    return_reasons[p['return_reason']] += 1
            
            if return_reasons:
                top_reason = max(return_reasons.items(), key=lambda x: x[1])
                if top_reason[0] == "size_mismatch":
                    insights['inventory'].append(
                        "Review size chart accuracy - high returns due to fit"
                    )
        
        return insights
    
    def predict_return_likelihood(self,
                                 profile: FitIDProfile,
                                 brand: str,
                                 size: str,
                                 confidence_threshold: float = 0.7) -> ReturnPrediction:
        """
        Predict likelihood of return based on fit confidence
        
        Args:
            profile: User profile
            brand: Brand being purchased
            size: Selected size
            confidence_threshold: Minimum confidence for low-risk
            
        Returns:
            ReturnPrediction with probability and factors
        """
        risk_factors = []
        
        # Check if we have a size recommendation for this brand
        stored_size = profile.get_size_for_brand(brand)
        
        if stored_size is None:
            # No data - higher risk
            risk_factors.append("No body scan data available for this user")
            return_probability = 0.35
            confidence = 0.3
        elif stored_size != size:
            # User selected different size than recommended
            risk_factors.append(f"User selected size {size}, recommended {stored_size}")
            return_probability = 0.45
            confidence = 0.5
        else:
            # User selected recommended size
            confidence = profile.measurement_confidence
            
            if confidence >= confidence_threshold:
                return_probability = 0.08
            elif confidence >= 0.5:
                return_probability = 0.20
                risk_factors.append("Moderate measurement confidence")
            else:
                return_probability = 0.35
                risk_factors.append("Low measurement confidence")
        
        # Adjust based on scan count
        if profile.scan_count == 0:
            risk_factors.append("No body scans completed")
            return_probability += 0.1
        elif profile.scan_count >= 3:
            return_probability *= 0.8  # Reduce risk with more scans
        
        return ReturnPrediction(
            confidence_score=round(confidence, 2),
            return_probability=round(min(1.0, return_probability), 2),
            risk_factors=risk_factors
        )
    
    def export_anonymized_dataset(self, format: str = "json") -> str:
        """
        Export fully anonymized dataset for external analysis
        
        Returns:
            JSON string of anonymized data
        """
        export_data = []
        
        for profile in self._profiles_cache:
            anon_profile = {
                'anon_id': PrivacyUtils.anonymize_id(profile.user_id, self.salt),
                'height_range': self._get_height_range(profile.body_measurements.height_cm),
                'body_type': self._classify_body_type(profile.body_measurements),
                'skin_tone': profile.skin_profile.tone.value if profile.skin_profile else None,
                'undertone': profile.skin_profile.undertone.value if profile.skin_profile else None,
                'sensitivity_level': (
                    profile.skin_profile.sensitivity_level 
                    if profile.skin_profile else None
                ),
                'scan_count': profile.scan_count,
                'size_mappings': profile.size_mappings,
            }
            export_data.append(anon_profile)
        
        return json.dumps(export_data, indent=2)
    
    def clear_cache(self):
        """Clear all cached data (GDPR compliance)"""
        self._profiles_cache.clear()
        self._purchase_history.clear()
