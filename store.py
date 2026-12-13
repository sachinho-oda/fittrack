"""Private tester accounts and versioned per-account fitness records."""

import argparse
import hashlib
import os
import secrets
from datetime import timedelta

from sqlalchemy import JSON, Column, Integer, MetaData, String, Table, create_engine
from sqlalchemy import insert, select, update
from sqlalchemy.schema import CreateSchema

from catalog import FOODS, TEMPLATES, meal_item

metadata = MetaData()
profiles = Table(
    "fittrack_profiles", metadata,
    Column("username", String(64), primary_key=True),
    Column("key_digest", String(64), nullable=False),
    Column("seed", Integer, nullable=False),
    Column("revision", Integer, nullable=False, default=0),
    Column("fitness", JSON, nullable=False),
)


def open_database(url=None):
    engine = create_engine(
        url or os.environ.get("FITTRACK_DATABASE_URL", "sqlite:///fittrack.sqlite3"),
        hide_parameters=True, pool_pre_ping=True,
    )
    if engine.dialect.name == "postgresql":
        engine = engine.execution_options(schema_translate_map={None: "fittrack_private"})
        with engine.begin() as connection:
            connection.execute(CreateSchema("fittrack_private", if_not_exists=True))
    metadata.create_all(engine)
    return engine


def initial_state(name, days, today):
    state = dict(name=name, onboarded=bool(days), goal="", location="Both", plan={}, schedule={},
                 sessions={}, meals={}, foods={}, exercises={}, templates={},
                 water={}, sleep={}, feedback=[])
    if not days:
        return state
    plan = TEMPLATES["Gym · 3 days"] if days >= 60 else TEMPLATES["Home · 3 days"]
    state["plan"] = plan
    for offset in range(days - 1, -1, -1):
        day = today - timedelta(days=offset)
        key = day.isoformat()
        state["meals"][key] = {"Breakfast": [meal_item("Vegetable poha", FOODS["Vegetable poha"], 1)]}
        state["water"][key] = [250, 250] if not offset else [500, 500, 500]
        state["sleep"][key] = dict(bed="22:30", wake="06:15", awake=15 + 5 * (offset % 4),
                                   minutes=450 - 5 * (offset % 4), quality=4, energy=4,
                                   soreness="Mild", notes="")
        workout = plan.get(str(day.weekday()))
        if workout and offset:
            state["sessions"][key] = dict(title=workout["title"], status="Complete",
                                          started=None, duration=42 * 60, exercises=[
                dict(name=row["name"], kind=row["kind"], target=row["target"], status="Done",
                     sets=[dict(amount=12 + (offset % 3), load=15 if row["kind"] == "Weight and reps" else 0)])
                for row in workout["exercises"]
            ])
    return state


def provision(engine, username, name, days, today):
    if not username.isascii() or not username.replace("-", "").isalnum() or len(username) > 64:
        raise ValueError("Use 1–64 ASCII letters, digits or hyphens for the username.")
    if days not in (0, 30, 90):
        raise ValueError("Choose 0, 30 or 90 days of fictional history.")
    key = secrets.token_urlsafe(24)
    with engine.begin() as connection:
        connection.execute(insert(profiles).values(
            username=username.lower(), key_digest=digest(key), seed=days,
            fitness=initial_state(name, days, today), revision=0,
        ))
    return key


def digest(key):
    return hashlib.sha256(key.encode()).hexdigest()


def login(engine, username, key):
    with engine.connect() as connection:
        expected = connection.execute(
            select(profiles.c.key_digest).where(profiles.c.username == username)
        ).scalar_one_or_none()
    return bool(expected and secrets.compare_digest(expected, digest(key)))


def read(engine, username):
    with engine.connect() as connection:
        return connection.execute(select(profiles.c.fitness, profiles.c.revision, profiles.c.seed)
                                  .where(profiles.c.username == username)).one_or_none()


def save(engine, username, state, revision):
    with engine.begin() as connection:
        result = connection.execute(update(profiles).where(
            profiles.c.username == username, profiles.c.revision == revision,
        ).values(fitness=state, revision=revision + 1))
        return result.rowcount == 1


if __name__ == "__main__":
    from zoneinfo import ZoneInfo
    from datetime import datetime

    parser = argparse.ArgumentParser(description="Provision one private FitTrack test account.")
    parser.add_argument("username")
    parser.add_argument("name")
    parser.add_argument("--seed-days", type=int, choices=[0, 30, 90], default=0)
    args = parser.parse_args()
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    print("Access key (shown once):", provision(open_database(), args.username, args.name, args.seed_days, today))
