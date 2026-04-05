"""
Recommendations API Routes
Size and fit recommendations
"""

from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional, Dict

from fitid.engines.fit_recommendation import (
    FitRecommendationEngine, ClothingCategory, SizeRecommendation
)
from fitid.core.profile import ProfileManager

router = APIRouter()
rec_engine = FitRecommendationEngine()
profile_manager = ProfileManager()


@router.get("/size/{user_id}")
async def get_size_recommendation(
    user_id: str,
    brand: str = Query(..., description="Brand name"),
    category: ClothingCategory = Query(..., description="Clothing category")
):
    """
    Get size recommendation for a specific brand and category
    
    Returns recommended size, confidence score, and fit notes
    """
    profile = profile_manager.get_profile(user_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    
    recommendation = rec_engine.recommend_size(profile, brand, category)
    
    if not recommendation:
        raise HTTPException(
            status_code=404, 
            detail=f"No size chart available for {brand} {category.value}"
        )
    
    return {
        "brand": recommendation.brand,
        "category": recommendation.category.value,
        "recommended_size": recommendation.recommended_size,
        "confidence": recommendation.confidence,
        "alternative_sizes": [
            {"size": s, "score": round(score, 2)} 
            for s, score in recommendation.alternative_sizes
        ],
        "fit_notes": recommendation.fit_notes,
        "measurement_gaps": recommendation.measurement_gaps
    }


@router.get("/all/{user_id}")
async def get_all_recommendations(
    user_id: str,
    category: Optional[ClothingCategory] = None
):
    """
    Get recommendations for all available brands
    
    Optionally filter by clothing category
    """
    profile = profile_manager.get_profile(user_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    
    recommendations = rec_engine.get_all_recommendations(profile, category)
    
    # Format response
    result = {}
    for brand, recs in recommendations.items():
        result[brand] = [
            {
                "category": r.category.value,
                "size": r.recommended_size,
                "confidence": r.confidence
            }
            for r in recs
        ]
    
    return {
        "user_id": user_id,
        "recommendations": result,
        "total_brands": len(result)
    }


@router.get("/convert")
async def convert_size(
    size: str = Query(..., description="Source size"),
    from_brand: str = Query(..., description="Source brand"),
    to_brand: str = Query(..., description="Target brand"),
    category: ClothingCategory = Query(..., description="Clothing category")
):
    """
    Convert size between brands
    
    Returns equivalent size in target brand based on measurement mapping
    """
    converted = rec_engine.convert_size(size, from_brand, to_brand, category)
    
    if not converted:
        raise HTTPException(
            status_code=404,
            detail=f"Cannot convert {size} from {from_brand} to {to_brand}"
        )
    
    return {
        "source": {"size": size, "brand": from_brand},
        "target": {"size": converted, "brand": to_brand},
        "category": category.value
    }
