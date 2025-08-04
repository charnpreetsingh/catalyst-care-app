# Patient Feedback System - Data Model Diagram

## Entity Relationship Diagram

```mermaid
erDiagram
    UserType {
        uuid id PK
        string name "doctor, patient"
    }
    
    Hospital {
        uuid id PK
        string name
    }
    
    User {
        uuid id PK
        string email UK
        string hashed_password
        string full_name
        boolean is_active
        boolean is_superuser
        uuid user_type_id FK
        uuid hospital_id FK
    }
    
    StrategyType {
        uuid id PK
        string name "enum: random"
    }
    
    Strategy {
        uuid id PK
        string name
        uuid strategy_type_id FK
    }
    
    SurveyCampaign {
        uuid id PK
        string name
        boolean is_active
        uuid strategy_id FK
        uuid hospital_id FK
    }
    
    QuestionType {
        uuid id PK
        string name "enum: rating, yes_no, templated, free_form"
    }
    
    Question {
        uuid id PK
        string name
        string detail
        uuid survey_campaign_id FK
        uuid question_type_id FK
    }
    
    PatientVisit {
        uuid id PK
        datetime visited_at
        uuid patient_id FK
        uuid doctor_id FK
        uuid campaign_id FK "nullable"
    }
    
    VisitOutcomes {
        uuid id PK
        string detail
        string diagnosis
        uuid doctor_id FK
        uuid patient_visit_id FK
    }
    
    ResponseType {
        uuid id PK
        string name "rating, yes_no, free_form"
    }
    
    YesNoResponse {
        uuid id PK
        boolean entry_text
        uuid response_type_id FK
    }
    
    RatingResponse {
        uuid id PK
        integer entry_number "1-10"
        uuid response_type_id FK
    }
    
    FreeFormResponse {
        uuid id PK
        string entry_text "max 5000 chars"
        uuid response_type_id FK
    }
    
    QuestionResponse {
        uuid id PK
        datetime submission_time
        uuid question_id FK
        uuid user_id FK
        uuid concrete_response_type_id FK
        uuid patient_visit_id FK
        uuid actual_response_id "nullable"
    }

    %% Relationships
    UserType ||--o{ User : "has"
    Hospital ||--o{ User : "employs"
    Hospital ||--o{ SurveyCampaign : "runs"
    
    StrategyType ||--o{ Strategy : "categorizes"
    Strategy ||--o{ SurveyCampaign : "uses"
    
    SurveyCampaign ||--o{ Question : "contains"
    SurveyCampaign ||--o{ PatientVisit : "assigned to"
    QuestionType ||--o{ Question : "defines"
    
    User ||--o{ PatientVisit : "patient"
    User ||--o{ PatientVisit : "doctor"
    User ||--o{ VisitOutcomes : "doctor creates"
    User ||--o{ QuestionResponse : "submits"
    
    PatientVisit ||--o{ VisitOutcomes : "has"
    PatientVisit ||--o{ QuestionResponse : "linked to"
    
    Question ||--o{ QuestionResponse : "answered by"
    
    ResponseType ||--o{ YesNoResponse : "type of"
    ResponseType ||--o{ RatingResponse : "type of"
    ResponseType ||--o{ FreeFormResponse : "type of"
    
    ResponseType ||--o{ QuestionResponse : "response type"
```

## Key Relationships Explained

### User Relationships
- **User ← UserType**: Each user has a type (doctor or patient)
- **User ← Hospital**: Users belong to a hospital
- **User → PatientVisit**: Users can be patients or doctors in visits
- **User → QuestionResponse**: Users submit feedback responses

### Survey Structure
- **Hospital → SurveyCampaign**: Each hospital can have multiple active campaigns
- **SurveyCampaign → Strategy**: Each campaign uses a specific strategy
- **Strategy → StrategyType**: Strategies are categorized (currently only "random" is implemented)
- **SurveyCampaign → Question**: Campaigns contain multiple questions
- **Question → QuestionType**: Each question has a type (rating, yes/no, templated, free_form)
- **PatientVisit → SurveyCampaign**: Visits can be optionally linked to a campaign for feedback collection

### Visit & Feedback Flow
- **PatientVisit**: Links a patient and doctor for a specific visit with optional campaign assignment
- **VisitOutcomes**: Doctor records outcomes/diagnosis for the visit (can be multiple per visit)
- **QuestionResponse**: Patient's feedback linked to visit and specific question
- **Response Storage**: The system uses a polymorphic response model where:
  - `concrete_response_type_id` points to the ResponseType table
  - `actual_response_id` stores the ID of the actual response (YesNoResponse, RatingResponse, or FreeFormResponse)

## Implementation Notes

1. **Polymorphic Responses**: The system uses a two-level response model:
   - QuestionResponse stores metadata and links to the visit/question
   - The actual response value is stored in YesNoResponse, RatingResponse, or FreeFormResponse tables
   - The API accepts simple `response_type` and `response_value` parameters but converts them to the appropriate model

2. **Role-Based Access**:
   - **Superusers Only**: Create, update, or delete campaigns and questions
   - **Doctors**: Create patient visits, add/update visit outcomes, view feedback
   - **Patients**: Submit feedback for their own visits only, view their visits
   - All users can read campaigns and questions from their hospital

3. **Active Campaigns**: The `is_active` flag on SurveyCampaign allows hospitals to enable/disable feedback collection

4. **Feedback Constraints**: 
   - Patients can only submit feedback once per question per visit (enforced in API)
   - Visits without campaigns are marked as "feedback complete" automatically
   - Only visits with active campaigns require feedback

5. **Audit Trail**: All responses include `submission_time` for tracking when feedback was provided

6. **Current Limitations**:
   - Only "random" strategy type is implemented
   - "templated" question type exists but implementation details are not clear
   - No built-in support for conditional questions or branching logic

## API Data Flow

### Feedback Submission
When a patient submits feedback through the API:
1. API receives: `{ question_id, visit_id, response_type, response_value }`
2. System validates the patient owns the visit and hasn't already answered
3. Creates appropriate response record (YesNoResponse, RatingResponse, or FreeFormResponse)
4. Creates QuestionResponse linking everything together
5. Returns confirmation with response IDs

### Feedback Retrieval
When fetching feedback responses:
1. QuestionResponse records are retrieved with visit/question details
2. System looks up the actual response using `actual_response_id`
3. Response values are extracted from the appropriate table based on question type
4. API returns a unified format with `response_value` field

### Visit Management
1. Doctors create visits with optional campaign assignment
2. System tracks feedback completion by counting responses vs total questions
3. Visits without campaigns are automatically marked as "feedback complete"