# Application Logging Standards

## 1. Logging format
- All application logs must be JSON.
- Timestamps must use UTC and ISO-8601.
- Logs must be written to stdout.
- All application events must include an event name and log level.

## 2. Event naming
Use lowercase snake_case.

Examples:
   - request_started
   - request_completed
   - user_registration_started
   - user_registration_completed
   - user_login_failed

Event names must describe what happened, not contain arbitrary messages.

## 3. Standard fields
| Field | Description |
| ------| ------------|
| event	| Event name |
| level	| Log severity |
| timestamp	| UTC timestamp |
| request_id | HTTP request correlation ID |
| trace_id | Distributed trace identifier, when available |
| user_id |	Internal user identifier, when applicable |
| duration_ms |	Operation duration, when applicable |
| status_code |	HTTP status code, when applicable |
| exception_type | Exception class, when applicable |

## 4. Log levels
 - DEBUG: Diagnostic information.
 - INFO: Normal application events.
 - WARNING: Unexpected but handled situations.
 - ERROR: Application operation failures.
 - CRITICAL: Severe failures requiring immediate attention.

## 5. Sensitive information
Never log:
 - Passwords or password hashes.
 - Access or refresh tokens.
 - Authorization headers.
 - Session cookies.
 - Database credentials.
 - Sensitive personal information.

## 6. Exception logging
 - Expected application exceptions are handled by their respective exception handlers.
 - Unexpected exceptions are logged by the global exception handler.
 - The same exception must not be logged repeatedly across layers.

## 7. Request logging
 - Every HTTP request receives a correlation ID.
 - Request start and completion events must share the same request ID.
 - Request duration must be recorded in milliseconds.
 - Request and response bodies must not be logged by default.

## 8. Third-party logging
 - Third-party logs must use the centralized JSON formatter where practical.
 - Uvicorn access logging must not duplicate application request logging.
 - SQL statement logging must be disabled in production unless explicitly required and safely configured.