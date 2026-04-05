"""
Core User Profile System - Foundation of FitID
Stores body measurements, skin data, preferences, and sensitivities
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum
import uuid


class FitPreference(str, Enum):
    TIGHT = "tight"
    REGULAR = "regular"
    LOOSE = "loose"


class Undertone(str, Enum):
    WARM = "warm"
    COOL = "cool"
    NEUTRAL = "neutral"


class SkinTone(str, Enum):
    FAIR = "fair"
    LIGHT = "light"
    MEDIUM = "medium"
    OLIVE = "olive"
    TAN = "tan"
    DEEP = "deep"
    DARK = "dark"


class BodyMeasurements(BaseModel):
    """Body measurements extracted from scan"""
    height_cm: float = Field(..., gt=0, lt=300, description="Height in centimeters")
    weight_kg: Optional[float] = Field(None, gt=0, lt=500)
    
    # Upper body
    chest_cm: Optional[float] = None
    bust_cm: Optional[float] = None  # For women's sizing
    waist_cm: float = Field(..., gt=0)
    shoulder_width_cm: Optional[float] = None
    arm_length_cm: Optional[float] = None
    neck_cm: Optional[float] = None
    
    # Lower body
    hip_cm: float = Field(..., gt=0)
    inseam_cm: Optional[float] = None
    thigh_cm: Optional[float] = None
    calf_cm: Optional[float] = None
    
    # Proportions (derived from measurements)
    waist_to_hip_ratio: Optional[float] = None
    leg_to_torso_ratio: Optional[float] = None
    
    # Posture data
    shoulder_angle: Optional[float] = None  # For posture analysis
    spine_curvature: Optional[float] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "height_cm": 175.0,
                "weight_kg": 70.0,
                "chest_cm": 96.0,
                "waist_cm": 82.0,
                "hip_cm": 94.0,
                "shoulder_width_cm": 44.0,
                "arm_length_cm": 62.0,
                "inseam_cm": 81.0
            }
        }


class SkinProfile(BaseModel):
    """Skin analysis results"""
    tone: SkinTone
    undertone: Undertone
    sensitivity_level: int = Field(..., ge=0, le=10)
    
    # RGB values for precise matching
    dominant_color_rgb: tuple[int, int, int]
    
    # Sensitivities
    fabric_sensitivities: List[str] = Field(default_factory=list)
    ingredient_sensitivities: List[str] = Field(default_factory=list)
    
    # Additional skin metrics
    oiliness: Optional[int] = Field(None, ge=0, le=10)
    dryness: Optional[int] = Field(None, ge=0, le=10)


class UserPreferences(BaseModel):
    """User shopping preferences"""
    fit_preference: FitPreference = FitPreference.REGULAR
    preferred_fabrics: List[str] = Field(default_factory=list)
    avoided_fabrics: List[str] = Field(default_factory=list)
    preferred_brands: List[str] = Field(default_factory=list)
    
    # Category preferences
    style_categories: List[str] = Field(default_factory=list)
    color_preferences: List[str] = Field(default_factory=list)
    
    # Notification settings
    email_notifications: bool = True
    push_notifications: bool = True


class FitIDProfile(BaseModel):
    """
    Core FitID Profile - Universal Fit Identity
    This is the foundation data structure for all FitID operations
    """
    
    # Identity
    user_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Core data
    body_measurements: BodyMeasurements
    skin_profile: Optional[SkinProfile] = None
    preferences: UserPreferences = Field(default_factory=UserPreferences)
    
    # Derived data
    size_mappings: Dict[str, str] = Field(default_factory=dict)  # brand -> size
    body_type_classification: Optional[str] = None
    
    # Privacy & Consent
    data_consent: bool = False
    biometric_consent: bool = False
    share_with_brands: bool = False
    
    # Metadata
    scan_count: int = 0
    last_scan_date: Optional[datetime] = None
    measurement_confidence: float = 0.0
    
    def update_measurements(self, measurements: BodyMeasurements, confidence: float):
        """Update body measurements with new scan data"""
        self.body_measurements = measurements
        self.measurement_confidence = confidence
        self.scan_count += 1
        self.last_scan_date = datetime.utcnow()
        self.updated_at = datetime.utcnow()
        
        # Recalculate proportions
        if measurements.waist_cm and measurements.hip_cm:
            self.body_measurements.waist_to_hip_ratio = (
                measurements.waist_cm / measurements.hip_cm
            )
    
    def update_skin_profile(self, skin_profile: SkinProfile):
        """Update skin analysis data"""
        self.skin_profile = skin_profile
        self.updated_at = datetime.utcnow()
    
    def set_size_mapping(self, brand: str, size: str):
        """Store computed size for a specific brand"""
        self.size_mappings[brand] = size
        self.updated_at = datetime.utcnow()
    
    def get_size_for_brand(self, brand: str) -> Optional[str]:
        """Retrieve stored size for a brand"""
        return self.size_mappings.get(brand)
    
    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "fitid-123-456",
                "body_measurements": {
                    "height_cm": 175.0,
                    "waist_cm": 82.0,
                    "hip_cm": 94.0
                },
                "skin_profile": {
                    "tone": "medium",
                    "undertone": "warm",
                    "sensitivity_level": 2
                },
                "preferences": {
                    "fit_preference": "regular",
                    "preferred_fabrics": ["cotton", "linen"]
                }
            }
        }


class ProfileManager:
    """Manages FitID profile CRUD operations"""
    
    def __init__(self):
        self._profiles: Dict[str, FitIDProfile] = {}
    
    def create_profile(self, 
                      measurements: BodyMeasurements,
                      skin_profile: Optional[SkinProfile] = None,
                      preferences: Optional[UserPreferences] = None) -> FitIDProfile:
        """Create a new FitID profile"""
        profile = FitIDProfile(
            body_measurements=measurements,
            skin_profile=skin_profile,
            preferences=preferences or UserPreferences()
        )
        self._profiles[profile.user_id] = profile
        return profile
    
    def get_profile(self, user_id: str) -> Optional[FitIDProfile]:
        """Retrieve a profile by user ID"""
        return self._profiles.get(user_id)
    
    def update_profile(self, user_id: str, **updates) -> Optional[FitIDProfile]:
        """Update profile fields"""
        profile = self._profiles.get(user_id)
        if profile:
            for key, value in updates.items():
                if hasattr(profile, key):
                    setattr(profile, key, value)
            profile.updated_at = datetime.utcnow()
        return profile
    
    def delete_profile(self, user_id: str) -> bool:
        """Delete a profile (GDPR compliance)"""
        if user_id in self._profiles:
            del self._profiles[user_id]
            return True
        return False
    
    def list_profiles(self) -> List[FitIDProfile]:
        """List all profiles (admin use)"""
        return list(self._profiles.values())
