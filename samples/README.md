# Architecture Definition Samples

This folder contains sample architecture definition files in YAML format that demonstrate different architectural patterns and use cases.

## Sample Files

### 1. **ecommerce-order-service.yaml** - Microservice Architecture
A microservice-based order processing system for e-commerce platforms.

**Key Features:**
- Multiple specialized services (Order API, Payment, Notifications)
- Redis caching layer
- Asynchronous payment processing
- Message queue integration with RabbitMQ
- PCI-DSS compliant

**Technologies:** FastAPI, PostgreSQL, Redis, RabbitMQ, Node.js

---

### 2. **cms-monolithic-app.yaml** - Monolithic Architecture
An enterprise content management system with integrated components.

**Key Features:**
- Unified Django application
- Media storage with MinIO
- Full-text search with Elasticsearch
- Blue-green deployment strategy
- Large-scale media handling (2TB storage)

**Technologies:** Django, PostgreSQL, MinIO, Elasticsearch, Redis

---

### 3. **serverless-image-processor.yaml** - Serverless Architecture
Event-driven image processing pipeline using AWS Lambda.

**Key Features:**
- Auto-scaling serverless functions
- S3 for storage
- SQS for job queuing
- CloudFront CDN integration
- Cost-optimized with pay-per-use model

**Technologies:** AWS Lambda (Python/Node.js), S3, SQS, CloudFront, DynamoDB

---

### 4. **banking-platform.yaml** - Layered Architecture
Enterprise banking platform with strict separation of concerns.

**Key Features:**
- Four-tier architecture (Presentation, API Gateway, Business Logic, Data)
- Fraud detection with machine learning
- Multi-factor authentication
- Comprehensive audit logging
- Multiple compliance requirements (PCI-DSS, ISO27001, PSD2)

**Technologies:** Spring Boot, React, Kong Gateway, PostgreSQL, Python ML, MongoDB

---

### 5. **realtime-messaging-system.yaml** - Event-Driven Architecture
Scalable real-time messaging platform with WebSocket support.

**Key Features:**
- WebSocket gateway supporting 100,000+ concurrent connections
- Apache Kafka for event streaming
- User presence detection
- Media sharing capabilities
- Real-time analytics with Apache Flink

**Technologies:** Node.js, Go, Kafka, MongoDB, Redis, Firebase, ClickHouse

---

## Using These Samples

### Import to ArchSync Manager

1. **Manual Upload**: Copy these files to your GitHub repository's architecture folder
2. **Sync**: Trigger a sync from the ArchSync dashboard or wait for the scheduled sync
3. **View**: Navigate to the Architectures page to see the imported files

### Testing Locally

```bash
# Validate YAML syntax
python -c "import yaml; yaml.safe_load(open('ecommerce-order-service.yaml'))"

# Pretty print
python -c "import yaml, json; print(json.dumps(yaml.safe_load(open('ecommerce-order-service.yaml')), indent=2))"
```

### MongoDB Import (for testing)

```bash
# Convert YAML to JSON and import
mongoimport --db archsync_db --collection architectures --file <(python -c "import yaml, json, sys; print(json.dumps({'_id': 'ecommerce-order-service', 'name': 'ecommerce-order-service.yaml', 'content': yaml.safe_load(open('ecommerce-order-service.yaml')), 'sha': 'sample123', 'version': 1, 'status': 'validated', 'last_updated': '2026-01-13T10:00:00Z'}))")
```

## Schema Compliance

All sample files comply with the architecture schema defined in [../architecture.md](../architecture.md).

### Required Fields

✅ `architecture.name`
✅ `architecture.version`
✅ `architecture.type`
✅ `architecture.components`
✅ `architecture.communication`
✅ `architecture.deployment`
✅ `architecture.security`
✅ `metadata.owner`
✅ `metadata.created`
✅ `metadata.updated`
✅ `metadata.tags`

### Architecture Types Used

- `microservice` - ecommerce-order-service.yaml
- `monolith` - cms-monolithic-app.yaml
- `serverless` - serverless-image-processor.yaml
- `layered` - banking-platform.yaml
- `event-driven` - realtime-messaging-system.yaml

## Customizing Samples

Feel free to modify these samples for your needs:

1. Update component technologies
2. Adjust resource allocations
3. Modify communication protocols
4. Change deployment strategies
5. Add/remove compliance requirements

## Additional Resources

- **Main Documentation**: [../README.md](../README.md)
- **Architecture Details**: [../architecture.md](../architecture.md)
- **API Documentation**: http://localhost:8003/docs

## Architecture Patterns Overview

| Pattern | Best For | Complexity | Scalability | Example |
|---------|----------|------------|-------------|---------|
| Microservice | Large distributed systems | High | Excellent | E-commerce Order Service |
| Monolithic | Small to medium apps | Low | Limited | CMS Platform |
| Serverless | Event-driven workloads | Medium | Excellent | Image Processor |
| Layered | Enterprise applications | Medium | Good | Banking Platform |
| Event-Driven | Real-time systems | High | Excellent | Messaging System |

## Questions?

For questions about these samples or the ArchSync Manager:
- Check the [main README](../README.md)
- Review the [architecture documentation](../architecture.md)
- Contact the platform team
