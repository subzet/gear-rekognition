#!/usr/bin/env python3
"""
Confidence-aware gear search.

Ranks matches by combining similarity score with detection confidence.
This filters out poorly detected people and prioritizes high-quality matches.

Usage:
    python confidence_search.py --gear-photo jacket.jpg --index-dir saved_index/
"""

import argparse
import cv2
import numpy as np
from pathlib import Path
from gear_embedder import GearEmbedder
from vector_index import GearVectorIndex
from typing import List, Dict


def rerank_by_confidence(
    matches: List[Dict],
    similarity_weight: float = 0.7,
    confidence_weight: float = 0.3,
    min_detection_confidence: float = 0.3
) -> List[Dict]:
    """
    Rerank matches by combining similarity and detection confidence.

    Args:
        matches: List of search results from index.search()
        similarity_weight: Weight for similarity score (0.0-1.0)
        confidence_weight: Weight for detection confidence (0.0-1.0)
        min_detection_confidence: Filter out detections below this threshold

    Returns:
        Reranked list of matches with composite scores
    """
    # Filter by minimum confidence
    filtered = [
        m for m in matches
        if m['metadata'].get('confidence', 0) >= min_detection_confidence
    ]

    if not filtered:
        print(f"⚠️  No matches above confidence threshold {min_detection_confidence}")
        return []

    # Normalize weights
    total = similarity_weight + confidence_weight
    sim_w = similarity_weight / total
    conf_w = confidence_weight / total

    # Calculate composite scores
    for match in filtered:
        similarity = match['similarity']
        confidence = match['metadata'].get('confidence', 0.5)

        # Composite score (weighted average)
        composite = sim_w * similarity + conf_w * confidence

        match['composite_score'] = composite
        match['original_rank'] = matches.index(match) + 1

    # Sort by composite score (descending)
    reranked = sorted(filtered, key=lambda x: x['composite_score'], reverse=True)

    return reranked


def display_results(matches: List[Dict], show_composite: bool = True):
    """
    Display search results with confidence information.

    Args:
        matches: List of matches
        show_composite: Whether to show composite scores
    """
    if not matches:
        print("No matches found")
        return

    print(f"Found {len(matches)} match(es):\n")

    for i, match in enumerate(matches, 1):
        print(f"Match {i}:")

        if show_composite and 'composite_score' in match:
            print(f"  Composite Score: {match['composite_score']:.4f}")
            print(f"  ├─ Similarity:   {match['similarity']:.4f}")
            print(f"  └─ Confidence:   {match['metadata']['confidence']:.4f}")
            if 'original_rank' in match:
                print(f"  Original Rank:   #{match['original_rank']}")
        else:
            print(f"  Similarity:      {match['similarity']:.4f}")
            print(f"  Confidence:      {match['metadata']['confidence']:.4f}")

        print(f"  Photo:           {match['metadata']['photo_name']}")
        print(f"  Person ID:       {match['metadata']['person_id']}")
        print()


