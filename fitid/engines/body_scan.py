"""
Body Scan & Measurement Engine
Uses computer vision to extract body landmarks and calculate measurements
"""

import cv2
import numpy as np
from typing import Optional, List, Tuple, Dict
from dataclasses import dataclass
import mediapipe as mp

from fitid.core.profile import BodyMeasurements


@dataclass
class PoseLandmarks:
    """Container for pose detection results"""
    landmarks: List[Dict[str, float]]
    confidence: float
    image_height: int
    image_width: int


class BodyScanEngine:
    """
    AI-powered body scanning system
    Extracts body measurements from images/video using pose estimation
    """
    
    # Body landmark indices from MediaPipe Pose
    LANDMARK_SHOULDER_LEFT = 11
    LANDMARK_SHOULDER_RIGHT = 12
    LANDMARK_ELBOW_LEFT = 13
    LANDMARK_ELBOW_RIGHT = 14
    LANDMARK_WRIST_LEFT = 15
    LANDMARK_WRIST_RIGHT = 16
    LANDMARK_HIP_LEFT = 23
    LANDMARK_HIP_RIGHT = 24
    LANDMARK_KNEE_LEFT = 25
    LANDMARK_KNEE_RIGHT = 26
    LANDMARK_ANKLE_LEFT = 27
    LANDMARK_ANKLE_RIGHT = 28
    
    def __init__(self, confidence_threshold: float = 0.7):
        self.confidence_threshold = confidence_threshold
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(
            static_image_mode=True,
            model_complexity=2,
            enable_segmentation=True,
            min_detection_confidence=confidence_threshold
        )
        
        # Proportional measurement ratios based on anthropometric data
        # These are multipliers relative to height
        self.body_ratios = {
            'chest_to_height': 0.52,
            'waist_to_height': 0.42,
            'hip_to_height': 0.53,
            'shoulder_to_height': 0.25,
            'arm_to_height': 0.35,
            'inseam_to_height': 0.45,
            'neck_to_height': 0.18,
        }
    
    def detect_pose(self, image: np.ndarray) -> Optional[PoseLandmarks]:
        """
        Detect human pose from image
        
        Args:
            image: OpenCV image (BGR format)
            
        Returns:
            PoseLandmarks object with detected landmarks
        """
        # Convert BGR to RGB
        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        height, width = image.shape[:2]
        
        # Process image
        results = self.pose.process(rgb_image)
        
        if not results.pose_landmarks:
            return None
        
        # Extract landmarks
        landmarks = []
        min_confidence = 1.0
        
        for idx, landmark in enumerate(results.pose_landmarks.landmark):
            landmarks.append({
                'x': landmark.x * width,
                'y': landmark.y * height,
                'z': landmark.z,
                'visibility': landmark.visibility
            })
            min_confidence = min(min_confidence, landmark.visibility)
        
        return PoseLandmarks(
            landmarks=landmarks,
            confidence=min_confidence,
            image_height=height,
            image_width=width
        )
    
    def calculate_distance(self, 
                          landmarks: PoseLandmarks, 
                          point1_idx: int, 
                          point2_idx: int) -> float:
        """Calculate pixel distance between two landmarks"""
        p1 = landmarks.landmarks[point1_idx]
        p2 = landmarks.landmarks[point2_idx]
        
        return np.sqrt(
            (p1['x'] - p2['x'])**2 + 
            (p1['y'] - p2['y'])**2
        )
    
    def estimate_measurements(self, 
                              pose_data: PoseLandmarks,
                              height_cm: float,
                              gender: str = 'male') -> BodyMeasurements:
        """
        Estimate body measurements from pose data
        
        Args:
            pose_data: Detected pose landmarks
            height_cm: User's actual height in cm (calibration)
            gender: 'male' or 'female' for proportional adjustments
            
        Returns:
            BodyMeasurements with estimated values
        """
        # Calculate pixel-to-cm ratio using height
        head_to_ankle_pixels = self._get_height_pixels(pose_data)
        pixel_to_cm = height_cm / head_to_ankle_pixels
        
        # Calculate measurements based on detected landmarks
        shoulder_width = self.calculate_distance(
            pose_data, self.LANDMARK_SHOULDER_LEFT, self.LANDMARK_SHOULDER_RIGHT
        ) * pixel_to_cm
        
        arm_length = (
            self.calculate_distance(pose_data, self.LANDMARK_SHOULDER_LEFT, self.LANDMARK_ELBOW_LEFT) +
            self.calculate_distance(pose_data, self.LANDMARK_ELBOW_LEFT, self.LANDMARK_WRIST_LEFT)
        ) * pixel_to_cm
        
        # Hip width from landmarks
        hip_width = self.calculate_distance(
            pose_data, self.LANDMARK_HIP_LEFT, self.LANDMARK_HIP_RIGHT
        ) * pixel_to_cm
        
        # Estimate circumferences using elliptical approximation
        # Circumference ≈ π * (width + depth) / 2
        # We estimate depth as width * 0.7 for average body proportions
        hip_depth = hip_width * 0.75
        hip_circumference = np.pi * (hip_width + hip_depth) / 2
        
        # Waist is typically 0.7-0.85 of hip width depending on body type
        waist_width = hip_width * (0.75 if gender == 'female' else 0.82)
        waist_depth = waist_width * 0.75
        waist_circumference = np.pi * (waist_width + waist_depth) / 2
        
        # Chest estimation
        shoulder_to_chest_ratio = 3.5
        chest_circumference = shoulder_width * shoulder_to_chest_ratio
        
        # Inseam calculation
        inseam_pixels = (
            self.calculate_distance(pose_data, self.LANDMARK_HIP_LEFT, self.LANDMARK_KNEE_LEFT) +
            self.calculate_distance(pose_data, self.LANDMARK_KNEE_LEFT, self.LANDMARK_ANKLE_LEFT)
        )
        inseam_cm = inseam_pixels * pixel_to_cm
        
        return BodyMeasurements(
            height_cm=height_cm,
            chest_cm=round(chest_circumference, 1),
            waist_cm=round(waist_circumference, 1),
            hip_cm=round(hip_circumference, 1),
            shoulder_width_cm=round(shoulder_width, 1),
            arm_length_cm=round(arm_length, 1),
            inseam_cm=round(inseam_cm, 1),
        )
    
    def _get_height_pixels(self, pose_data: PoseLandmarks) -> float:
        """Estimate height in pixels from top of head to ankle"""
        # Approximate head top (above nose)
        nose_y = pose_data.landmarks[0]['y']  # Nose landmark
        head_top_y = nose_y - (pose_data.image_height * 0.08)  # Estimate head size
        
        # Ankle position (average of both ankles)
        ankle_left = pose_data.landmarks[self.LANDMARK_ANKLE_LEFT]['y']
        ankle_right = pose_data.landmarks[self.LANDMARK_ANKLE_RIGHT]['y']
        ankle_y = (ankle_left + ankle_right) / 2
        
        return abs(ankle_y - head_top_y)
    
    def scan_from_image(self, 
                       image_path: str, 
                       height_cm: float,
                       gender: str = 'male') -> Tuple[Optional[BodyMeasurements], float]:
        """
        Full scan pipeline: image → measurements
        
        Returns:
            Tuple of (measurements, confidence_score)
        """
        # Load image
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Could not load image from {image_path}")
        
        # Detect pose
        pose_data = self.detect_pose(image)
        if pose_data is None:
            return None, 0.0
        
        # Check confidence
        if pose_data.confidence < self.confidence_threshold:
            return None, pose_data.confidence
        
        # Calculate measurements
        measurements = self.estimate_measurements(pose_data, height_cm, gender)
        
        # Calculate overall confidence based on landmark visibility
        confidence = self._calculate_measurement_confidence(pose_data)
        
        return measurements, confidence
    
    def _calculate_measurement_confidence(self, pose_data: PoseLandmarks) -> float:
        """Calculate confidence score based on landmark visibility"""
        key_landmarks = [
            self.LANDMARK_SHOULDER_LEFT, self.LANDMARK_SHOULDER_RIGHT,
            self.LANDMARK_HIP_LEFT, self.LANDMARK_HIP_RIGHT,
            self.LANDMARK_KNEE_LEFT, self.LANDMARK_KNEE_RIGHT,
            self.LANDMARK_ANKLE_LEFT, self.LANDMARK_ANKLE_RIGHT,
        ]
        
        visibilities = [
            pose_data.landmarks[idx]['visibility'] 
            for idx in key_landmarks
        ]
        
        return sum(visibilities) / len(visibilities)


