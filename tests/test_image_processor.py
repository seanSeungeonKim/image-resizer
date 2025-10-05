"""Unit tests for the image processor core functionality."""

import pytest
import tempfile
import shutil
from pathlib import Path
from PIL import Image
from unittest.mock import Mock, patch

from src.image_processor import ImageProcessor
from src.config import config, ResizeMode


class TestImageProcessor:
    """Test suite for ImageProcessor class."""

    @pytest.fixture
    def processor(self):
        """Create ImageProcessor instance for testing."""
        return ImageProcessor()

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for test files."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)

    @pytest.fixture
    def sample_image(self, temp_dir):
        """Create a sample test image."""
        image = Image.new('RGB', (1000, 800), color='red')
        image_path = temp_dir / "test_image.jpg"
        image.save(image_path, 'JPEG')
        return image_path

    @pytest.fixture
    def large_image(self, temp_dir):
        """Create a large test image."""
        image = Image.new('RGB', (4000, 3000), color='blue')
        image_path = temp_dir / "large_test_image.jpg"
        image.save(image_path, 'JPEG')
        return image_path

    @pytest.fixture
    def png_with_transparency(self, temp_dir):
        """Create PNG with transparency for testing."""
        image = Image.new('RGBA', (500, 500), (255, 0, 0, 128))
        image_path = temp_dir / "transparent.png"
        image.save(image_path, 'PNG')
        return image_path

    def test_open_image_success(self, processor, sample_image):
        """Test successful image opening."""
        img = processor.open_image(sample_image)
        assert img.size == (1000, 800)
        assert img.mode in ('RGB', 'RGBA')

    def test_open_image_not_found(self, processor):
        """Test opening non-existent image raises FileNotFoundError."""
        with pytest.raises(FileNotFoundError):
            processor.open_image("nonexistent.jpg")

    def test_open_image_too_large(self, processor, temp_dir):
        """Test file size limit enforcement."""
        # Create a mock large file
        large_file = temp_dir / "huge.jpg"
        large_file.write_text("x" * (config.MAX_FILE_SIZE_MB * 1024 * 1024 + 1))
        
        with pytest.raises(ValueError, match="File too large"):
            processor.open_image(large_file)

    def test_calculate_dimensions_fit_mode(self, processor):
        """Test dimension calculation in FIT mode."""
        original_size = (1000, 800)
        
        # Width only
        new_size = processor.calculate_dimensions(original_size, target_width=500)
        assert new_size == (500, 400)
        
        # Height only  
        new_size = processor.calculate_dimensions(original_size, target_height=400)
        assert new_size == (500, 400)
        
        # Both width and height (should fit within bounds)
        new_size = processor.calculate_dimensions(original_size, target_width=600, target_height=300)
        assert new_size == (375, 300)  # Limited by height

    def test_calculate_dimensions_crop_mode(self, processor):
        """Test dimension calculation in CROP mode."""
        original_size = (1000, 800)
        
        new_size = processor.calculate_dimensions(
            original_size, 
            target_width=400, 
            target_height=400, 
            mode=ResizeMode.CROP
        )
        assert new_size == (400, 400)

    def test_calculate_dimensions_exact_mode(self, processor):
        """Test dimension calculation in EXACT mode."""
        original_size = (1000, 800)
        
        new_size = processor.calculate_dimensions(
            original_size,
            target_width=300,
            target_height=500,
            mode=ResizeMode.EXACT
        )
        assert new_size == (300, 500)

    def test_calculate_dimensions_no_target_error(self, processor):
        """Test error when no width or height specified."""
        with pytest.raises(ValueError, match="Must specify at least width or height"):
            processor.calculate_dimensions((1000, 800))

    def test_calculate_dimensions_exceeds_maximum(self, processor):
        """Test error when dimensions exceed maximum."""
        with pytest.raises(ValueError, match="exceeds maximum"):
            processor.calculate_dimensions((1000, 800), target_width=config.MAX_DIMENSION + 1)

    def test_resize_image_fit_mode(self, processor, sample_image):
        """Test image resizing in FIT mode."""
        image = processor.open_image(sample_image)
        resized = processor.resize_image(image, target_width=500)
        
        assert resized.size == (500, 400)

    def test_resize_image_crop_mode(self, processor, sample_image):
        """Test image resizing in CROP mode."""
        image = processor.open_image(sample_image)
        resized = processor.resize_image(
            image, 
            target_width=400, 
            target_height=400, 
            mode=ResizeMode.CROP
        )
        
        assert resized.size == (400, 400)

    def test_resize_and_crop_center_crop(self, processor, sample_image):
        """Test center cropping functionality."""
        image = processor.open_image(sample_image)
        cropped = processor._resize_and_crop(image, 200, 200)
        
        assert cropped.size == (200, 200)

    def test_save_image_jpeg(self, processor, sample_image, temp_dir):
        """Test saving image as JPEG."""
        image = processor.open_image(sample_image)
        output_path = temp_dir / "output.jpg"
        
        processor.save_image(image, output_path, "JPEG", quality=80)
        
        assert output_path.exists()
        # Verify the saved image
        saved_img = Image.open(output_path)
        assert saved_img.format == "JPEG"

    def test_save_image_png_with_transparency(self, processor, png_with_transparency, temp_dir):
        """Test saving PNG with transparency."""
        image = processor.open_image(png_with_transparency)
        output_path = temp_dir / "output.png"
        
        processor.save_image(image, output_path, "PNG")
        
        assert output_path.exists()
        saved_img = Image.open(output_path)
        assert saved_img.format == "PNG"
        assert 'transparency' in saved_img.info or saved_img.mode == 'RGBA'

    def test_save_image_transparency_to_jpeg(self, processor, png_with_transparency, temp_dir):
        """Test converting transparency to white background when saving as JPEG."""
        image = processor.open_image(png_with_transparency)
        output_path = temp_dir / "output.jpg"
        
        processor.save_image(image, output_path, "JPEG")
        
        assert output_path.exists()
        saved_img = Image.open(output_path)
        assert saved_img.format == "JPEG"
        assert saved_img.mode == "RGB"

    def test_process_image_complete_pipeline(self, processor, sample_image, temp_dir):
        """Test complete image processing pipeline."""
        output_path = temp_dir / "processed.jpg"
        
        result = processor.process_image(
            input_path=sample_image,
            output_path=output_path,
            target_width=400,
            target_height=300,
            mode=ResizeMode.FIT,
            quality=80,
            output_format="JPEG"
        )
        
        # Verify output file exists
        assert output_path.exists()
        
        # Verify result metadata
        assert result['input_file'] == str(sample_image)
        assert result['output_file'] == str(output_path)
        assert result['original_dimensions'] == (1000, 800)
        assert result['new_dimensions'] == (375, 300)  # Maintains aspect ratio
        assert result['mode'] == ResizeMode.FIT
        assert result['quality'] == 80
        assert result['format'] == "JPEG"
        assert 'compression_ratio' in result
        assert result['compression_ratio'] > 0

    def test_process_image_quality_bounds(self, processor, sample_image, temp_dir):
        """Test quality setting is bounded correctly."""
        output_path = temp_dir / "quality_test.jpg"
        
        # Test quality below minimum
        result = processor.process_image(
            input_path=sample_image,
            output_path=output_path,
            target_width=400,
            quality=30,  # Below minimum (60)
            output_format="JPEG"
        )
        
        assert result['quality'] == 60  # Should be clamped to minimum

    @pytest.mark.parametrize("width,height,expected_size", [
        (200, None, (200, 160)),
        (None, 160, (200, 160)),
        (300, 200, (250, 200)),  # Fit within bounds
    ])
    def test_resize_parametrized(self, processor, sample_image, width, height, expected_size):
        """Test various resize scenarios with parameters."""
        image = processor.open_image(sample_image)
        resized = processor.resize_image(image, target_width=width, target_height=height)
        assert resized.size == expected_size

    def test_mobile_optimization_settings(self, processor, sample_image, temp_dir):
        """Test mobile-specific optimization settings."""
        output_path = temp_dir / "mobile.jpg"
        
        result = processor.process_image(
            input_path=sample_image,
            output_path=output_path,
            target_width=800,
            quality=85,
            output_format="JPEG"
        )
        
        # Verify mobile optimizations are applied
        assert output_path.exists()
        
        # Check that compression achieved significant size reduction
        original_size_mb = result['original_size_mb']
        new_size_mb = result['new_size_mb']
        compression_ratio = result['compression_ratio']
        
        assert new_size_mb < original_size_mb
        assert compression_ratio > 1

    def test_error_handling_invalid_mode(self, processor, sample_image):
        """Test error handling for invalid resize mode."""
        image = processor.open_image(sample_image)
        
        with pytest.raises(ValueError, match="Unsupported resize mode"):
            processor.resize_image(image, target_width=400, mode="invalid_mode")

    def test_crop_mode_requires_both_dimensions(self, processor, sample_image):
        """Test that crop mode requires both width and height."""
        image = processor.open_image(sample_image)
        
        with pytest.raises(ValueError, match="Crop mode requires both width and height"):
            processor.resize_image(image, target_width=400, mode=ResizeMode.CROP)
