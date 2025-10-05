"""Shared pytest configuration and fixtures."""

import pytest
import tempfile
import shutil
from pathlib import Path
from PIL import Image


@pytest.fixture
def temp_dir():
    """Create temporary directory for test files."""
    temp_dir = tempfile.mkdtemp()
    yield Path(temp_dir)
    shutil.rmtree(temp_dir)


@pytest.fixture
def sample_image(temp_dir):
    """Create a sample test image."""
    image = Image.new('RGB', (800, 600), color='red')
    image_path = temp_dir / "test.jpg"
    image.save(image_path, 'JPEG', quality=85)
    return image_path


@pytest.fixture  
def sample_heic_mock(temp_dir):
    """Mock HEIC file (actually JPEG for testing)."""
    image = Image.new('RGB', (2000, 1500), color='blue')
    image_path = temp_dir / "IMG_1234.HEIC"
    # Save as JPEG but with HEIC extension for testing
    image.save(image_path, 'JPEG', quality=90)
    return image_path


@pytest.fixture
def png_with_alpha(temp_dir):
    """Create PNG with transparency."""
    image = Image.new('RGBA', (400, 300), (255, 0, 0, 128))
    image_path = temp_dir / "transparent.png"
    image.save(image_path, 'PNG')
    return image_path
