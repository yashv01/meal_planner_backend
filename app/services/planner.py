import random
from sqlmodel.ext.asyncio.session import AsyncSession
from app.services.external_api import mealdb_service
from app.models import MealPlan, DailySchedule

class MealPlannerService:
    @staticmethod
    def map_diet_to_category(diet_type: str) -> str:
        """
        Maps user diet constraints directly to MealDB's API category filters.
        """
        mapping = {
            "Vegetarian": "Vegetarian",
            "Vegan": "Vegan",
            "Seafood": "Seafood",
            "Standard": "Beef"  # Default mapping for standard protein filtering
        }
        return mapping.get(diet_type, "Vegetarian")

    async def generate_and_save_plan(self, session: AsyncSession, plan_id: int, diet_type: str, duration: int):
        """
        Asynchronously fetches distinct recipe matches, structures the 
        day-by-day schedules, and saves them to the relational database.
        """
        category = self.map_diet_to_category(diet_type)
        available_recipes = await mealdb_service.fetch_recipes_by_category(category)

        if len(available_recipes) < 3:
            raise ValueError("Insufficient recipes returned from external provider to build a plan.")

        # Read the unpopulated plan skeleton row
        meal_plan = await session.get(MealPlan, plan_id)
        if not meal_plan:
            return

        for day in range(1, duration + 1):
            # Sample random recipe choices to ensure a unique layout per user generation
            sampled = random.sample(available_recipes, 3)
            
            schedule_day = DailySchedule(
                meal_plan_id=plan_id,
                day_number=day,
                breakfast_recipe_id=sampled[0].id,
                lunch_recipe_id=sampled[1].id,
                dinner_recipe_id=sampled[2].id
            )
            session.add(schedule_day)
        
        await session.commit()

planner_service = MealPlannerService()