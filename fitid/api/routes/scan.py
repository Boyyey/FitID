"""
Body Scan API Routes
Image upload and measurement extraction
"""

from fastapi import APIRouter, UploadFile, File, HTTPException, Form, status
from typing import Optional
import tempfile
import os

from fitid.engines.body_scan import BodyScanEngine, MeasurementValidator
from fitid.core.profile import ProfileManager

router = APIRouter()
scan_engine = BodyScanEngine()
profile_manager = ProfileManager()


@router.post("/body")
async def scan_body(
    user_id: str = Form(...),
    height_cm: float = Form(...),
    gender: str = Form("male"),
    image: UploadFile = File(...)
):
    """
    Upload body image for measurement extraction
    
    - **user_id**: User's FitID profile ID
    - **height_cm**: User's actual height for calibration
    - **gender**: male or female for proportion adjustments
    - **image**: Full-body image
    """
    # Validate inputs
    if height_cm < 100 or height_cm > 250:
        raise HTTPException(status_code=400, detail="Height must be between 100-250cm")
    
    if gender not in ["male", "female"]:
        raise HTTPException(status_code=400, detail="Gender must be 'male' or 'female'")
    
    # Get profile
    profile = profile_manager.get_profile(user_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    
    # Save uploaded file temporarily
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as tmp:
            content = await image.read()
            tmp.write(content)
            tmp_path = tmp.name
        
        # Process scan
        measurements, confidence = scan_engine.scan_from_image(tmp_path, height_cm, gender)
        
        if measurements is None:
            raise HTTPException(
                status_code=422, 
                detail="Could not detect body pose in image. Please ensure full body is visible."
            )
        
        # Validate measurements
        is_valid, errors = MeasurementValidator.validate(measurements)
        
        # Update profile
        profile.update_measurements(measurements, confidence)
        
        return {
            "success": True,
            "measurements": measurements.model_dump(),
            "confidence": confidence,
            "validation": {
                "is_valid": is_valid,
                "errors": errors
            },
            "scan_count": profile.scan_count
        }
        
    finally:
        # Cleanup temp file
        if 'tmp_path' in locals() and os.path.exists(tmp_path):
            os.remove(tmp_path)


@router.post("/skin")
async def scan_skin(
    user_id: str = Form(...),
    image: UploadFile = File(...)
):
    """
    Upload facial image for skin analysis
    
    - **user_id**: User's FitID profile ID
    - **image**: Facial image for skin tone/undertone analysis
    """
    from fitid.engines.skin_analysis import SkinAnalysisEngine
    
    # Get profile
    profile = profile_manager.get_profile(user_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    
    skin_engine = SkinAnalysisEngine()
    
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as tmp:
            content = await image.read()
            tmp.write(content)
            tmp_path = tmp.name
        
        # Analyze skin
        result = skin_engine.analyze_skin(tmp_path)
        
        if not result.face_detected:
            raise HTTPException(
                status_code=422,
                detail="Could not detect face in image. Please ensure face is clearly visible."
            )
        
        # Create skin profile
        from fitid.core.profile import SkinProfile
        skin_profile = SkinProfile(
            tone=result.tone,
            undertone=result.undertone,
            sensitivity_level=5,  # Default, can be refined via questionnaire
            dominant_color_rgb=result.dominant_color,
            fabric_sensitivities=result.sensitivity_indicators
        )
        
        # Update profile
        profile.update_skin_profile(skin_profile)
        
        return {
            "success": True,
            "skin_profile": skin_profile.model_dump(),
            "confidence": result.confidence,
            "indicators": result.sensitivity_indicators
        }
        
    finally:
        if 'tmp_path' in locals() and os.path.exists(tmp_path):
            os.remove(tmp_path)
