import asyncio
import os
from celery import Celery
from app.database import async_engine
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlalchemy.orm import sessionmaker
from app.services.planner import planner_service

# Dynamically pull the environment variable directly from the OS at the exact second this file executes.
# If it's running inside Docker, it will pull redis://redis:6379/0. If it fails, fallback safely.
DOCKER_REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")

# Force Celery to explicitly look at the Docker network bridge alias 'redis'
celery_app = Celery(
    "tasks", 
    broker=DOCKER_REDIS_URL, 
    backend=DOCKER_REDIS_URL
)

celery_app.conf.update(
    broker_url=DOCKER_REDIS_URL,
    result_backend=DOCKER_REDIS_URL,
    broker_connection_retry_on_startup=True
)

@celery_app.task(name="tasks.generate_meal_plan_task")
def generate_meal_plan_task(plan_id: int, diet_type: str, duration: int):
    """
    Background worker execution wrapper. Since Celery runs synchronously by default,
    we bridge it to our asynchronous engine using asyncio.run().
    """
    async def run_async_generation():
        async_session = sessionmaker(async_engine, class_=AsyncSession, expire_on_commit=False)
        async with async_session() as session:
            await planner_service.generate_and_save_plan(
                session=session,
                plan_id=plan_id,
                diet_type=diet_type,
                duration=duration
            )

    # Boot the async loop inside the worker thread execution context
    asyncio.run(run_async_generation())