"""Command-line interface for the image resizer."""

import click
import json
from pathlib import Path
from typing import Optional, Dict, Any
from .image_processor import ImageProcessor
from .config import config, ResizeMode


class CLIProcessor:
    """CLI wrapper around ImageProcessor for flexible usage."""
    
    def __init__(self):
        self.processor = ImageProcessor()
    
    def process_with_options(
        self,
        input_path: str,
        output_path: Optional[str] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        mode: str = ResizeMode.FIT,
        quality: int = config.DEFAULT_QUALITY,
        format_name: str = "JPEG",
        auto_name: bool = False,
        output_dir: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Process image with flexible options (ready for client-side integration).
        
        Args:
            input_path: Source image path
            output_path: Destination path (auto-generated if None)
            width: Target width
            height: Target height
            mode: Resize mode
            quality: Output quality
            format_name: Output format
            auto_name: Auto-generate output filename
            output_dir: Output directory (for auto-naming)
            
        Returns:
            Processing result dictionary
        """
        input_path = Path(input_path)
        
        # Auto-generate output path if needed (useful for batch processing)
        if not output_path or auto_name:
            output_path = self._generate_output_path(
                input_path, width, height, mode, format_name, output_dir
            )
        
        # Process the image
        result = self.processor.process_image(
            input_path=input_path,
            output_path=output_path,
            target_width=width,
            target_height=height,
            mode=mode,
            quality=quality,
            output_format=format_name
        )
        
        return result
    
    def _generate_output_path(
        self,
        input_path: Path,
        width: Optional[int],
        height: Optional[int], 
        mode: str,
        format_name: str,
        output_dir: Optional[str] = None
    ) -> Path:
        """Generate descriptive output filename."""
        
        # Build suffix based on parameters
        suffix_parts = []
        
        if width and height:
            suffix_parts.append(f"{width}x{height}")
        elif width:
            suffix_parts.append(f"{width}w")
        elif height:
            suffix_parts.append(f"{height}h")
        
        if mode != ResizeMode.FIT:
            suffix_parts.append(mode)
        
        suffix = "_" + "_".join(suffix_parts) if suffix_parts else "_resized"
        
        # Determine output directory
        if output_dir:
            output_directory = Path(output_dir)
            output_directory.mkdir(parents=True, exist_ok=True)
        else:
            output_directory = input_path.parent
        
        # Generate filename
        extension = ".jpg" if format_name == "JPEG" else ".png"
        output_filename = f"{input_path.stem}{suffix}{extension}"
        
        return output_directory / output_filename


@click.command()
@click.argument('input_path', type=click.Path(exists=True))
@click.option('--output', '-o', help='Output file path (auto-generated if not specified)')
@click.option('--width', '-w', type=int, help='Target width in pixels')
@click.option('--height', '-h', type=int, help='Target height in pixels')
@click.option('--mode', '-m', 
              type=click.Choice([ResizeMode.FIT, ResizeMode.CROP, ResizeMode.EXACT]), 
              default=ResizeMode.FIT,
              help='Resize mode: fit (default), crop, exact')
@click.option('--quality', '-q', type=int, default=config.DEFAULT_QUALITY,
              help=f'JPEG quality (60-95, default: {config.DEFAULT_QUALITY})')
@click.option('--format', '-f', 'format_name',
              type=click.Choice(['JPEG', 'PNG']), 
              default='JPEG',
              help='Output format (default: JPEG)')
@click.option('--output-dir', '-d', help='Output directory (for auto-generated filenames)')
@click.option('--batch', is_flag=True, help='Process all images in input directory')
@click.option('--json', 'json_output', is_flag=True, help='Output results as JSON')
@click.option('--verbose', '-v', is_flag=True, help='Verbose output')
def resize_image(
    input_path: str,
    output: Optional[str],
    width: Optional[int],
    height: Optional[int],
    mode: str,
    quality: int,
    format_name: str,
    output_dir: Optional[str],
    batch: bool,
    json_output: bool,
    verbose: bool
):
    """
    Resize images for mobile optimization.
    
    Examples:
    
        # Basic resize (mobile thumbnail)
        python -m src.cli photo.jpg --width 300
        
        # Square crop for social media
        python -m src.cli photo.jpg --width 400 --height 400 --mode crop
        
        # High quality resize
        python -m src.cli photo.jpg --width 800 --quality 90
        
        # Batch process directory
        python -m src.cli sample_images/ --batch --width 800 --output-dir resized/
        
        # JSON output (useful for automation/APIs)
        python -m src.cli photo.jpg --width 300 --json
    """
    
    try:
        cli_processor = CLIProcessor()
        
        if batch:
            results = _process_batch(
                cli_processor, input_path, width, height, mode, 
                quality, format_name, output_dir, verbose, json_output
            )
        else:
            results = [cli_processor.process_with_options(
                input_path=input_path,
                output_path=output,
                width=width,
                height=height,
                mode=mode,
                quality=quality,
                format_name=format_name,
                auto_name=not output,
                output_dir=output_dir
            )]
        
        if json_output:
            click.echo(json.dumps(results, indent=2))
        else:
            _display_results(results, verbose)
            
    except Exception as e:
        if json_output:
            click.echo(json.dumps({"error": str(e)}, indent=2), err=True)
        else:
            click.echo(f"❌ Error: {str(e)}", err=True)
        raise click.Abort()


def _process_batch(
    cli_processor: CLIProcessor,
    input_dir: str,
    width: Optional[int],
    height: Optional[int],
    mode: str,
    quality: int,
    format_name: str,
    output_dir: Optional[str],
    verbose: bool,
    json_output: bool = False
) -> list:
    """Process all images in a directory."""
    
    input_path = Path(input_dir)
    if not input_path.is_dir():
        raise click.BadParameter(f"{input_dir} is not a directory")
    
    # Find all supported image files
    image_extensions = ['.jpg', '.jpeg', '.png', '.heic', '.heif']
    image_files = []
    
    for ext in image_extensions:
        image_files.extend(input_path.glob(f'*{ext}'))
        image_files.extend(input_path.glob(f'*{ext.upper()}'))
    
    if not image_files:
        raise click.BadParameter(f"No supported image files found in {input_dir}")
    
    if not verbose and not json_output:
        click.echo(f"📁 Processing {len(image_files)} images...")
    
    results = []
    
    # Process images with or without progress bar
    if json_output:
        # No progress bar for JSON output to avoid contaminating output
        for image_file in image_files:
            try:
                result = cli_processor.process_with_options(
                    input_path=str(image_file),
                    width=width,
                    height=height,
                    mode=mode,
                    quality=quality,
                    format_name=format_name,
                    auto_name=True,
                    output_dir=output_dir or str(input_path / "resized")
                )
                results.append(result)
                
                if verbose:
                    click.echo(f"✅ {image_file.name} → {Path(result['output_file']).name}")
                    
            except Exception as e:
                error_result = {
                    "input_file": str(image_file),
                    "error": str(e)
                }
                results.append(error_result)
                
                if verbose:
                    click.echo(f"❌ {image_file.name}: {str(e)}")
    else:
        # Use progress bar for regular output
        with click.progressbar(image_files, label='Processing images') as files:
            for image_file in files:
                try:
                    result = cli_processor.process_with_options(
                        input_path=str(image_file),
                        width=width,
                        height=height,
                        mode=mode,
                        quality=quality,
                        format_name=format_name,
                        auto_name=True,
                        output_dir=output_dir or str(input_path / "resized")
                    )
                    results.append(result)
                    
                    if verbose:
                        click.echo(f"✅ {image_file.name} → {Path(result['output_file']).name}")
                        
                except Exception as e:
                    error_result = {
                        "input_file": str(image_file),
                        "error": str(e)
                    }
                    results.append(error_result)
                    
                    if verbose:
                        click.echo(f"❌ {image_file.name}: {str(e)}")
    
    return results


def _display_results(results: list, verbose: bool) -> None:
    """Display processing results in a user-friendly format."""
    
    successful = [r for r in results if 'error' not in r]
    failed = [r for r in results if 'error' in r]
    
    if len(results) == 1 and successful:
        # Single file result
        result = successful[0]
        click.echo("🎉 Image processed successfully!")
        click.echo(f"📂 Output: {result['output_file']}")
        click.echo(f"📏 Size: {result['original_dimensions']} → {result['new_dimensions']}")
        click.echo(f"📊 File: {result['original_size_mb']}MB → {result['new_size_mb']}MB")
        click.echo(f"🗜️  Compression: {result['compression_ratio']}x smaller")
        
        if verbose:
            click.echo(f"⚙️  Settings: {result['mode']} mode, quality {result['quality']}")
    
    elif len(results) > 1:
        # Batch results summary
        click.echo(f"\n📊 Batch Processing Complete!")
        click.echo(f"✅ Successful: {len(successful)}")
        
        if failed:
            click.echo(f"❌ Failed: {len(failed)}")
        
        if successful:
            total_original = sum(r['original_size_mb'] for r in successful)
            total_new = sum(r['new_size_mb'] for r in successful)
            avg_compression = total_original / total_new if total_new > 0 else 0
            
            click.echo(f"💾 Total saved: {total_original - total_new:.1f}MB")
            click.echo(f"🗜️  Average compression: {avg_compression:.1f}x")
        
        if verbose and failed:
            click.echo("\n❌ Failed files:")
            for result in failed:
                click.echo(f"   {Path(result['input_file']).name}: {result['error']}")


# For programmatic usage (useful when integrating with web/API)
def resize_image_programmatic(
    input_path: str,
    **kwargs
) -> Dict[str, Any]:
    """
    Programmatic interface for image resizing.
    Useful for API integration or when called from other Python code.
    """
    cli_processor = CLIProcessor()
    return cli_processor.process_with_options(input_path, **kwargs)


if __name__ == '__main__':
    resize_image()
