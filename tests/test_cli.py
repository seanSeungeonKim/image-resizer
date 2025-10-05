"""Unit tests for the CLI interface."""

import pytest
import json
import tempfile
import shutil
from pathlib import Path
from PIL import Image
from click.testing import CliRunner
from unittest.mock import patch, Mock

from src.cli import resize_image, resize_image_programmatic, CLIProcessor
from src.config import ResizeMode


class TestCLI:
    """Test suite for CLI interface."""

    @pytest.fixture
    def runner(self):
        """Create Click test runner."""
        return CliRunner()

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for test files."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)

    @pytest.fixture
    def sample_image(self, temp_dir):
        """Create a sample test image."""
        image = Image.new('RGB', (800, 600), color='green')
        image_path = temp_dir / "cli_test.jpg"
        image.save(image_path, 'JPEG')
        return image_path

    @pytest.fixture
    def sample_images_dir(self, temp_dir):
        """Create directory with multiple test images."""
        images_dir = temp_dir / "images"
        images_dir.mkdir()
        
        # Create multiple test images
        for i, color in enumerate(['red', 'blue', 'yellow'], 1):
            image = Image.new('RGB', (600, 400), color=color)
            image_path = images_dir / f"test_{i}.jpg"
            image.save(image_path, 'JPEG')
        
        return images_dir

    def test_cli_basic_resize(self, runner, sample_image, temp_dir):
        """Test basic CLI resize functionality."""
        output_path = temp_dir / "output.jpg"
        
        result = runner.invoke(resize_image, [
            str(sample_image),
            '--width', '400',
            '--output', str(output_path)
        ])
        
        assert result.exit_code == 0
        assert "Image processed successfully!" in result.output
        assert output_path.exists()

    def test_cli_auto_naming(self, runner, sample_image):
        """Test CLI auto-naming functionality."""
        result = runner.invoke(resize_image, [
            str(sample_image),
            '--width', '300'
        ])
        
        assert result.exit_code == 0
        
        # Check that auto-generated file exists
        expected_file = sample_image.parent / f"{sample_image.stem}_300w.jpg"
        assert expected_file.exists()

    def test_cli_crop_mode(self, runner, sample_image):
        """Test CLI crop mode."""
        result = runner.invoke(resize_image, [
            str(sample_image),
            '--width', '400',
            '--height', '400',
            '--mode', 'crop',
            '--verbose'
        ])
        
        assert result.exit_code == 0
        assert "crop mode" in result.output

    def test_cli_json_output(self, runner, sample_image):
        """Test CLI JSON output mode."""
        result = runner.invoke(resize_image, [
            str(sample_image),
            '--width', '300',
            '--json'
        ])
        
        assert result.exit_code == 0
        
        # Parse JSON output
        output_data = json.loads(result.output)
        assert isinstance(output_data, list)
        assert len(output_data) == 1
        
        result_data = output_data[0]
        assert 'input_file' in result_data
        assert 'output_file' in result_data
        assert 'original_dimensions' in result_data
        assert 'new_dimensions' in result_data
        assert result_data['new_dimensions'] == [300, 225]

    def test_cli_verbose_output(self, runner, sample_image):
        """Test CLI verbose output."""
        result = runner.invoke(resize_image, [
            str(sample_image),
            '--width', '400',
            '--verbose'
        ])
        
        assert result.exit_code == 0
        assert "Settings:" in result.output
        assert "fit mode" in result.output

    def test_cli_quality_setting(self, runner, sample_image):
        """Test CLI quality parameter."""
        result = runner.invoke(resize_image, [
            str(sample_image),
            '--width', '400',
            '--quality', '90',
            '--verbose'
        ])
        
        assert result.exit_code == 0
        assert "quality 90" in result.output

    def test_cli_output_directory(self, runner, sample_image, temp_dir):
        """Test CLI output directory specification."""
        output_dir = temp_dir / "output"
        
        result = runner.invoke(resize_image, [
            str(sample_image),
            '--width', '400',
            '--output-dir', str(output_dir)
        ])
        
        assert result.exit_code == 0
        assert output_dir.exists()
        
        # Check that file was created in output directory
        output_files = list(output_dir.glob("*.jpg"))
        assert len(output_files) == 1

    def test_cli_batch_processing(self, runner, sample_images_dir, temp_dir):
        """Test CLI batch processing."""
        output_dir = temp_dir / "batch_output"
        
        result = runner.invoke(resize_image, [
            str(sample_images_dir),
            '--batch',
            '--width', '300',
            '--output-dir', str(output_dir)
        ])
        
        assert result.exit_code == 0
        assert "Batch Processing Complete!" in result.output
        assert "Successful: 3" in result.output
        
        # Check that all files were processed
        output_files = list(output_dir.glob("*.jpg"))
        assert len(output_files) == 3

    def test_cli_batch_processing_json(self, runner, sample_images_dir):
        """Test CLI batch processing with JSON output."""
        result = runner.invoke(resize_image, [
            str(sample_images_dir),
            '--batch',
            '--width', '200',
            '--json'
        ])
        
        assert result.exit_code == 0
        
        # Parse JSON output
        output_data = json.loads(result.output)
        assert isinstance(output_data, list)
        assert len(output_data) == 3  # Three test images
        
        # Check each result
        for result_data in output_data:
            assert 'input_file' in result_data
            assert 'new_dimensions' in result_data
            assert result_data['new_dimensions'][0] == 200  # Width should be 200

    def test_cli_nonexistent_file_error(self, runner):
        """Test CLI error handling for nonexistent file."""
        result = runner.invoke(resize_image, [
            'nonexistent.jpg',
            '--width', '400'
        ])
        
        assert result.exit_code != 0

    def test_cli_invalid_directory_batch(self, runner, sample_image):
        """Test CLI error when batch flag used on non-directory."""
        result = runner.invoke(resize_image, [
            str(sample_image),  # File, not directory
            '--batch',
            '--width', '400'
        ])
        
        assert result.exit_code != 0

    def test_cli_help_message(self, runner):
        """Test CLI help message."""
        result = runner.invoke(resize_image, ['--help'])
        
        assert result.exit_code == 0
        assert "Resize images for mobile optimization" in result.output
        assert "Examples:" in result.output
        assert "--width" in result.output
        assert "--height" in result.output
        assert "--mode" in result.output

    @pytest.mark.parametrize("mode", ['fit', 'crop', 'exact'])
    def test_cli_different_modes(self, runner, sample_image, mode):
        """Test CLI with different resize modes."""
        args = [str(sample_image), '--width', '300', '--mode', mode, '--verbose']
        
        if mode == 'crop':
            args.extend(['--height', '300'])  # Crop requires both dimensions
        
        result = runner.invoke(resize_image, args)
        
        assert result.exit_code == 0
        assert f"{mode} mode" in result.output

    def test_cli_format_options(self, runner, sample_image):
        """Test CLI format options."""
        # Test PNG output
        result = runner.invoke(resize_image, [
            str(sample_image),
            '--width', '300',
            '--format', 'PNG'
        ])
        
        assert result.exit_code == 0
        
        # Check that PNG file was created
        expected_file = sample_image.parent / f"{sample_image.stem}_300w.png"
        assert expected_file.exists()


