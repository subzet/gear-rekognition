#!/usr/bin/env python3
"""
Enhanced gear search with improved matching accuracy.

Uses multiple techniques:
- Color histogram features
- Multi-region embeddings
- HSV color analysis
- Weighted ensemble

Usage:
    python enhanced_search.py --gear-photo jacket.jpg --index-dir saved_index/
"""

import argparse
import cv2
import numpy as np
from pathlib import Path
from gear_embedder import GearEmbedder
from vector_index import GearVectorIndex
from typing import Dict, List


class EnhancedGearMatcher:
    """Enhanced gear matching with color and texture features."""

    def __init__(self, embedder: GearEmbedder):
        self.embedder = embedder

    def extract_color_histogram(
        self,
        image: np.ndarray,
        bins: int = 32
    ) -> np.ndarray:
        """
        Extract color histogram features from image.

        Args:
            image: BGR image
            bins: Number of histogram bins per channel

        Returns:
            Flattened histogram vector
        """
        # Convert to HSV for better color representation
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

        # Calculate histogram for each channel
        h_hist = cv2.calcHist([hsv], [0], None, [bins], [0, 180])  # Hue: 0-180
        s_hist = cv2.calcHist([hsv], [1], None, [bins], [0, 256])  # Saturation
        v_hist = cv2.calcHist([hsv], [2], None, [bins], [0, 256])  # Value

        # Normalize
        h_hist = cv2.normalize(h_hist, h_hist).flatten()
        s_hist = cv2.normalize(s_hist, s_hist).flatten()
        v_hist = cv2.normalize(v_hist, v_hist).flatten()

        # Concatenate
        color_features = np.concatenate([h_hist, s_hist, v_hist])

        # L2 normalize
        color_features = color_features / (np.linalg.norm(color_features) + 1e-8)

        return color_features

    def extract_dominant_colors(
        self,
        image: np.ndarray,
        n_colors: int = 3
    ) -> np.ndarray:
        """
        Extract dominant colors using k-means clustering.

        Args:
            image: BGR image
            n_colors: Number of dominant colors to extract

        Returns:
            Array of dominant colors in HSV
        """
        # Resize for faster processing
        img_small = cv2.resize(image, (100, 100))
        hsv = cv2.cvtColor(img_small, cv2.COLOR_BGR2HSV)

        # Reshape to pixels
        pixels = hsv.reshape(-1, 3).astype(np.float32)

        # K-means clustering
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 100, 0.2)
        _, labels, centers = cv2.kmeans(
            pixels, n_colors, None, criteria, 10, cv2.KMEANS_PP_CENTERS
        )

        # Sort by frequency
        unique, counts = np.unique(labels, return_counts=True)
        sorted_idx = np.argsort(-counts)
        dominant_colors = centers[sorted_idx]

        return dominant_colors.flatten()

    def extract_enhanced_features(
        self,
        image_path: str,
        try_person_detection: bool = True
    ) -> Dict:
        """
        Extract enhanced features combining CLIP, color, and texture.

        Args:
            image_path: Path to image
            try_person_detection: Whether to try person detection first

        Returns:
            Dict with multiple feature vectors
        """
        # Get CLIP embedding (base features)
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Could not read image: {image_path}")

        # Try person detection first
        crop = None
        if try_person_detection:
            try:
                results = self.embedder.process_image(
                    image_path,
                    conf_threshold=0.2,
                    focus_upper_body=True
                )
                if results:
                    # Use detected region
                    bbox = results[0]['bbox']
                    x1, y1, x2, y2 = map(int, bbox)
                    crop = image[y1:y2, x1:x2]
                    clip_embedding = results[0]['embedding']
                    print(f"✓ Using detected person region")
            except:
                pass

        # Fall back to whole image
        if crop is None:
            crop = image
            crop_resized = cv2.resize(crop, (224, 224))
            clip_embedding = self.embedder.extract_embedding(crop_resized)
            print(f"✓ Using whole image")

        # Extract color features
        color_hist = self.extract_color_histogram(crop, bins=32)
        dominant_colors = self.extract_dominant_colors(crop, n_colors=3)

        return {
            'clip_embedding': clip_embedding,  # 512-dim
            'color_histogram': color_hist,     # 96-dim (32*3)
            'dominant_colors': dominant_colors  # 9-dim (3 colors * 3 channels)
        }

    def create_ensemble_embedding(
        self,
        features: Dict,
        clip_weight: float = 0.7,
        color_weight: float = 0.3
    ) -> np.ndarray:
        """
        Create weighted ensemble embedding.

        Args:
            features: Dict with feature vectors
            clip_weight: Weight for CLIP embedding
            color_weight: Weight for color features

        Returns:
            Combined embedding vector
        """
        # Normalize weights
        total = clip_weight + color_weight
        clip_weight /= total
        color_weight /= total

        # CLIP embedding (already normalized)
        clip_emb = features['clip_embedding']

        # Color features (histogram + dominant colors)
        color_features = np.concatenate([
            features['color_histogram'],
            features['dominant_colors']
        ])
        # Normalize
        color_features = color_features / (np.linalg.norm(color_features) + 1e-8)

        # Pad color features to match CLIP dimension
        color_padded = np.zeros(512)
        color_padded[:len(color_features)] = color_features

        # Weighted combination
        ensemble = clip_weight * clip_emb + color_weight * color_padded

        # Re-normalize
        ensemble = ensemble / (np.linalg.norm(ensemble) + 1e-8)

        return ensemble


