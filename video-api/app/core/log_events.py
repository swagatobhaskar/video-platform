
class LogEvent:
    # Application lifecycle
    APPLICATION_STARTED = "application_started"
    APPLICATION_STOPPED = "application_stopped"

    # HTTP requests
    REQUEST_STARTED = "request_started"
    REQUEST_COMPLETED = "request_completed"

    # User registration
    USER_REGISTRATION_STARTED = "user_registration_started"
    USER_REGISTRATION_COMPLETED = "user_registration_completed"
    USER_REGISTRATION_REJECTED = "user_registration_rejected"

    # Authentication
    USER_LOGIN_SUCCESSFUL = "user_login_successful"
    USER_LOGIN_FAILED = "user_login_failed"

    # Exceptions
    UNHANDLED_APPLICATION_EXCEPTION = (
        "unhandled_application_exception"
    )

    # Database
    DATABASE_CONNECTION_ESTABLISHED = (
        "database_connection_established"
    )
    DATABASE_OPERATION_FAILED = "database_operation_failed"

"""
Now, instead of writing arbitrary strings everywhere: logger.info("user_registration_completed")

Use:
from app.core.log_events import LogEvent

logger.info(
    LogEvent.USER_REGISTRATION_COMPLETED,
    user_id=new_user.id,
)

This prevents spelling inconsistencies and makes future searches easier.

-------------------------------
To establish a logging contract

Create a short document:

docs/
└── logging-standards.md
"""