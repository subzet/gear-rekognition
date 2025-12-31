#!/usr/bin/env python3
"""
Download sample snowboarding/skiing images from Unsplash API.

Requires Unsplash API credentials in .env file:
    UNSPLASH_ACCESS_KEY=your_access_key

Get your free API key at: https://unsplash.com/developers

Usage:
    python download_samples.py --count 10 --output test_images/
"""

import argparse
import os
import requests
import json
from pathlib import Path
from typing import List, Dict, Optional
from dotenv import load_dotenv


class UnsplashDownloader:
    """Download images from Unsplash API."""

    API_BASE = "https://api.unsplash.com"

    def __init__(self, access_key: str):
        """
        Initialize Unsplash API client.

        Args:
            access_key: Unsplash API access key
        """
        self.access_key = access_key
        self.headers = {
            "Authorization": f"Client-ID {access_key}",
            "Accept-Version": "v1"
        }

    def search_photos(
        self,
        query: str,
        per_page: int = 30,
        page: int = 1,
        orientation: Optional[str] = None
    ) -> List[Dict]:
        """
        Search for photos using Unsplash API.

        Args:
            query: Search query (e.g., "snowboarding", "skiing")
            per_page: Results per page (max 30)
            page: Page number
            orientation: Optional filter ("landscape", "portrait", "squarish")

        Returns:
            List of photo metadata dicts
        """
        url = f"{self.API_BASE}/search/photos"

        params = {
            "query": query,
            "per_page": min(per_page, 30),
            "page": page
        }

        if orientation:
            params["orientation"] = orientation

        try:
            response = requests.get(url, headers=self.headers, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()

            return data.get("results", [])

        except requests.exceptions.RequestException as e:
            print(f"API Error: {e}")
            return []

    def download_photo(
        self,
        photo: Dict,
        output_path: Path,
        quality: str = "regular"
    ) -> bool:
        """
        Download a photo from Unsplash.

        Args:
            photo: Photo metadata from search results
            output_path: Path to save image
            quality: Image quality ("raw", "full", "regular", "small", "thumb")

        Returns:
            True if successful, False otherwise
        """
        try:
            # Get download URL (quality: raw, full, regular, small, thumb)
            download_url = photo["urls"].get(quality, photo["urls"]["regular"])

            # Download image
            response = requests.get(download_url, timeout=30, stream=True)
            response.raise_for_status()

            # Save to file
            with open(output_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)

            # Trigger download tracking (Unsplash API requirement)
            if "links" in photo and "download_location" in photo["links"]:
                self._trigger_download(photo["links"]["download_location"])

            return True

        except Exception as e:
            print(f"Download error: {e}")
            return False

    def _trigger_download(self, download_location: str):
        """
        Trigger Unsplash download tracking (API requirement).

        Args:
            download_location: Download tracking URL from photo metadata
        """
        try:
            requests.get(download_location, headers=self.headers, timeout=10)
        except:
            pass  # Non-critical

    def save_attribution(
        self,
        photo: Dict,
        output_path: Path
    ):
        """
        Save photo attribution metadata.

        Args:
            photo: Photo metadata from API
            output_path: Path where image was saved
        """
        attribution = {
            "photographer": photo["user"]["name"],
            "photographer_url": photo["user"]["links"]["html"],
            "photo_url": photo["links"]["html"],
            "download_location": photo["links"].get("download_location"),
            "description": photo.get("description") or photo.get("alt_description"),
        }

        # Save as JSON
        json_path = output_path.with_suffix('.json')
        with open(json_path, 'w') as f:
            json.dump(attribution, f, indent=2)

        return attribution


def download_from_unsplash(
    query: str,
    count: int,
    output_dir: Path,
    access_key: str,
    orientation: Optional[str] = None,
    quality: str = "regular"
) -> int:
    """
    Download images from Unsplash API.

    Args:
        query: Search query
        count: Number of images to download
        output_dir: Output directory
        access_key: Unsplash API access key
        orientation: Optional orientation filter
        quality: Image quality

    Returns:
        Number of images downloaded
    """
    print(f"Downloading {count} images from Unsplash...")
    print(f"Query: '{query}'")
    if orientation:
        print(f"Orientation: {orientation}")
    print()

    output_dir.mkdir(exist_ok=True, parents=True)

    # Initialize API client
    client = UnsplashDownloader(access_key)

    # Calculate pages needed
    per_page = min(count, 30)
    pages = (count + per_page - 1) // per_page

    downloaded = 0
    all_photos = []

    # Fetch photos
    print("Fetching photo list from API...")
    for page in range(1, pages + 1):
        photos = client.search_photos(
            query=query,
            per_page=per_page,
            page=page,
            orientation=orientation
        )

        all_photos.extend(photos)

        if len(all_photos) >= count:
            break

    all_photos = all_photos[:count]
    print(f"Found {len(all_photos)} photos\n")

    # Download photos
    for i, photo in enumerate(all_photos, 1):
        try:
            # Create filename
            photo_id = photo["id"]
            filename = f"{query}_{i:03d}_{photo_id}.jpg"
            output_path = output_dir / filename

            print(f"[{i}/{len(all_photos)}] Downloading {filename}")
            print(f"  By: {photo['user']['name']}")

            # Download
            success = client.download_photo(photo, output_path, quality=quality)

            if success:
                # Save attribution
                attribution = client.save_attribution(photo, output_path)
                print(f"  ✓ Saved to: {output_path}")
                print(f"  ✓ Attribution: {attribution['photographer']}")
                downloaded += 1
            else:
                print(f"  ✗ Failed to download")

            print()

        except Exception as e:
            print(f"  Error: {e}\n")

    print(f"{'='*60}")
    print(f"Successfully downloaded {downloaded}/{count} images")
    print(f"{'='*60}")

    return downloaded


def print_manual_download_instructions():
    """Print instructions for manual download."""
    print("\n" + "="*60)
    print("MANUAL DOWNLOAD INSTRUCTIONS")
    print("="*60)
    print("\nRecommended sources for snowboarding/skiing photos:\n")

    print("1. Unsplash (High quality, free):")
    print("   https://unsplash.com/s/photos/snowboarding")
    print("   - Search for: snowboarding, skiing, ski resort")
    print("   - Download images to test_images/ folder\n")

    print("2. Pexels (Free stock):")
    print("   https://www.pexels.com/search/snowboarding/")
    print("   - No attribution required\n")

    print("3. Pixabay (Free):")
    print("   https://pixabay.com/images/search/snowboarding/")
    print("   - Free for commercial use\n")

    print("4. Your own photos:")
    print("   - Use photos from your snowboarding trips")
    print("   - Copy to test_images/ folder\n")

    print("Tips:")
    print("  - Look for photos with clearly visible people")
    print("  - Choose images with colorful jackets/gear")
    print("  - Include both close-ups and action shots")
    print("  - Aim for 10-50 images for good testing")
    print()


def main():
    parser = argparse.ArgumentParser(
        description='Download sample snowboarding/skiing images from Unsplash'
    )
    parser.add_argument(
        '--count',
        type=int,
        default=10,
        help='Number of images to download'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='test_images',
        help='Output directory'
    )
    parser.add_argument(
        '--query',
        type=str,
        default='snowboarding',
        help='Search query (snowboarding, skiing, etc.)'
    )
    parser.add_argument(
        '--orientation',
        type=str,
        choices=['landscape', 'portrait', 'squarish'],
        help='Filter by orientation'
    )
    parser.add_argument(
        '--quality',
        type=str,
        default='regular',
        choices=['raw', 'full', 'regular', 'small', 'thumb'],
        help='Image quality (default: regular)'
    )
    parser.add_argument(
        '--manual',
        action='store_true',
        help='Show manual download instructions instead'
    )

    args = parser.parse_args()

    if args.manual:
        print_manual_download_instructions()
        return

    # Load environment variables
    load_dotenv()
    access_key = os.getenv('UNSPLASH_ACCESS_KEY')

    if not access_key:
        print("Error: UNSPLASH_ACCESS_KEY not found in .env file")
        print("\nTo use this script:")
        print("1. Create a .env file in the project root")
        print("2. Add your Unsplash API key:")
        print("   UNSPLASH_ACCESS_KEY=your_access_key_here")
        print("\nGet a free API key at: https://unsplash.com/developers")
        print("\nOr use manual download:")
        print(f"  python {parser.prog} --manual")
        return

    output_dir = Path(args.output)

    try:
        downloaded = download_from_unsplash(
            query=args.query,
            count=args.count,
            output_dir=output_dir,
            access_key=access_key,
            orientation=args.orientation,
            quality=args.quality
        )

        if downloaded > 0:
            print(f"\n✓ Images saved to {output_dir}/")
            print(f"✓ Attribution metadata saved as .json files")
            print(f"\nNext steps:")
            print(f"  python example.py --index-dir {output_dir}/ --query {output_dir}/{args.query}_001_*.jpg")

            # Print attribution notice
            print(f"\n{'='*60}")
            print("ATTRIBUTION NOTICE")
            print(f"{'='*60}")
            print("These photos are from Unsplash and require attribution.")
            print("Attribution metadata has been saved for each photo.")
            print("Please credit photographers when using images publicly.")
            print("See .json files for photographer details.")

    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
