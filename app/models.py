from typing import List, Optional
from sqlmodel import Field, Relationship, SQLModel
from datetime import datetime

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(unique=True, index=True)
    email: str = Field(unique=True)
    hashed_password: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Structural relationships
    meal_plans: List["MealPlan"] = Relationship(back_populates="user")


class MealPlan(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    goal: str             # e.g., "Weight Loss", "Maintenance", "Muscle Gain"
    diet_type: str        # e.g., "Vegetarian", "Vegan", "Standard", "Seafood"
    duration_days: int    # e.g., 1, 3, 7
    created_at: datetime = Field(default_factory=datetime.utcnow)
    is_active: bool = Field(default=True)
    
    # Back-populations
    user: User = Relationship(back_populates="meal_plans")
    days: List["DailySchedule"] = Relationship(
        back_populates="meal_plan", 
        sa_relationship_kwargs={"cascade": "all, delete-orphan"} # Automatically clear rows if plan is deleted
    )


class DailySchedule(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    meal_plan_id: int = Field(foreign_key="mealplan.id", index=True)
    day_number: int       # Day 1, Day 2, etc.
    
    # Normalize by keeping references to specific third-party API recipe identifiers
    breakfast_recipe_id: str
    lunch_recipe_id: str
    dinner_recipe_id: str

    meal_plan: MealPlan = Relationship(back_populates="days")