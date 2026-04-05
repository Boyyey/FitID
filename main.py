"""
FitID - Main Entry Point
Run the API server or execute demo
"""

import sys
import uvicorn
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from fitid.config import get_settings


def run_server(host: str = "0.0.0.0", port: int = 8000, reload: bool = False):
    """Run the FastAPI server"""
    settings = get_settings()
    print(f"🚀 Starting {settings.APP_NAME} v{settings.VERSION}")
    print(f"📍 API Documentation: http://{host}:{port}/docs")
    print(f"🔍 ReDoc: http://{host}:{port}/redoc")
    
    uvicorn.run(
        "fitid.api.main:app",
        host=host,
        port=port,
        reload=reload,
        log_level="info"
    )


def run_demo():
    """Run a demo of FitID capabilities"""
    print("=" * 60)
    print("FitID - Universal Fit Identity Demo")
    print("=" * 60)
    
    from fitid.core.profile import (
        FitIDProfile, BodyMeasurements, SkinProfile, 
        UserPreferences, SkinTone, Undertone, FitPreference
    )
    from fitid.engines.fit_recommendation import FitRecommendationEngine, ClothingCategory
    from fitid.engines.product_matching import ProductCatalog
    
    # Create a sample profile
    print("\n👤 Creating FitID Profile...")
    measurements = BodyMeasurements(
        height_cm=175.0,
        weight_kg=70.0,
        chest_cm=96.0,
        waist_cm=82.0,
        hip_cm=94.0,
        shoulder_width_cm=44.0,
        arm_length_cm=62.0,
        inseam_cm=81.0
    )
    
    skin_profile = SkinProfile(
        tone=SkinTone.MEDIUM,
        undertone=Undertone.WARM,
        sensitivity_level=3,
        dominant_color_rgb=(180, 140, 120),
        fabric_sensitivities=[],
        oiliness=4,
        dryness=2
    )
    
    preferences = UserPreferences(
        fit_preference=FitPreference.REGULAR,
        preferred_fabrics=["cotton", "linen"],
        avoided_fabrics=["synthetics", "wool"],
        preferred_brands=["Nike", "Levi's"],
        style_categories=["casual", "activewear"]
    )
    
    profile = FitIDProfile(
        body_measurements=measurements,
        skin_profile=skin_profile,
        preferences=preferences,
        data_consent=True,
        biometric_consent=True
    )
    
    print(f"✅ Profile created: {profile.user_id}")
    print(f"   Height: {measurements.height_cm}cm")
    print(f"   Skin Tone: {skin_profile.tone.value} ({skin_profile.undertone.value} undertone)")
    
    # Generate recommendations
    print("\n📏 Generating Size Recommendations...")
    rec_engine = FitRecommendationEngine()
    
    for brand in ["Nike", "Levi's", "Zara"]:
        for category in [ClothingCategory.TOPS, ClothingCategory.BOTTOMS]:
            rec = rec_engine.recommend_size(profile, brand, category)
            if rec:
                profile.set_size_mapping(brand, rec.recommended_size)
                print(f"   {brand} {category.value}: Size {rec.recommended_size} (confidence: {rec.confidence:.0%})")
    
    # Product matching
    print("\n👕 Finding Compatible Products...")
    catalog = ProductCatalog()
    catalog.seed_sample_products()
    
    matches = catalog.engine.find_compatible_products(profile, min_score=40, limit=10)
    
    for match in matches[:5]:
        status = "✅" if match.is_compatible else "⚠️"
        print(f"   {status} {match.product.name} ({match.product.brand})")
        print(f"      Match Score: {match.match_score:.0f}%")
        if match.size_recommendation:
            print(f"      Recommended Size: {match.size_recommendation.recommended_size}")
        if match.match_reasons:
            print(f"      Why: {', '.join(match.match_reasons[:2])}")
    
    # Business Intelligence
    print("\n📊 Business Intelligence Preview...")
    from fitid.engines.business_intelligence import BusinessIntelligenceEngine
    
    bi_engine = BusinessIntelligenceEngine()
    bi_engine.ingest_profile(profile)
    
    # Simulate purchase
    bi_engine.ingest_purchase(
        anonymized_user_id="user-123",
        product_id="levis-jeans-501",
        brand="Levi's",
        size="32",
        returned=False
    )
    
    metrics = bi_engine.generate_metrics(days=30)
    print(f"   Total Profiles: {metrics.total_profiles}")
    print(f"   Top Demands: {', '.join(metrics.top_demands) if metrics.top_demands else 'N/A'}")
    
    # Return prediction
    print("\n🔮 Return Prediction...")
    prediction = bi_engine.predict_return_likelihood(profile, "Nike", "M")
    risk = "LOW ✅" if prediction.is_low_risk() else "HIGH ⚠️" if prediction.is_high_risk() else "MEDIUM"
    print(f"   Return Probability: {prediction.return_probability:.0%} ({risk})")
    if prediction.risk_factors:
        print(f"   Risk Factors: {', '.join(prediction.risk_factors)}")
    
    print("\n" + "=" * 60)
    print("Demo completed! FitID is ready to use.")
    print("Run 'python main.py server' to start the API server.")
    print("=" * 60)


def main():
    """Main entry point"""
    command = sys.argv[1] if len(sys.argv) > 1 else "demo"
    
    if command == "server":
        # Check for host/port args
        host = sys.argv[2] if len(sys.argv) > 2 else "0.0.0.0"
        port = int(sys.argv[3]) if len(sys.argv) > 3 else 8000
        run_server(host, port)
    elif command == "demo":
        run_demo()
    elif command == "help":
        print("FitID - Universal Fit Identity System")
        print("")
        print("Usage:")
        print("  python main.py server [host] [port]  - Run API server")
        print("  python main.py demo                - Run demo")
        print("  python main.py help                - Show this help")
    else:
        print(f"Unknown command: {command}")
        print("Run 'python main.py help' for usage information")


if __name__ == "__main__":
    main()
