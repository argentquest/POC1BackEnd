# Architecture Schema Documentation

This directory contains the formal JSON Schema definition and validation tools for the ArchSync architecture definition format.

## Files

- **[architecture-schema.json](architecture-schema.json)** - JSON Schema (Draft 2020-12) defining the architecture format
- **[SCHEMA_ANALYSIS.md](SCHEMA_ANALYSIS.md)** - Comprehensive analysis of the schema design and influences
- **[validate_architecture.py](validate_architecture.py)** - Python validation script
- **README.md** - This file

## Quick Start

### Validate a Single File

```bash
python schema/validate_architecture.py samples/ecommerce-order-service.yaml
```

### Validate All Sample Files

```bash
python schema/validate_architecture.py --all
```

### Verbose Output

```bash
python schema/validate_architecture.py --all --verbose
```

## Schema Overview

The ArchSync architecture schema is a **custom JSON Schema** designed for documenting software architectures. It defines:

### Core Structure

```yaml
architecture:
  name: string              # Required
  version: semver           # Required
  type: enum                # Required (microservice, monolith, etc.)
  description: string       # Optional
  components: []            # Required (min 1)
  communication: []         # Required (min 1)
  deployment: {}            # Required
  security: {}              # Required

metadata:
  owner: string            # Required
  created: datetime        # Required
  updated: datetime        # Required
  tags: []                 # Required
  compliance: []           # Optional
  documentation_url: uri   # Optional
```

### Key Features

✅ **Type-safe** - Strict validation with JSON Schema
✅ **Comprehensive** - Covers components, communication, deployment, and security
✅ **Flexible** - Supports multiple architectural patterns
✅ **Extensible** - Custom configuration objects for components
✅ **Compliance-aware** - Built-in support for regulatory standards

## Supported Architecture Types

| Type | Description | Example |
|------|-------------|---------|
| `microservice` | Distributed microservices | E-commerce order service |
| `monolith` | Single unified application | CMS platform |
| `serverless` | Function-as-a-Service | Image processor |
| `event-driven` | Message-driven architecture | Messaging system |
| `layered` | N-tier architecture | Banking platform |
| `hexagonal` | Ports and adapters | Domain-driven design |
| `clean` | Clean architecture pattern | Uncle Bob's approach |
| `modular` | Modular monolith | Modular structure |

## Supported Component Types

### APIs & Services
- `rest-api`, `graphql-api`, `grpc-api`

### Data Storage
- `database`, `cache`, `storage`

### Integration
- `queue`, `gateway`, `load-balancer`, `service-mesh`, `cdn`

### Infrastructure
- `auth-provider`, `monitoring`, `logging`

## Validation

### Prerequisites

```bash
pip install jsonschema pyyaml
```

### Python Example

```python
import json
import yaml
from jsonschema import validate

# Load schema
with open('schema/architecture-schema.json') as f:
    schema = json.load(f)

# Load architecture
with open('samples/ecommerce-order-service.yaml') as f:
    architecture = yaml.safe_load(f)

# Validate
validate(architecture, schema)
print("✅ Valid!")
```

### Node.js Example

```javascript
const Ajv = require('ajv');
const yaml = require('js-yaml');
const fs = require('fs');

const ajv = new Ajv();
const schema = JSON.parse(fs.readFileSync('schema/architecture-schema.json'));
const architecture = yaml.load(fs.readFileSync('samples/ecommerce-order-service.yaml'));

const validate = ajv.compile(schema);
if (validate(architecture)) {
  console.log('✅ Valid!');
} else {
  console.log('❌ Errors:', validate.errors);
}
```

## Validation Script Usage

### Basic Validation

```bash
# Validate specific file
python schema/validate_architecture.py samples/ecommerce-order-service.yaml

# Output:
# ============================================================
# Architecture Definition Validator
# ============================================================
# Schema: schema/architecture-schema.json
# ✅ Schema loaded successfully
#
# Validating: ecommerce-order-service.yaml
# ------------------------------------------------------------
# ✅ Valid architecture definition
```

### Batch Validation

```bash
# Validate all samples
python schema/validate_architecture.py --all

# Output:
# Found 5 architecture files
#
# Validating: banking-platform.yaml
# ------------------------------------------------------------
# ✅ Valid architecture definition
#
# [... more files ...]
#
# ============================================================
# Validation Summary
# ============================================================
# ✅ Passed: 5
# ❌ Failed: 0
# Total: 5
```

### Verbose Mode

```bash
# Show detailed architecture summary
python schema/validate_architecture.py samples/ecommerce-order-service.yaml --verbose

# Additional output:
# Architecture Summary:
#   Name: E-Commerce Order Service
#   Version: 2.1.0
#   Type: microservice
#   Components: 5
#   Communications: 4
#   Owner: platform-team
#   Compliance: PCI-DSS, SOC2, GDPR
#   Tags: production, critical, pci-compliant, high-traffic
```

## Common Validation Errors

### Missing Required Field

```
❌ Validation failed

Errors:
  Validation Error: 'name' is a required property
  Path: architecture
```

**Fix:** Add the missing required field.

### Invalid Enum Value

