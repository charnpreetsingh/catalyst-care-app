# Catalyst Care Architecture Diagrams

## Current Architecture

```mermaid
graph TB
    subgraph "Client Layer"
        Browser[Web Browser]
        Mobile[Mobile App - Future]
    end
    
    subgraph "Frontend - React.js"
        ReactApp[React App<br/>- React Components<br/>- TanStack Router<br/>- Tailwind CSS]
        Auth[Auth Module<br/>- JWT Token Storage<br/>- Protected Routes]
    end
    
    subgraph "Backend - FastAPI"
        API[FastAPI Server<br/>- REST API<br/>- JWT Authentication<br/>- Role-based Access]
        
        subgraph "API Routes"
            AuthRoutes[Auth Routes<br/>- Login/Logout<br/>- Password Reset]
            UserRoutes[User Routes<br/>- User Management<br/>- Profile Updates]
            HospitalRoutes[Hospital Routes<br/>- Hospital CRUD]
            SurveyRoutes[Survey Routes<br/>- Campaigns<br/>- Questions]
            VisitRoutes[Visit Routes<br/>- Patient Visits<br/>- Outcomes]
            FeedbackRoutes[Feedback Routes<br/>- Submit Responses<br/>- View Feedback]
        end
        
        subgraph "Core Services"
            CRUD[CRUD Operations<br/>- SQLModel ORM]
            AuthService[Auth Service<br/>- Password Hashing<br/>- JWT Generation]
            EmailService[Email Service<br/>- Password Reset<br/>- Notifications]
        end
    end
    
    subgraph "Data Layer"
        Postgres[(PostgreSQL<br/>- User Data<br/>- Hospital Data<br/>- Survey Data<br/>- Visit Records<br/>- Feedback Responses)]
        Alembic[Alembic<br/>Database Migrations]
    end
    
    subgraph "Development Tools"
        Docker[Docker Compose<br/>- Backend<br/>- Frontend<br/>- Database<br/>- Proxy]
        Mailcatcher[Mailcatcher<br/>Development Email]
    end
    
    Browser --> ReactApp
    Mobile -.-> API
    ReactApp --> Auth
    Auth --> API
    
    API --> AuthRoutes
    API --> UserRoutes
    API --> HospitalRoutes
    API --> SurveyRoutes
    API --> VisitRoutes
    API --> FeedbackRoutes
    
    AuthRoutes --> AuthService
    UserRoutes --> CRUD
    HospitalRoutes --> CRUD
    SurveyRoutes --> CRUD
    VisitRoutes --> CRUD
    FeedbackRoutes --> CRUD
    
    AuthService --> CRUD
    EmailService --> Mailcatcher
    
    CRUD --> Postgres
    Alembic --> Postgres
    
    Docker -.-> ReactApp
    Docker -.-> API
    Docker -.-> Postgres
    Docker -.-> Mailcatcher
```

## Scaled Architecture with Redis and Microservices

