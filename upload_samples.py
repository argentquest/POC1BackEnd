#!/usr/bin/env python3
"""
Script to upload sample YAML files to MongoDB via the API
"""

import requests
import sys
from pathlib import Path

API_URL = "http://localhost:8003"


def upload_yaml_file(yaml_path: Path):
    """Upload a single YAML file to the API"""
    print(f"\n📤 Uploading: {yaml_path.name}")

    try:
        # Read YAML content
        with open(yaml_path, 'r', encoding='utf-8') as f:
            yaml_content = f.read()

        # Post to API
        response = requests.post(
            f"{API_URL}/api/architectures/upload",
            json={"yaml_content": yaml_content},
            headers={"Content-Type": "application/json"}
        )

        response.raise_for_status()
        result = response.json()

        if result.get("created"):
            print(f"   ✅ Created: {result['architecture']['name']} (v{result['architecture']['version']})")
        else:
            print(f"   ✅ Updated: {result['architecture']['name']} (v{result['architecture']['version']})")

        return True

    except requests.exceptions.RequestException as e:
        print(f"   ❌ Failed: {e}")
        if hasattr(e, 'response') and e.response is not None:
            try:
                error_detail = e.response.json()
                print(f"   Error details: {error_detail}")
            except:
                print(f"   Response: {e.response.text}")
        return False
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False


def main():
    """Main function to upload all YAML files"""
    print("=" * 70)
    print("YAML Architecture Upload Tool")
    print("=" * 70)

    # Find all YAML files in samples directory
    samples_dir = Path(__file__).parent.parent / "samples"

    if not samples_dir.exists():
        print(f"❌ Samples directory not found: {samples_dir}")
        sys.exit(1)

    yaml_files = list(samples_dir.glob("*.yaml")) + list(samples_dir.glob("*.yml"))

    if not yaml_files:
        print(f"❌ No YAML files found in {samples_dir}")
        sys.exit(1)

    print(f"\nFound {len(yaml_files)} YAML file(s) to upload")
    print(f"API endpoint: {API_URL}/api/architectures/upload\n")

    # Upload each file
    success_count = 0
    failed_count = 0

    for yaml_file in sorted(yaml_files):
        if upload_yaml_file(yaml_file):
            success_count += 1
        else:
            failed_count += 1

    # Summary
    print("\n" + "=" * 70)
    print("Upload Summary")
    print("=" * 70)
    print(f"Total files:     {len(yaml_files)}")
    print(f"✅ Successful:   {success_count}")
    print(f"❌ Failed:       {failed_count}")
    print()

    sys.exit(0 if failed_count == 0 else 1)


if __name__ == "__main__":
    main()
