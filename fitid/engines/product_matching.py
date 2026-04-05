"""
Product Matching Engine
Filters and matches products based on user profile compatibility
"""

from typing import List, Dict, Optional, Set, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime

from fitid.core.profile import FitIDProfile, SkinProfile, UserPreferences
from fitid.engines.fit_recommendation import SizeRecommendation, ClothingCategory


class ProductCategory(str, Enum):
    CLOTHING = "clothing"
    FOOTWEAR = "footwear"
    ACCESSORIES = "accessories"
    BEAUTY = "beauty"
    HOME = "home"


@dataclass
class Product:
    """Product representation"""
    id: str
    name: str
    brand: str
    category: ProductCategory
    subcategory: str  # e.g., "t-shirts", "jeans"
    
    # Size information
    available_sizes: List[str]
    size_type: str  # "alpha", "numeric", "universal"
    
    # Physical properties
    fabrics: List[str] = field(default_factory=list)
    colors: List[str] = field(default_factory=list)
    
    # Care instructions and features
    care_instructions: List[str] = field(default_factory=list)
    features: List[str] = field(default_factory=list)
    
    # Compatibility flags
    hypoallergenic: bool = False
    organic: bool = False
    sustainable: bool = False
    
    # Pricing
    price: float = 0.0
    currency: str = "USD"
    
    # Metadata
    tags: List[str] = field(default_factory=list)
    added_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class MatchResult:
    """Result of product matching against user profile"""
    product: Product
    match_score: float  # 0-100
    is_compatible: bool
    
    # Specific match details
    size_recommendation: Optional[SizeRecommendation] = None
    compatibility_factors: Dict[str, float] = field(default_factory=dict)
    warnings: List[str] = field(default_factory=list)
    
    # Explanation
    match_reasons: List[str] = field(default_factory=list)
    mismatch_reasons: List[str] = field(default_factory=list)


