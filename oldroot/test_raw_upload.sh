#!/bin/bash
# Test the raw YAML upload endpoint

echo "Testing Raw YAML Upload Endpoint"
echo "=================================="
echo ""

# Upload banking platform
echo "Uploading banking-platform.yaml..."
curl -X POST http://localhost:8003/api/architectures/uploadyaml \
  -H "Content-Type: text/plain" \
  --data-binary @samples/banking-platform.yaml

echo ""
echo ""
echo "Done! Check http://localhost:5173/architectures to see it."
