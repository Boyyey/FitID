"""
Profile API Routes
User profile CRUD operations
"""

from fastapi import APIRouter, HTTPException, status
from typing import List, Optional

from fitid.core.profile import (
    FitIDProfile, BodyMeasurements, SkinProfile, 
    UserPreferences, ProfileManager
)

router = APIRouter()
profile_manager = ProfileManager()


@router.post("/", response_model=FitIDProfile, status_code=status.HTTP_201_CREATED)
async def create_profile(
    measurements: BodyMeasurements,
    skin_profile: Optional[SkinProfile] = None,
    preferences: Optional[UserPreferences] = None
):
    """Create a new FitID profile"""
    profile = profile_manager.create_profile(measurements, skin_profile, preferences)
    return profile


@router.get("/{user_id}", response_model=FitIDProfile)
async def get_profile(user_id: str):
    """Retrieve a profile by user ID"""
    profile = profile_manager.get_profile(user_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile


@router.put("/{user_id}", response_model=FitIDProfile)
async def update_profile(user_id: str, updates: dict):
    """Update profile fields"""
    profile = profile_manager.update_profile(user_id, **updates)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_profile(user_id: str):
    """Delete a profile (GDPR compliance)"""
    success = profile_manager.delete_profile(user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Profile not found")
    return None


@router.get("/", response_model=List[FitIDProfile])
async def list_profiles():
    """List all profiles (admin use)"""
    return profile_manager.list_profiles()
