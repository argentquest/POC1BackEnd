# Architecture Schema Analysis

## Overview

The ArchSync architecture definition format is a **custom schema** designed specifically for this project. While not based on any single existing standard, it draws inspiration from several industry-standard formats.

## Schema Identification

### Is it Based on JSON Schema?

**Answer:** The schema is **documented using JSON Schema Draft 2020-12**, but the architecture definition format itself is a custom design.

- **Schema Definition**: Uses JSON Schema to formally define validation rules
- **Architecture Format**: Custom YAML/JSON structure for software architecture documentation
- **Purpose**: Describe software systems with components, communication, deployment, and security

## Common Structure Across All Samples

```yaml
architecture:              # Main architecture definition
  name: string            # Required: Architecture name
  version: semver         # Required: Version (e.g., "1.0.0")
  type: enum              # Required: Architecture pattern
  description: string     # Optional: Detailed description

  components: []          # Required: List of components
    - id: string          # Unique component identifier
      name: string        # Human-readable name
      type: enum          # Component type (api, database, cache, etc.)
      technology: string  # Tech stack (FastAPI, PostgreSQL, etc.)
      version: string     # Technology version
      port: integer       # Network port
      dependencies: []    # List of component IDs
      configuration: {}   # Flexible config object
      resources: {}       # CPU, memory, storage

  communication: []       # Required: Communication patterns
    - from: string        # Source component ID
      to: string          # Destination component ID
      protocol: enum      # HTTP, gRPC, TCP, etc.
      port: integer       # Port number
      async: boolean      # Sync or async
      description: string # Human-readable description

  deployment: {}          # Required: Deployment configuration
    strategy: enum        # rolling-update, blue-green, etc.
    replicas: integer     # Number of instances
    platform: string      # Kubernetes, AWS Lambda, etc.
    resources: {}         # Overall resource allocation
    health_checks: {}     # Liveness and readiness probes

  security: {}            # Required: Security configuration
    authentication: enum  # jwt, oauth2, api-key, etc.
    authorization: enum   # rbac, abac, acl
    encryption: {}        # in_transit and at_rest booleans
    secrets_management: string  # Vault, AWS Secrets Manager, etc.

metadata:                 # Required: Metadata
  owner: string          # Required: Team or individual
  created: datetime      # Required: ISO 8601 timestamp
  updated: datetime      # Required: Last update timestamp
  tags: []               # Required: Searchable tags
  compliance: []         # Optional: GDPR, PCI-DSS, SOC2, etc.
  documentation_url: uri # Optional: Link to docs
```

## Influences and Inspirations

The schema draws concepts from:

### 1. **Kubernetes Manifests**
- Component resources (cpu, memory)
- Deployment strategies (rolling-update, blue-green)
- Health checks (liveness, readiness)
- Replica configuration

**Example:**
```yaml
resources:
  cpu: "1000m"
  memory: "1Gi"
```

### 2. **Docker Compose**
- Service dependencies
- Port mappings
- Component versioning

**Example:**
```yaml
dependencies: [order-db, redis-cache]
port: 8080
```

### 3. **OpenAPI/Swagger**
- Structured documentation approach
- Version management
- Metadata organization

### 4. **AWS CloudFormation / Terraform**
- Component-based architecture
- Dependency graphs
- Configuration parameters

### 5. **C4 Model (Context, Containers, Components, Code)**
- Component identification
- Communication patterns
- System boundaries

## Key Differences from Standards

| Aspect | This Schema | Kubernetes | Docker Compose | OpenAPI |
|--------|-------------|------------|----------------|---------|
| **Purpose** | Architecture documentation | Deployment config | Container orchestration | API specification |
| **Scope** | System-wide | Single cluster | Single host/swarm | Single API |
| **Focus** | Communication & patterns | Resource management | Service linking | Endpoints & models |
| **Level** | High-level architecture | Infrastructure | Container level | API level |

## Schema Components

### Required Fields

✅ **Architecture Block:**
- `name` - Architecture name
- `version` - Semantic version
- `type` - Pattern (microservice, monolith, serverless, event-driven, layered)
- `components` - Array of components (min 1)
- `communication` - Array of communication patterns (min 1)
- `deployment` - Deployment configuration
- `security` - Security configuration

✅ **Metadata Block:**
- `owner` - Responsible party
- `created` - Creation timestamp
- `updated` - Last update timestamp
- `tags` - Categorization tags

### Optional Fields

- `architecture.description`
- `metadata.compliance`
- `metadata.documentation_url`
- Component-specific: `port`, `version`, `dependencies`, `configuration`

## Supported Architecture Types

1. **microservice** - Distributed microservices architecture
2. **monolith** - Single unified application
3. **serverless** - Function-as-a-Service architecture
4. **event-driven** - Event-sourcing and message-driven
5. **layered** - Traditional n-tier architecture
6. **hexagonal** - Ports and adapters pattern
7. **clean** - Clean architecture pattern
8. **modular** - Modular monolith

