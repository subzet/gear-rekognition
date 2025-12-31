"""
Shared constants for Gear Recognition system.

This module defines all constants used across the project, including:
- Fashion model class mappings
- Item type definitions
- Detection methods
- Default configuration values
"""

# ============================================================================
# Fashion Model Class Definitions (DeepFashion2)
# ============================================================================

# Complete DeepFashion2 class mapping
# https://github.com/switchablenorms/DeepFashion2
DEEPFASHION2_CLASSES = {
    0: "short_sleeve_top",
    1: "long_sleeve_top",       # Jackets (on person)
    2: "short_sleeve_outwear",
    3: "long_sleeve_outwear",   # Jackets (standalone/heavy)
    4: "vest",
    5: "sling",
    6: "shorts",
    7: "trousers",              # Pants
    8: "skirt",
    9: "short_sleeve_dress",
    10: "long_sleeve_dress",
    11: "vest_dress",
    12: "sling_dress"
}

# Classes we care about for gear recognition
JACKET_CLASSES = [1, 3]  # long_sleeve_top, long_sleeve_outwear
PANTS_CLASSES = [7]      # trousers

# Readable names for our item types
FASHION_CLASSES = {
    1: "long_sleeve_top",       # Person wearing jacket
    3: "long_sleeve_outwear",   # Standalone jacket
    7: "trousers"               # Pants
}

# Unified item type categories
ITEM_TYPES = {
    "jacket": JACKET_CLASSES,
    "pants": PANTS_CLASSES
}

# ============================================================================
# YOLO COCO Classes (relevant ones)
# ============================================================================

COCO_CLASSES = {
    0: "person",
    1: "bicycle",
    2: "car",
    # ... (80 classes total)
    # We primarily use:
    # 0: person
    # 28: snowboard (if needed)
    # 30: skis (if needed)
}

# Relevant COCO classes for our use case
PERSON_CLASS = 0
SNOWBOARD_CLASS = 28
SKIS_CLASS = 30

# ============================================================================
# Detection Methods
# ============================================================================

DETECTION_METHODS = {
    "person_based": "person_based",      # Legacy: detect person, crop upper body
    "fashion_model": "fashion_model",    # Production: DeepFashion2 detection
    "whole_image": "whole_image",        # Fallback: use entire image
    "manual_crop": "manual_crop"         # User-provided crop
}

# ============================================================================
# Similarity Metrics
# ============================================================================

SIMILARITY_METRICS = {
    "cosine": "cosine",        # Cosine similarity (default)
    "euclidean": "euclidean",  # Euclidean distance
    "dot": "dot"               # Dot product
}

# ============================================================================
# Default Configuration Values
# ============================================================================

# Model defaults
DEFAULT_YOLO_MODEL = "yolov8n.pt"
DEFAULT_FASHION_MODEL = "deepfashion2_yolov8s-seg.pt"
DEFAULT_CLIP_MODEL = "openai/clip-vit-base-patch32"

# Detection defaults
DEFAULT_CONFIDENCE_THRESHOLD = 0.25
DEFAULT_MIN_CROP_SIZE = 20  # pixels

# Search defaults
DEFAULT_TOP_K = 10
DEFAULT_SIMILARITY_THRESHOLD = 0.3
DEFAULT_SIMILARITY_METRIC = "cosine"

# Embedding defaults
CLIP_EMBEDDING_DIM = 512
CLIP_INPUT_SIZE = (224, 224)

# Storage defaults
DEFAULT_INDEX_DIR = "fashion_index"
DEFAULT_IMAGE_DIR = "test_images"

# ============================================================================
# API Constants (for production)
# ============================================================================

# HTTP status codes
HTTP_200_OK = 200
HTTP_201_CREATED = 201
HTTP_202_ACCEPTED = 202
HTTP_400_BAD_REQUEST = 400
HTTP_401_UNAUTHORIZED = 401
HTTP_404_NOT_FOUND = 404
HTTP_500_INTERNAL_ERROR = 500

# Job statuses
JOB_STATUS = {
    "queued": "queued",
    "processing": "processing",
    "completed": "completed",
    "failed": "failed"
}

# User roles
USER_ROLES = {
    "photographer": "photographer",
    "admin": "admin",
    "user": "user"
}

# Subscription plans
SUBSCRIPTION_PLANS = {
    "free": "free",
    "basic": "basic",
    "pro": "pro",
    "enterprise": "enterprise"
}

# ============================================================================
# File Extensions
# ============================================================================

SUPPORTED_IMAGE_FORMATS = [".jpg", ".jpeg", ".png", ".webp"]
SUPPORTED_MODEL_FORMATS = [".pt", ".pth", ".onnx"]

# ============================================================================
# Performance Limits
# ============================================================================

# File size limits (in bytes)
MAX_IMAGE_SIZE = 50 * 1024 * 1024  # 50 MB
MAX_BATCH_SIZE = 200  # Maximum images per batch upload

# Processing limits
MAX_PROCESSING_TIME = 300  # 5 minutes per job
MAX_SEARCH_RESULTS = 100

# Rate limits (requests per minute)
RATE_LIMIT_ANONYMOUS = 10
RATE_LIMIT_BASIC = 60
RATE_LIMIT_PRO = 300
RATE_LIMIT_ENTERPRISE = 1000

# ============================================================================
# Error Messages
# ============================================================================

ERROR_MESSAGES = {
    "no_detection": "No {item_type} detected in the image",
    "invalid_image": "Invalid image file or format",
    "index_not_found": "Index not found at {path}",
    "model_not_found": "Model not found at {path}",
    "insufficient_confidence": "Detection confidence too low: {confidence:.2f}",
    "crop_too_small": "Detected region too small: {width}x{height}",
    "no_matches": "No matches found above threshold {threshold}",
    "rate_limit": "Rate limit exceeded. Try again in {seconds} seconds",
    "unauthorized": "Authentication required",
    "invalid_token": "Invalid or expired token"
}

# ============================================================================
# Success Messages
# ============================================================================

SUCCESS_MESSAGES = {
    "detection_success": "Detected {item_type} with confidence {confidence:.2f}",
    "search_success": "Found {count} match(es)",
    "index_built": "Index built successfully with {count} items",
    "batch_queued": "Batch processing queued: {count} photos"
}

# ============================================================================
# Visualization Colors (BGR format for OpenCV)
# ============================================================================

COLORS = {
    "coco_bbox": (0, 255, 0),      # Green
    "fashion_bbox": (255, 0, 255),  # Magenta
    "query_bbox": (255, 0, 255),    # Magenta
    "match_bbox": (0, 255, 0)       # Green
}

# RGB colors for matplotlib
COLORS_RGB = {
    "coco_bbox": (0, 255, 0),
    "fashion_bbox": (255, 0, 255),
    "query_bbox": (255, 0, 255),
    "match_bbox": (0, 255, 0)
}

# ============================================================================
# Logging Constants
# ============================================================================

LOG_LEVELS = {
    "DEBUG": "DEBUG",
    "INFO": "INFO",
    "WARNING": "WARNING",
    "ERROR": "ERROR",
    "CRITICAL": "CRITICAL"
}

LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
