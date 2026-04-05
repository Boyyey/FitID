"""
Business Intelligence API Routes
Analytics and insights for brands
"""

from fastapi import APIRouter, HTTPException, Query
from typing import Optional

from fitid.engines.business_intelligence import BusinessIntelligenceEngine
from fitid.core.profile import ProfileManager

router = APIRouter()
bi_engine = BusinessIntelligenceEngine()
profile_manager = ProfileManager()


@router.get("/metrics")
async def get_metrics(
    days: int = Query(30, ge=1, le=365),
    brand: Optional[str] = None
):
    """
    Get anonymized business intelligence metrics
    
    Returns aggregated data on user demographics and sizing
    """
    metrics = bi_engine.generate_metrics(days, brand)
    
    return {
        "period": {
            "start": metrics.period_start.isoformat(),
            "end": metrics.period_end.isoformat()
        },
        "summary": {
            "total_profiles": metrics.total_profiles,
            "new_profiles": metrics.new_profiles,
            "active_scans": metrics.active_scans
        },
        "demographics": {
            "height_distribution": metrics.height_distribution,
            "body_types": metrics.body_type_distribution,
            "skin_tones": metrics.skin_tone_distribution,
            "undertones": metrics.undertone_distribution,
            "sensitivity_levels": metrics.sensitivity_distribution
        },
        "brand_data": metrics.brand_size_matches,
        "insights": {
            "top_demands": metrics.top_demands,
            "inventory_recommendations": metrics.inventory_recommendations
        }
    }


@router.get("/return-prediction/{user_id}")
async def predict_return(
    user_id: str,
    brand: str = Query(...),
    size: str = Query(...)
):
    """
    Predict return likelihood for a purchase
    
    Helps brands assess risk before fulfillment
    """
    profile = profile_manager.get_profile(user_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    
    prediction = bi_engine.predict_return_likelihood(profile, brand, size)
    
    return {
        "user_id": user_id,
        "brand": brand,
        "selected_size": size,
        "confidence_score": prediction.confidence_score,
        "return_probability": prediction.return_probability,
        "risk_level": (
            "low" if prediction.is_low_risk()
            else "high" if prediction.is_high_risk()
            else "medium"
        ),
        "risk_factors": prediction.risk_factors
    }


@router.post("/ingest-purchase")
async def ingest_purchase(data: dict):
    """
    Ingest purchase data for return analysis
    
    Brands should call this after purchase and update with return status
    """
    bi_engine.ingest_purchase(
        anonymized_user_id=data.get("user_id"),
        product_id=data.get("product_id"),
        brand=data.get("brand"),
        size=data.get("size"),
        returned=data.get("returned", False),
        return_reason=data.get("return_reason")
    )
    
    return {"status": "ingested"}


@router.get("/export")
async def export_anonymized_data():
    """
    Export fully anonymized dataset
    
    For external analysis with complete privacy protection
    """
    data = bi_engine.export_anonymized_dataset()
    return {"data": data}
