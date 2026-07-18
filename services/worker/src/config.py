import os


class Config:
    DB_HOST: str = os.getenv("DB_HOST", "localhost")
    DB_PORT: int = int(os.getenv("DB_PORT", "5432"))
    DB_USER: str = os.getenv("DB_USER", "postgres")
    DB_NAME: str = os.getenv("DB_NAME", "fieldtime")
    DB_SSLMODE: str = os.getenv("DB_SSLMODE", "require")

    LUCCA_API_URL: str = os.getenv("LUCCA_API_URL", "")
    LUCCA_API_KEY: str = os.getenv("LUCCA_API_KEY", "")

    PME_API_URL: str = os.getenv("PME_API_URL", "")
    PME_API_KEY: str = os.getenv("PME_API_KEY", "")
    PME_SERVICE_KEY: str = os.getenv("PME_SERVICE_KEY", "")

    API_HOST: str | None = os.getenv("API_HOST")
    API_PORT: int = int(os.getenv("API_PORT", "8080"))
    SWA_AUTH_ENABLED: bool = os.getenv("SWA_AUTH_ENABLED", "true").lower() in ("1", "true", "yes")

    HEALTH_HOST: str = os.getenv("HEALTH_HOST", "0.0.0.0")  # nosec B104
    HEALTH_PORT: int = int(os.getenv("HEALTH_PORT", "9000"))

    SERVICEBUS_FULLY_QUALIFIED_NAMESPACE: str = os.getenv(
        "SERVICEBUS_FULLY_QUALIFIED_NAMESPACE", ""
    )
    SERVICEBUS_QUEUE_NAME: str = os.getenv("SERVICEBUS_QUEUE_NAME", "raw_time_entries_queue")
    NOTIFICATION_QUEUE_NAME: str = os.getenv("NOTIFICATION_QUEUE_NAME", "notification_queue")

    MANAGER_EMAIL: str = os.getenv("MANAGER_EMAIL", "")

    ACS_ENDPOINT: str = os.getenv("ACS_ENDPOINT", "")
    SENDER_EMAIL: str = os.getenv("SENDER_EMAIL", "")
