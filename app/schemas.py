from pydantic import BaseModel, EmailStr
from typing import List, Optional

# --- Authentication Schemas ---
class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    email: EmailStr

    model_config = {"from_attributes": True}

# --- Meal Planner Generation Schemas ---
class PlanRequest(BaseModel):
    goal: str         # e.g., "Weight Loss", "Maintenance", "Muscle Gain"
    diet_type: str    # e.g., "Vegetarian", "Vegan", "Standard", "Seafood"
    duration_days: int # e.g., 1, 3, 7

class RecipeMinimal(BaseModel):
    id: str
    title: str
    image_url: Optional[str] = None
    category: Optional[str] = None

class DayScheduleResponse(BaseModel):
    day_number: int
    breakfast: RecipeMinimal
    lunch: RecipeMinimal
    dinner: RecipeMinimal

class MealPlanResponse(BaseModel):
    id: int
    goal: str
    diet_type: str
    duration_days: int
    is_active: bool
    schedule: List[DayScheduleResponse]

    model_config = {"from_attributes": True}