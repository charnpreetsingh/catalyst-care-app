# Catalyst Care Scaling Strategy

## Current Architecture Analysis

### Strengths
- Clean separation between frontend (React.js) and backend (FastAPI)
- PostgreSQL for reliable data storage
- Docker-based development environment
- JWT-based authentication
- Role-based access control

### Bottlenecks
- Single database instance
- No caching layer
- Synchronous request processing
- No horizontal scaling capability
- All services in a monolithic API

## Scaling Roadmap

### Phase 1: Performance Optimization (1-2 months)
**Goal**: Improve performance without architectural changes

```mermaid
graph TB
    subgraph "Quick Wins"
        Frontend[React App] --> CDN[CDN<br/>CloudFlare/Fastly]
        Frontend --> API[FastAPI]
        
        API --> Redis[(Redis Cache)]
        API --> PgBouncer[PgBouncer<br/>Connection Pooling]
        PgBouncer --> Postgres[(PostgreSQL)]
    end
```

**Implementation Steps**:
1. Add Redis for caching:
   ```python
   # Cache configuration
   CACHE_CONFIG = {
       "user_profile": 300,  # 5 minutes
       "hospital_list": 3600,  # 1 hour
       "campaign_questions": 1800,  # 30 minutes
       "visit_summary": 600,  # 10 minutes
   }
   ```

2. Implement database query optimization:
   - Add missing indexes
   - Optimize N+1 queries
   - Use database views for complex reports

3. Frontend optimizations:
   - Implement React Query for data caching
   - Code splitting with React.lazy()
   - Optimize bundle size with webpack
   - Static asset caching with service workers

### Phase 2: Horizontal Scaling (2-3 months)
**Goal**: Enable multiple instances and load balancing

```mermaid
graph TB
    subgraph "Frontend Layer"
        CDN[CDN] --> Nginx1[Nginx 1<br/>React Static Files]
        CDN --> Nginx2[Nginx 2<br/>React Static Files]
    end
    
    subgraph "API Layer"
        LB[Load Balancer] --> API1[FastAPI Instance 1]
        LB --> API2[FastAPI Instance 2]
        LB --> APIN[FastAPI Instance N]
    end
    
    API1 --> Redis[(Redis Cluster)]
    API2 --> Redis
    APIN --> Redis
    
    API1 --> PGPool[PgPool-II]
    API2 --> PGPool
    APIN --> PGPool
    
    PGPool --> Master[(PostgreSQL Master)]
    PGPool --> Replica1[(PostgreSQL Replica 1)]
    PGPool --> Replica2[(PostgreSQL Replica 2)]
```

**Implementation Steps**:
1. Static Frontend Deployment:
   ```dockerfile
   # React production build
   FROM node:18 AS build
   WORKDIR /app
   COPY package*.json ./
   RUN npm ci
   COPY . .
   RUN npm run build

   # Nginx to serve static files
   FROM nginx:alpine
   COPY --from=build /app/build /usr/share/nginx/html
   COPY nginx.conf /etc/nginx/conf.d/default.conf
   ```

2. Containerize API with Kubernetes:
   ```yaml
   apiVersion: apps/v1
   kind: Deployment
   metadata:
     name: catalyst-api
   spec:
     replicas: 3
     selector:
       matchLabels:
         app: catalyst-api
   ```

3. Set up database replication:
   - Master for writes
   - Read replicas for queries
   - Automatic failover

4. Configure React app for API endpoints:
   ```javascript
   // config.js
   const API_BASE_URL = process.env.REACT_APP_API_URL || 'https://api.catalystcare.com';
   
   // Use environment-specific API endpoints
   const config = {
     development: 'http://localhost:8000',
     staging: 'https://staging-api.catalystcare.com',
     production: 'https://api.catalystcare.com'
   };
   ```

### Phase 3: Microservices Migration (3-6 months)
**Goal**: Break monolith into manageable services

```mermaid
graph TB
    Gateway[API Gateway] --> AuthMS[Auth Service]
    Gateway --> UserMS[User Service]
    Gateway --> HospitalMS[Hospital Service]
    Gateway --> SurveyMS[Survey Service]
    Gateway --> VisitMS[Visit Service]
    Gateway --> FeedbackMS[Feedback Service]
    
    subgraph "Shared Infrastructure"
        MQ[Message Queue<br/>RabbitMQ/Kafka]
        Cache[(Redis)]
        
    end
    
    AuthMS --> Cache
    UserMS --> Cache
    SurveyMS --> Cache
    
    VisitMS --> MQ
    FeedbackMS --> MQ
    MQ --> AnalyticsMS[Analytics Service]
    MQ --> NotificationMS[Notification Service]
```

**Service Breakdown**:

1. **Auth Service**
   - JWT generation/validation
   - Password management
   - Session management

2. **User Service**
   - User CRUD operations
   - Profile management
   - Hospital associations

3. **Hospital Service**
   - Hospital management
   - Staff assignments
   - Hospital settings

4. **Survey Service**
   - Campaign management
   - Question bank
   - Survey templates

