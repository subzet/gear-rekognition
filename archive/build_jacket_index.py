#!/usr/bin/env python3
"""
Build a jacket-optimized index.

Instead of person crops, extracts ONLY the jacket region for better
matching with isolated jacket photos.

Usage:
    python build_jacket_index.py --input test_images/ --output jacket_index/
"""

import argparse
import cv2
import numpy as np
from pathlib import Path
from gear_embedder import GearEmbedder
from vector_index import GearVectorIndex


def extract_jacket_only_crop(image, bbox, jacket_ratio=0.4):
    """
    Extract just the jacket region from a detected person.

    Args:
        image: Full image
        bbox: Person bounding box
        jacket_ratio: Ratio of person height to use for jacket (0.0-1.0)

    Returns:
        Cropped jacket region
    """
    x1, y1, x2, y2 = map(int, bbox)

    person_height = y2 - y1
    person_width = x2 - x1

    # Jacket region: top 40% of person, centered horizontally
    jacket_height = int(person_height * jacket_ratio)

    # Start from top, take jacket_height pixels
    jacket_y1 = y1
    jacket_y2 = y1 + jacket_height

    # Keep full width for now
    jacket_x1 = x1
    jacket_x2 = x2

    # Ensure within bounds
    jacket_y2 = min(jacket_y2, image.shape[0])
    jacket_x2 = min(jacket_x2, image.shape[1])

    crop = image[jacket_y1:jacket_y2, jacket_x1:jacket_x2]

    return crop


def build_jacket_index(
    input_dir: Path,
    output_dir: Path,
    embedder: GearEmbedder,
    jacket_ratio: float = 0.4
):
    """
    Build index with jacket-only crops.
    """
    print(f"Building jacket-optimized index from {input_dir}")
    print(f"Jacket crop ratio: {jacket_ratio:.1f} (top {jacket_ratio*100:.0f}% of person)")
    print()

    # Initialize index
    index = GearVectorIndex(embedding_dim=512, metric='cosine')

    # Get all images
    image_paths = (
        list(input_dir.glob('*.jpg')) +
        list(input_dir.glob('*.jpeg')) +
        list(input_dir.glob('*.png'))
    )

    if not image_paths:
        print(f"No images found in {input_dir}")
        return

    print(f"Processing {len(image_paths)} images...\n")

    total_jackets = 0

    for img_path in image_paths:
        print(f"Processing: {img_path.name}")

        try:
            # Read image
            image = cv2.imread(str(img_path))

            # Detect persons
            detections = embedder.detect_persons(str(img_path), conf_threshold=0.3)

            if not detections:
                print(f"  No persons detected")
                continue

            print(f"  Found {len(detections)} person(s)")

            for i, det in enumerate(detections):
                bbox = det['bbox']
                confidence = det['confidence']

                # Extract jacket-only crop
                jacket_crop = extract_jacket_only_crop(image, bbox, jacket_ratio)

                if jacket_crop.shape[0] < 20 or jacket_crop.shape[1] < 20:
                    print(f"    Person {i+1}: Crop too small, skipping")
                    continue

                # Resize and extract embedding
                jacket_resized = cv2.resize(jacket_crop, (224, 224))
                embedding = embedder.extract_embedding(jacket_resized)

                # Add to index
                metadata = {
                    'photo_path': str(img_path),
                    'photo_name': img_path.name,
                    'person_id': i,
                    'confidence': confidence,
                    'bbox': bbox,
                    'jacket_crop': 'optimized'
                }

                vector_id = index.add_embedding(embedding, metadata)
                print(f"    Person {i+1}: Added (vector_id={vector_id}, conf={confidence:.2f})")
                total_jackets += 1

        except Exception as e:
            print(f"  Error: {e}")

        print()

    # Save index
    output_dir.mkdir(exist_ok=True, parents=True)
    index.save(str(output_dir))

    print(f"{'='*60}")
    print(f"Jacket-optimized index created!")
    print(f"  Total jackets indexed: {total_jackets}")
    print(f"  Saved to: {output_dir}")
    print(f"{'='*60}")
    print(f"\nTo search with your jacket photo:")
    print(f"  python search_by_gear.py \\")
    print(f"    --gear-photo test_gear_images/IMG_8372.jpeg \\")
    print(f"    --index-dir {output_dir}/ \\")
    print(f"    --no-person-detection")


def main():
    parser = argparse.ArgumentParser(
        description='Build jacket-optimized index'
    )
    parser.add_argument(
        '--input',
        type=str,
        required=True,
        help='Input directory with photos'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='jacket_index',
        help='Output directory for index'
    )
    parser.add_argument(
        '--jacket-ratio',
        type=float,
        default=0.4,
        help='Ratio of person height to use for jacket (0.0-1.0)'
    )

    args = parser.parse_args()

    print("="*60)
    print("JACKET-OPTIMIZED INDEX BUILDER")
    print("="*60)
    print()

    print("Initializing models...")
    embedder = GearEmbedder(yolo_model='yolov8n.pt')
    print()

    build_jacket_index(
        input_dir=Path(args.input),
        output_dir=Path(args.output),
        embedder=embedder,
        jacket_ratio=args.jacket_ratio
    )


if __name__ == '__main__':
    main()
