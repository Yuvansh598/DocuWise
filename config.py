# =============================================================================
# config.py — Central configuration for DocuWise V1
#
# This is the single source of truth for all application constants.
# Every other module imports from here. No functions, classes, or
# execution code belong in this file.
# =============================================================================

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# =============================================================================
# 1. LLM PROVIDER CONFIGURATION
# =============================================================================

LLM_PROVIDER: str = "nvidia"
LLM_TEMPERATURE: float = 0.1

# =============================================================================
# 2. NVIDIA NIM CONFIGURATION
# =============================================================================

NVIDIA_API_KEY: str = os.environ.get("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", "")
NVIDIA_BASE_URL: str = "https://integrate.api.nvidia.com/v1"
NVIDIA_MODEL: str = "meta/llama-3.3-70b-instruct"
NVIDIA_REQUEST_DELAY_SECONDS: float = 5.0
NVIDIA_MAX_REQUESTS_PER_MINUTE: int = 10
NVIDIA_MAX_REQUESTS_PER_HOUR: int = 300
MAX_LLM_REQUESTS_PER_SCAN: int = 100
ENABLE_LLM_ANALYSIS: bool = True
ENABLE_FALLBACK_ANALYSIS: bool = True
ENABLE_ANALYSIS_CACHE: bool = True

# =============================================================================
# 3. GEMINI CONFIGURATION
# =============================================================================

GEMINI_API_KEY: str = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL: str = "gemini-2.0-flash"
GEMINI_MAX_OUTPUT_TOKENS: int = 1024
GEMINI_TEMPERATURE: float = 0.2

# =============================================================================
# 4. DATABASE CONFIGURATION
# =============================================================================

DB_PATH: str = "storage/docuwise.db"
DB_JOURNAL_MODE: str = "WAL"
DB_TIMEOUT_SECONDS: float = 10.0
TIMESTAMP_FORMAT: str = "%Y-%m-%dT%H:%M:%S.%f"

# =============================================================================
# 5. EMBEDDING CONFIGURATION
# =============================================================================

STORAGE_DIR: str = "storage"
EMBEDDINGS_DIR: str = "storage/embeddings"
EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
EMBEDDING_DIMENSION: int = 384

# =============================================================================
# 6. RELATIONSHIP DETECTION CONFIGURATION
# =============================================================================

SIMILARITY_THRESHOLD: float = 0.88
NEAR_DUPLICATE_THRESHOLD: float = 0.75
DEBUG_DUPLICATES: bool = True
VERSION_THRESHOLD: float = 0.90
VERSION_FILENAME_PATTERNS: list[str] = [
    "v1", "v2", "v3", "v4", "v5",
    "draft", "final", "revised", "updated",
    "_old", "_backup", "_copy",
]
RELATIONSHIP_BATCH_SIZE: int = 500

# =============================================================================
# 7. PROCESSING CONFIGURATION
# =============================================================================

MAX_TEXT_CHARS_FOR_LLM: int = 3000
MIN_WORD_COUNT: int = 50
API_CALL_DELAY_SECONDS: float = 1.0
MAX_RETRY_ATTEMPTS: int = 3
RETRY_BACKOFF_SECONDS: float = 2.0
SCAN_BATCH_SIZE: int = 50
SKIP_UNCHANGED_FILES: bool = True

# =============================================================================
# 8. FILE SCANNING CONFIGURATION
# =============================================================================

SUPPORTED_EXTENSIONS: list[str] = [".pdf", ".docx", ".txt", ".pptx", ".xlsx"]
JUNK_FILENAME_PATTERNS: list[str] = ["~$", "copy of", "draft", "untitled", "new document", "temp", "tmp"]
DEFAULT_CATEGORIES: list[str] = ["Academic", "Work", "Finance", "Legal", "Personal", "Technical", "Miscellaneous"]
CATEGORY_IMPORTANCE_WEIGHTS: dict[str, float] = {
    "Legal": 1.0,
    "Finance": 0.9,
    "Work": 0.8,
    "Academic": 0.75,
    "Technical": 0.7,
    "Personal": 0.6,
    "Miscellaneous": 0.4,
}

# =============================================================================
# 9. RULE ENGINE CONFIGURATION
# =============================================================================

RULE_ACTIONS: list[str] = ["highlight", "suggest_deletion", "mark_important", "tag"]
RELATIONSHIP_TYPES: list[str] = ["duplicate", "similar", "newer_version", "related"]
PROCESSING_STATUSES: list[str] = ["pending", "extracted", "image_only", "embedded", "analyzed", "completed", "failed"]
MAX_TAGS_PER_DOCUMENT: int = 8
IMPORTANCE_SCORE_THRESHOLD: float = 0.40

# =============================================================================
# 10. CONFIDENCE SCORE CONFIGURATION
# =============================================================================

LOW_CONFIDENCE_THRESHOLD: float = 0.60
HIGH_CONFIDENCE_THRESHOLD: float = 0.80
DEFAULT_CONFIDENCE_FALLBACK: float = 0.50
MD5_MATCH_CONFIDENCE: float = 1.00
FILENAME_HEURISTIC_CONFIDENCE: float = 0.65

# =============================================================================
# 11. OCR CONFIGURATION
# =============================================================================

OCR_ENABLED: bool = False
OCR_EXTENSIONS: list[str] = [".png", ".jpg", ".jpeg", ".tiff", ".bmp"]
OCR_ENGINE: str = "tesseract"
OCR_MIN_CONFIDENCE: int = 60

# =============================================================================
# 12. LOGGING CONFIGURATION
# =============================================================================

LOG_LEVEL: str = "INFO"
LOG_FILE_PATH: str = "storage/docuwise.log"
LOG_MAX_BYTES: int = 5 * 1024 * 1024
LOG_BACKUP_COUNT: int = 3
LOG_FORMAT: str = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"

# =============================================================================
# 13. UI DEFAULTS
# =============================================================================

HIGHLIGHT_COLORS: dict[str, str] = {
    "Red": "#FF4C4C",
    "Yellow": "#FFD700",
    "Green": "#4CAF50",
    "Blue": "#4A90D9",
    "Purple": "#9B59B6",
    "Orange": "#FF8C00",
}
DEFAULT_HIGHLIGHT_COLOR: str = "Yellow"
SUMMARY_PREVIEW_LENGTH: int = 120
TABLE_PAGE_SIZE: int = 100
APP_TITLE: str = "DocuWise — Document Intelligence"
DEFAULT_WINDOW_WIDTH: int = 1280
DEFAULT_WINDOW_HEIGHT: int = 800
