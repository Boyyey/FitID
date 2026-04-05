# FitID - Universal Fit Identity System

> **One Step. Infinite Possibilities. Stop Guessing. Start Fitting.**

FitID is an AI-powered universal fit identity that transforms online shopping by removing guesswork and replacing it with precision. Through a one-time smart body scan, FitID accurately captures body dimensions, proportions, posture, skin tone and undertone, and skin sensitivities.

## 🎯 Mission

To transform digital commerce by creating a universal fit identity that eliminates guesswork, reduces returns, and enables brands to deliver perfectly personalized shopping experiences at scale.

## 🌟 Vision

To become the world's universal fit infrastructure, powering personalized commerce across every product category, platform, and market.

---

## 🏗️ System Architecture

FitID consists of 5 AI-powered engines working together:

### 1. Body Scan & Measurement Engine
- **Input**: Images / video (phone camera)
- **Output**: Accurate body measurements (height, chest, waist, hip, etc.)
- **Technology**: MediaPipe pose estimation, anthropometric calculations

### 2. Skin Analysis Engine
- **Input**: Face/skin images
- **Output**: Skin tone + undertone, sensitivity classification
- **Technology**: Computer vision, color clustering (K-means), Lab color space analysis

### 3. Fit Recommendation Engine
- **Input**: Body data + Brand size charts
- **Output**: Exact size per brand with confidence scores
- **Technology**: Measurement mapping, fit scoring algorithms

### 4. Product Matching Engine
- **Input**: User profile + Product database
- **Output**: Only compatible products ranked by match score
- **Technology**: Multi-factor filtering, preference matching

### 5. Business Intelligence Engine
- **Input**: Aggregated (anonymous) user data
- **Output**: Insights for brands (returns, preferences, targeting)
- **Technology**: Privacy-preserving analytics, return prediction

---

## 🚀 Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/fitid/fitid.git
cd fitid

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Run Demo

```bash
python main.py demo
```

### Start API Server

```bash
python main.py server 0.0.0.0 8000
```

API documentation will be available at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

---

## 📡 API Endpoints

### Profiles
- `POST /profiles/` - Create new FitID profile
- `GET /profiles/{user_id}` - Get profile
- `PUT /profiles/{user_id}` - Update profile
- `DELETE /profiles/{user_id}` - Delete profile (GDPR)

### Body Scan
- `POST /scan/body` - Upload image for body measurements
- `POST /scan/skin` - Upload image for skin analysis

### Recommendations
- `GET /recommendations/size/{user_id}?brand=X&category=Y` - Get size recommendation
- `GET /recommendations/all/{user_id}` - Get all brand recommendations
- `GET /recommendations/convert?size=X&from_brand=A&to_brand=B` - Convert sizes

### Products
- `GET /products/compatible/{user_id}` - Get compatible products
- `GET /products/{product_id}` - Get product details

### Business Intelligence
- `GET /analytics/metrics` - Get anonymized metrics
- `GET /analytics/return-prediction/{user_id}` - Predict return likelihood
- `POST /analytics/ingest-purchase` - Ingest purchase data

---

## 📋 Example Usage

### Creating a Profile

```python
from fitid.core.profile import FitIDProfile, BodyMeasurements

measurements = BodyMeasurements(
    height_cm=175.0,
    chest_cm=96.0,
    waist_cm=82.0,
    hip_cm=94.0
)

profile = FitIDProfile(body_measurements=measurements)
print(f"Created profile: {profile.user_id}")
```

### Getting Size Recommendations

```python
from fitid.engines.fit_recommendation import FitRecommendationEngine, ClothingCategory

engine = FitRecommendationEngine()
rec = engine.recommend_size(profile, "Nike", ClothingCategory.TOPS)

print(f"Recommended size: {rec.recommended_size}")
print(f"Confidence: {rec.confidence:.0%}")
print(f"Fit notes: {rec.fit_notes}")
```

### Finding Compatible Products

```python
from fitid.engines.product_matching import ProductCatalog

catalog = ProductCatalog()
catalog.seed_sample_products()

matches = catalog.engine.find_compatible_products(profile, min_score=60)
for match in matches:
    print(f"{match.product.name}: {match.match_score:.0f}% match")
```

---

## 🔐 Privacy & Security

FitID prioritizes user privacy:

- **Data Encryption**: All biometric data is encrypted
- **User Consent**: Explicit consent required for data collection
- **Anonymization**: Business intelligence uses k-anonymity and differential privacy
- **Right to Deletion**: Full GDPR compliance for data deletion
- **Consent Management**: Granular control over data sharing with brands

---

## 🛠️ Technology Stack

- **Backend**: Python 3.11+, FastAPI
- **Computer Vision**: OpenCV, MediaPipe
- **ML/Analytics**: scikit-learn, scikit-image, pandas
- **Data**: Pydantic, SQLAlchemy (for database integration)
- **API**: FastAPI, Uvicorn

---

## 📁 Project Structure

```
fitid/
├── fitid/
│   ├── __init__.py
│   ├── config/           # Configuration settings
│   ├── core/             # Core profile system
│   │   └── profile.py    # FitID profile classes
│   ├── engines/          # AI engines
│   │   ├── body_scan.py
│   │   ├── skin_analysis.py
│   │   ├── fit_recommendation.py
│   │   ├── product_matching.py
│   │   └── business_intelligence.py
│   └── api/              # REST API
│       ├── main.py
│       └── routes/
├── main.py               # Entry point
├── requirements.txt
└── README.md
```

---

## 🔮 Future Roadmap

1. **Advanced 3D Body Scanning** - Depth camera integration
2. **ML-Enhanced Measurements** - Train on body scan datasets
3. **Collaborative Filtering** - "Users like you bought..."
4. **Virtual Try-On** - "View on Me" feature with 3D avatars
5. **Mobile App** - React Native / Flutter client
6. **Brand Integration SDK** - Easy integration for e-commerce platforms

---

## 📄 License

FitID is proprietary software. All rights reserved.

---

**Stop Guessing. Start Fitting.**
