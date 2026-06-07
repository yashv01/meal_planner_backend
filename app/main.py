from fastapi import FastAPI, Depends, HTTPException, status
from contextlib import asynccontextmanager
from typing import List
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.config import settings
from app.database import init_db, get_session
from app.models import User, MealPlan, DailySchedule
from app.schemas import (
    UserCreate, UserResponse, 
    PlanRequest, MealPlanResponse, 
    DayScheduleResponse, RecipeMinimal
)
from app.services.external_api import mealdb_service
from app.tasks import generate_meal_plan_task

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initializes structural database tables on container boot
    await init_db()
    yield

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="An asynchronous backend microservice for customized meal planning.",
    version="1.0.0",
    lifespan=lifespan
)

# --- SYSTEM HEALTH ROUTE ---
@app.get("/health", tags=["System"])
async def health_check():
    return {
        "status": "healthy",
        "environment": settings.ENV,
        "project": settings.PROJECT_NAME
    }

# --- AUTHENTICATION & USER MANAGEMENT ---
@app.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED, tags=["Authentication"])
async def register_user(user_in: UserCreate, session: AsyncSession = Depends(get_session)):
    """
    Registers a new unique user profile inside the database system.
    """
    # Defensive check to ensure email uniqueness
    existing_user = await session.exec(select(User).where(User.email == user_in.email))
    if existing_user.first():
        raise HTTPException(status_code=400, detail="A user profile with this email already exists.")
    
    # In production, you would use a hashing utility like passlib/bcrypt here
    new_user = User(
        username=user_in.username,
        email=user_in.email,
        hashed_password=f"super_secure_hash_{user_in.password}"
    )
    session.add(new_user)
    await session.commit()
    await session.refresh(new_user)
    return new_user

# --- MEAL PLANNER ENGINE ENDPOINTS ---
@app.post("/plans/generate", status_code=status.HTTP_202_ACCEPTED, tags=["Meal Planner"])
async def trigger_meal_plan_generation(
    plan_req: PlanRequest, 
    user_id: int = 1,  # Mocked user context for code sample clarity
    session: AsyncSession = Depends(get_session)
):
    """
    Drops a meal plan generation job into the asynchronous task queue.
    Returns a 202 Accepted confirmation receipt instantly.
    """
    # 1. Create a placeholder user profile on-the-fly if one doesn't exist for our test case
    user = await session.get(User, user_id)
    if not user:
        user = User(username="developer_test", email="test@example.com", hashed_password="mock")
        session.add(user)
        await session.commit()
        await session.refresh(user)

    # 2. Deactivate all prior plans to ensure only one schedule is active at a time
    prior_plans = await session.exec(select(MealPlan).where(MealPlan.user_id == user.id))
    for old_plan in prior_plans.all():
        old_plan.is_active = False
        session.add(old_plan)

    # 3. Commit a skeleton blueprint plan row to grab an explicit primary key ID
    skeleton_plan = MealPlan(
        user_id=user.id,
        goal=plan_req.goal,
        diet_type=plan_req.diet_type,
        duration_days=plan_req.duration_days,
        is_active=True
    )
    session.add(skeleton_plan)
    await session.commit()
    await session.refresh(skeleton_plan)

    # 4. Offload the heavy network parsing loops to our Redis message broker cluster safely
    generate_meal_plan_task.delay(
        plan_id=skeleton_plan.id,
        diet_type=skeleton_plan.diet_type,
        duration=skeleton_plan.duration_days
    )

    return {
        "message": "Asynchronous meal plan generation successfully prioritized inside broker queue.",
        "meal_plan_id": skeleton_plan.id,
        "status": "Processing"
    }

@app.get("/plans/active", response_model=MealPlanResponse, tags=["Meal Planner"])
async def get_active_meal_plan(user_id: int = 1, session: AsyncSession = Depends(get_session)):
    """
    Fetches the active meal plan for the user, queries the database for the 
    assigned recipe IDs, hydates their descriptive names/metadata from the API, 
    and outputs the fully structured schedule map.
    """
    # Query for current active plan blueprint row configuration
    plan_query = await session.exec(
        select(MealPlan).where(MealPlan.user_id == user_id, MealPlan.is_active == True)
    )
    active_plan = plan_query.first()
    if not active_plan:
        raise HTTPException(status_code=404, detail="No active customized meal plan located for this user profile.")

    # Gather assigned sequential days row maps
    days_query = await session.exec(
        select(DailySchedule).where(DailySchedule.meal_plan_id == active_plan.id).order_by(DailySchedule.day_number)
    )
    day_records = days_query.all()

    compiled_schedule = []
    
    # Hydrate raw structural IDs sequentially into beautiful descriptive response schemas
    for record in day_records:
        # Fetching names asynchronously in a loop from our external client wrapper
        b_details = await mealdb_service.get_recipe_details(record.breakfast_recipe_id)
        l_details = await mealdb_service.get_recipe_details(record.lunch_recipe_id)
        d_details = await mealdb_service.get_recipe_details(record.dinner_recipe_id)

        compiled_schedule.append(
            DayScheduleResponse(
                day_number=record.day_number,
                breakfast=RecipeMinimal(
                    id=record.breakfast_recipe_id,
                    title=b_details.get("strMeal", "Unknown Breakfast") if b_details else "Recipe Removed",
                    image_url=b_details.get("strMealThumb") if b_details else None,
                    category=active_plan.diet_type
                ),
                lunch=RecipeMinimal(
                    id=record.lunch_recipe_id,
                    title=l_details.get("strMeal", "Unknown Lunch") if l_details else "Recipe Removed",
                    image_url=l_details.get("strMealThumb") if l_details else None,
                    category=active_plan.diet_type
                ),
                dinner=RecipeMinimal(
                    id=record.dinner_recipe_id,
                    title=d_details.get("strMeal", "Unknown Dinner") if d_details else "Recipe Removed",
                    image_url=d_details.get("strMealThumb") if d_details else None,
                    category=active_plan.diet_type
                )
            )
        )

    return MealPlanResponse(
        id=active_plan.id,
        goal=active_plan.goal,
        diet_type=active_plan.diet_type,
        duration_days=active_plan.duration_days,
        is_active=active_plan.is_active,
        schedule=compiled_schedule
    )