class MeasurementValidator:
    """Validates body measurements for plausibility"""
    
    # Anthropometric ranges (in cm)
    VALID_RANGES = {
        'height_cm': (100, 250),
        'chest_cm': (60, 180),
        'waist_cm': (50, 150),
        'hip_cm': (60, 160),
        'shoulder_width_cm': (30, 70),
        'arm_length_cm': (40, 90),
        'inseam_cm': (50, 110),
    }
    
    @classmethod
    def validate(cls, measurements: BodyMeasurements) -> Tuple[bool, List[str]]:
        """
        Validate measurements are within plausible ranges
        
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []
        data = measurements.model_dump()
        
        for field, (min_val, max_val) in cls.VALID_RANGES.items():
            value = data.get(field)
            if value is not None:
                if value < min_val or value > max_val:
                    errors.append(
                        f"{field} ({value}) is outside valid range [{min_val}, {max_val}]"
                    )
        
        # Cross-validation rules
        if measurements.chest_cm and measurements.waist_cm:
            if measurements.chest_cm < measurements.waist_cm:
                errors.append("Chest measurement is smaller than waist - check scan quality")
        
        if measurements.hip_cm and measurements.waist_cm:
            if measurements.hip_cm < measurements.waist_cm * 0.7:
                errors.append("Hip measurement seems too small relative to waist")
        
        return len(errors) == 0, errors
