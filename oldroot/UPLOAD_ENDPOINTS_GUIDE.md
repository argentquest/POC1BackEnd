# Upload Endpoints Guide

## Overview

The ArchSync Manager provides two endpoints for uploading architecture YAML files to MongoDB. Both endpoints **automatically extract the architecture name** from the YAML and **generate unique IDs** based on content.

## Endpoints

### 1. Upload JSON-Wrapped YAML

**Endpoint:** `POST /api/architectures/uploadjson`

**Content-Type:** `application/json`

**Body Format:**
```json
{
  "yaml_content": "<your YAML content as string>"
}
```

**Example:**
```bash
curl -X POST http://localhost:8003/api/architectures/uploadjson \
  -H "Content-Type: application/json" \
  -d '{"yaml_content": "architecture:\n  name: \"My Architecture\"\n  ..."}'
```

**Use Case:** Programmatic uploads from applications, scripts, or web forms.

---

### 2. Upload Raw YAML

**Endpoint:** `POST /api/architectures/uploadyaml`

**Content-Type:** `text/plain`

**Body Format:** Raw YAML text

**Example:**
```bash
curl -X POST http://localhost:8003/api/architectures/uploadyaml \
  -H "Content-Type: text/plain" \
  --data-binary @samples/banking-platform.yaml
```

**Use Case:** Direct file uploads, shell scripts, testing, CLI tools.

---

## Key Features

### ✅ Automatic Name Extraction

The architecture name is **extracted from the YAML** automatically:

```yaml
architecture:
  name: "Digital Banking Platform"  # ← Auto-extracted
  version: "4.2.1"
  type: layered
```

**No manual `name` parameter needed!**

### ✅ Unique ID Generation

IDs are generated using the format: `{slug}-{hash}`

**Examples:**
- `digital-banking-platform-5ddf4100`
- `e-commerce-order-service-e5e8c29d`
- `enterprise-content-management-system-16aad741`

**Components:**
- **Slug:** Human-readable part from architecture name
- **Hash:** First 8 characters of SHA-256 hash of content

### ✅ Content-Based Uniqueness

- **Same content** = **Same ID** (idempotent)
- **Different content** = **Different ID** (new version)

### ✅ Version Tracking

**First Upload:**
```json
{
  "message": "Architecture created successfully",
  "architecture": {
    "_id": "digital-banking-platform-5ddf4100",
    "name": "Digital Banking Platform",
    "version": 1,
    "status": "validated"
  },
  "created": true
}
```

**Duplicate Upload (same content):**
```json
{
  "message": "Architecture already exists with same content",
  "architecture": { ... },
  "created": false
}
```

**Modified Content (same name, different content):**
```json
{
  "message": "Architecture created successfully",
  "architecture": {
    "_id": "digital-banking-platform-abc78901",  // ← New hash!
    "version": 2,                                // ← Incremented
    "status": "validated"
  },
  "created": true
}
```

---

## Upload Scripts

### Python Script (JSON Endpoint)

**File:** `upload_samples.py`

```python
import requests

response = requests.post(
    "http://localhost:8003/api/architectures/uploadjson",
    json={"yaml_content": yaml_content},
    timeout=30
)
```

**Usage:**
```bash
python upload_samples.py
```

### Bash Script (YAML Endpoint)

**File:** `test_raw_upload.sh`

```bash
curl -X POST http://localhost:8003/api/architectures/uploadyaml \
  -H "Content-Type: text/plain" \
  --data-binary @samples/banking-platform.yaml
```

**Usage:**
```bash
./test_raw_upload.sh
```

### Windows Batch Script (YAML Endpoint)

**File:** `test_raw_upload.bat`

```batch
curl -X POST http://localhost:8003/api/architectures/uploadyaml ^
  -H "Content-Type: text/plain" ^
  --data-binary @samples/banking-platform.yaml
```

**Usage:**
```cmd
test_raw_upload.bat
```

---

## Current Architectures in Database

| ID | Name | Version |
|----|------|---------|
| `digital-banking-platform-5ddf4100` | Digital Banking Platform | 1 |
| `e-commerce-order-service-e5e8c29d` | E-Commerce Order Service | 1 |
| `enterprise-content-management-system-16aad741` | Enterprise Content Management System | 1 |

---

## Error Handling

### Missing Architecture Name

If the YAML doesn't contain `architecture.name`:

```json
{
  "detail": "Architecture name not found in YAML. The YAML must have 'architecture.name' field."
}
```

### Invalid YAML

If the YAML is malformed:

```json
{
  "detail": "Invalid YAML format: ..."
}
```

### Validation Errors

If the YAML doesn't match the JSON schema:

```json
{
  "detail": "Architecture validation failed",
  "errors": [...]
}
```

---

## API Documentation

View the interactive API docs:

- **Swagger UI:** http://localhost:8003/docs
- **ReDoc:** http://localhost:8003/redoc

---

## Frontend Integration

View uploaded architectures in the web UI:

- **Dashboard:** http://localhost:5173/
- **Architectures List:** http://localhost:5173/architectures
- **Edit Architecture:** http://localhost:5173/architectures/{id}/edit

---

## Related Documentation

- [ARCHITECTURE_ID_SPEC.md](ARCHITECTURE_ID_SPEC.md) - Detailed ID generation specification
- [DEBUG_GUIDE.md](DEBUG_GUIDE.md) - Debug and development guide
- [architecture.md](architecture.md) - Full system architecture

---

**No manual IDs or names needed - the system handles everything automatically!** 🚀
