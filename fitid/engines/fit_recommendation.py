"""
Fit Recommendation Engine
Maps user measurements to brand-specific sizes
"""

from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

from fitid.core.profile import BodyMeasurements, FitIDProfile, FitPreference


class ClothingCategory(str, Enum):
    TOPS = "tops"
    BOTTOMS = "bottoms"
    DRESSES = "dresses"
    OUTERWEAR = "outerwear"


@dataclass
class SizeChart:
    """Brand size chart definition"""
    brand: str
    category: ClothingCategory
    region: str  # US, EU, UK, etc.
    
    # Size definitions with measurement ranges
    # Format: size -> {measurement_name -> (min, max)}
    sizes: Dict[str, Dict[str, Tuple[float, float]]]
    
    # Measurement names used in this chart
    measurements: List[str]
    
    # Fit notes
    fit_type: str = "regular"  # slim, regular, relaxed
    size_up_for_loose: bool = False


@dataclass
class SizeRecommendation:
    """Recommendation result for a specific brand/category"""
    brand: str
    category: ClothingCategory
    recommended_size: str
    confidence: float
    alternative_sizes: List[Tuple[str, float]]  # (size, fit_score)
    fit_notes: List[str]
    
    # Measurement comparison
    measurement_gaps: Dict[str, float]  # positive = loose, negative = tight


class BrandSizeDatabase:
    """Database of brand size charts"""
    
    def __init__(self):
        self._charts: Dict[str, List[SizeChart]] = {}
        self._load_default_charts()
    
    def _load_default_charts(self):
        """Load common brand size charts"""
        
        # Example: Nike Men's Tops
        self.add_chart(SizeChart(
            brand="Nike",
            category=ClothingCategory.TOPS,
            region="US",
            sizes={
                "S": {"chest": (88, 96), "waist": (73, 81)},
                "M": {"chest": (96, 104), "waist": (81, 89)},
                "L": {"chest": (104, 112), "waist": (89, 97)},
                "XL": {"chest": (112, 124), "waist": (97, 109)},
                "XXL": {"chest": (124, 136), "waist": (109, 121)},
            },
            measurements=["chest", "waist"],
            fit_type="regular",
        ))
        
        # Example: Levi's Men's Bottoms (Jeans)
        self.add_chart(SizeChart(
            brand="Levi's",
            category=ClothingCategory.BOTTOMS,
            region="US",
            sizes={
                "28": {"waist": (71, 73), "hip": (86, 89)},
                "30": {"waist": (76, 78), "hip": (91, 94)},
                "32": {"waist": (81, 83), "hip": (96, 99)},
                "34": {"waist": (86, 89), "hip": (102, 104)},
                "36": {"waist": (91, 94), "hip": (107, 109)},
                "38": {"waist": (97, 99), "hip": (112, 114)},
            },
            measurements=["waist", "hip"],
            fit_type="regular",
        ))
        
        # Example: Zara Men's Tops
        self.add_chart(SizeChart(
            brand="Zara",
            category=ClothingCategory.TOPS,
            region="EU",
            sizes={
                "S": {"chest": (90, 94), "waist": (76, 82)},
                "M": {"chest": (94, 100), "waist": (82, 88)},
                "L": {"chest": (100, 106), "waist": (88, 94)},
                "XL": {"chest": (106, 114), "waist": (94, 102)},
            },
            measurements=["chest", "waist"],
            fit_type="slim",
        ))
        
        # Example: H&M Women's Tops
        self.add_chart(SizeChart(
            brand="H&M",
            category=ClothingCategory.TOPS,
            region="EU",
            sizes={
                "XS": {"bust": (80, 84), "waist": (64, 68)},
                "S": {"bust": (84, 88), "waist": (68, 72)},
                "M": {"bust": (88, 93), "waist": (72, 77)},
                "L": {"bust": (93, 98), "waist": (77, 82)},
                "XL": {"bust": (98, 104), "waist": (82, 88)},
            },
            measurements=["bust", "waist"],
            fit_type="regular",
        ))
    
    def add_chart(self, chart: SizeChart):
        """Add a size chart to the database"""
        key = f"{chart.brand}_{chart.category.value}"
        if key not in self._charts:
            self._charts[key] = []
        self._charts[key].append(chart)
    
    def get_chart(self, brand: str, category: ClothingCategory) -> Optional[SizeChart]:
        """Get size chart for brand and category"""
        key = f"{brand}_{category.value}"
        charts = self._charts.get(key, [])
        # Return first matching chart (could be extended to handle regions)
        return charts[0] if charts else None
    
    def list_brands(self) -> List[str]:
        """List all available brands"""
        brands = set()
        for key in self._charts.keys():
            brand = key.split('_')[0]
            brands.add(brand)
        return sorted(list(brands))