## Supported Component Types

### APIs & Services
- `rest-api` - RESTful HTTP API
- `graphql-api` - GraphQL endpoint
- `grpc-api` - gRPC service

### Data Storage
- `database` - SQL/NoSQL database
- `cache` - In-memory cache
- `storage` - File/object storage

### Integration
- `queue` - Message queue
- `gateway` - API gateway
- `load-balancer` - Load balancer
- `service-mesh` - Service mesh component
- `cdn` - Content Delivery Network

### Infrastructure
- `auth-provider` - Authentication service
- `monitoring` - Monitoring system
- `logging` - Logging aggregation

## Supported Protocols

- `HTTP` / `HTTPS` - Web traffic
- `gRPC` - Remote procedure calls
- `TCP` / `UDP` - Transport layer
- `WebSocket` - Bidirectional communication
- `AMQP` - Advanced Message Queuing Protocol
- `MQTT` - IoT messaging protocol
- `Kafka` - Event streaming

## Compliance Standards

The schema recognizes these compliance frameworks:

- **PCI-DSS** - Payment Card Industry Data Security Standard
- **HIPAA** - Health Insurance Portability and Accountability Act
- **SOC2** - Service Organization Control 2
- **ISO27001** - Information Security Management
- **GDPR** - General Data Protection Regulation
- **CCPA** - California Consumer Privacy Act
- **PSD2** - Payment Services Directive 2
- **FedRAMP** - Federal Risk and Authorization Management Program

## Validation

### JSON Schema Validation

The schema is defined in [architecture-schema.json](architecture-schema.json) using JSON Schema Draft 2020-12.

### Python Validation Example

```python
import yaml
import jsonschema
import json

# Load schema
with open('schema/architecture-schema.json') as f:
    schema = json.load(f)

# Load and validate architecture
with open('samples/ecommerce-order-service.yaml') as f:
    architecture = yaml.safe_load(f)

try:
    jsonschema.validate(architecture, schema)
    print("✅ Valid architecture definition")
except jsonschema.ValidationError as e:
    print(f"❌ Validation error: {e.message}")
```

### JavaScript Validation Example

```javascript
const Ajv = require('ajv');
const yaml = require('js-yaml');
const fs = require('fs');

const ajv = new Ajv();
const schema = JSON.parse(fs.readFileSync('schema/architecture-schema.json'));
const architecture = yaml.load(fs.readFileSync('samples/ecommerce-order-service.yaml'));

const validate = ajv.compile(schema);
const valid = validate(architecture);

if (valid) {
  console.log('✅ Valid architecture definition');
} else {
  console.log('❌ Validation errors:', validate.errors);
}
```

## Future Extensions

Potential schema enhancements:

1. **Cost Modeling** - Add cost estimation fields
2. **Performance Metrics** - Define SLA and performance requirements
3. **Disaster Recovery** - RPO/RTO specifications
4. **Data Flow** - Explicit data flow diagrams
5. **Testing Strategy** - Testing requirements and strategies
6. **Observability** - Metrics, traces, and logging configuration
7. **Dependencies** - External system dependencies
8. **Versioning** - Schema evolution and migration paths

## Comparison with Industry Standards

### ArchiMate

**Similarities:**
- Component-based modeling
- Relationship definitions
- Layered approach

**Differences:**
- ArchiMate is enterprise-wide, this is system-specific
- ArchiMate uses complex metamodel, this is simpler
- ArchiMate is business-oriented, this is technical

### UML

**Similarities:**
- Component diagrams concept
- Deployment diagrams inspiration
- Communication patterns

**Differences:**
- UML is graphical, this is text-based
- UML is implementation-focused, this is architecture-focused
- UML has many diagram types, this is unified

### ADR (Architecture Decision Records)

**Similarities:**
- Documentation-driven approach
- Version control friendly
- Metadata tracking

**Differences:**
- ADRs document decisions, this documents structure
- ADRs are append-only, this is updateable
- ADRs explain "why", this explains "what"

## Conclusion

The ArchSync architecture schema is a **custom, purpose-built format** that:

✅ Combines best practices from multiple industry standards
✅ Focuses specifically on software architecture documentation
✅ Provides machine-readable, validatable definitions
✅ Supports multiple architectural patterns
✅ Includes security and compliance considerations
✅ Is versionable and git-friendly

While not based on a single existing standard, it's designed to be:
- **Familiar** to engineers who work with modern infrastructure tools
- **Comprehensive** enough to document complex systems
- **Simple** enough to adopt without extensive training
- **Flexible** to accommodate various architectural patterns

## References

- JSON Schema: https://json-schema.org/
- Kubernetes API: https://kubernetes.io/docs/reference/
- Docker Compose: https://docs.docker.com/compose/
- OpenAPI Specification: https://swagger.io/specification/
- C4 Model: https://c4model.com/
- ArchiMate: https://www.opengroup.org/archimate-forum