class ProductMatchingEngine:
    """
    Filters and ranks products based on user profile compatibility
    """
    
    # Fabric compatibility mapping for skin sensitivities
    SAFE_FABRICS_BY_SENSITIVITY = {
        "low": ["cotton", "linen", "silk", "wool", "polyester", "nylon", "spandex"],
        "medium": ["cotton", "organic cotton", "linen", "silk", "modal", "tencel"],
        "high": ["organic cotton", "silk", "undyed cotton", "bamboo"],
        "severe": ["certified organic cotton", "silk", "undyed natural fibers"],
    }
    
    # Known irritant fabrics
    IRRITANT_FABRICS = [
        "synthetic dyes", "formaldehyde-treated", "azo dyes",
        "heavy wool", "scratchy acrylic"
    ]
    
    def __init__(self):
        self._products: Dict[str, Product] = {}
    
    def add_product(self, product: Product):
        """Add product to catalog"""
        self._products[product.id] = product
    
    def get_product(self, product_id: str) -> Optional[Product]:
        """Retrieve product by ID"""
        return self._products.get(product_id)
    
    def _check_fabric_compatibility(self,
                                   product: Product,
                                   skin_profile: Optional[SkinProfile]) -> Tuple[bool, List[str]]:
        """
        Check if product fabrics are compatible with user's skin
        
        Returns:
            (is_compatible, list_of_warnings)
        """
        if not skin_profile:
            return True, []
        
        # Determine sensitivity level
        if skin_profile.sensitivity_level <= 2:
            level = "low"
        elif skin_profile.sensitivity_level <= 5:
            level = "medium"
        elif skin_profile.sensitivity_level <= 7:
            level = "high"
        else:
            level = "severe"
        
        safe_fabrics = self.SAFE_FABRICS_BY_SENSITIVITY[level]
        warnings = []
        
        # Check each fabric
        for fabric in product.fabrics:
            fabric_lower = fabric.lower()
            
            # Check for known irritants
            for irritant in self.IRRITANT_FABRICS:
                if irritant in fabric_lower:
                    warnings.append(f"Contains potential irritant: {fabric}")
            
            # Check if fabric is in safe list
            is_safe = any(safe in fabric_lower for safe in safe_fabrics)
            if not is_safe and level in ["high", "severe"]:
                warnings.append(f"Fabric '{fabric}' may irritate sensitive skin")
        
        # Product is compatible if no severe warnings
        is_compatible = len([w for w in warnings if "irritant" in w]) == 0
        
        return is_compatible, warnings
    
    def _check_color_compatibility(self,
                                  product: Product,
                                  skin_profile: Optional[SkinProfile]) -> float:
        """
        Score color compatibility with skin tone
        
        Returns:
            Compatibility score 0-1
        """
        if not skin_profile:
            return 0.5  # Neutral if no skin data
        
        # Simplified color compatibility rules
        undertone = skin_profile.undertone
        score = 0.5
        
        # Warm undertone compatibility
        warm_colors = ["red", "orange", "yellow", "olive", "gold", "coral", "peach", "cream"]
        cool_colors = ["blue", "purple", "pink", "green", "silver", "white", "gray"]
        
        for color in product.colors:
            color_lower = color.lower()
            
            if undertone.value == "warm":
                if any(c in color_lower for c in warm_colors):
                    score += 0.15
                elif any(c in color_lower for c in cool_colors):
                    score -= 0.1
            elif undertone.value == "cool":
                if any(c in color_lower for c in cool_colors):
                    score += 0.15
                elif any(c in color_lower for c in warm_colors):
                    score -= 0.1
            else:  # Neutral
                score += 0.05  # Small boost for neutral skin
        
        return min(1.0, max(0.0, score))
    
    def _check_preference_match(self,
                               product: Product,
                               preferences: UserPreferences) -> float:
        """
        Score product against user preferences
        
        Returns:
            Preference match score 0-1
        """
        score = 0.5
        matches = 0
        checks = 0
        
        # Fabric preference check
        if preferences.preferred_fabrics:
            checks += 1
            pref_fabrics = [f.lower() for f in preferences.preferred_fabrics]
            for fabric in product.fabrics:
                if any(pf in fabric.lower() for pf in pref_fabrics):
                    matches += 1
        
        # Avoided fabrics check
        if preferences.avoided_fabrics:
            checks += 1
            avoided = [f.lower() for f in preferences.avoided_fabrics]
            has_avoided = any(
                any(av in fabric.lower() for av in avoided)
                for fabric in product.fabrics
            )
            if not has_avoided:
                matches += 1
        
        # Brand preference check
        if preferences.preferred_brands:
            checks += 1
            if product.brand in preferences.preferred_brands:
                matches += 1
        
        # Hypoallergenic preference (implied by sensitivity)
        if preferences.fit_preference:  # Just using this as a proxy for any preference
            checks += 1
            matches += 0.5  # Base match
        
        if checks > 0:
            score = matches / checks
        
        return score
    
    def match_product(self,
                     product: Product,
                     profile: FitIDProfile,
                     size_rec: Optional[SizeRecommendation] = None) -> MatchResult:
        """
        Match a single product against user profile
        
        Args:
            product: Product to evaluate
            profile: User's FitID profile
            size_rec: Pre-calculated size recommendation (optional)
            
        Returns:
            MatchResult with score and compatibility details
        """
        factors = {}
        warnings = []
        match_reasons = []
        mismatch_reasons = []
        
        # 1. Size compatibility (40% weight)
        if size_rec:
            factors['size'] = size_rec.confidence * 0.4
            if size_rec.confidence > 0.8:
                match_reasons.append(f"Perfect size match: {size_rec.recommended_size}")
            elif size_rec.confidence > 0.6:
                match_reasons.append(f"Good size match: {size_rec.recommended_size}")
            else:
                mismatch_reasons.append("Size match is uncertain")
                warnings.extend(size_rec.fit_notes)
        else:
            factors['size'] = 0.0
            mismatch_reasons.append("Size recommendation unavailable")
        
        # 2. Fabric compatibility (25% weight)
        fabric_compatible, fabric_warnings = self._check_fabric_compatibility(
            product, profile.skin_profile
        )
        factors['fabric'] = 0.25 if fabric_compatible else 0.05
        if fabric_compatible:
            match_reasons.append("Fabrics are skin-safe")
        else:
            mismatch_reasons.append("Fabric may cause irritation")
        warnings.extend(fabric_warnings)
        
        # 3. Color compatibility (15% weight)
        color_score = self._check_color_compatibility(product, profile.skin_profile)
        factors['color'] = color_score * 0.15
        if color_score > 0.7:
            match_reasons.append("Colors complement your skin tone")
        
        # 4. Preference match (20% weight)
        pref_score = self._check_preference_match(product, profile.preferences)
        factors['preference'] = pref_score * 0.2
        if pref_score > 0.7:
            match_reasons.append("Matches your style preferences")
        
        # Calculate total score
        total_score = sum(factors.values()) * 100
        
        # Determine compatibility threshold
        is_compatible = (
            factors['size'] >= 0.2 and  # At least some size match
            fabric_compatible and
            total_score >= 40  # Minimum threshold
        )
        
        return MatchResult(
            product=product,
            match_score=round(total_score, 1),
            is_compatible=is_compatible,
            size_recommendation=size_rec,
            compatibility_factors=factors,
            warnings=warnings,
            match_reasons=match_reasons,
            mismatch_reasons=mismatch_reasons
        )
    
    def find_compatible_products(self,
                                profile: FitIDProfile,
                                category: Optional[ProductCategory] = None,
                                brand: Optional[str] = None,
                                min_score: float = 50.0,
                                limit: int = 50) -> List[MatchResult]:
        """
        Find all compatible products for a user
        
        Args:
            profile: User's FitID profile
            category: Filter by product category
            brand: Filter by brand
            min_score: Minimum match score threshold
            limit: Maximum results to return
            
        Returns:
            List of MatchResult objects, sorted by score
        """
        results = []
        
        for product in self._products.values():
            # Apply filters
            if category and product.category != category:
                continue
            if brand and product.brand != brand:
                continue
            
            # Match product
            match = self.match_product(product, profile)
            
            # Apply score threshold
            if match.match_score >= min_score:
                results.append(match)
        
        # Sort by score descending
        results.sort(key=lambda r: r.match_score, reverse=True)
        
        return results[:limit]
    
    def batch_add_products(self, products: List[Product]):
        """Add multiple products to catalog"""
        for product in products:
            self.add_product(product)