def visualize_confidence_matches(
    gear_photo_path: str,
    matches: List[Dict],
    max_results: int = 5
):
    """
    Visualize matches with confidence information.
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
        match_bbox = match['metadata'].get('bbox')

        composite = match.get('composite_score', match['similarity'])
        similarity = match['similarity']
        confidence = match['metadata']['confidence']

        match_img = cv2.imread(match_path)
        match_img_rgb = cv2.cvtColor(match_img, cv2.COLOR_BGR2RGB)

        # Draw bbox if available
        if match_bbox:
            x1, y1, x2, y2 = map(int, match_bbox)
            cv2.rectangle(match_img_rgb, (x1, y1), (x2, y2), (0, 255, 0), 3)

        axes[i + 1].imshow(match_img_rgb)

        # Show composite score
        title = f"Match {i+1}\n"
        if 'composite_score' in match:
            title += f"Score: {composite:.3f}\n"
            title += f"(Sim:{similarity:.2f} Conf:{confidence:.2f})"
        else:
            title += f"Sim: {similarity:.3f}"

        axes[i + 1].set_title(title, fontsize=11)
        axes[i + 1].axis('off')

    plt.tight_layout()
    plt.show()


def main():
    parser = argparse.ArgumentParser(
        description='Confidence-aware gear search'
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
        default=20,
        help='Number of candidates to fetch (will be filtered/reranked)'
    )
    parser.add_argument(
        '--show-top',
        type=int,
        default=10,
        help='Number of top results to show after reranking'
    )
    parser.add_argument(
        '--similarity-threshold',
        type=float,
        default=0.3,
        help='Minimum similarity threshold'
    )
    parser.add_argument(
        '--confidence-threshold',
        type=float,
        default=0.5,
        help='Minimum detection confidence (filters low-quality detections)'
    )
    parser.add_argument(
        '--similarity-weight',
        type=float,
        default=0.7,
        help='Weight for similarity in composite score (0.0-1.0)'
    )
    parser.add_argument(
        '--confidence-weight',
        type=float,
        default=0.3,
        help='Weight for confidence in composite score (0.0-1.0)'
    )
    parser.add_argument(
        '--no-person-detection',
        action='store_true',
        help='Skip person detection in query image'
    )
    parser.add_argument(
        '--visualize',
        action='store_true',
        help='Show visual results'
    )

    args = parser.parse_args()

    # Check if index exists
    index_path = Path(args.index_dir)
    if not (index_path / 'metadata.pkl').exists():
        print(f"Error: Index not found at {args.index_dir}")
        print("\nCreate an index first:")
        print(f"  python example.py --index-dir test_images/ --query test_images/photo1.jpg")
        return

    print("Initializing models...")
    embedder = GearEmbedder(yolo_model='yolov8n.pt')

    print(f"\nLoading index from {args.index_dir}...")
    index = GearVectorIndex.load(args.index_dir)
    stats = index.get_stats()
    print(f"Loaded {stats['total_vectors']} vectors")

    # Show confidence distribution
    confidences = [
        meta.get('confidence', 0)
        for meta in index.metadata.values()
    ]
    print(f"\nDetection confidence stats:")
    print(f"  Mean:   {np.mean(confidences):.2f}")
    print(f"  Median: {np.median(confidences):.2f}")
    print(f"  Min:    {np.min(confidences):.2f}")
    print(f"  Max:    {np.max(confidences):.2f}")

    low_conf = sum(1 for c in confidences if c < args.confidence_threshold)
    print(f"  Below {args.confidence_threshold}: {low_conf}/{len(confidences)} ({100*low_conf/len(confidences):.1f}%)")

    print("\n" + "="*60)
    print(f"Searching with gear photo: {args.gear_photo}")
    print(f"Weights: Similarity={args.similarity_weight:.1f}, Confidence={args.confidence_weight:.1f}")
    print("="*60 + "\n")

    # Extract embedding from query
    try:
        if args.no_person_detection:
            image = cv2.imread(args.gear_photo)
            image_resized = cv2.resize(image, (224, 224))
            gear_embedding = embedder.extract_embedding(image_resized)
            print("✓ Using whole image")
        else:
            try:
                results = embedder.process_image(
                    args.gear_photo,
                    conf_threshold=0.2,
                    focus_upper_body=True
                )
                if results:
                    gear_embedding = results[0]['embedding']
                    print(f"✓ Detected person (conf={results[0]['confidence']:.2f})")
                else:
                    # Fallback
                    image = cv2.imread(args.gear_photo)
                    image_resized = cv2.resize(image, (224, 224))
                    gear_embedding = embedder.extract_embedding(image_resized)
                    print("⚠ No person detected, using whole image")
            except Exception as e:
                print(f"⚠ Detection failed ({e}), using whole image")
                image = cv2.imread(args.gear_photo)
                image_resized = cv2.resize(image, (224, 224))
                gear_embedding = embedder.extract_embedding(image_resized)

        print(f"✓ Extracted embedding (dim={len(gear_embedding)})\n")

        # Search with higher k to get more candidates
        matches = index.search(
            gear_embedding,
            k=args.top_k,
            threshold=args.similarity_threshold
        )

        if not matches:
            print(f"No matches found above similarity threshold {args.similarity_threshold}")
            print("\nTry:")
            print(f"  --similarity-threshold 0.2")
            return

        print(f"Initial search: {len(matches)} candidates\n")

        # Rerank by confidence
        reranked = rerank_by_confidence(
            matches,
            similarity_weight=args.similarity_weight,
            confidence_weight=args.confidence_weight,
            min_detection_confidence=args.confidence_threshold
        )

        if not reranked:
            print(f"\nTip: Lower confidence threshold:")
            print(f"  --confidence-threshold 0.3")
            return

        print(f"After confidence filtering: {len(reranked)} matches\n")
        print("="*60 + "\n")

        # Show top N results
        top_results = reranked[:args.show_top]
        display_results(top_results, show_composite=True)

        # Visualize
        if args.visualize:
            print("Generating visualization...")
            visualize_confidence_matches(
                args.gear_photo,
                top_results,
                max_results=min(5, len(top_results))
            )

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
