"""Configuration settings for the image resizer."""

from dataclasses import dataclass
from typing import Tuple, Optional


@dataclass
class ImageConfig:
    """Configuration class for image processing settings."""
    
    # Default settings (mobile-optimized)
    DEFAULT_QUALITY: int = 85
    DEFAULT_FORMAT: str = "JPEG"
    MAX_DIMENSION: int = 4096  # Reasonable for mobile (4K max)
    MAX_FILE_SIZE_MB: int = 25  # Typical mobile photo size limit
    
    # Mobile-focused supported formats
    SUPPORTED_INPUT_FORMATS = {
        "HEIC", "HEIF",  # iPhone camera default (iOS 11+)
        "JPEG", "JPG",   # Android default, iPhone compatible mode
        "PNG"            # Screenshots on both platforms
    }
    
    SUPPORTED_OUTPUT_FORMATS = {
        "JPEG",  # Most universal, smaller file sizes
        "PNG"    # When transparency needed
    }
    
    # Quality ranges for mobile-optimized formats
    QUALITY_RANGES = {
        "JPEG": (60, 95),  # Mobile-optimized range (smaller files)
        "PNG": (0, 9)      # PNG compression level
    }


# Resize modes
class ResizeMode:
    """Available resize modes."""
    FIT = "fit"          # Resize within bounds, maintain aspect ratio
    CROP = "crop"        # Crop to exact dimensions
    EXACT = "exact"      # Exact dimensions, may distort
    THUMBNAIL = "thumbnail"  # Smart thumbnail generation


# Global config instance
config = ImageConfig()
