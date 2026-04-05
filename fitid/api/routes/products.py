"""
Products API Routes
Product catalog and matching
"""

from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional

from fitid.engines.product_matching import ProductCatalog, ProductCategory, Product
from fitid.engines.fit_recommendation import FitRecommendationEngine, ClothingCategory
from fitid.core.profile import ProfileManager

router = APIRouter()
catalog = ProductCatalog()
catalog.seed_sample_products()
product_engine = catalog.engine
rec_engine = FitRecommendationEngine()
profile_manager = ProfileManager()


@router.get("/compatible/{user_id}")
async def get_compatible_products(
    user_id: str,
    category: Optional[ProductCategory] = None,
    brand: Optional[str] = None,
    min_score: float = Query(50.0, ge=0, le=100),
    limit: int = Query(50, ge=1, le=100)
):
    """
    Get products compatible with user's FitID profile
    
    Returns products ranked by match score with compatibility details
    """
    profile = profile_manager.get_profile(user_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    
    matches = product_engine.find_compatible_products(
        profile, category, brand, min_score, limit
    )
    
    return {
        "user_id": user_id,
        "total_matches": len(matches),
        "products": [
            {
                "id": m.product.id,
                "name": m.product.name,
                "brand": m.product.brand,
                "category": m.product.category.value,
                "price": m.product.price,
                "match_score": m.match_score,
                "is_compatible": m.is_compatible,
                "recommended_size": (
                    m.size_recommendation.recommended_size 
                    if m.size_recommendation else None
                ),
                "match_reasons": m.match_reasons,
                "warnings": m.warnings
            }
            for m in matches
        ]
    }


@router.get("/{product_id}")
async def get_product(product_id: str):
    """Get product details"""
    product = product_engine.get_product(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    return {
        "id": product.id,
        "name": product.name,
        "brand": product.brand,
        "category": product.category.value,
        "subcategory": product.subcategory,
        "available_sizes": product.available_sizes,
        "fabrics": product.fabrics,
        "colors": product.colors,
        "features": product.features,
        "hypoallergenic": product.hypoallergenic,
        "organic": product.organic,
        "sustainable": product.sustainable,
        "price": product.price,
        "currency": product.currency,
        "tags": product.tags
    }


@router.post("/seed")
async def seed_products():
    """Seed sample products (for testing)"""
    count = catalog.seed_sample_products()
    return {"message": f"Seeded {count} sample products"}