class FitRecommendationEngine:
    """
    Core engine for calculating size recommendations
    """
    
    def __init__(self):
        self.size_db = BrandSizeDatabase()
        
        # Fit tolerance multipliers based on preference
        self.fit_multipliers = {
            FitPreference.TIGHT: 0.95,    # 5% tighter
            FitPreference.REGULAR: 1.0,     # Standard
            FitPreference.LOOSE: 1.05,      # 5% looser
        }
    
    def calculate_fit_score(self,
                          measurements: BodyMeasurements,
                          size_ranges: Dict[str, Tuple[float, float]],
                          tolerance: float = 0.0) -> float:
        """
        Calculate how well measurements fit within size ranges
        
        Args:
            measurements: User body measurements
            size_ranges: Size chart ranges for a specific size
            tolerance: Additional tolerance (0.0 = exact fit)
            
        Returns:
            Fit score 0-1 (1 = perfect fit)
        """
        scores = []
        
        for measure_name, (min_val, max_val) in size_ranges.items():
            # Get user measurement
            user_val = getattr(measurements, measure_name, None)
            if user_val is None:
                continue
            
            # Apply tolerance
            adjusted_min = min_val * (1 - tolerance)
            adjusted_max = max_val * (1 + tolerance)
            
            # Calculate fit
            if adjusted_min <= user_val <= adjusted_max:
                # Within range - calculate how centered
                center = (adjusted_min + adjusted_max) / 2
                deviation = abs(user_val - center) / (adjusted_max - adjusted_min)
                score = 1.0 - (deviation * 0.5)  # Penalize being off-center slightly
            else:
                # Outside range
                if user_val < adjusted_min:
                    diff = adjusted_min - user_val
                else:
                    diff = user_val - adjusted_max
                
                # Score decreases as distance from range increases
                score = max(0.0, 1.0 - (diff / adjusted_min))
            
            scores.append(score)
        
        # Overall score is average of individual measurements
        return sum(scores) / len(scores) if scores else 0.0
    
    def recommend_size(self,
                      profile: FitIDProfile,
                      brand: str,
                      category: ClothingCategory,
                      tolerance: Optional[float] = None) -> Optional[SizeRecommendation]:
        """
        Get size recommendation for user across brand/category
        
        Args:
            profile: User's FitID profile
            brand: Target brand
            category: Clothing category
            tolerance: Override tolerance (uses preference if None)
            
        Returns:
            SizeRecommendation with best fit
        """
        chart = self.size_db.get_chart(brand, category)
        if not chart:
            return None
        
        # Get tolerance based on preference
        if tolerance is None:
            multiplier = self.fit_multipliers.get(profile.preferences.fit_preference, 1.0)
            tolerance = abs(multiplier - 1.0)
        
        # Calculate fit score for each size
        size_scores = []
        for size, ranges in chart.sizes.items():
            score = self.calculate_fit_score(
                profile.body_measurements,
                ranges,
                tolerance
            )
            size_scores.append((size, score))
        
        # Sort by score descending
        size_scores.sort(key=lambda x: x[1], reverse=True)
        
        if not size_scores:
            return None
        
        best_size, best_score = size_scores[0]
        
        # Calculate measurement gaps
        gaps = self._calculate_measurement_gaps(
            profile.body_measurements,
            chart.sizes[best_size]
        )
        
        # Generate fit notes
        fit_notes = self._generate_fit_notes(
            gaps,
            profile.preferences.fit_preference,
            chart.fit_type
        )
        
        # Alternative sizes (within 10% of best score)
        alternatives = [
            (size, score) for size, score in size_scores[1:]
            if score >= best_score * 0.9
        ]
        
        return SizeRecommendation(
            brand=brand,
            category=category,
            recommended_size=best_size,
            confidence=round(best_score, 2),
            alternative_sizes=alternatives[:3],  # Top 3 alternatives
            fit_notes=fit_notes,
            measurement_gaps=gaps
        )
    
    def _calculate_measurement_gaps(self,
                                   measurements: BodyMeasurements,
                                   size_ranges: Dict[str, Tuple[float, float]]) -> Dict[str, float]:
        """Calculate difference between user measurements and size ranges"""
        gaps = {}
        
        for measure_name, (min_val, max_val) in size_ranges.items():
            user_val = getattr(measurements, measure_name, None)
            if user_val is None:
                continue
            
            center = (min_val + max_val) / 2
            gap = user_val - center
            gap_percent = (gap / center) * 100
            
            gaps[measure_name] = round(gap_percent, 1)
        
        return gaps
    
    def _generate_fit_notes(self,
                           gaps: Dict[str, float],
                           preference: FitPreference,
                           brand_fit: str) -> List[str]:
        """Generate human-readable fit notes"""
        notes = []
        
        # Check for tight areas
        tight_threshold = -5 if preference == FitPreference.LOOSE else -3
        tight_areas = [m for m, g in gaps.items() if g < tight_threshold]
        if tight_areas:
            notes.append(f"May be tight in: {', '.join(tight_areas)}")
        
        # Check for loose areas
        loose_threshold = 8 if preference == FitPreference.TIGHT else 5
        loose_areas = [m for m, g in gaps.items() if g > loose_threshold]
        if loose_areas:
            notes.append(f"May be loose in: {', '.join(loose_areas)}")
        
        # Brand fit advice
        if brand_fit == "slim" and preference == FitPreference.LOOSE:
            notes.append("Brand runs slim - consider sizing up for looser fit")
        elif brand_fit == "relaxed" and preference == FitPreference.TIGHT:
            notes.append("Brand runs relaxed - consider sizing down for tighter fit")
        
        return notes
    
    def get_all_recommendations(self,
                               profile: FitIDProfile,
                               category: Optional[ClothingCategory] = None) -> Dict[str, List[SizeRecommendation]]:
        """
        Get recommendations for all brands in a category
        
        Returns:
            Dict mapping brand to list of recommendations
        """
        results = {}
        
        brands = self.size_db.list_brands()
        
        for brand in brands:
            if category:
                rec = self.recommend_size(profile, brand, category)
                if rec:
                    results[brand] = [rec]
            else:
                # Get all categories for brand
                brand_recs = []
                for cat in ClothingCategory:
                    rec = self.recommend_size(profile, brand, cat)
                    if rec:
                        brand_recs.append(rec)
                if brand_recs:
                    results[brand] = brand_recs
        
        return results
    
    def convert_size(self,
                    size: str,
                    from_brand: str,
                    to_brand: str,
                    category: ClothingCategory) -> Optional[str]:
        """
        Convert size between brands based on measurement equivalence
        
        Args:
            size: Size in from_brand
            from_brand: Source brand
            to_brand: Target brand
            category: Clothing category
            
        Returns:
            Equivalent size in to_brand or None
        """
        from_chart = self.size_db.get_chart(from_brand, category)
        to_chart = self.size_db.get_chart(to_brand, category)
        
        if not from_chart or not to_chart:
            return None
        
        # Get measurement ranges for source size
        if size not in from_chart.sizes:
            return None
        
        source_ranges = from_chart.sizes[size]
        
        # Find best matching size in target brand
        best_match = None
        best_score = 0.0
        
        for to_size, to_ranges in to_chart.sizes.items():
            # Calculate overlap of measurement ranges
            overlap_scores = []
            for measure in from_chart.measurements:
                if measure in to_ranges:
                    from_min, from_max = source_ranges[measure]
                    to_min, to_max = to_ranges[measure]
                    
                    # Calculate range overlap
                    overlap = max(0, min(from_max, to_max) - max(from_min, to_min))
                    from_range = from_max - from_min
                    
                    if from_range > 0:
                        overlap_scores.append(overlap / from_range)
            
            if overlap_scores:
                avg_overlap = sum(overlap_scores) / len(overlap_scores)
                if avg_overlap > best_score:
                    best_score = avg_overlap
                    best_match = to_size
        
        return best_match if best_score > 0.5 else None
