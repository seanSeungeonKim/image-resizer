"""Core image processing logic for mobile-focused image resizing."""

import os
from pathlib import Path
from typing import Tuple, Optional, Union
from PIL import Image
import pillow_heif
from .config import config, ResizeMode


# Register HEIF opener with Pillow for iPhone HEIC support
pillow_heif.register_heif_opener()


class ImageProcessor:
    """Handles image resizing and processing operations."""
    
    def __init__(self):
        """Initialize the image processor."""
        self.supported_formats = config.SUPPORTED_INPUT_FORMATS
    
    def open_image(self, input_path: Union[str, Path]) -> Image.Image:
        """
        Open and validate an image file.
        
        Args:
            input_path: Path to the input image
            
        Returns:
            PIL Image object
            
        Raises:
            FileNotFoundError: If image file doesn't exist
            ValueError: If file is not a supported image format
            OSError: If image is corrupted or invalid
        """
        input_path = Path(input_path)
        
        if not input_path.exists():
            raise FileNotFoundError(f"Image file not found: {input_path}")
        
        # Check file size
        file_size_mb = input_path.stat().st_size / (1024 * 1024)
        if file_size_mb > config.MAX_FILE_SIZE_MB:
            raise ValueError(f"File too large: {file_size_mb:.1f}MB (max: {config.MAX_FILE_SIZE_MB}MB)")
        
        try:
            with Image.open(input_path) as img:
                # Load the image data and convert to RGB for consistency
                # This handles HEIC, JPEG, PNG properly
                if img.mode in ('RGBA', 'LA'):
                    # Keep transparency for PNG
                    return img.copy()
                else:
                    # Convert to RGB for JPEG output compatibility
                    return img.convert('RGB')
                    
        except Exception as e:
            raise OSError(f"Cannot open image {input_path}: {str(e)}")
    
    def calculate_dimensions(
        self, 
        original_size: Tuple[int, int],
        target_width: Optional[int] = None,
        target_height: Optional[int] = None,
        mode: str = ResizeMode.FIT
    ) -> Tuple[int, int]:
        """
        Calculate new dimensions based on resize mode and target size.
        
        Args:
            original_size: (width, height) of original image
            target_width: Desired width (optional)
            target_height: Desired height (optional)  
            mode: Resize mode (fit, crop, exact)
            
        Returns:
            Tuple of (new_width, new_height)
            
        Raises:
            ValueError: If neither width nor height specified
        """
        orig_width, orig_height = original_size
        
        if not target_width and not target_height:
            raise ValueError("Must specify at least width or height")
        
        # Validate dimensions don't exceed maximum
        if target_width and target_width > config.MAX_DIMENSION:
            raise ValueError(f"Width {target_width} exceeds maximum {config.MAX_DIMENSION}")
        if target_height and target_height > config.MAX_DIMENSION:
            raise ValueError(f"Height {target_height} exceeds maximum {config.MAX_DIMENSION}")
        
        if mode == ResizeMode.EXACT:
            # Exact dimensions - may distort aspect ratio
            return (target_width or orig_width, target_height or orig_height)
        
        elif mode == ResizeMode.FIT:
            # Fit within bounds - maintain aspect ratio
            if target_width and target_height:
                # Both specified - fit within the box
                ratio = min(target_width / orig_width, target_height / orig_height)
            elif target_width:
                # Only width specified
                ratio = target_width / orig_width
            else:
                # Only height specified
                ratio = target_height / orig_height
            
            new_width = int(orig_width * ratio)
            new_height = int(orig_height * ratio)
            return (new_width, new_height)
        
        elif mode == ResizeMode.CROP:
            # Crop to exact dimensions - maintain aspect ratio but crop excess
            if not target_width or not target_height:
                raise ValueError("Crop mode requires both width and height")
            
            # Calculate ratio to fill the target dimensions
            ratio = max(target_width / orig_width, target_height / orig_height)
            return (target_width, target_height)
        
        else:
            raise ValueError(f"Unsupported resize mode: {mode}")
    
    def resize_image(
        self,
        image: Image.Image,
        target_width: Optional[int] = None,
        target_height: Optional[int] = None,
        mode: str = ResizeMode.FIT,
        quality: int = config.DEFAULT_QUALITY
    ) -> Image.Image:
        """
        Resize an image according to specified parameters.
        
        Args:
            image: PIL Image to resize
            target_width: Target width in pixels
            target_height: Target height in pixels
            mode: Resize mode (fit, crop, exact)
            quality: JPEG quality (60-95 for mobile optimization)
            
        Returns:
            Resized PIL Image
        """
        original_size = image.size
        new_size = self.calculate_dimensions(
            original_size, target_width, target_height, mode
        )
        
        if mode == ResizeMode.CROP and target_width and target_height:
            # For crop mode, we need to crop to exact dimensions
            return self._resize_and_crop(image, target_width, target_height)
        else:
            # Standard resize with high-quality resampling
            return image.resize(new_size, Image.Resampling.LANCZOS)
    
    def _resize_and_crop(self, image: Image.Image, width: int, height: int) -> Image.Image:
        """
        Resize image and crop to exact dimensions (smart crop from center).
        
        Args:
            image: Source image
            width: Target width  
            height: Target height
            
        Returns:
            Cropped and resized image
        """
        # Calculate ratio to fill target dimensions
        orig_width, orig_height = image.size
        ratio = max(width / orig_width, height / orig_height)
        
        # Resize to fill target area
        new_width = int(orig_width * ratio)
        new_height = int(orig_height * ratio) 
        resized = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        # Calculate crop box (center crop)
        left = (new_width - width) // 2
        top = (new_height - height) // 2
        right = left + width
        bottom = top + height
        
        return resized.crop((left, top, right, bottom))
    
    def save_image(
        self,
        image: Image.Image,
        output_path: Union[str, Path],
        format_name: str = "JPEG",
        quality: int = config.DEFAULT_QUALITY
    ) -> None:
        """
        Save image to file with mobile-optimized settings.
        
        Args:
            image: PIL Image to save
            output_path: Output file path
            format_name: Output format (JPEG or PNG)
            quality: Quality setting (60-95 for JPEG)
        """
        output_path = Path(output_path)
        
        # Ensure output directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Validate and clamp quality range
        if format_name == "JPEG":
            min_q, max_q = config.QUALITY_RANGES["JPEG"]
            quality = max(min_q, min(quality, max_q))
        
        save_kwargs = {}
        
        if format_name == "JPEG":
            # Ensure RGB mode for JPEG (no transparency)
            if image.mode in ('RGBA', 'LA', 'P'):
                # Create white background for transparency
                background = Image.new('RGB', image.size, (255, 255, 255))
                if image.mode == 'P':
                    image = image.convert('RGBA')
                background.paste(image, mask=image.split()[-1] if 'A' in image.mode else None)
                image = background
            
            save_kwargs.update({
                'format': 'JPEG',
                'quality': quality,
                'optimize': True,  # Mobile optimization
                'progressive': True  # Better loading on mobile
            })
        
        elif format_name == "PNG":
            save_kwargs.update({
                'format': 'PNG',
                'optimize': True
            })
        
        image.save(output_path, **save_kwargs)
    
    def process_image(
        self,
        input_path: Union[str, Path],
        output_path: Union[str, Path],
        target_width: Optional[int] = None,
        target_height: Optional[int] = None,
        mode: str = ResizeMode.FIT,
        quality: int = config.DEFAULT_QUALITY,
        output_format: str = "JPEG"
    ) -> dict:
        """
        Complete image processing pipeline: open -> resize -> save.
        
        Args:
            input_path: Source image path
            output_path: Destination path
            target_width: Target width in pixels
            target_height: Target height in pixels
            mode: Resize mode
            quality: Output quality
            output_format: Output format (JPEG or PNG)
            
        Returns:
            Dictionary with processing results and metadata
        """
        # Open and validate image
        image = self.open_image(input_path)
        original_size = image.size
        
        # Validate and clamp quality before processing
        if output_format == "JPEG":
            min_q, max_q = config.QUALITY_RANGES["JPEG"]
            quality = max(min_q, min(quality, max_q))
        
        # Resize image
        resized_image = self.resize_image(
            image, target_width, target_height, mode, quality
        )
        new_size = resized_image.size
        
        # Save processed image
        self.save_image(resized_image, output_path, output_format, quality)
        
        # Calculate file size reduction
        original_size_mb = Path(input_path).stat().st_size / (1024 * 1024)
        new_size_mb = Path(output_path).stat().st_size / (1024 * 1024)
        
        return {
            'input_file': str(input_path),
            'output_file': str(output_path), 
            'original_dimensions': original_size,
            'new_dimensions': new_size,
            'original_size_mb': round(original_size_mb, 2),
            'new_size_mb': round(new_size_mb, 2),
            'compression_ratio': round(original_size_mb / new_size_mb, 1) if new_size_mb > 0 else 0,
            'mode': mode,
            'quality': quality,
            'format': output_format
        }
