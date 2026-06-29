"""API роутер для отчётов с авторизацией."""

import logging
from datetime import date
from typing import Optional

from dishka import FromDishka
from dishka.integrations.fastapi import inject
from fastapi import APIRouter, Depends, HTTPException, Query

from app.application.interactors import (
    FetchDataStatusInteractor,
    FetchReportsInteractor,
)
from app.presentation.deps import User, get_current_user
from app.presentation.shemas import ErrorResponse, ReportResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get(
    "",
    response_model=ReportResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        404: {"model": ErrorResponse, "description": "No data found"},
        500: {"model": ErrorResponse, "description": "Internal server error"},
    },
    summary="Получить отчёт по текущему пользователю",
    description="""
    Возвращает отчёт **только для авторизованного пользователя**.
    
    User ID извлекается из JWT токена Keycloak.
    Пользователь может получить доступ только к собственным данным.
    
    ## Авторизация
    
    Требуется Bearer токен в заголовке:
    ```
    Authorization: Bearer <access_token>
    ```
    
    ## Ограничение доступа
    
    - Пользователь получает отчёт только по себе
    - User ID берётся из токена (claim `sub`), а не из параметров запроса
    - Невозможно запросить чужой отчёт
    """,
)
@inject
async def get_my_reports(
    fetch_reports: FromDishka[FetchReportsInteractor],
    current_user: User = Depends(get_current_user),  # noqa: B008
    date_from: Optional[date] = Query(None, description="Начальная дата (YYYY-MM-DD)"),  # noqa: B008
    date_to: Optional[date] = Query(None, description="Конечная дата (YYYY-MM-DD)"),  # noqa: B008
    limit: int = Query(30, ge=1, le=365, description="Максимальное количество записей"),
):
    """
    Получение отчёта для текущего авторизованного пользователя.

    User ID извлекается из JWT токена - пользователь может получить
    доступ ТОЛЬКО к своим данным.
    """

    logger.info(
        f"User {current_user.username} (id: {current_user.id}) "
        f"requesting reports for themselves"
    )

    try:
        return await fetch_reports(current_user, date_from, date_to, limit)

    except Exception as e:
        logger.error(f"Error getting reports for user {current_user.username}: {e}")
        raise HTTPException(
            status_code=500, detail=f"Ошибка получения отчёта: {str(e)}"
        ) from e


@router.get(
    "/status",
    summary="Статус данных",
    description="Проверка доступности данных и даты последнего ETL",
)
@inject
async def get_status(
    fetch_status: FromDishka[FetchDataStatusInteractor],
    current_user: User = Depends(get_current_user),  # noqa: B008
):
    """Получение статуса данных в OLAP (требует авторизации)."""
    logger.info(f"User {current_user.username} checking data status")

    try:
        return await fetch_status(current_user)

    except Exception as e:
        logger.error(f"Error checking status: {e}")
        return {
            "status": "error",
            "user": current_user.username,
            "latest_etl_date": None,
            "message": f"Ошибка подключения к OLAP: {str(e)}",
        }


@router.get(
    "/me",
    summary="Информация о текущем пользователе",
    description="Возвращает информацию о пользователе из JWT токена",
)
async def get_current_user_info(current_user: User = Depends(get_current_user)):  # noqa: B008
    """Получение информации о текущем авторизованном пользователе."""
    return {
        "user_id": current_user.id,
        "username": current_user.username,
        "email": current_user.email,
        "roles": current_user.roles,
    }
