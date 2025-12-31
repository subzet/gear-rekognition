#!/usr/bin/env python3
"""
Search for similar gear using a standalone gear photo (jacket, etc.).

This is useful when you have a product photo or cropped gear image
without a full person in the photo.

Usage:
    python search_by_gear.py --gear-photo jacket.jpg --index-dir saved_index/
"""

import argparse
import cv2
import numpy as np
from pathlib import Path
from gear_embedder import GearEmbedder
from vector_index import GearVectorIndex


def extract_gear_only_embedding(
    embedder: GearEmbedder,
    gear_photo_path: str,
    try_person_detection: bool = True
) -> np.ndarray:
    """
    Extract embedding from a gear-only photo.

    Args:
        embedder: GearEmbedder instance
        gear_photo_path: Path to gear photo (jacket, pants, etc.)
        try_person_detection: If True, try to detect person first;
                             if False or detection fails, use whole image

    Returns:
        Embedding vector (512-dim)
    """
    # First, try person detection if requested
    if try_person_detection:
        try:
            results = embedder.process_image(
                gear_photo_path,
                conf_threshold=0.2,  # Lower threshold
                focus_upper_body=True
            )

            if results:
                print(f"✓ Detected person in image (conf={results[0]['confidence']:.2f})")
                return results[0]['embedding']
            else:
                print("⚠ No person detected, using whole image...")

        except Exception as e:
            print(f"⚠ Detection failed ({e}), using whole image...")

    # Fall back to using the whole image
    print("Using whole image as gear region")
    image = cv2.imread(gear_photo_path)

    if image is None:
        raise ValueError(f"Could not read image: {gear_photo_path}")

    # Resize to CLIP input size
    image_resized = cv2.resize(image, (224, 224))

    # Extract embedding
    embedding = embedder.extract_embedding(image_resized)

    return embedding


def visualize_gear_matches(
    gear_photo_path: str,
    matches: list,
    max_results: int = 5
):
    """
    Display gear photo and top matches.
    """
    import matplotlib.pyplot as plt

    if not matches:
        print("No matches to visualize")
        return

    n_results = min(len(matches), max_results)
    fig, axes = plt.subplots(1, n_results + 1, figsize=(5 * (n_results + 1), 5))

    if n_results == 0:
        axes = [axes]

    # Show query gear
    query_img = cv2.imread(gear_photo_path)
    query_img_rgb = cv2.cvtColor(query_img, cv2.COLOR_BGR2RGB)

    axes[0].imshow(query_img_rgb)
    axes[0].set_title("Query Gear", fontsize=14, fontweight='bold')
    axes[0].axis('off')

    # Show matches
    for i, match in enumerate(matches[:max_results]):
        match_path = match['metadata']['photo_path']
        match_bbox = match['metadata'].get('bbox')  # Use .get() for safety
        similarity = match['similarity']

        match_img = cv2.imread(match_path)
        match_img_rgb = cv2.cvtColor(match_img, cv2.COLOR_BGR2RGB)

        # Draw bbox if available
        if match_bbox:
            x1, y1, x2, y2 = match_bbox
            cv2.rectangle(match_img_rgb, (x1, y1), (x2, y2), (0, 255, 0), 3)

        axes[i + 1].imshow(match_img_rgb)
        axes[i + 1].set_title(
            f"Match {i+1}\nSimilarity: {similarity:.3f}",
            fontsize=12
        )
        axes[i + 1].axis('off')

    plt.tight_layout()
    plt.show()


def main():
    parser = argparse.ArgumentParser(
        description='Search for similar gear using a jacket/gear photo'
    )
    parser.add_argument(
        '--gear-photo',
        type=str,
        required=True,
        help='Path to gear photo (jacket, pants, etc.)'
    )
    parser.add_argument(
        '--index-dir',
        type=str,
        default='saved_index',
        help='Directory containing saved index'
    )
    parser.add_argument(
        '--top-k',
        type=int,
        default=10,
        help='Number of top matches to return'
    )
    parser.add_argument(
        '--threshold',
        type=float,
        default=0.3,
        help='Minimum similarity threshold (0.0-1.0)'
    )
    parser.add_argument(
        '--no-person-detection',
        action='store_true',
        help='Skip person detection, use whole image'
    )
    parser.add_argument(
        '--visualize',
        action='store_true',
        help='Show visual results (requires matplotlib)'
    )

    args = parser.parse_args()

    # Check if index exists
    index_path = Path(args.index_dir)
    if not (index_path / 'metadata.pkl').exists():
        print(f"Error: Index not found at {args.index_dir}")
        print("\nYou need to create an index first:")
        print(f"  python example.py --index-dir test_images/ --query test_images/photo1.jpg")
        return

    print("Initializing models...")
    embedder = GearEmbedder(yolo_model='yolov8n.pt')

    print(f"\nLoading index from {args.index_dir}...")
    index = GearVectorIndex.load(args.index_dir)
    print(f"Loaded {index.get_stats()['total_vectors']} vectors")

    print("\n" + "="*60)
    print(f"Searching with gear photo: {args.gear_photo}")
    print("="*60 + "\n")

    # Extract embedding from gear photo
    try:
        gear_embedding = extract_gear_only_embedding(
            embedder,
            args.gear_photo,
            try_person_detection=not args.no_person_detection
        )

        print(f"✓ Extracted embedding (dim={len(gear_embedding)})")
        print()

        # Search
        matches = index.search(
            gear_embedding,
            k=args.top_k,
            threshold=args.threshold
        )

        # Display results
        if not matches:
            print(f"No matches found above threshold {args.threshold}")
            print("\nTry lowering the threshold:")
            print(f"  python {parser.prog} --gear-photo {args.gear_photo} --threshold 0.2")
        else:
            print(f"Found {len(matches)} match(es):\n")

            for i, match in enumerate(matches, 1):
                print(f"Match {i}:")
                print(f"  Similarity:  {match['similarity']:.4f}")
                print(f"  Photo:       {match['metadata']['photo_name']}")
                print(f"  Person ID:   {match['metadata']['person_id']}")
                print(f"  Confidence:  {match['metadata']['confidence']:.2f}")
                print()

            # Visualize if requested
            if args.visualize:
                print("Generating visualization...")
                visualize_gear_matches(
                    args.gear_photo,
                    matches,
                    max_results=min(5, len(matches))
                )

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
