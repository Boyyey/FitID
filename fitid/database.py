"""
Database Models for FitID
SQLAlchemy models for persistent storage
"""

from sqlalchemy import create_engine, Column, String, Float, Integer, DateTime, Boolean, JSON, ForeignKey, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from datetime import datetime
from typing import Optional, Dict, Any, List
import json
import hashlib
import secrets

from fitid.config import get_settings

settings = get_settings()

Base = declarative_base()


class UserDB(Base):
    """User account model"""
    __tablename__ = "users"
    
    id = Column(String, primary_key=True)
    username = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=True)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)
    
    # Relationships
    profile = relationship("ProfileDB", back_populates="user", uselist=False)


class ProfileDB(Base):
    """FitID Profile database model"""
    __tablename__ = "profiles"
    
    id = Column(String, primary_key=True)
    user_id = Column(String, ForeignKey("users.id"), unique=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Body measurements
    height_cm = Column(Float, nullable=False)
    weight_kg = Column(Float, nullable=True)
    chest_cm = Column(Float, nullable=True)
    bust_cm = Column(Float, nullable=True)
    waist_cm = Column(Float, nullable=False)
    hip_cm = Column(Float, nullable=False)
    shoulder_width_cm = Column(Float, nullable=True)
    arm_length_cm = Column(Float, nullable=True)
    neck_cm = Column(Float, nullable=True)
    inseam_cm = Column(Float, nullable=True)
    thigh_cm = Column(Float, nullable=True)
    calf_cm = Column(Float, nullable=True)
    
    # Derived metrics
    waist_to_hip_ratio = Column(Float, nullable=True)
    leg_to_torso_ratio = Column(Float, nullable=True)
    shoulder_angle = Column(Float, nullable=True)
    spine_curvature = Column(Float, nullable=True)
    
    # Skin profile
    skin_tone = Column(String, nullable=True)
    undertone = Column(String, nullable=True)
    sensitivity_level = Column(Integer, nullable=True)
    dominant_color_rgb = Column(String, nullable=True)  # JSON string "[r,g,b]"
    fabric_sensitivities = Column(JSON, default=list)
    ingredient_sensitivities = Column(JSON, default=list)
    oiliness = Column(Integer, nullable=True)
    dryness = Column(Integer, nullable=True)
    
    # Preferences
    fit_preference = Column(String, default="regular")
    preferred_fabrics = Column(JSON, default=list)
    avoided_fabrics = Column(JSON, default=list)
    preferred_brands = Column(JSON, default=list)
    style_categories = Column(JSON, default=list)
    color_preferences = Column(JSON, default=list)
    email_notifications = Column(Boolean, default=True)
    push_notifications = Column(Boolean, default=True)
    
    # Metadata
    size_mappings = Column(JSON, default=dict)  # brand -> size
    body_type_classification = Column(String, nullable=True)
    data_consent = Column(Boolean, default=False)
    biometric_consent = Column(Boolean, default=False)
    share_with_brands = Column(Boolean, default=False)
    scan_count = Column(Integer, default=0)
    last_scan_date = Column(DateTime, nullable=True)
    measurement_confidence = Column(Float, default=0.0)
    
    # Relationships
    user = relationship("UserDB", back_populates="profile")


class ProductDB(Base):
    """Product database model"""
    __tablename__ = "products"
    
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    brand = Column(String, nullable=False, index=True)
    category = Column(String, nullable=False)
    subcategory = Column(String, nullable=False)
    
    # Size info
    available_sizes = Column(JSON, default=list)
    size_type = Column(String, default="alpha")
    
    # Physical properties
    fabrics = Column(JSON, default=list)
    colors = Column(JSON, default=list)
    care_instructions = Column(JSON, default=list)
    features = Column(JSON, default=list)
    
    # Flags
    hypoallergenic = Column(Boolean, default=False)
    organic = Column(Boolean, default=False)
    sustainable = Column(Boolean, default=False)
    
    # Pricing
    price = Column(Float, default=0.0)
    currency = Column(String, default="USD")
    
    # Product URL for purchasing
    product_url = Column(String, nullable=True)
    image_url = Column(String, nullable=True)
    
    # Metadata
    tags = Column(JSON, default=list)
    added_at = Column(DateTime, default=datetime.utcnow)


class PurchaseDB(Base):
    """Purchase record for BI/analytics"""
    __tablename__ = "purchases"
    
    id = Column(String, primary_key=True)
    anonymized_user_id = Column(String, index=True)
    product_id = Column(String, ForeignKey("products.id"))
    brand = Column(String)
    size = Column(String)
    price = Column(Float)
    returned = Column(Boolean, default=False)
    return_reason = Column(String, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)


# Database engine and session
def get_engine():
    """Create database engine"""
    return create_engine(settings.DATABASE_URL, connect_args={"check_same_thread": False})


def init_db():
    """Initialize database tables"""
    engine = get_engine()
    Base.metadata.create_all(bind=engine)
    return engine


def get_db_session() -> Session:
    """Get a database session"""
    engine = get_engine()
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return SessionLocal()


class DatabaseManager:
    """High-level database operations"""
    
    def __init__(self):
        self.engine = init_db()
    
    # User operations
    def create_user(self, username: str, password: str, email: Optional[str] = None, is_admin: bool = False) -> Dict[str, Any]:
        """Create a new user with hashed password"""
        session = get_db_session()
        try:
            # Hash password
            password_hash = self._hash_password(password)
            
            user = UserDB(
                id=secrets.token_urlsafe(16),
                username=username,
                password_hash=password_hash,
                email=email,
                is_admin=is_admin,
                created_at=datetime.utcnow()
            )
            session.add(user)
            session.commit()
            session.refresh(user)
            # Return dict before session closes
            return {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'is_admin': user.is_admin,
                'created_at': user.created_at
            }
        finally:
            session.close()
    
    def verify_user(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        """Verify user credentials and return user data dict"""
        session = get_db_session()
        try:
            user = session.query(UserDB).filter(UserDB.username == username).first()
            if user and self._verify_password(password, user.password_hash):
                # Update last login
                user.last_login = datetime.utcnow()
                session.commit()
                # Return dict with needed data before session closes
                return {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'is_admin': user.is_admin,
                    'created_at': user.created_at,
                    'last_login': user.last_login
                }
            return None
        finally:
            session.close()
    
    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get user by ID"""
        session = get_db_session()
        try:
            user = session.query(UserDB).filter(UserDB.id == user_id).first()
            if user:
                return {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'is_admin': user.is_admin,
                    'created_at': user.created_at,
                    'last_login': user.last_login
                }
            return None
        finally:
            session.close()
    
    def _hash_password(self, password: str) -> str:
        """Hash password using SHA-256 with salt"""
        salt = secrets.token_hex(16)
        pwdhash = hashlib.sha256((password + salt).encode()).hexdigest()
        return f"{salt}${pwdhash}"
    
    def _verify_password(self, password: str, stored_hash: str) -> bool:
        """Verify password against stored hash"""
        salt, hash_value = stored_hash.split("$")
        pwdhash = hashlib.sha256((password + salt).encode()).hexdigest()
        return pwdhash == hash_value
    
    # Profile operations
    def save_profile(self, profile_data: Dict[str, Any]) -> Dict[str, Any]:
        """Save or update profile"""
        session = get_db_session()
        try:
            # Check if profile exists
            existing = session.query(ProfileDB).filter(
                ProfileDB.id == profile_data.get("user_id")
            ).first()
            
            if existing:
                # Update existing
                for key, value in profile_data.items():
                    if hasattr(existing, key):
                        setattr(existing, key, value)
                existing.updated_at = datetime.utcnow()
                profile = existing
            else:
                # Create new
                profile = ProfileDB(**profile_data)
                session.add(profile)
            
            session.commit()
            session.refresh(profile)
            # Return dict before session closes
            return {
                'id': profile.id,
                'user_id': profile.user_id,
                'height': profile.height_cm,
                'weight': profile.weight_kg,
                'chest': profile.chest_cm,
                'waist': profile.waist_cm,
                'hip': profile.hip_cm,
                'shoulder_width': profile.shoulder_width_cm,
                'arm_length': profile.arm_length_cm,
                'inseam': profile.inseam_cm,
                'skin_tone': profile.skin_tone,
                'undertone': profile.undertone,
                'sensitivity_level': profile.sensitivity_level,
                'size_mappings': profile.size_mappings,
                'created_at': profile.created_at,
                'updated_at': profile.updated_at
            }
        finally:
            session.close()

    def get_profile(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get profile by user ID"""
        session = get_db_session()
        try:
            profile = session.query(ProfileDB).filter(ProfileDB.id == user_id).first()
            if profile:
                return {
                    'id': profile.id,
                    'user_id': profile.user_id,
                    'height': profile.height_cm,
                    'weight': profile.weight_kg,
                    'chest': profile.chest_cm,
                    'waist': profile.waist_cm,
                    'hip': profile.hip_cm,
                    'shoulder_width': profile.shoulder_width_cm,
                    'arm_length': profile.arm_length_cm,
                    'inseam': profile.inseam_cm,
                    'skin_tone': profile.skin_tone,
                    'undertone': profile.undertone,
                    'sensitivity_level': profile.sensitivity_level,
                    'size_mappings': profile.size_mappings,
                    'created_at': profile.created_at,
                    'updated_at': profile.updated_at
                }
            return None
        finally:
            session.close()

    def list_all_profiles(self) -> List[Dict[str, Any]]:
        """List all profiles (admin)"""
        session = get_db_session()
        try:
            profiles = session.query(ProfileDB).all()
            return [
                {
                    'id': p.id,
                    'user_id': p.user_id,
                    'height': p.height_cm,
                    'weight': p.weight_kg,
                    'chest': p.chest_cm,
                    'waist': p.waist_cm,
                    'hip': p.hip_cm,
                    'size_mappings': p.size_mappings,
                    'created_at': p.created_at,
                    'updated_at': p.updated_at
                }
                for p in profiles
            ]
        finally:
            session.close()

    def delete_profile(self, user_id: str) -> bool:
        """Delete profile (GDPR compliance)"""
        session = get_db_session()
        try:
            profile = session.query(ProfileDB).filter(ProfileDB.id == user_id).first()
            if profile:
                session.delete(profile)
                session.commit()
                return True
            return False
        finally:
            session.close()
    
    def list_all_profiles(self) -> list:
        """List all profiles (admin)"""
        session = get_db_session()
        try:
            return session.query(ProfileDB).all()
        finally:
            session.close()
    
    def count_profiles(self) -> int:
        """Count total profiles"""
        session = get_db_session()
        try:
            return session.query(ProfileDB).count()
        finally:
            session.close()
    
    # Product operations
    def add_product(self, product_data: Dict[str, Any]) -> Dict[str, Any]:
        """Add a product"""
        session = get_db_session()
        try:
            product = ProductDB(**product_data)
            session.add(product)
            session.commit()
            session.refresh(product)
            return {
                'id': product.id,
                'name': product.name,
                'brand': product.brand,
                'category': product.category,
                'subcategory': product.subcategory,
                'price': product.price,
                'product_url': product.product_url,
                'image_url': product.image_url,
                'features': product.features,
                'hypoallergenic': product.hypoallergenic,
                'organic': product.organic,
                'available_sizes': product.available_sizes
            }
        finally:
            session.close()
    
    def get_product(self, product_id: str) -> Optional[Dict[str, Any]]:
        """Get product by ID"""
        session = get_db_session()
        try:
            product = session.query(ProductDB).filter(ProductDB.id == product_id).first()
            if product:
                return {
                    'id': product.id,
                    'name': product.name,
                    'brand': product.brand,
                    'category': product.category,
                    'subcategory': product.subcategory,
                    'price': product.price,
                    'product_url': product.product_url,
                    'image_url': product.image_url,
                    'features': product.features,
                    'hypoallergenic': product.hypoallergenic,
                    'organic': product.organic,
                    'available_sizes': product.available_sizes
                }
            return None
        finally:
            session.close()
    
    def list_products(self, brand: Optional[str] = None, category: Optional[str] = None) -> List[Dict[str, Any]]:
        """List products with optional filters"""
        session = get_db_session()
        try:
            query = session.query(ProductDB)
            if brand:
                query = query.filter(ProductDB.brand == brand)
            if category:
                query = query.filter(ProductDB.category == category)
            products = query.all()
            return [
                {
                    'id': p.id,
                    'name': p.name,
                    'brand': p.brand,
                    'category': p.category,
                    'subcategory': p.subcategory,
                    'price': p.price,
                    'product_url': p.product_url,
                    'image_url': p.image_url,
                    'features': p.features,
                    'hypoallergenic': p.hypoallergenic,
                    'organic': p.organic,
                    'available_sizes': p.available_sizes
                }
                for p in products
            ]
        finally:
            session.close()
    
    def seed_products(self):
        """Seed sample products with URLs"""
        sample_products = [
            {
                "id": "nike-tshirt-001",
                "name": "Nike Dri-FIT T-Shirt",
                "brand": "Nike",
                "category": "clothing",
                "subcategory": "t-shirts",
                "available_sizes": ["S", "M", "L", "XL"],
                "size_type": "alpha",
                "fabrics": ["polyester", "cotton blend"],
                "colors": ["black", "white", "gray", "navy"],
                "features": ["moisture-wicking", "breathable"],
                "price": 35.00,
                "product_url": "https://www.nike.com/t/dri-fit-t-shirt",
                "image_url": "https://via.placeholder.com/300x400/e94560/ffffff?text=Nike+Tee",
                "tags": ["activewear", "casual", "sport"]
            },
            {
                "id": "levis-jeans-501",
                "name": "Levi's 501 Original Jeans",
                "brand": "Levi's",
                "category": "clothing",
                "subcategory": "jeans",
                "available_sizes": ["28", "30", "32", "34", "36", "38"],
                "size_type": "numeric",
                "fabrics": ["cotton", "denim"],
                "colors": ["blue", "black", "indigo"],
                "features": ["classic fit", "durable"],
                "hypoallergenic": True,
                "price": 89.50,
                "product_url": "https://www.levi.com/US/en_US/clothing/men/jeans/501-original-fit-mens-jeans",
                "image_url": "https://via.placeholder.com/300x400/16213e/ffffff?text=Levis+Jeans",
                "tags": ["casual", "classic", "denim"]
            },
            {
                "id": "zara-linen-shirt",
                "name": "Zara Premium Linen Shirt",
                "brand": "Zara",
                "category": "clothing",
                "subcategory": "shirts",
                "available_sizes": ["S", "M", "L", "XL"],
                "size_type": "alpha",
                "fabrics": ["linen", "cotton"],
                "colors": ["white", "beige", "light blue", "olive"],
                "features": ["breathable", "lightweight"],
                "hypoallergenic": True,
                "price": 49.90,
                "product_url": "https://www.zara.com/us/en/premium-linen-shirt",
                "image_url": "https://via.placeholder.com/300x400/0f3460/ffffff?text=Zara+Shirt",
                "tags": ["summer", "smart casual", "breathable"]
            },
            {
                "id": "organic-cotton-tee",
                "name": "100% Organic Cotton T-Shirt",
                "brand": "EcoWear",
                "category": "clothing",
                "subcategory": "t-shirts",
                "available_sizes": ["XS", "S", "M", "L", "XL", "XXL"],
                "size_type": "alpha",
                "fabrics": ["organic cotton", "undyed cotton"],
                "colors": ["natural white", "beige", "earth tones"],
                "features": ["hypoallergenic", "undyed", "chemical-free"],
                "hypoallergenic": True,
                "organic": True,
                "sustainable": True,
                "price": 28.00,
                "product_url": "https://www.ecowear.com/organic-cotton-tee",
                "image_url": "https://via.placeholder.com/300x400/4CAF50/ffffff?text=Eco+Tee",
                "tags": ["eco-friendly", "sensitive skin", "organic"]
            },
            {
                "id": "adidas-ultraboost",
                "name": "Adidas Ultraboost 22",
                "brand": "Adidas",
                "category": "footwear",
                "subcategory": "running",
                "available_sizes": ["7", "8", "9", "10", "11", "12"],
                "size_type": "numeric",
                "fabrics": ["primeknit", "boost foam"],
                "colors": ["black", "white", "gray"],
                "features": ["responsive cushioning", "breathable upper"],
                "price": 190.00,
                "product_url": "https://www.adidas.com/us/ultraboost-22",
                "image_url": "https://via.placeholder.com/300x400/ff6b6b/ffffff?text=Ultraboost",
                "tags": ["running", "athletic", "premium"]
            },
            {
                "id": "uniqlo-airism",
                "name": "Uniqlo AIRism T-Shirt",
                "brand": "Uniqlo",
                "category": "clothing",
                "subcategory": "t-shirts",
                "available_sizes": ["XS", "S", "M", "L", "XL", "XXL"],
                "size_type": "alpha",
                "fabrics": ["polyester", "airism"],
                "colors": ["white", "black", "gray", "navy"],
                "features": ["moisture-wicking", "cool touch", "quick dry"],
                "price": 14.90,
                "product_url": "https://www.uniqlo.com/us/en/products/airism-t-shirt",
                "image_url": "https://via.placeholder.com/300x400/2196F3/ffffff?text=AIRism",
                "tags": ["basics", "functional", "affordable"]
            },
        ]
        
        added_count = 0
        for product_data in sample_products:
            existing = self.get_product(product_data["id"])
            if not existing:
                self.add_product(product_data)
                added_count += 1
        
        return added_count
    
    # Analytics operations
    def record_purchase(self, purchase_data: Dict[str, Any]):
        """Record a purchase for BI"""
        session = get_db_session()
        try:
            purchase = PurchaseDB(**purchase_data)
            session.add(purchase)
            session.commit()
        finally:
            session.close()
    
    def get_analytics(self) -> Dict[str, Any]:
        """Get analytics data"""
        session = get_db_session()
        try:
            total_profiles = session.query(ProfileDB).count()
            total_users = session.query(UserDB).count()
            total_products = session.query(ProductDB).count()
            
            # Size distribution
            size_counts = {}
            profiles = session.query(ProfileDB).all()
            for p in profiles:
                for brand, size in (p.size_mappings or {}).items():
                    key = f"{brand}:{size}"
                    size_counts[key] = size_counts.get(key, 0) + 1
            
            return {
                "total_profiles": total_profiles,
                "total_users": total_users,
                "total_products": total_products,
                "size_distribution": size_counts,
                "top_sizes": sorted(size_counts.items(), key=lambda x: x[1], reverse=True)[:10]
            }
        finally:
            session.close()


# Global database manager instance
db_manager = DatabaseManager()
