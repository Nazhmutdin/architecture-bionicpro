from clickhouse_connect.driver import Client, create_client
from dishka import Provider, Scope, provide

from app.application.interactors import FetchReportsInteractor
from app.config import clickhouse_config
from app.infrastructure.clickhouse import ClickHouseService

type ClickHouseClient = Client


class ApplicationProvider(Provider):
    @provide(scope=Scope.APP)
    def provide_clickhouse_client(self) -> ClickHouseClient:
        return create_client(
            host=clickhouse_config.host,
            port=clickhouse_config.port,
            database=clickhouse_config.database,
        )

    @provide(scope=Scope.APP)
    def provide_clickhouse_service(self, client: ClickHouseClient) -> ClickHouseService:
        return ClickHouseService(client)

    @provide(scope=Scope.APP)
    def provide_fetch_reports_interactor(
        self, clickhouse: ClickHouseService
    ) -> FetchReportsInteractor:
        return FetchReportsInteractor(clickhouse)
