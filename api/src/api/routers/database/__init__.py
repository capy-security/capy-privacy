"""Database CRUD routers mounted under /database."""

from fastapi import APIRouter

from api.routers.database.allowed_ips import router as allowed_ips_router
from api.routers.database.blocklist_sources import router as blocklist_sources_router
from api.routers.database.categories import router as categories_router
from api.routers.database.clients import router as clients_router
from api.routers.database.domains import router as domains_router
from api.routers.database.groups import router as groups_router
from api.routers.database.metrics import router as metrics_router
from api.routers.database.statistics import router as statistics_router
from api.routers.database.users import router as users_router

router = APIRouter(
    prefix="/database",
    tags=["database"],
    responses={404: {"description": "Not found"}},
)

router.include_router(clients_router)
router.include_router(allowed_ips_router)
router.include_router(categories_router)
router.include_router(blocklist_sources_router)
router.include_router(domains_router)
router.include_router(groups_router)
router.include_router(metrics_router)
router.include_router(statistics_router)
router.include_router(users_router)
