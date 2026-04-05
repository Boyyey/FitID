"""
Skin Analysis Engine
Detects skin tone, undertone, and sensitivity from facial images
"""

import cv2
import numpy as np
from typing import Optional, Tuple, List
from dataclasses import dataclass
from sklearn.cluster import KMeans
from collections import Counter

from fitid.core.profile import SkinProfile, SkinTone, Undertone


@dataclass
class SkinAnalysisResult:
    """Result container for skin analysis"""
    tone: SkinTone
    undertone: Undertone
    dominant_color: Tuple[int, int, int]
    confidence: float
    face_detected: bool
    sensitivity_indicators: List[str]


class SkinAnalysisEngine:
    """
    AI-powered skin analysis system
    Extracts tone, undertone, and sensitivity data from facial images
    """
    
    def __init__(self):
        # Load face detection cascade
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
        
        # Reference color ranges for skin tone classification (Lab color space)
        # These are approximate ranges for classification
        self.tone_ranges = {
            SkinTone.FAIR: {'L': (70, 100), 'a': (10, 25), 'b': (10, 25)},
            SkinTone.LIGHT: {'L': (60, 80), 'a': (10, 25), 'b': (12, 28)},
            SkinTone.MEDIUM: {'L': (45, 65), 'a': (12, 28), 'b': (15, 35)},
            SkinTone.OLIVE: {'L': (40, 60), 'a': (5, 18), 'b': (20, 40)},
            SkinTone.TAN: {'L': (35, 55), 'a': (15, 30), 'b': (25, 45)},
            SkinTone.DEEP: {'L': (25, 45), 'a': (18, 32), 'b': (28, 50)},
            SkinTone.DARK: {'L': (15, 35), 'a': (15, 30), 'b': (25, 45)},
        }
    
    def detect_face(self, image: np.ndarray) -> Optional[Tuple[int, int, int, int]]:
        """
        Detect face in image
        
        Returns:
            (x, y, w, h) bounding box or None
        """
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(100, 100)
        )
        
        if len(faces) == 0:
            return None
        
        # Return largest face
        largest = max(faces, key=lambda f: f[2] * f[3])
        return tuple(largest)
    
    def extract_skin_region(self, 
                          image: np.ndarray, 
                          face_bbox: Tuple[int, int, int, int]) -> np.ndarray:
        """
        Extract skin region from face (cheek area)
        
        We use the cheek area as it's most representative of true skin tone
        and less affected by shadows or facial hair
        """
        x, y, w, h = face_bbox
        
        # Define cheek region (left cheek, avoiding beard area)
        # Cheek is in upper half of face, on the side
        cheek_x = x + int(w * 0.15)
        cheek_y = y + int(h * 0.35)
        cheek_w = int(w * 0.25)
        cheek_h = int(h * 0.20)
        
        cheek_region = image[
            cheek_y:cheek_y + cheek_h,
            cheek_x:cheek_x + cheek_w
        ]
        
        return cheek_region
    
    def get_dominant_colors(self, 
                           skin_region: np.ndarray, 
                           k: int = 3) -> List[Tuple[int, int, int]]:
        """
        Extract dominant colors using K-means clustering
        
        Args:
            skin_region: BGR image of skin area
            k: Number of clusters
            
        Returns:
            List of dominant colors (BGR)
        """
        # Reshape image for K-means
        pixels = skin_region.reshape(-1, 3)
        pixels = np.float32(pixels)
        
        # K-means clustering
        kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
        kmeans.fit(pixels)
        
        # Get colors by cluster size
        counts = Counter(kmeans.labels_)
        colors = kmeans.cluster_centers_.astype(int)
        
        # Sort by frequency
        sorted_colors = sorted(
            [(colors[i], counts[i]) for i in range(k)],
            key=lambda x: x[1],
            reverse=True
        )
        
        return [tuple(color[0]) for color, _ in sorted_colors]
    
    def classify_tone(self, color_lab: Tuple[float, float, float]) -> SkinTone:
        """
        Classify skin tone based on Lab color values
        
        Args:
            color_lab: (L, a, b) color values
            
        Returns:
            SkinTone classification
        """
        L, a, b = color_lab
        
        best_match = SkinTone.MEDIUM
        best_score = float('inf')
        
        for tone, ranges in self.tone_ranges.items():
            # Calculate distance to center of range
            L_center = (ranges['L'][0] + ranges['L'][1]) / 2
            a_center = (ranges['a'][0] + ranges['a'][1]) / 2
            b_center = (ranges['b'][0] + ranges['b'][1]) / 2
            
            score = np.sqrt(
                (L - L_center)**2 + 
                (a - a_center)**2 + 
                (b - b_center)**2
            )
            
            if score < best_score:
                best_score = score
                best_match = tone
        
        return best_match
    
    def detect_undertone(self, color_lab: Tuple[float, float, float]) -> Undertone:
        """
        Detect skin undertone based on Lab color values
        
        Rules:
        - Cool undertone: higher 'b' (blue), lower 'a' (green)
        - Warm undertone: higher 'a' (yellow), higher 'b' (orange)
        - Neutral: balanced a and b values
        """
        L, a, b = color_lab
        
        # Calculate warm vs cool indicators
        # 'a' channel: negative = green, positive = red/magenta
        # 'b' channel: negative = blue, positive = yellow
        
        warm_score = a * 0.6 + b * 0.4  # Higher = warmer
        cool_score = b * -0.4  # Lower b = cooler
        
        # Heuristic classification
        if warm_score > cool_score + 3:
            return Undertone.WARM
        elif cool_score > warm_score + 3:
            return Undertone.COOL
        else:
            return Undertone.NEUTRAL
    
    def analyze_skin(self, image_path: str) -> SkinAnalysisResult:
        """
        Complete skin analysis pipeline
        
        Args:
            image_path: Path to facial image
            
        Returns:
            SkinAnalysisResult with tone, undertone, and other metrics
        """
        # Load image
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Could not load image from {image_path}")
        
        # Detect face
        face_bbox = self.detect_face(image)
        if face_bbox is None:
            return SkinAnalysisResult(
                tone=SkinTone.MEDIUM,
                undertone=Undertone.NEUTRAL,
                dominant_color=(128, 128, 128),
                confidence=0.0,
                face_detected=False,
                sensitivity_indicators=[]
            )
        
        # Extract skin region
        skin_region = self.extract_skin_region(image, face_bbox)
        
        # Get dominant colors
        dominant_colors = self.get_dominant_colors(skin_region, k=3)
        primary_color = dominant_colors[0]
        
        # Convert to Lab color space for analysis
        color_rgb = np.uint8([[primary_color]])
        color_rgb = cv2.cvtColor(color_rgb, cv2.COLOR_BGR2RGB)
        color_lab = cv2.cvtColor(color_rgb, cv2.COLOR_RGB2LAB)[0][0]
        
        # Normalize Lab values
        L = color_lab[0] * 100 / 255
        a = color_lab[1] - 128
        b = color_lab[2] - 128
        
        # Classify
        tone = self.classify_tone((L, a, b))
        undertone = self.detect_undertone((L, a, b))
        
        # Detect sensitivity indicators (redness, uneven texture)
        sensitivity_indicators = self._detect_sensitivity_markers(skin_region)
        
        # Calculate confidence based on face detection quality and color variance
        confidence = self._calculate_confidence(skin_region, face_bbox)
        
        return SkinAnalysisResult(
            tone=tone,
            undertone=undertone,
            dominant_color=primary_color,
            confidence=confidence,
            face_detected=True,
            sensitivity_indicators=sensitivity_indicators
        )
    
    def _detect_sensitivity_markers(self, skin_region: np.ndarray) -> List[str]:
        """Detect visual markers of skin sensitivity"""
        indicators = []
        
        # Convert to HSV for analysis
        hsv = cv2.cvtColor(skin_region, cv2.COLOR_BGR2HSV)
        
        # Check for high redness (potential sensitivity/inflammation)
        lower_red = np.array([0, 50, 50])
        upper_red = np.array([10, 255, 255])
        red_mask = cv2.inRange(hsv, lower_red, upper_red)
        red_ratio = np.sum(red_mask > 0) / red_mask.size
        
        if red_ratio > 0.15:
            indicators.append("elevated_redness")
        
        # Check for uneven texture
        gray = cv2.cvtColor(skin_region, cv2.COLOR_BGR2GRAY)
        laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
        
        if laplacian_var > 500:
            indicators.append("uneven_texture")
        
        return indicators
    
    def _calculate_confidence(self, 
                             skin_region: np.ndarray, 
                             face_bbox: Tuple[int, int, int, int]) -> float:
        """Calculate analysis confidence score"""
        # Factors: region size, color variance, face size
        x, y, w, h = face_bbox
        
        # Face size factor (larger = more confident)
        face_size_score = min(w * h / 10000, 1.0)  # Normalize
        
        # Color consistency (lower variance = more confident)
        color_var = np.var(skin_region)
        consistency_score = 1.0 - min(color_var / 1000, 1.0)
        
        # Combine scores
        confidence = (face_size_score * 0.5 + consistency_score * 0.5)
        
        return round(confidence, 2)


