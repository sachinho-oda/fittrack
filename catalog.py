"""Starter catalogs. Food portions are illustrative recipe estimates."""

from copy import deepcopy

EXERCISES = {
    "Goblet squat": "Weight and reps", "Dumbbell bench press": "Weight and reps",
    "Dumbbell row": "Weight and reps", "Romanian deadlift": "Weight and reps",
    "Lat pulldown": "Weight and reps", "Leg press": "Weight and reps",
    "Overhead press": "Weight and reps", "Dumbbell curl": "Weight and reps",
    "Push-up": "Reps", "Bodyweight squat": "Reps", "Reverse lunge": "Reps",
    "Glute bridge": "Reps", "Dead bug": "Reps", "Plank": "Seconds",
    "Walking": "Distance and time", "Running": "Distance and time",
    "Cycling": "Distance and time", "Mobility": "Seconds",
}


def workout(title, names):
    return dict(title=title, exercises=[
        dict(name=name, kind=EXERCISES[name], target="30 sec" if EXERCISES[name] == "Seconds"
             else "2 × 10" if EXERCISES[name] == "Reps" else "3 × 10")
        for name in names
    ])


gym = workout("Full body", ["Goblet squat", "Dumbbell bench press", "Dumbbell row"])
home = workout("Home strength", ["Bodyweight squat", "Push-up", "Glute bridge", "Plank"])
TEMPLATES = {
    "Home · 3 days": {str(day): deepcopy(home) for day in (1, 3, 5)},
    "Gym · 3 days": {str(day): deepcopy(gym) for day in (0, 2, 4)},
}


def food(unit, kcal, protein, carbs, fat, diet="Vegetarian"):
    return dict(unit=unit, kcal=kcal, protein=protein, carbs=carbs, fat=fat, diet=diet)


FOODS = {
    "Roti": food("1 medium (35 g)", 100, 3, 19, 1),
    "Cooked rice": food("1 bowl (150 g)", 195, 4, 42, 0.5),
    "Vegetable poha": food("1 bowl (180 g)", 260, 6, 45, 7),
    "Moong dal": food("1 katori (150 g)", 150, 9, 22, 3),
    "Rajma curry": food("1 katori (150 g)", 180, 9, 26, 5),
    "Chole": food("1 katori (150 g)", 210, 10, 29, 6),
    "Curd": food("1 katori (100 g)", 65, 4, 5, 3),
    "Paneer bhurji": food("1 serving (150 g)", 310, 18, 10, 22),
    "Idli": food("1 piece (50 g)", 65, 2, 13, 0.5),
    "Vegetable upma": food("1 bowl (180 g)", 250, 6, 38, 8),
    "Khichdi": food("1 bowl (200 g)", 245, 9, 43, 4),
    "Bhindi sabzi": food("1 katori (120 g)", 110, 3, 13, 5),
    "Egg curry": food("1 egg and gravy (150 g)", 190, 9, 9, 13, "Non-vegetarian"),
    "Chicken curry": food("1 bowl (180 g)", 270, 25, 9, 15, "Non-vegetarian"),
}


def meal_item(name, portion, quantity):
    return dict(name=name, quantity=quantity, **portion)


def totals(meals):
    return {metric: sum(item[metric] * item["quantity"] for items in meals.values()
                        for item in items) for metric in ("kcal", "protein", "carbs", "fat")}
