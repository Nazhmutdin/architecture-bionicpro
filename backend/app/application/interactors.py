import logging
from datetime import date
from typing import Optional

from app.infrastructure.clickhouse import ClickHouseService
from app.presentation.shemas import ReportResponse, User

logger = logging.getLogger(__name__)


class FetchReportsInteractor:
    def __init__(self, clickhouse: ClickHouseService):
        self._clickhouse = clickhouse

    async def __call__(
        self,
        current_user: User,
        date_from: Optional[date],
        date_to: Optional[date],
        limit: int,
    ):
        user_id = current_user.username  # username соответствует user_id в витрине

        logger.info(
            f"User {current_user.username} (id: {current_user.id}) "
            f"requesting reports for themselves"
        )
        # Проверка последней даты ETL
        latest_etl_date = self._clickhouse.get_latest_etl_date()

        # Если ETL ещё не запускался — отчётов быть не может
        if not latest_etl_date:
            return ReportResponse(
                success=True,
                user_id=user_id,
                reports=[],
                total_count=0,
                message="Данные ещё не подготовлены (ETL не выполнялся)",
            )

        # Ограничиваем период только обработанными Airflow данными
        effective_date_to = date_to or latest_etl_date

        if effective_date_to > latest_etl_date:
            logger.warning(
                f"User {user_id} requested date_to={effective_date_to}, "
                f"but latest ETL date is {latest_etl_date}. Clamping to latest."
            )
            effective_date_to = latest_etl_date

        if date_from and date_from > latest_etl_date:
            return ReportResponse(
                success=True,
                user_id=user_id,
                reports=[],
                total_count=0,
                message=f"Нет данных за выбранный период. Последняя обработка ETL: {latest_etl_date}",  # noqa: E501
            )

        # Получение отчётов из ClickHouse ТОЛЬКО для текущего пользователя
        reports = self._clickhouse.get_reports_by_user(
            user_id=user_id,
            date_from=date_from,
            date_to=effective_date_to,
            limit=limit,
        )

        if not reports:
            message = f"Нет данных для пользователя {user_id}"
            message += f". Последняя обработка ETL: {latest_etl_date}"

            return ReportResponse(
                success=True,
                user_id=user_id,
                reports=[],
                total_count=0,
                message=message,
            )

        return ReportResponse(
            success=True,
            user_id=user_id,
            reports=reports,
            total_count=len(reports),
            message=f"Данные актуальны на {latest_etl_date}",
        )


class FetchDataStatusInteractor:
    def __init__(self, clickhouse: ClickHouseService):
        self._clickhouse = clickhouse

    async def __call__(self, current_user: User):
        latest_etl_date = self._clickhouse.get_latest_etl_date()

        return {
            "status": "ok",
            "user": current_user.username,
            "latest_etl_date": latest_etl_date.isoformat() if latest_etl_date else None,
            "message": "Данные доступны"
            if latest_etl_date
            else "Данные ещё не загружены",
        }