class ProductCatalog:
    """Product catalog management"""
    
    def __init__(self):
        self.engine = ProductMatchingEngine()
    
    def seed_sample_products(self):
        """Add sample products for testing"""
        sample_products = [
            Product(
                id="nike-tshirt-001",
                name="Nike Dri-FIT T-Shirt",
                brand="Nike",
                category=ProductCategory.CLOTHING,
                subcategory="t-shirts",
                available_sizes=["S", "M", "L", "XL"],
                size_type="alpha",
                fabrics=["polyester", "cotton blend"],
                colors=["black", "white", "gray", "navy"],
                features=["moisture-wicking", "breathable"],
                hypoallergenic=False,
                price=35.00,
                tags=["activewear", "casual", "sport"]
            ),
            Product(
                id="levis-jeans-501",
                name="Levi's 501 Original Jeans",
                brand="Levi's",
                category=ProductCategory.CLOTHING,
                subcategory="jeans",
                available_sizes=["28", "30", "32", "34", "36", "38"],
                size_type="numeric",
                fabrics=["cotton", "denim"],
                colors=["blue", "black", "indigo"],
                features=["classic fit", "durable"],
                hypoallergenic=True,
                price=89.50,
                tags=["casual", "classic", "denim"]
            ),
            Product(
                id="zara-linen-shirt",
                name="Zara Premium Linen Shirt",
                brand="Zara",
                category=ProductCategory.CLOTHING,
                subcategory="shirts",
                available_sizes=["S", "M", "L", "XL"],
                size_type="alpha",
                fabrics=["linen", "cotton"],
                colors=["white", "beige", "light blue", "olive"],
                features=["breathable", "lightweight"],
                hypoallergenic=True,
                organic=False,
                price=49.90,
                tags=["summer", "smart casual", "breathable"]
            ),
            Product(
                id="organic-cotton-tee",
                name="100% Organic Cotton T-Shirt",
                brand="EcoWear",
                category=ProductCategory.CLOTHING,
                subcategory="t-shirts",
                available_sizes=["XS", "S", "M", "L", "XL", "XXL"],
                size_type="alpha",
                fabrics=["organic cotton", "undyed cotton"],
                colors=["natural white", "beige", "earth tones"],
                features=["hypoallergenic", "undyed", "chemical-free"],
                hypoallergenic=True,
                organic=True,
                sustainable=True,
                price=28.00,
                tags=["eco-friendly", "sensitive skin", "organic"]
            ),
        ]
        
        self.engine.batch_add_products(sample_products)
        return len(sample_products)