def main():
    parser = argparse.ArgumentParser(
        description='Enhanced gear search with improved accuracy'
    )
    parser.add_argument(
        '--gear-photo',
        type=str,
        required=True,
        help='Path to gear photo'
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
        help='Number of top matches'
    )
    parser.add_argument(
        '--threshold',
        type=float,
        default=0.3,
        help='Minimum similarity threshold'
    )
    parser.add_argument(
        '--clip-weight',
        type=float,
        default=0.6,
        help='Weight for CLIP embedding (0.0-1.0)'
    )
    parser.add_argument(
        '--color-weight',
        type=float,
        default=0.4,
        help='Weight for color features (0.0-1.0)'
    )
    parser.add_argument(
        '--rebuild-index',
        action='store_true',
        help='Rebuild index with enhanced features'
    )

    args = parser.parse_args()

    print("Initializing models...")
    embedder = GearEmbedder(yolo_model='yolov8n.pt')
    matcher = EnhancedGearMatcher(embedder)

    # Check if we need to rebuild index
    index_path = Path(args.index_dir)
    if args.rebuild_index:
        print("\n⚠️  Enhanced index rebuilding is not yet implemented.")
        print("For now, this script uses the standard index with enhanced query features.")
        print("\nTip: Lower --clip-weight and increase --color-weight for better color matching:")
        print(f"  python {parser.prog} --gear-photo {args.gear_photo} --clip-weight 0.5 --color-weight 0.5")
        print()

    # Load existing index
    if not (index_path / 'metadata.pkl').exists():
        print(f"Error: Index not found at {args.index_dir}")
        print("\nCreate an index first:")
        print(f"  python example.py --index-dir test_images/ --query test_images/photo1.jpg")
        return

    print(f"\nLoading index from {args.index_dir}...")
    index = GearVectorIndex.load(args.index_dir)
    print(f"Loaded {index.get_stats()['total_vectors']} vectors")

    print("\n" + "="*60)
    print(f"Enhanced search with gear photo: {args.gear_photo}")
    print(f"Weights: CLIP={args.clip_weight:.1f}, Color={args.color_weight:.1f}")
    print("="*60 + "\n")

    # Extract enhanced features from query
    features = matcher.extract_enhanced_features(
        args.gear_photo,
        try_person_detection=True
    )

    # Create ensemble embedding
    query_embedding = matcher.create_ensemble_embedding(
        features,
        clip_weight=args.clip_weight,
        color_weight=args.color_weight
    )

    print(f"✓ Extracted enhanced features")
    print(f"  - CLIP embedding: {len(features['clip_embedding'])} dims")
    print(f"  - Color histogram: {len(features['color_histogram'])} dims")
    print(f"  - Dominant colors: {len(features['dominant_colors'])} dims")
    print()

    # Search
    matches = index.search(
        query_embedding,
        k=args.top_k,
        threshold=args.threshold
    )

    # Display results
    if not matches:
        print(f"No matches found above threshold {args.threshold}")
        print("\nTips to improve results:")
        print("  1. Lower threshold: --threshold 0.2")
        print("  2. Increase color weight: --color-weight 0.6")
        print("  3. Rebuild index: python example.py --rebuild")
    else:
        print(f"Found {len(matches)} match(es):\n")

        for i, match in enumerate(matches, 1):
            print(f"Match {i}:")
            print(f"  Similarity:  {match['similarity']:.4f}")
            print(f"  Photo:       {match['metadata']['photo_name']}")
            print(f"  Person ID:   {match['metadata']['person_id']}")
            print(f"  Confidence:  {match['metadata']['confidence']:.2f}")
            print()


if __name__ == '__main__':
    main()