```
❌ Validation failed

Errors:
  Validation Error: 'custom-type' is not one of ['microservice', 'monolith', 'serverless', 'event-driven', 'layered']
  Path: architecture -> type
```

**Fix:** Use one of the valid enum values.

### Pattern Mismatch

```
❌ Validation failed

Errors:
  Validation Error: '1.0' does not match '^\\d+\\.\\d+\\.\\d+$'
  Path: architecture -> version
```

**Fix:** Use semantic versioning (e.g., "1.0.0").

## Schema Evolution

### Version History

- **v1.0** (2026-01-13) - Initial schema definition
  - Core architecture and metadata blocks
  - Support for 8 architecture types
  - 14 component types
  - 9 communication protocols
  - 8 compliance standards

### Backward Compatibility

Schema updates follow semantic versioning:
- **Major** - Breaking changes (require migration)
- **Minor** - New optional fields (backward compatible)
- **Patch** - Bug fixes and clarifications

## Integration with ArchSync

The schema is used by ArchSync Manager for:

1. **Validation** - Ensure YAML files are well-formed
2. **Documentation** - Auto-generate API documentation
3. **Type Safety** - Pydantic models generated from schema
4. **IDE Support** - JSON Schema enables autocomplete and validation

### Backend Integration

```python
# backend/app/models.py uses the schema implicitly
from pydantic import BaseModel

class ArchitectureFile(BaseModel):
    id: str
    name: str
    content: Dict[str, Any]  # Validated against schema
    sha: str
    version: int
    status: str
    last_updated: datetime
```

### Frontend Integration

```typescript
// frontend/src/types.ts mirrors the schema
export interface ArchitectureFile {
  _id: string;
  name: string;
  content: any;  // Architecture schema structure
  sha: string;
  version: number;
  status: 'draft' | 'validated';
  last_updated: string;
}
```

## IDE Support

### VS Code

Add to `.vscode/settings.json`:

```json
{
  "yaml.schemas": {
    "./schema/architecture-schema.json": "/samples/*.yaml"
  }
}
```

This enables:
- ✅ Auto-completion
- ✅ Real-time validation
- ✅ Inline documentation
- ✅ Error highlighting

### IntelliJ IDEA / WebStorm

1. Go to **Settings** → **Languages & Frameworks** → **Schemas and DTDs** → **JSON Schema Mappings**
2. Add new mapping:
   - **Schema file**: `schema/architecture-schema.json`
   - **File path pattern**: `samples/*.yaml`

## Best Practices

### ✅ Do's

- Use semantic versioning for `architecture.version`
- Keep component IDs lowercase with hyphens (kebab-case)
- Document all communication patterns
- Specify resource requirements
- Include compliance requirements
- Use descriptive names and descriptions
- Keep configuration objects simple and flat

### ❌ Don'ts

- Don't use spaces in component IDs
- Don't omit required fields
- Don't use invalid enum values
- Don't hardcode credentials in configuration
- Don't exceed string length limits
- Don't create circular dependencies

## Example Valid Architecture

```yaml
architecture:
  name: "Example Service"
  version: "1.0.0"
  type: microservice
  description: "A simple example"

  components:
    - id: api-service
      name: "API Service"
      type: rest-api
      technology: FastAPI
      version: "0.100.0"
      port: 8080
      resources:
        cpu: "1000m"
        memory: "1Gi"

    - id: database
      name: "PostgreSQL Database"
      type: database
      technology: PostgreSQL
      version: "15.2"
      port: 5432
      resources:
        cpu: "2000m"
        memory: "4Gi"
        storage: "100Gi"

  communication:
    - from: api-service
      to: database
      protocol: TCP
      port: 5432
      async: false

  deployment:
    strategy: rolling-update
    replicas: 3
    platform: Kubernetes
    resources:
      cpu: "3000m"
      memory: "5Gi"
    health_checks:
      liveness: "/health/live"
      readiness: "/health/ready"

  security:
    authentication: jwt
    authorization: rbac
    encryption:
      in_transit: true
      at_rest: true
    secrets_management: "HashiCorp Vault"

metadata:
  owner: "platform-team"
  created: "2026-01-13T10:00:00Z"
  updated: "2026-01-13T10:00:00Z"
  tags: ["example", "microservice"]
  compliance: ["SOC2"]
```

## Contributing

To propose schema changes:

1. Update [architecture-schema.json](architecture-schema.json)
2. Update [SCHEMA_ANALYSIS.md](SCHEMA_ANALYSIS.md)
3. Add test cases in [../samples](../samples)
4. Run validation: `python validate_architecture.py --all`
5. Update version in schema `$id`

## Resources

- **JSON Schema Specification**: https://json-schema.org/
- **YAML Specification**: https://yaml.org/spec/
- **Main Documentation**: [../README.md](../README.md)
- **Architecture Details**: [../architecture.md](../architecture.md)
- **Sample Architectures**: [../samples/](../samples/)

## Questions?

For questions about the schema:
- Check [SCHEMA_ANALYSIS.md](SCHEMA_ANALYSIS.md) for detailed analysis
- Review sample files in [../samples/](../samples/)
- Contact the platform team
