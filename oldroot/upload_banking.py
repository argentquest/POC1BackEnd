#!/usr/bin/env python3
"""
Quick script to upload banking-platform.yaml to MongoDB
"""
import requests

API_URL = "http://localhost:8003"
YAML_FILE = "samples/banking-platform.yaml"

def main():
    print("=" * 60)
    print("Uploading Banking Platform Architecture")
    print("=" * 60)
    print()

    # Read YAML file
    print(f"Reading: {YAML_FILE}")
    with open(YAML_FILE, 'r', encoding='utf-8') as f:
        yaml_content = f.read()

    print(f"✓ Read {len(yaml_content)} characters")
    print()

    # Upload to API
    print("Uploading to MongoDB...")
    try:
        response = requests.post(
            f"{API_URL}/api/architectures/uploadjson",
            json={"yaml_content": yaml_content},
            timeout=30
        )

        if response.status_code == 200:
            result = response.json()
            print("✓ SUCCESS!")
            print()
            print(f"Architecture: {result['architecture']['name']}")
            print(f"Version: {result['architecture']['version']}")
            print(f"Status: {result['architecture']['status']}")
            print(f"Created: {result.get('created', False)}")
            print()
            print("View it at:")
            print(f"  Frontend: http://localhost:5173/architectures")
            print(f"  API: {API_URL}/api/architectures/{result['architecture']['_id']}")
        else:
            print(f"✗ FAILED: {response.status_code}")
            print(response.text)

    except requests.exceptions.ConnectionError:
        print("✗ Cannot connect to backend!")
        print(f"  Make sure backend is running at {API_URL}")
    except Exception as e:
        print(f"✗ Error: {e}")

if __name__ == "__main__":
    main()
