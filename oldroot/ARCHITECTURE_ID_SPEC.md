# Architecture ID Specification

## Overview

MongoDB document IDs for architectures are **automatically generated** to be both human-readable and guaranteed unique.

## ID Format

```
{slug}-{short-hash}
```

**Examples:**
- `digital-banking-platform-a1b2c3d4`
- `e-commerce-order-service-5f8a9b1c`
- `cms-monolithic-app-3d4e7f2a`

## Components

### 1. Slug (Human-Readable Part)

Generated from the `architecture.name` field in the YAML:

1. Convert to lowercase
2. Replace all non-alphanumeric characters with hyphens
3. Remove leading/trailing hyphens
4. Collapse multiple consecutive hyphens

**Examples:**
- "Digital Banking Platform" → `digital-banking-platform`
- "E-Commerce Order Service" → `e-commerce-order-service`
- "CMS: Monolithic App!!!" → `cms-monolithic-app`

### 2. Short Hash (Uniqueness Guarantee)

- First 8 characters of the SHA-256 hash of the architecture content
- Ensures **content-based uniqueness**
- Same content = same hash = same ID (idempotent)
- Different content = different hash = different ID

## Properties

### ✅ **Guaranteed Unique**
- The hash portion ensures no ID collisions
- Each unique architecture content gets a unique ID

### ✅ **Content-Based**
- Same architecture content always generates the same ID
- Uploading identical content is idempotent (no duplicates)

### ✅ **Human-Readable**
- IDs start with a readable slug
- Easy to identify in database queries and logs

### ✅ **URL-Safe**
- Only contains lowercase letters, numbers, and hyphens
- Safe for use in REST APIs and URLs

## Name Extraction

The architecture name is **automatically extracted** from the YAML:

```yaml
architecture:
  name: "Digital Banking Platform"  # ← Extracted from here
  version: "4.2.1"
  type: layered
  description: "..."
```

**No manual name input required!**

## Version Tracking

When you upload an architecture:

### First Upload
- **New architecture** with `version: 1`
- ID: `{slug}-{hash1}`

### Modified Content
- **New document** created with `version: 2`
- ID: `{slug}-{hash2}` (different hash!)
- Both versions coexist in database

### Identical Content
- **No new document** created
- Returns existing document
- Message: "Architecture already exists with same content"

## Examples

### Example 1: First Upload

**YAML:**
```yaml
architecture:
  name: "Banking Platform"
  # ... rest of content ...
```

**Result:**
```json
{
  "_id": "banking-platform-abc12345",
  "name": "Banking Platform",
  "version": 1,
  "sha": "abc123456789...",
  "status": "validated"
}
```

### Example 2: Modified Content

**YAML:** (same name, different content)
```yaml
architecture:
  name: "Banking Platform"
  # ... modified content ...
```

**Result:**
```json
{
  "_id": "banking-platform-def67890",  // ← Different hash!
  "name": "Banking Platform",
  "version": 2,                        // ← Incremented
  "sha": "def678901234...",
  "status": "validated"
}
```

### Example 3: Duplicate Upload

Upload same content twice → Second upload returns existing document:

```json
{
  "message": "Architecture already exists with same content",
  "architecture": { ... },
  "created": false
}
```

## Benefits

| Benefit | Description |
|---------|-------------|
| **No manual IDs** | System generates IDs automatically |
| **No collisions** | Content hash guarantees uniqueness |
| **Idempotent** | Safe to upload same content multiple times |
| **Traceable** | Human-readable slug helps debugging |
| **Version-aware** | Different content = new version with new ID |
| **Content-driven** | ID reflects the actual content, not arbitrary |

## Database Queries

### Find by ID
```javascript
db.architectures.findOne({ _id: "banking-platform-abc12345" })
```

### Find by Name (all versions)
```javascript
db.architectures.find({ name: "Banking Platform" })
```

### Find Latest Version
```javascript
db.architectures.find({ name: "Banking Platform" }).sort({ version: -1 }).limit(1)
```

## API Usage

Both upload endpoints work the same way:

### JSON Endpoint
```bash
curl -X POST http://localhost:8003/api/architectures/uploadjson \
  -H "Content-Type: application/json" \
  -d '{"yaml_content": "architecture:\n  name: \"My Architecture\"\n  ..."}'
```

### YAML Endpoint
```bash
curl -X POST http://localhost:8003/api/architectures/uploadyaml \
  -H "Content-Type: text/plain" \
  --data-binary @samples/banking-platform.yaml
```

**Both automatically:**
1. Extract name from YAML
2. Generate unique ID
3. Track versions
4. Prevent duplicates

---

**No manual IDs needed - the system handles everything!** 🎉
