#!/usr/bin/env python3
"""Generate sample schematic images for testing the auto-arcgis pipeline."""

import os
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

def create_sample_schematic_001():
    """Create a simple basement plumbing layout."""
    # Create a 400x300 white background
    img = Image.new('RGB', (400, 300), color='white')
    draw = ImageDraw.Draw(img)
    
    # Draw pipe lines (black lines)
    draw.line([(50, 100), (350, 100)], fill='black', width=3)  # Main horizontal pipe
    draw.line([(150, 50), (150, 150)], fill='black', width=3)  # Vertical riser
    draw.line([(200, 100), (200, 200)], fill='black', width=2)  # Branch pipe
    
    # Draw valve symbol (square with diagonal line)
    draw.rectangle([140, 90, 160, 110], outline='black', width=2)
    draw.line([(140, 90), (160, 110)], fill='black', width=2)
    
    # Draw pipe segment annotation box
    draw.rectangle([180, 95, 220, 105], outline='blue', width=1)
    
    # Add some text labels
    try:
        font = ImageFont.load_default()
        draw.text((150, 120), "Gate Valve", fill='black', font=font)
        draw.text((180, 110), "2\" Main", fill='blue', font=font)
        draw.text((10, 10), "Test Schematic 001", fill='black', font=font)
        draw.text((10, 280), "Scale: 1/4\" = 1'-0\"", fill='gray', font=font)
    except Exception:
        # Fallback if font loading fails
        pass
    
    return img

def create_sample_schematic_002():
    """Create a simple floor plan with fixtures."""
    # Create a 500x400 white background
    img = Image.new('RGB', (500, 400), color='white')
    draw = ImageDraw.Draw(img)
    
    # Draw room outline
    draw.rectangle([50, 50, 450, 350], outline='black', width=2)
    
    # Draw plumbing lines
    draw.line([(100, 200), (400, 200)], fill='black', width=3)  # Main supply line
    draw.line([(300, 100), (300, 300)], fill='black', width=2)  # Vertical branch
    
    # Draw sink fixture (rectangle with circle)
    draw.rectangle([290, 190, 310, 210], outline='black', width=2)
    draw.ellipse([295, 195, 305, 205], outline='black', width=1)
    
    # Draw tee junction (T-shape)
    draw.rectangle([340, 190, 360, 210], outline='black', width=2)
    draw.line([(345, 190), (355, 210)], fill='black', width=2)
    draw.line([(340, 200), (360, 200)], fill='black', width=2)
    
    # Add text labels
    try:
        font = ImageFont.load_default()
        draw.text((290, 220), "Sink", fill='black', font=font)
        draw.text((340, 220), "Tee", fill='black', font=font)
        draw.text((10, 10), "Test Schematic 002", fill='black', font=font)
        draw.text((10, 370), "Scale: 1/8\" = 1'-0\"", fill='gray', font=font)
    except Exception:
        pass
    
    return img

def main():
    """Generate sample images."""
    # Create data/raw directory if it doesn't exist
    raw_dir = Path("data/raw")
    raw_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate and save sample images
    img1 = create_sample_schematic_001()
    img1.save(raw_dir / "sample_schematic_001.png")
    print(f"Created {raw_dir / 'sample_schematic_001.png'}")
    
    img2 = create_sample_schematic_002()
    img2.save(raw_dir / "sample_schematic_002.png")
    print(f"Created {raw_dir / 'sample_schematic_002.png'}")
    
    print("Sample schematic images generated successfully!")

if __name__ == "__main__":
    main()