```mermaid
graph TB
    subgraph "Client Layer"
        Browser[Web Browser]
        Mobile[Mobile App]
        API_Clients[API Clients]
    end
    
    subgraph "CDN & Load Balancer"
        CloudFlare[CloudFlare CDN<br/>- Static Assets<br/>- DDoS Protection]
        LB[Load Balancer<br/>- SSL Termination<br/>- Request Routing]
    end
    
    subgraph "API Gateway"
        Gateway[API Gateway<br/>- Rate Limiting<br/>- Request Routing<br/>- Authentication<br/>- API Versioning]
    end
    
    subgraph "Frontend Services"
        React1[React App Instance 1<br/>- Nginx Static Serving]
        React2[React App Instance 2<br/>- Nginx Static Serving]
        ReactN[React App Instance N<br/>- Nginx Static Serving]
    end
    
    subgraph "Microservices"
        subgraph "Auth Service"
            Auth1[Auth Service<br/>- JWT Management<br/>- User Sessions]
            Auth2[Auth Service<br/>Replica]
        end
        
        subgraph "User Service"
            User1[User Service<br/>- User CRUD<br/>- Profile Management]
            User2[User Service<br/>Replica]
        end
        
        subgraph "Hospital Service"
            Hospital1[Hospital Service<br/>- Hospital Management<br/>- Staff Assignment]
        end
        
        subgraph "Survey Service"
            Survey1[Survey Service<br/>- Campaign Management<br/>- Question Bank]
            Survey2[Survey Service<br/>Replica]
        end
        
        subgraph "Visit Service"
            Visit1[Visit Service<br/>- Visit Tracking<br/>- Outcome Recording]
            Visit2[Visit Service<br/>Replica]
        end
        
        subgraph "Feedback Service"
            Feedback1[Feedback Service<br/>- Response Collection<br/>- Analytics]
            Feedback2[Feedback Service<br/>Replica]
        end
        
        subgraph "Notification Service"
            Notif1[Notification Service<br/>- Email<br/>- SMS<br/>- Push Notifications]
        end
        
        subgraph "Analytics Service"
            Analytics1[Analytics Service<br/>- Report Generation<br/>- Data Aggregation]
        end
    end
    
    subgraph "Message Queue"
        RabbitMQ[RabbitMQ/Kafka<br/>- Event Streaming<br/>- Async Processing]
    end
    
    subgraph "Caching Layer"
        Redis1[(Redis Cluster<br/>- Session Cache<br/>- API Response Cache<br/>- Rate Limiting)]
        Redis2[(Redis Replica)]
    end
    
    subgraph "Data Layer"
        subgraph "Primary Databases"
            UserDB[(User DB<br/>PostgreSQL<br/>- Users<br/>- Auth Data)]
            HospitalDB[(Hospital DB<br/>PostgreSQL<br/>- Hospitals<br/>- Campaigns)]
            VisitDB[(Visit DB<br/>PostgreSQL<br/>- Visits<br/>- Feedback)]
        end
        
        subgraph "Read Replicas"
            UserDBR[(User DB<br/>Read Replica)]
            HospitalDBR[(Hospital DB<br/>Read Replica)]
            VisitDBR[(Visit DB<br/>Read Replica)]
        end
        
        subgraph "Analytics DB"
            DataWarehouse[(Data Warehouse<br/>- Historical Data<br/>- Reporting)]
        end
    end
    
    subgraph "Monitoring & Logging"
        Prometheus[Prometheus<br/>Metrics Collection]
        Grafana[Grafana<br/>Dashboards]
        ELK[ELK Stack<br/>- Elasticsearch<br/>- Logstash<br/>- Kibana]
    end
    
    Browser --> CloudFlare
    Mobile --> CloudFlare
    API_Clients --> LB
    
    CloudFlare --> LB
    LB --> Gateway
    LB --> React1
    LB --> React2
    LB --> ReactN
    
    Gateway --> Auth1
    Gateway --> Auth2
    Gateway --> User1
    Gateway --> User2
    Gateway --> Hospital1
    Gateway --> Survey1
    Gateway --> Survey2
    Gateway --> Visit1
    Gateway --> Visit2
    Gateway --> Feedback1
    Gateway --> Feedback2
    
    Auth1 --> Redis1
    Auth2 --> Redis1
    User1 --> Redis1
    Survey1 --> Redis1
    Visit1 --> Redis1
    Feedback1 --> Redis1
    
    Auth1 --> UserDB
    Auth2 --> UserDBR
    User1 --> UserDB
    User2 --> UserDBR
    
    Hospital1 --> HospitalDB
    Survey1 --> HospitalDB
    Survey2 --> HospitalDBR
    
    Visit1 --> VisitDB
    Visit2 --> VisitDBR
    Feedback1 --> VisitDB
    Feedback2 --> VisitDBR
    
    Feedback1 --> RabbitMQ
    Visit1 --> RabbitMQ
    RabbitMQ --> Analytics1
    RabbitMQ --> Notif1
    
    Analytics1 --> DataWarehouse
    Analytics1 --> VisitDBR
    
    All_Services -.-> Prometheus
    All_Services -.-> ELK
    Prometheus --> Grafana
```

## Key Architectural Improvements

### 1. Microservices Benefits
- **Independent Scaling**: Each service can scale based on its load
- **Technology Flexibility**: Services can use different tech stacks
- **Fault Isolation**: One service failure doesn't bring down the system
- **Team Independence**: Different teams can work on different services

### 2. Redis Caching Strategy
- **Session Management**: Store JWT tokens and user sessions
- **API Response Cache**: Cache frequently accessed data (hospitals, campaigns)
- **Rate Limiting**: Track API usage per user/IP
- **Real-time Data**: Pub/Sub for real-time notifications

### 3. Database Sharding
- **User Data**: Shard by hospital_id
- **Visit Data**: Shard by date ranges
- **Feedback Data**: Shard by campaign_id

### 4. Message Queue Integration
- **Asynchronous Processing**: Email notifications, report generation
- **Event Sourcing**: Track all state changes
- **Service Communication**: Loose coupling between services

### 5. Monitoring & Observability
- **Metrics**: Response times, error rates, throughput
- **Logging**: Centralized logging with correlation IDs
- **Tracing**: Distributed tracing for request flow

## Migration Strategy

### Phase 1: Add Caching (Current + Redis)
```mermaid
graph LR
    API[FastAPI] --> Redis[(Redis Cache)]
    API --> Postgres[(PostgreSQL)]
    Redis -.-> API
```

### Phase 2: Extract First Service
```mermaid
graph LR
    API[FastAPI Core] --> AuthService[Auth Service]
    AuthService --> Redis[(Redis)]
    AuthService --> UserDB[(User DB)]
    API --> Postgres[(Main DB)]
```

### Phase 3: Gradual Service Extraction
- Extract services one by one
- Start with least coupled services (Analytics, Notifications)
- Move to core services (User, Hospital, Visit)
- Keep backward compatibility during migration

## Deployment Considerations

### Container Orchestration
- **Kubernetes**: For production deployment
- **Docker Swarm**: For smaller deployments
- **Service Mesh**: Istio/Linkerd for service communication

### CI/CD Pipeline
- **GitHub Actions**: Current CI/CD
- **ArgoCD**: For Kubernetes deployments
- **Blue-Green Deployments**: Zero downtime updates

### Security Enhancements
- **OAuth 2.0/OpenID Connect**: For third-party integrations
- **API Key Management**: For service-to-service auth
- **Secrets Management**: HashiCorp Vault or AWS Secrets Manager