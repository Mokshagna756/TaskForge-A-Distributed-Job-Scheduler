# TaskForge ER Diagram

```mermaid
erDiagram

    USERS {
        int id PK
        string username
        string email
        string password
        datetime created_at
    }

    PROJECTS {
        int id PK
        string name
        text description
        datetime created_at
    }

    QUEUES {
        int id PK
        string name
        int priority
        int concurrency_limit
        boolean is_paused
        int project_id FK
    }

    JOBS {
        int id PK
        string name
        string job_type
        string status
        int priority
        text payload
        int queue_id FK
        int worker_id FK
        int retry_count
        int max_retries
        string retry_strategy
        boolean simulate_failure
        datetime scheduled_at
    }

    WORKERS {
        int id PK
        string name
        string status
        datetime last_heartbeat
    }

    JOB_EXECUTIONS {
        int id PK
        int job_id FK
        int attempt_number
        string status
        string worker_name
        text error_message
        float execution_time
    }

    JOB_LOGS {
        int id PK
        int job_id FK
        text message
        string level
        datetime created_at
    }

    DEAD_LETTER_QUEUE {
        int id PK
        int job_id FK
        text failure_reason
        datetime failed_at
    }

    PROJECTS ||--o{ QUEUES : owns
    QUEUES ||--o{ JOBS : contains
    WORKERS ||--o{ JOBS : executes
    JOBS ||--o{ JOB_EXECUTIONS : records
    JOBS ||--o{ JOB_LOGS : generates
    JOBS ||--o| DEAD_LETTER_QUEUE : moves_to