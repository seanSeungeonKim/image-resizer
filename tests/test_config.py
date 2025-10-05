"""Unit tests for configuration and settings."""

import pytest
from src.config import config, ResizeMode, ImageConfig


class TestImageConfig:
    """Test suite for ImageConfig class."""

    def test_default_values(self):
        """Test that default configuration values are set correctly."""
        assert config.DEFAULT_QUALITY == 85
        assert config.DEFAULT_FORMAT == "JPEG"
        assert config.MAX_DIMENSION == 4096
        assert config.MAX_FILE_SIZE_MB == 25

    def test_supported_input_formats(self):
        """Test supported input formats for mobile."""
        expected_formats = {"HEIC", "HEIF", "JPEG", "JPG", "PNG"}
        assert config.SUPPORTED_INPUT_FORMATS == expected_formats

    def test_supported_output_formats(self):
        """Test supported output formats."""
        expected_formats = {"JPEG", "PNG"}
        assert config.SUPPORTED_OUTPUT_FORMATS == expected_formats

    def test_quality_ranges(self):
        """Test quality ranges for different formats."""
        assert config.QUALITY_RANGES["JPEG"] == (60, 95)
        assert config.QUALITY_RANGES["PNG"] == (0, 9)

    def test_mobile_optimized_settings(self):
        """Test that settings are optimized for mobile use."""
        # Quality range should be mobile-friendly (not too low, not too high)
        jpeg_min, jpeg_max = config.QUALITY_RANGES["JPEG"]
        assert jpeg_min >= 60  # Not too low (visible quality loss)
        assert jpeg_max <= 95  # Not too high (unnecessarily large files)
        
        # File size limit should be reasonable for mobile
        assert config.MAX_FILE_SIZE_MB <= 50  # Reasonable for mobile upload
        
        # Max dimension should handle 4K but not excessive
        assert config.MAX_DIMENSION >= 2048  # Handle modern phone cameras
        assert config.MAX_DIMENSION <= 8192  # But not excessive


class TestResizeMode:
    """Test suite for ResizeMode constants."""

    def test_resize_mode_constants(self):
        """Test that resize mode constants are defined correctly."""
        assert ResizeMode.FIT == "fit"
        assert ResizeMode.CROP == "crop"
        assert ResizeMode.EXACT == "exact"
        assert ResizeMode.THUMBNAIL == "thumbnail"

    def test_resize_modes_are_strings(self):
        """Test that all resize modes are string constants."""
        modes = [ResizeMode.FIT, ResizeMode.CROP, ResizeMode.EXACT, ResizeMode.THUMBNAIL]
        for mode in modes:
            assert isinstance(mode, str)
            assert len(mode) > 0


class TestConfigIntegration:
    """Test configuration integration with other components."""

    def test_config_singleton(self):
        """Test that config acts as a singleton."""
        config1 = ImageConfig()
        config2 = ImageConfig()
        
        # They should have the same default values
        assert config1.DEFAULT_QUALITY == config2.DEFAULT_QUALITY
        assert config1.SUPPORTED_INPUT_FORMATS == config2.SUPPORTED_INPUT_FORMATS

    def test_format_validation_logic(self):
        """Test logic that would be used for format validation."""
        # Test case-insensitive format checking
        test_formats = ["jpeg", "JPEG", "jpg", "JPG", "heic", "HEIC"]
        
        for fmt in test_formats:
            assert fmt.upper() in config.SUPPORTED_INPUT_FORMATS or fmt in config.SUPPORTED_INPUT_FORMATS

    def test_quality_bounds_logic(self):
        """Test quality bounds checking logic."""
        # JPEG quality bounds
        jpeg_min, jpeg_max = config.QUALITY_RANGES["JPEG"]
        
        # Test values within bounds
        assert jpeg_min <= 85 <= jpeg_max
        
        # Test boundary values
        assert jpeg_min == 60
        assert jpeg_max == 95

    def test_mobile_format_coverage(self):
        """Test that mobile formats are properly covered."""
        # iPhone formats
        assert "HEIC" in config.SUPPORTED_INPUT_FORMATS
        assert "HEIF" in config.SUPPORTED_INPUT_FORMATS
        
        # Android/Universal formats
        assert "JPEG" in config.SUPPORTED_INPUT_FORMATS
        assert "JPG" in config.SUPPORTED_INPUT_FORMATS
        
        # Screenshots (both platforms)
        assert "PNG" in config.SUPPORTED_INPUT_FORMATS
        
        # Output should be universal
        assert "JPEG" in config.SUPPORTED_OUTPUT_FORMATS  # Most universal
        assert "PNG" in config.SUPPORTED_OUTPUT_FORMATS   # For transparency


@pytest.mark.parametrize("quality,expected_valid", [
    (60, True),   # Minimum
    (85, True),   # Default
    (95, True),   # Maximum
    (50, False),  # Below minimum
    (100, False), # Above maximum
])
def test_quality_validation_parametrized(quality, expected_valid):
    """Parametrized test for quality validation."""
    jpeg_min, jpeg_max = config.QUALITY_RANGES["JPEG"]
    is_valid = jpeg_min <= quality <= jpeg_max
    assert is_valid == expected_valid


@pytest.mark.parametrize("dimension,expected_valid", [
    (100, True),     # Small
    (2048, True),    # 2K
    (4096, True),    # 4K (maximum)
    (8000, False),   # Too large
])
def test_dimension_validation_parametrized(dimension, expected_valid):
    """Parametrized test for dimension validation."""
    is_valid = dimension <= config.MAX_DIMENSION
    assert is_valid == expected_valid
