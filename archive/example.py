#!/usr/bin/env python3
"""
Simple example script demonstrating the gear recognition pipeline.

Usage:
    python example.py --index-dir test_images/ --query test_images/photo1.jpg
"""

import argparse
from pathlib import Path
from gear_embedder import GearEmbedder
from vector_index import GearVectorIndex


def main():
    parser = argparse.ArgumentParser(description='Gear Recognition Example')
    parser.add_argument(
        '--index-dir',
        type=str,
        required=True,
        help='Directory containing photos to index'
    )
    parser.add_argument(
        '--query',
        type=str,
        required=True,
        help='Query image path'
    )
    parser.add_argument(
        '--save-dir',
        type=str,
        default='saved_index',
        help='Directory to save/load index'
    )
    parser.add_argument(
        '--top-k',
        type=int,
        default=5,
        help='Number of top matches to return'
    )
    parser.add_argument(
        '--threshold',
        type=float,
        default=0.5,
        help='Minimum similarity threshold (0.0-1.0)'
    )
    parser.add_argument(
        '--rebuild',
        action='store_true',
        help='Rebuild index even if saved version exists'
    )

    args = parser.parse_args()

    # Initialize embedder
    print("Initializing models...")
    embedder = GearEmbedder(yolo_model='yolov8n.pt')

    # Check if index exists and should be loaded
    save_path = Path(args.save_dir)
    index_files_exist = (
        (save_path / 'metadata.pkl').exists() and
        (save_path / 'faiss_index.bin').exists()
    )

    if index_files_exist and not args.rebuild:
        print(f"\nLoading existing index from {args.save_dir}...")
        index = GearVectorIndex.load(args.save_dir)
        print(f"Loaded {index.get_stats()['total_vectors']} vectors")
    else:
        print("\nBuilding new index...")
        index = GearVectorIndex(embedding_dim=embedder.embedding_dim)

        # Get all images from index directory
        index_dir = Path(args.index_dir)
        image_paths = (
            list(index_dir.glob('*.jpg')) +
            list(index_dir.glob('*.jpeg')) +
            list(index_dir.glob('*.png'))
        )

        if not image_paths:
            print(f"No images found in {args.index_dir}")
            return

        print(f"Found {len(image_paths)} images to process\n")

        # Process and index images
        for i, img_path in enumerate(image_paths, 1):
            print(f"[{i}/{len(image_paths)}] Processing {img_path.name}...")

            try:
                results = embedder.process_image(
                    str(img_path),
                    conf_threshold=0.3,
                    focus_upper_body=True
                )

                for j, result in enumerate(results):
                    metadata = {
                        'photo_path': str(img_path),
                        'photo_name': img_path.name,
                        'person_id': j,
                        'confidence': result['confidence']
                    }
                    vector_id = index.add_embedding(result['embedding'], metadata)
                    print(f"  Added person {j+1} (vector_id={vector_id}, "
                          f"conf={result['confidence']:.2f})")

            except Exception as e:
                print(f"  Error: {e}")

        # Save index
        print(f"\nSaving index to {args.save_dir}...")
        index.save(args.save_dir)

    # Process query image
    print(f"\n{'='*60}")
    print(f"Searching with query image: {args.query}")
    print(f"{'='*60}\n")

    try:
        query_results = embedder.process_image(
            args.query,
            conf_threshold=0.3,
            focus_upper_body=True
        )

        if not query_results:
            print("No person detected in query image!")
            return

        print(f"Detected {len(query_results)} person(s) in query image")
        print(f"Using first detection for search...\n")

        # Search
        query_embedding = query_results[0]['embedding']
        matches = index.search(
            query_embedding,
            k=args.top_k,
            threshold=args.threshold
        )

        # Display results
        if not matches:
            print(f"No matches found above threshold {args.threshold}")
        else:
            print(f"Found {len(matches)} match(es):\n")

            for i, match in enumerate(matches, 1):
                print(f"Match {i}:")
                print(f"  Similarity:  {match['similarity']:.4f}")
                print(f"  Photo:       {match['metadata']['photo_name']}")
                print(f"  Person ID:   {match['metadata']['person_id']}")
                print(f"  Confidence:  {match['metadata']['confidence']:.2f}")
                print()

    except Exception as e:
        print(f"Error processing query: {e}")


if __name__ == '__main__':
    main()
