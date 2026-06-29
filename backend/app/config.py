import os


class ClickHouseConfig:
    def __init__(self):
        self.host = os.getenv("CLICKHOUSE_HOST", "clickhouse")
        self.port = int(os.getenv("CLICKHOUSE_PORT", "8123"))
        self.database = os.getenv("CLICKHOUSE_DATABASE", "bionicpro")


class KeycloakConfig:
    def __init__(self):
        self.url = os.getenv("KEYCLOAK_URL", "http://keycloak:8080")
        self.realm = os.getenv("KEYCLOAK_REALM", "reports-realm")
        self.client_id = os.getenv("KEYCLOAK_CLIENT_ID", "reports-api")


clickhouse_config = ClickHouseConfig()
keycloak_config = KeycloakConfig()
