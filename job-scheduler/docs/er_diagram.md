# Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    User ||--o{ Project : owns
    Project ||--o{ Queue : contains
    Queue ||--o{ Job : holds
    RetryPolicy ||--o{ Queue : configures
    RetryPolicy ||--o{ Job : configures
    Job ||--o{ JobExecution : records
    Worker ||--o{ JobExecution : executes
    Worker ||--o{ WorkerHeartbeat : emits
    Job ||--o{ JobLog : logs

    User {
        uuid id PK
        string email
        string password_hash
        string role
    }

    Project {
        uuid id PK
        string name
        uuid owner_id FK
    }

    Queue {
        uuid id PK
        uuid project_id FK
        string name
        int priority
        int concurrency_limit
        boolean is_paused
        string description
        uuid retry_policy_id FK
    }

    RetryPolicy {
        uuid id PK
        string type
        int max_retries
        int delay_ms
    }

    Job {
        uuid id PK
        uuid queue_id FK
        string status
        json payload
        datetime run_at
        string cron_expression
        uuid retry_policy_id FK
        int attempt_count
        string schedule_type
        boolean is_batch
        int batch_size
        datetime created_at
        datetime updated_at
    }

    JobExecution {
        uuid id PK
        uuid job_id FK
        uuid worker_id FK
        string status
        datetime started_at
        datetime completed_at
        string error_message
        string log_output
    }

    JobLog {
        uuid id PK
        uuid job_id FK
        string level
        string message
        datetime created_at
    }

    Worker {
        uuid id PK
        string name
        datetime last_heartbeat
        boolean is_active
    }

    WorkerHeartbeat {
        uuid id PK
        uuid worker_id FK
        string status
        datetime created_at
    }
```