class TestCLIProcessor:
    """Test suite for CLIProcessor class."""

    @pytest.fixture
    def cli_processor(self):
        """Create CLIProcessor instance."""
        return CLIProcessor()

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for test files."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)

    @pytest.fixture
    def sample_image(self, temp_dir):
        """Create a sample test image."""
        image = Image.new('RGB', (1000, 750), color='purple')
        image_path = temp_dir / "processor_test.jpg"
        image.save(image_path, 'JPEG')
        return image_path

    def test_cli_processor_basic_processing(self, cli_processor, sample_image, temp_dir):
        """Test CLIProcessor basic functionality."""
        output_path = temp_dir / "cli_output.jpg"
        
        result = cli_processor.process_with_options(
            input_path=str(sample_image),
            output_path=str(output_path),
            width=500,
            mode=ResizeMode.FIT,
            quality=80
        )
        
        assert output_path.exists()
        assert result['new_dimensions'] == (500, 375)
        assert result['mode'] == ResizeMode.FIT
        assert result['quality'] == 80

    def test_cli_processor_auto_naming(self, cli_processor, sample_image):
        """Test CLIProcessor auto-naming functionality."""
        result = cli_processor.process_with_options(
            input_path=str(sample_image),
            width=400,
            height=300,
            mode=ResizeMode.CROP,
            auto_name=True
        )
        
        output_path = Path(result['output_file'])
        assert output_path.exists()
        assert "400x300_crop" in output_path.name

    def test_cli_processor_output_directory(self, cli_processor, sample_image, temp_dir):
        """Test CLIProcessor with custom output directory."""
        output_dir = temp_dir / "custom_output"
        
        result = cli_processor.process_with_options(
            input_path=str(sample_image),
            width=300,
            auto_name=True,
            output_dir=str(output_dir)
        )
        
        output_path = Path(result['output_file'])
        assert output_path.parent == output_dir
        assert output_path.exists()

    def test_generate_output_path(self, cli_processor, temp_dir):
        """Test output path generation logic."""
        input_path = temp_dir / "test.jpg"
        input_path.touch()  # Create empty file
        
        # Test width only
        output_path = cli_processor._generate_output_path(
            input_path, width=800, height=None, mode=ResizeMode.FIT, format_name="JPEG"
        )
        assert "800w" in output_path.name
        assert output_path.suffix == ".jpg"
        
        # Test width and height
        output_path = cli_processor._generate_output_path(
            input_path, width=400, height=400, mode=ResizeMode.CROP, format_name="PNG"
        )
        assert "400x400_crop" in output_path.name
        assert output_path.suffix == ".png"
        
        # Test height only
        output_path = cli_processor._generate_output_path(
            input_path, width=None, height=600, mode=ResizeMode.FIT, format_name="JPEG"
        )
        assert "600h" in output_path.name


class TestProgrammaticInterface:
    """Test suite for programmatic interface."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for test files."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)

    @pytest.fixture
    def sample_image(self, temp_dir):
        """Create a sample test image."""
        image = Image.new('RGB', (600, 400), color='orange')
        image_path = temp_dir / "programmatic_test.jpg"
        image.save(image_path, 'JPEG')
        return image_path

    def test_resize_image_programmatic(self, sample_image, temp_dir):
        """Test programmatic interface function."""
        output_path = temp_dir / "programmatic_output.jpg"
        
        result = resize_image_programmatic(
            input_path=str(sample_image),
            output_path=str(output_path),
            width=300,
            quality=75
        )
        
        assert output_path.exists()
        assert result['new_dimensions'] == (300, 200)
        assert result['quality'] == 75
        assert 'compression_ratio' in result

    def test_programmatic_auto_naming(self, sample_image):
        """Test programmatic interface with auto-naming."""
        result = resize_image_programmatic(
            input_path=str(sample_image),
            width=250,
            auto_name=True
        )
        
        output_path = Path(result['output_file'])
        assert output_path.exists()
        assert "250w" in output_path.name
