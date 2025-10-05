"""
Simplified Lambda function for AWS deployment.

This version focuses on core JPEG/PNG functionality without complex dependencies.
HEIC support can be added later with AWS-managed services or Lambda layers.
"""

import json
import logging
import os
import tempfile
import uuid
import base64
import time
from pathlib import Path
from typing import Dict, Any
from PIL import Image
import io

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)


def lambda_handler(event: Dict[str, Any], context) -> Dict[str, Any]:
    """
    Simplified Lambda handler for image resizing.
    
    Handles both /resize and /health endpoints.
    """
    logger.info(f"Processing request: {event.get('httpMethod')} {event.get('path')}")
    
    # Handle different endpoints
    path = event.get('path', '')
    method = event.get('httpMethod', '')
    
    # Health check endpoint
    if path == '/health' and method == 'GET':
        return health_handler(event, context)
    
    # Resize endpoint
    if path == '/resize' and method == 'POST':
        return resize_handler(event, context)
    
    # Handle OPTIONS for CORS
    if method == 'OPTIONS':
        return create_cors_response()
    
    # Unknown endpoint
    return create_error_response(404, f"Endpoint not found: {method} {path}")


def resize_handler(event: Dict[str, Any], context) -> Dict[str, Any]:
    """Handle image resize requests."""
    
    try:
        # Parse request
        request_body = event.get('body')
        if isinstance(request_body, str):
            request_data = json.loads(request_body)
        else:
            request_data = event
        
        # Extract parameters
        width = request_data.get('width')
        height = request_data.get('height')
        mode = request_data.get('mode', 'fit')
        quality = int(request_data.get('quality', 85))
        output_format = request_data.get('format', 'JPEG')
        filename = request_data.get('filename', 'image.jpg')
        image_data = request_data.get('image_data')
        
        # Validate
        if not width and not height:
            return create_error_response(400, "Width or height required")
        if not image_data:
            return create_error_response(400, "Image data required")
        
        # Process image
        result = process_image_simple(
            image_data, filename, width, height, mode, quality, output_format
        )
        
        logger.info("Image processing completed successfully")
        return create_success_response(result)
        
    except Exception as e:
        logger.error(f"Processing error: {str(e)}")
        return create_error_response(500, f"Processing failed: {str(e)}")


def process_image_simple(
    image_data: str,
    filename: str, 
    width: int = None,
    height: int = None,
    mode: str = 'fit',
    quality: int = 85,
    output_format: str = 'JPEG'
) -> Dict[str, Any]:
    """Simplified image processing for Lambda."""
    
    # Decode image
    try:
        image_bytes = base64.b64decode(image_data)
        img = Image.open(io.BytesIO(image_bytes))
    except Exception as e:
        raise ValueError(f"Invalid image data: {str(e)}")
    
    # Get original dimensions
    original_width, original_height = img.size
    
    # Calculate new dimensions
    if mode == 'fit':
        # Maintain aspect ratio
        if width and height:
            ratio = min(width / original_width, height / original_height)
        elif width:
            ratio = width / original_width
        else:
            ratio = height / original_height
        
        new_width = int(original_width * ratio)
        new_height = int(original_height * ratio)
        
    elif mode == 'crop':
        # Crop to exact dimensions
        if not width or not height:
            raise ValueError("Crop mode requires both width and height")
        new_width, new_height = width, height
        
    else:  # exact
        new_width = width or original_width
        new_height = height or original_height
    
    # Resize image
    if mode == 'crop' and width and height:
        # Smart crop: resize then crop center
        ratio = max(width / original_width, height / original_height)
        temp_width = int(original_width * ratio)
        temp_height = int(original_height * ratio)
        
        resized = img.resize((temp_width, temp_height), Image.Resampling.LANCZOS)
        
        # Center crop
        left = (temp_width - width) // 2
        top = (temp_height - height) // 2
        right = left + width
        bottom = top + height
        
        processed_img = resized.crop((left, top, right, bottom))
    else:
        # Simple resize
        processed_img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
    
    # Convert to output format
    if output_format == 'JPEG' and processed_img.mode in ('RGBA', 'LA', 'P'):
        # Convert transparency to white background for JPEG
        background = Image.new('RGB', processed_img.size, (255, 255, 255))
        if processed_img.mode == 'P':
            processed_img = processed_img.convert('RGBA')
        if 'A' in processed_img.mode:
            background.paste(processed_img, mask=processed_img.split()[-1])
        processed_img = background
    
    # Save to bytes
    output_buffer = io.BytesIO()
    if output_format == 'JPEG':
        processed_img.save(output_buffer, format='JPEG', quality=quality, optimize=True)
    else:
        processed_img.save(output_buffer, format='PNG', optimize=True)
    
    output_bytes = output_buffer.getvalue()
    output_base64 = base64.b64encode(output_bytes).decode('utf-8')
    
    # Calculate metrics
    original_size_bytes = len(image_bytes)
    new_size_bytes = len(output_bytes)
    
    return {
        'original_dimensions': [original_width, original_height],
        'new_dimensions': [new_width, new_height],
        'original_size_mb': round(original_size_bytes / (1024 * 1024), 2),
        'new_size_mb': round(new_size_bytes / (1024 * 1024), 2),
        'compression_ratio': round(original_size_bytes / new_size_bytes, 1) if new_size_bytes > 0 else 0,
        'mode': mode,
        'quality': quality,
        'format': output_format,
        'output_filename': f"{Path(filename).stem}_{new_width}x{new_height}.{output_format.lower()}",
        'output_base64': output_base64,
        'lambda_request_id': getattr(context, 'aws_request_id', 'local-test') if 'context' in locals() and context else 'local-test'
    }


def create_success_response(result: Dict[str, Any]) -> Dict[str, Any]:
    """Create success response."""
    return {
        'statusCode': 200,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*'
        },
        'body': json.dumps({
            'success': True,
            'result': result,
            'message': 'Image processed successfully'
        })
    }


def create_error_response(status_code: int, message: str) -> Dict[str, Any]:
    """Create error response."""
    return {
        'statusCode': status_code,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*'
        },
        'body': json.dumps({
            'success': False,
            'error': message
        })
    }


def health_handler(event, context):
    """Simple health check endpoint."""
    return {
        'statusCode': 200,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*'
        },
        'body': json.dumps({
            'status': 'healthy',
            'service': 'mobile-image-resizer',
            'version': '1.0.0',
            'timestamp': int(time.time()),
            'lambda_request_id': getattr(context, 'aws_request_id', 'local-test') if context else 'local-test'
        })
    }


def create_cors_response():
    """Handle CORS preflight requests."""
    return {
        'statusCode': 200,
        'headers': {
            'Access-Control-Allow-Origin': '*',
            'Access-Control-Allow-Methods': 'GET,POST,OPTIONS',
            'Access-Control-Allow-Headers': 'Content-Type,Authorization',
            'Access-Control-Max-Age': '86400'
        },
        'body': ''
    }