class SkinQuestionnaire:
    """
    MVP: Questionnaire-based skin sensitivity assessment
    To be used when image analysis is insufficient or as supplementary data
    """
    
    SENSITIVITY_QUESTIONS = [
        {
            "id": "reactivity",
            "question": "How does your skin react to new products?",
            "options": [
                {"value": 0, "label": "Never reacts"},
                {"value": 2, "label": "Rarely reacts"},
                {"value": 5, "label": "Sometimes gets irritated"},
                {"value": 8, "label": "Often reacts/redness"},
                {"value": 10, "label": "Very sensitive, frequent reactions"},
            ]
        },
        {
            "id": "fabric_reactions",
            "question": "Have you had reactions to fabrics or clothing?",
            "options": [
                {"value": 0, "label": "Never"},
                {"value": 3, "label": "Rarely"},
                {"value": 6, "label": "Occasionally with certain fabrics"},
                {"value": 10, "label": "Frequently"},
            ]
        },
        {
            "id": "known_allergies",
            "question": "Do you have known fabric or dye allergies?",
            "options": [
                {"value": 0, "label": "None"},
                {"value": 3, "label": "Suspected"},
                {"value": 7, "label": "Diagnosed mild"},
                {"value": 10, "label": "Diagnosed severe"},
            ]
        }
    ]
    
    @classmethod
    def calculate_sensitivity_score(cls, answers: dict) -> int:
        """
        Calculate overall sensitivity score from questionnaire answers
        
        Args:
            answers: Dict mapping question_id to selected value
            
        Returns:
            Sensitivity score 0-10
        """
        if not answers:
            return 0
        
        total_score = sum(answers.values())
        max_possible = 30  # 3 questions, max 10 each
        
        # Normalize to 0-10 scale
        normalized = (total_score / max_possible) * 10
        return round(normalized)
    
    @classmethod
    def get_fabric_recommendations(cls, sensitivity_score: int) -> dict:
        """
        Get fabric recommendations based on sensitivity score
        
        Returns:
            Dict with recommended and avoid fabrics
        """
        if sensitivity_score <= 2:
            return {
                "recommended": ["cotton", "linen", "silk", "bamboo", "modal"],
                "avoid": [],
                "note": "Most fabrics should be fine"
            }
        elif sensitivity_score <= 5:
            return {
                "recommended": ["organic cotton", "bamboo", "silk", "tencel"],
                "avoid": ["synthetic blends", "wool", "polyester"],
                "note": "Stick to natural, breathable fabrics"
            }
        elif sensitivity_score <= 7:
            return {
                "recommended": ["organic cotton", "silk", "unbleached linen"],
                "avoid": ["synthetics", "wool", "dyed fabrics", "treated fabrics"],
                "note": "Hypoallergenic fabrics only, avoid dyes"
            }
        else:
            return {
                "recommended": ["certified organic cotton", "silk", "undyed natural fabrics"],
                "avoid": ["all synthetics", "wool", "dyed fabrics", "fragranced fabrics", "treated fabrics"],
                "note": "Medical-grade hypoallergenic fabrics required"
            }