5. **Visit Service**
   - Visit tracking
   - Outcome recording
   - Visit history

6. **Feedback Service**
   - Response collection
   - Feedback analytics
   - Response validation

7. **Analytics Service** (New)
   - Report generation
   - Data aggregation
   - Export functionality

8. **Notification Service** (New)
   - Email notifications
   - SMS alerts
   - Push notifications

### Phase 4: Advanced Scaling (6-12 months)
**Goal**: Global scale and advanced features

```mermaid
graph TB
    subgraph "Region 1 - US East"
        LB1[Load Balancer]
        Services1[Microservices]
        DB1[(Database Cluster)]
    end
    
    subgraph "Region 2 - US West"
        LB2[Load Balancer]
        Services2[Microservices]
        DB2[(Database Cluster)]
    end
    
    subgraph "Region 3 - Europe"
        LB3[Load Balancer]
        Services3[Microservices]
        DB3[(Database Cluster)]
    end
    
    subgraph "Global Services"
        GlobalCDN[Global CDN]
        GlobalCache[(Global Redis)]
        GlobalMQ[Global Message Bus]
    end
    
    LB1 -.-> GlobalCache
    LB2 -.-> GlobalCache
    LB3 -.-> GlobalCache
    
    DB1 -.-> GlobalMQ
    DB2 -.-> GlobalMQ
    DB3 -.-> GlobalMQ
```

## Technology Choices

### Message Queue
**Option 1: RabbitMQ** (Recommended for start)
- Easier to set up
- Good for most use cases
- Built-in management UI

**Option 2: Apache Kafka** (For high scale)
- Better for event streaming
- Higher throughput
- More complex setup

### Caching Strategy
```python
# Redis caching decorator example
from functools import wraps
import redis
import json

redis_client = redis.Redis(host='localhost', port=6379, decode_responses=True)

def cache_result(expiration=3600):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            cache_key = f"{func.__name__}:{str(args)}:{str(kwargs)}"
            
            # Try to get from cache
            cached = redis_client.get(cache_key)
            if cached:
                return json.loads(cached)
            
            # Get fresh data
            result = await func(*args, **kwargs)
            
            # Store in cache
            redis_client.setex(
                cache_key, 
                expiration, 
                json.dumps(result, default=str)
            )
            
            return result
        return wrapper
    return decorator

# Usage
@cache_result(expiration=300)
async def get_hospital_campaigns(hospital_id: str):
    # Expensive database query
    return await db.fetch_campaigns(hospital_id)
```

### Database Sharding Strategy
```sql
-- Shard by hospital_id
CREATE TABLE users_shard_1 PARTITION OF users
    FOR VALUES WITH (modulus 4, remainder 0);
    
CREATE TABLE users_shard_2 PARTITION OF users
    FOR VALUES WITH (modulus 4, remainder 1);
    
-- Shard by date for visits
CREATE TABLE visits_2024_q1 PARTITION OF visits
    FOR VALUES FROM ('2024-01-01') TO ('2024-04-01');
```

## Monitoring & Observability

### Key Metrics to Track
1. **Application Metrics**
   - Request rate (req/sec)
   - Response time (p50, p95, p99)
   - Error rate
   - Active users

2. **Business Metrics**
   - Feedback submission rate
   - Campaign completion rate
   - User engagement
   - Hospital adoption

3. **Infrastructure Metrics**
   - CPU/Memory usage
   - Database connections
   - Cache hit rate
   - Queue depth

### Monitoring Stack
```yaml
# Prometheus configuration
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'catalyst-api'
    static_configs:
      - targets: ['api:8000']
    metrics_path: '/metrics'
  
  - job_name: 'postgres'
    static_configs:
      - targets: ['postgres-exporter:9187']
  
  - job_name: 'redis'
    static_configs:
      - targets: ['redis-exporter:9121']
```

## Cost Optimization

### Estimated Costs by Phase

**Phase 1 (Basic Caching)**
- Redis: $50-100/month
- CDN: $20-50/month
- Total: ~$150/month

**Phase 2 (Horizontal Scaling)**
- Multiple API instances: $200-400/month
- Database replicas: $150-300/month
- Load balancer: $20/month
- Total: ~$600/month

**Phase 3 (Microservices)**
- Kubernetes cluster: $300-500/month
- Multiple databases: $400-800/month
- Message queue: $100-200/month
- Total: ~$1,500/month

**Phase 4 (Multi-region)**
- Per region: $1,500-2,000/month
- Global services: $500-1,000/month
- Total: ~$5,000-7,000/month

## Risk Mitigation

### Technical Risks
1. **Data Consistency**: Use distributed transactions or saga pattern
2. **Service Discovery**: Implement service mesh (Istio/Linkerd)
3. **Cascading Failures**: Circuit breakers and timeouts
4. **Data Loss**: Regular backups and disaster recovery

### Migration Risks
1. **Zero Downtime**: Blue-green deployments
2. **Rollback Strategy**: Feature flags and gradual rollout
3. **Data Migration**: Dual writes during transition
4. **API Compatibility**: Version management and deprecation policy