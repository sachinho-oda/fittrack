"""Streamlit entry point for FitTrack."""

import base64
from copy import deepcopy
from datetime import datetime, time, timedelta, timezone
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st

from catalog import EXERCISES, FOODS, TEMPLATES, meal_item, totals
from store import initial_state, login, open_database, read, save

st.set_page_config(page_title="FitTrack", page_icon="⚡", layout="centered")
st.markdown("""<style>
.block-container{max-width:800px;padding-top:2.4rem}
[data-testid=stHeader]{background:transparent}
h1,h2,h3{letter-spacing:-.035em}
[data-testid=stMetric]{background:#191D25;border:1px solid #2a303b;border-radius:14px;padding:12px}
.brand{font-size:1.65rem;font-weight:850;font-style:italic;letter-spacing:-.05em}
.brand span{color:#c1fa6b;margin-right:.45rem}
.hero{min-height:175px;display:flex;align-items:center;padding:24px;border-radius:16px;
background:#191d25 center 48%/cover;font-size:clamp(1.7rem,5vw,2.6rem);font-weight:800;line-height:1.05}
.stButton button,.stFormSubmitButton button{min-height:44px;border-radius:10px}
[data-testid=stBaseButton-primary]{color:#101410}
.exercise-card{display:grid;grid-template-columns:minmax(0,1fr) clamp(72px,22vw,126px);
gap:14px;align-items:center;background:#191d25;border:1px solid #343c48;
border-left:3px solid #c1fa6b;border-radius:14px;padding:14px 14px 14px 16px}
.exercise-card .exercise-position{color:#c1fa6b;font-size:.78rem;font-weight:650;letter-spacing:.025em}
.exercise-card .exercise-name{margin:3px 0 5px;padding:0;color:#f5f5f5;
font-size:clamp(1.18rem,4vw,1.55rem);line-height:1.12;overflow-wrap:anywhere}
.exercise-card .exercise-target{margin:0;color:#d3d8e2;font-size:.9rem;overflow-wrap:anywhere}
.exercise-card .exercise-visual{aspect-ratio:1;border-radius:10px;background-color:#303745;
background-size:200% 200%;display:grid;place-items:center;color:#c1fa6b;
font-size:1.65rem;font-weight:700}

</style>""", unsafe_allow_html=True)

DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
MEALS = ("Breakfast", "Lunch", "Dinner", "Snack")
EXERCISE_ART = {
    "Weight and reps": "0% 0%",
    "Reps": "100% 0%",
    "Seconds": "100% 0%",
    "Distance and time": "0% 100%",
}
IST = ZoneInfo("Asia/Kolkata")
today = datetime.now(IST).date()
today_key = today.isoformat()


@st.cache_resource
def database():
    return open_database()


engine = database()


def brand():
    st.markdown('<div class="brand"><span>╱╱</span>FitTrack</div>', unsafe_allow_html=True)


def authenticate():
    with st.form("access"):
        username = st.text_input("Tester username").strip().lower()
        key = st.text_input("Access key", type="password")
        if st.form_submit_button("Open FitTrack", type="primary"):
            if login(engine, username, key):
                st.session_state.username = username
                st.rerun()
            st.error("Check your tester username and access key.")


brand()
if "username" not in st.session_state:
    st.title("Private testing")
    st.caption("Use the tester credentials you received.")
    authenticate()
    st.stop()

username = st.session_state.username
record = read(engine, username)
if record is None:
    del st.session_state.username
    st.rerun()
state, revision, seed_days = record


def commit():
    if save(engine, username, state, revision):
        st.rerun()
    st.error("This profile changed in another tab. Refresh and retry your last change.")
    st.stop()


def heading(title, caption=None):
    st.title(title)
    if caption:
        st.caption(caption)


def save_profile(form_key, skippable=False):
    with st.form(form_key):
        name = st.text_input("Display name", value=state["name"], max_chars=60)
        goal = st.text_input("Fitness goal (optional)", value=state["goal"], max_chars=120)
        location = st.selectbox("Training location", ["Both", "Home", "Gym"],
                                index=["Both", "Home", "Gym"].index(state["location"]))
        if st.form_submit_button("Save preferences", type="primary"):
            state.update(name=name.strip() or state["name"], goal=goal.strip(),
                         location=location, onboarded=True)
            commit()
    if skippable and st.button("Skip for now"):
        state["onboarded"] = True
        commit()


def duration(minutes):
    return f"{minutes // 60}h {minutes % 60:02}m"


def planned(day):
    return state.get("schedule", {}).get(day.isoformat(), state["plan"].get(str(day.weekday())))


def move_to(section):
    st.session_state.navigation = section
    if section == "Workout":
        st.session_state.workout_tab = "Track workout"


def home():
    heading(f"Hello, {state['name']}", today.strftime("%A, %d %B"))
    workout = planned(today)
    quotes = ("One set at a time.", "Build on your last session.", "Make time to move.")
    quote = quotes[today.toordinal() % len(quotes)] if workout else "Rest is part of the plan."
    photo = Path(__file__).with_name("assets") / "training.jpg"
    background = ""
    if photo.exists():
        data = base64.b64encode(photo.read_bytes()).decode()
        background = f'style="background-image:linear-gradient(90deg,#0d0f14e6,transparent),url(data:image/jpeg;base64,{data})"'
    st.markdown(f'<div class="hero" {background}>{escape(quote)}</div>', unsafe_allow_html=True)
    monday = today - timedelta(days=today.weekday())
    week = [monday + timedelta(days=n) for n in range(7)]
    st.caption("Your week")
    st.write(" · ".join(f"{d:%a} {'✓' if state['sessions'].get(d.isoformat(), {}).get('status') == 'Complete' else '●' if planned(d) else '–'}" for d in week))
    with st.container(border=True):
        st.subheader(workout["title"] if workout else "Today’s schedule")
        if workout:
            st.caption(f"{len(workout['exercises'])} exercises")
        st.button("Open workout", type="primary", on_click=move_to, args=("Workout",))
    meal_count = len(state["meals"].get(today_key, {}))
    sleep = state["sleep"].get(today_key)
    first, second = st.columns(2)
    first.metric("Meals logged", meal_count)
    second.metric("Water today", f"{sum(state['water'].get(today_key, [])):,} ml")
    first.metric("Last night", duration(sleep["minutes"]) if sleep else "—")
    second.metric("Energy", f"{sleep['energy']}/5" if sleep else "—")
    st.button("Log a meal", on_click=move_to, args=("Nutrition",))
    st.button("Log sleep", on_click=move_to, args=("Recovery",))


def merge_catalog(shared, custom):
    return {**shared, **custom}


def plan_editor():
    with st.expander("Start from a template"):
        template = st.selectbox("Editable starter plan", list(TEMPLATES))
        confirm = st.checkbox("Replace my current weekly plan", value=not bool(state["plan"]))
        if st.button("Use template", disabled=not confirm):
            state["plan"] = deepcopy(TEMPLATES[template])
            commit()
    day = st.selectbox("Edit day", DAYS, index=today.weekday())
    key = str(DAYS.index(day))
    current = state["plan"].get(key, {"title": "", "exercises": []})
    catalog = merge_catalog(EXERCISES, state["exercises"])
    with st.form(f"plan_{key}"):
        title = st.text_input("Workout name", value=current["title"], max_chars=80)
        selected = st.multiselect("Exercises in planned order", list(catalog),
                                  default=[row["name"] for row in current["exercises"]])
        submitted = st.form_submit_button("Save training day", type="primary")
    if submitted:
        if not title.strip() or not selected:
            st.error("Enter a workout name and select at least one exercise.")
        else:
            previous = {row["name"]: row for row in current["exercises"]}
            state["plan"][key] = dict(title=title.strip(), exercises=[
                previous.get(name, dict(name=name, kind=catalog[name], target="")) for name in selected
            ])
            commit()
    if current["exercises"]:
        with st.form(f"targets_{key}"):
            targets = [st.text_input(row["name"], value=row["target"], placeholder="3 × 10",
                                     max_chars=60) for row in current["exercises"]]
            if st.form_submit_button("Save exercise targets"):
                for row, target in zip(current["exercises"], targets):
                    row["target"] = target.strip()
                commit()
        if st.button("Set as rest day"):
            del state["plan"][key]
            commit()


def reschedule():
    with st.expander("Move a scheduled workout"):
        with st.form("reschedule"):
            source = st.date_input("Scheduled date", today)
            target = st.date_input("New date", today + timedelta(days=1), min_value=today)
            if st.form_submit_button("Move workout"):
                if source == target or not planned(source):
                    st.error("Choose two different dates and a scheduled workout to move.")
                elif source.isoformat() in state["sessions"] or target.isoformat() in state["sessions"]:
                    st.error("Choose dates without an existing workout log.")
                elif planned(target):
                    st.error("Choose a rest day to avoid overwriting another workout.")
                else:
                    moved = deepcopy(planned(source))
                    overrides = state.setdefault("schedule", {})
                    overrides[source.isoformat()] = None
                    overrides[target.isoformat()] = moved
                    commit()


def exercise_library():
    catalog = merge_catalog(EXERCISES, state["exercises"])
    query = st.text_input("Search exercises").strip().casefold()
    for name, kind in catalog.items():
        if query in name.casefold():
            st.write(f"**{name}** · {kind}")
    with st.form("custom_exercise"):
        name = st.text_input("Custom exercise name", max_chars=80).strip()
        kind = st.selectbox("Track", ["Weight and reps", "Reps", "Seconds", "Distance and time"])
        if st.form_submit_button("Add exercise"):
            if not name or name.casefold() in {item.casefold() for item in catalog}:
                st.error("Enter a unique exercise name.")
            else:
                state["exercises"][name] = kind
                commit()


def previous_sets(name, kind, current_day):
    for day, session in sorted(state["sessions"].items(), reverse=True):
        if day < current_day and session["status"] == "Complete":
            for exercise in session["exercises"]:
                if exercise["name"] == name and exercise["kind"] == kind and exercise["sets"]:
                    return exercise["sets"]
    return []


@st.fragment(run_every=1)
def rest_timer():
    until = st.session_state.get("rest_until")
    remaining = max(0, int(until - datetime.now(timezone.utc).timestamp())) if until else 0
    if remaining:
        st.info(f"Rest  {remaining // 60:02}:{remaining % 60:02}")
        longer, skip = st.columns(2)
        if longer.button("+15 sec"):
            st.session_state.rest_until += 15
            st.rerun(scope="fragment")
        if skip.button("End rest"):
            st.session_state.rest_until = None
            st.rerun(scope="fragment")
    elif until:
        st.caption("Rest complete")


@st.cache_data
def exercise_art():
    asset = Path(__file__).with_name("assets") / "exercise-equipment.jpg"
    return base64.b64encode(asset.read_bytes()).decode()


def exercise_card(row, index, count):
    name = row["name"]
    position = "100% 100%" if name == "Cycling" else EXERCISE_ART.get(row["kind"])
    if name in EXERCISES and position:
        visual = (
            '<div class="exercise-visual" aria-hidden="true" '
            f'style="background-image:url(data:image/jpeg;base64,{exercise_art()});'
            f'background-position:{position}"></div>'
        )
    else:
        visual = '<div class="exercise-visual" aria-hidden="true">◆</div>'
    target = row.get("target") or ""
    details = f"Target · {target}" if target else row["kind"]
    st.html(
        f'<section class="exercise-card" aria-label="Current exercise">'
        f'<div><div class="exercise-position">Exercise {index + 1} of {count}</div>'
        f'<h3 class="exercise-name">{escape(name)}</h3>'
        f'<p class="exercise-target">{escape(details)}</p></div>{visual}</section>'
    )


def live_workout(session, day_key):
    st.subheader(session["title"])
    if session["status"] == "Complete":
        st.success("Workout complete")
        st.write(f"{sum(len(row['sets']) for row in session['exercises'])} logged sets · {session['duration'] // 60} min")
        for row in session["exercises"]:
            st.write(f"**{row['name']}** · {row['status']} · {len(row['sets'])} sets")
        return
    pending = [index for index, row in enumerate(session["exercises"]) if row["status"] == "Pending"]
    if pending:
        exercises = session["exercises"]
        selection_key = f"exercise_{day_key}"
        index = st.session_state.get(selection_key)
        if index not in pending:
            index = pending[0]
            st.session_state[selection_key] = index
        exercise_card(exercises[index], index, len(exercises))
        if len(pending) > 1:
            with st.expander("Change exercise"):
                st.selectbox("Exercise", pending, format_func=lambda i: f"{i + 1}. {exercises[i]['name']}",
                             key=selection_key)
        row = exercises[index]
        mode = st.radio("Tracking mode", ["Quick", "Detailed"], horizontal=True, index=1)
        if mode == "Detailed":
            kind = row["kind"]
            previous = previous_sets(row["name"], kind, day_key)
            rep_or_time = kind in ("Seconds", "Distance and time")
            seed = previous[min(len(row["sets"]), len(previous) - 1)] if previous else {}
            if previous:
                load_label = "km" if kind == "Distance and time" else "kg"
                load_text = f" · {seed.get('load', 0):g} {load_label}" if kind in ("Weight and reps", "Distance and time") else ""
                st.caption(f"Last time · {seed['amount']} {'sec' if rep_or_time else 'reps'}{load_text}")
            for number, entry in enumerate(row["sets"], start=1):
                suffix = (f" · {entry['load']:g} kg" if kind == "Weight and reps" else
                          f" · {entry['load']:g} km" if kind == "Distance and time" else "")
                st.write(f"Set {number} · {entry['amount']} {'sec' if rep_or_time else 'reps'}{suffix}")
            with st.form(f"set_{day_key}_{index}_{len(row['sets'])}"):
                amount = st.number_input("Seconds" if rep_or_time else "Reps", 1, 86400 if rep_or_time else 999,
                                         int(seed.get("amount", 30 if rep_or_time else 10)))
                load = st.number_input("Distance (km)" if kind == "Distance and time" else "Weight (kg)",
                                       0.0, 999.0, float(seed.get("load", 0)), step=0.25) if kind in ("Weight and reps", "Distance and time") else 0
                if st.form_submit_button("Save set", type="primary"):
                    row["sets"].append(dict(amount=amount, load=load))
                    commit()
            if st.button("Start 60 sec rest"):
                st.session_state.rest_until = datetime.now(timezone.utc).timestamp() + 60
            rest_timer()
        with st.expander("Swap exercise"):
            catalog = merge_catalog(EXERCISES, state["exercises"])
            replacement = st.selectbox("Replacement", list(catalog), key=f"swap_{day_key}_{index}")
            if st.button("Apply swap", disabled=bool(row["sets"])):
                row.update(name=replacement, kind=catalog[replacement], target="")
                commit()
        done, skip = st.columns(2)
        if done.button("Complete exercise"):
            row["status"] = "Done"
            commit()
        if skip.button("Skip exercise"):
            row["status"] = "Skipped"
            commit()
    if st.button("Finish workout", type="primary", disabled=bool(pending)):
        session.update(status="Complete", duration=max(0, int(
            datetime.now(timezone.utc).timestamp() - session["started"])))
        commit()


def workout_page():
    heading("Workout")
    week, library, live = st.tabs(
        ["Weekly plan", "Exercise library", "Track workout"], key="workout_tab", on_change="rerun"
    )
    with week:
        monday = today - timedelta(days=today.weekday())
        for index, day in enumerate(DAYS):
            day_plan = planned(monday + timedelta(days=index))
            st.write(f"**{day}** · {day_plan['title'] if day_plan else 'Rest day'}")
        plan_editor()
        reschedule()
    with library:
        exercise_library()
    with live:
        day = st.date_input("Workout date", today, max_value=today)
        key = day.isoformat()
        session = state["sessions"].get(key)
        if session:
            live_workout(session, key)
        else:
            scheduled = planned(day)
            if not scheduled:
                available = list(state["plan"].values())
                if available:
                    scheduled = st.selectbox("Use a different planned workout today", available,
                                             index=None, format_func=lambda item: item["title"])
            if st.button("Start workout", type="primary", disabled=not scheduled):
                state["sessions"][key] = dict(title=scheduled["title"], status="In progress",
                                              duration=0, started=datetime.now(timezone.utc).timestamp(),
                                              exercises=[dict(**row, status="Pending", sets=[])
                                                         for row in scheduled["exercises"]])
                commit()


def nutrition():
    heading("Nutrition", "Indian food diary · nutrition values vary by recipe and portion.")
    day = st.date_input("Diary date", today, max_value=today)
    key = day.isoformat()
    daily = state["meals"].get(key, {})
    summary = totals(daily)
    first, second = st.columns(2)
    first.metric("Calories", f"{summary['kcal']:,.0f} kcal")
    second.metric("Protein", f"{summary['protein']:.1f} g")
    first.metric("Carbs", f"{summary['carbs']:.1f} g")
    second.metric("Fat", f"{summary['fat']:.1f} g")

    diary, custom, hydration = st.tabs(["Meals", "My foods", "Water"], key="nutrition_tab", on_change="rerun")
    with diary:
        category = st.selectbox("Meal", MEALS)
        foods = merge_catalog(FOODS, state["foods"])
        diet = st.selectbox("Filter foods", ["All", "Vegetarian", "Non-vegetarian"])
        names = [name for name, portion in foods.items() if diet == "All" or portion["diet"] == diet]
        if names:
            with st.form("log_food"):
                name = st.selectbox("Search food", names,
                                    format_func=lambda item: f"{item} · {foods[item]['unit']}")
                quantity = st.number_input("Servings", 0.05, 100.0, 1.0, step=0.25)
                if st.form_submit_button("Log food", type="primary"):
                    state["meals"].setdefault(key, {}).setdefault(category, []).append(
                        meal_item(name, foods[name], quantity))
                    commit()
        for label, items in daily.items():
            with st.expander(f"{label} · {len(items)} items", expanded=label == category):
                for index, item in enumerate(items):
                    with st.form(f"meal_{key}_{label}_{index}"):
                        st.write(f"**{item['name']}** · {item['unit']}")
                        quantity = st.number_input("Servings", 0.05, 100.0, float(item["quantity"]), step=0.25)
                        left, right = st.columns(2)
                        if left.form_submit_button("Update"):
                            item["quantity"] = quantity
                            commit()
                        if right.form_submit_button("Remove"):
                            items.pop(index)
                            if not items:
                                del daily[label]
                            commit()
        with st.expander("Meal templates"):
            with st.form("new_meal_template"):
                name = st.text_input("Template name", max_chars=80).strip()
                if st.form_submit_button("Save selected meal as template", disabled=not daily.get(category)):
                    if not name or name in state["templates"]:
                        st.error("Enter a unique template name.")
                    else:
                        state["templates"][name] = deepcopy(daily[category])
                        commit()
            if state["templates"]:
                name = st.selectbox("Saved meal", list(state["templates"]))
                if st.button("Add template to selected meal"):
                    state["meals"].setdefault(key, {}).setdefault(category, []).extend(
                        deepcopy(state["templates"][name]))
                    commit()
    with custom:
        with st.form("custom_food"):
            name = st.text_input("Food name", max_chars=80).strip()
            unit = st.text_input("Serving description", placeholder="1 bowl (150 g)", max_chars=80).strip()
            diet = st.selectbox("Diet", ["Vegetarian", "Non-vegetarian"])
            kcal = st.number_input("Calories per serving", 0.0, 10000.0, step=1.0)
            protein = st.number_input("Protein (g)", 0.0, 1000.0)
            carbs = st.number_input("Carbs (g)", 0.0, 1000.0)
            fat = st.number_input("Fat (g)", 0.0, 1000.0)
            if st.form_submit_button("Save custom food"):
                if not name or not unit or name.casefold() in {item.casefold() for item in foods}:
                    st.error("Enter a unique food name and describe one serving.")
                else:
                    state["foods"][name] = dict(unit=unit, kcal=kcal, protein=protein,
                                                carbs=carbs, fat=fat, diet=diet)
                    commit()
        for name, portion in state["foods"].items():
            st.write(f"**{name}** · {portion['unit']}")
    with hydration:
        entries = state["water"].get(key, [])
        st.metric("Water logged", f"{sum(entries):,} ml")
        for column, amount in zip(st.columns(3), (100, 250, 500)):
            if column.button(f"+{amount} ml"):
                state["water"].setdefault(key, []).append(amount)
                commit()
        with st.form("water"):
            amount = st.number_input("Custom amount (ml)", 1, 5000, 250)
            if st.form_submit_button("Log water"):
                state["water"].setdefault(key, []).append(amount)
                commit()
        if entries and st.button("Undo last water entry"):
            entries.pop()
            commit()


def recovery():
    heading("Recovery")
    day = st.date_input("Wake date", today, max_value=today)
    key = day.isoformat()
    logged = state["sleep"].get(key)
    values = logged or dict(bed="22:30", wake="06:00", awake=0, quality=3, energy=3,
                            soreness="None", notes="")
    if logged:
        st.metric("Estimated time asleep", duration(logged["minutes"]))
    with st.form(f"sleep_{key}"):
        st.subheader("Sleep and daily check-in")
        bed = st.time_input("Bedtime", time.fromisoformat(values["bed"]))
        same_day = st.checkbox("Bedtime was on the wake date", value=values.get("same_day", False))
        wake = st.time_input("Wake time", time.fromisoformat(values["wake"]))
        awake = st.number_input("Minutes awake overnight", 0, 720, values["awake"])
        quality = st.slider("Sleep quality", 1, 5, values["quality"])
        energy = st.slider("Energy", 1, 5, values["energy"])
        levels = ["None", "Mild", "Moderate", "High"]
        soreness = st.select_slider("Soreness", options=levels, value=values["soreness"])
        notes = st.text_area("Notes (optional)", values["notes"], max_chars=500)
        if st.form_submit_button("Save check-in", type="primary"):
            minutes = (datetime.combine(day, wake) - datetime.combine(
                day if same_day else day - timedelta(days=1), bed)).total_seconds() / 60
            if not 0 < minutes <= 1440 or awake >= minutes:
                st.error("Check the bedtime, wake time and minutes awake.")
            else:
                state["sleep"][key] = dict(bed=bed.strftime("%H:%M"), wake=wake.strftime("%H:%M"),
                                           awake=awake, same_day=same_day, minutes=int(minutes - awake),
                                           quality=quality, energy=energy, soreness=soreness,
                                           notes=notes.strip())
                commit()
    recent = {key: value["minutes"] / 60 for key, value in state["sleep"].items()
              if (today - timedelta(days=6)).isoformat() <= key <= today_key}
    if recent:
        st.subheader("Last seven days")
        show_line(recent, "Hours asleep")


def show_line(series, label):
    import pandas as pd
    frame = pd.DataFrame({"Day": list(sorted(series)), label: [series[key] for key in sorted(series)]})
    st.line_chart(frame, x="Day", y=label, color="#C1FA6B", height=220)


def progress():
    heading("Progress")
    window = st.radio("History window", [7, 30, 90], horizontal=True, format_func=lambda n: f"{n} days")
    since = (today - timedelta(days=window - 1)).isoformat()
    sessions = {day: session for day, session in state["sessions"].items()
                if day >= since and session["status"] == "Complete"}
    first, second = st.columns(2)
    first.metric("Workouts", len(sessions))
    second.metric("Time active", duration(sum(item["duration"] for item in sessions.values()) // 60))
    if not sessions:
        st.info("Complete a workout to start seeing your training history.")
    history = {}
    for day, session in sorted(sessions.items()):
        for exercise in session["exercises"]:
            if exercise["kind"] == "Weight and reps" and exercise["sets"]:
                stats = history.setdefault(exercise["name"], {})
                stats[day] = max(stats.get(day, 0), max(row["load"] for row in exercise["sets"]))
    if history:
        exercise = st.selectbox("Exercise progression", sorted(history))
        show_line(history[exercise], "Heaviest set (kg)")
    sleep = {day: value["minutes"] / 60 for day, value in state["sleep"].items() if day >= since}
    water = {day: sum(values) for day, values in state["water"].items() if day >= since and values}
    if sleep:
        show_line(sleep, "Hours asleep")
    if water:
        show_line(water, "Water logged (ml)")
    if sessions:
        st.subheader("Workout history")
        for day, session in sorted(sessions.items(), reverse=True):
            with st.expander(f"{day} · {session['title']}"):
                for row in session["exercises"]:
                    st.write(f"**{row['name']}** · {row['status']} · {len(row['sets'])} sets")


def profile():
    heading("Profile", f"Private tester · {username}")
    save_profile("profile")
    with st.form("feedback"):
        st.subheader("Give feedback")
        category = st.selectbox("Category", ["Usability", "Bug", "Suggestion", "Other"])
        rating = st.slider("Overall experience", 1, 5, 4)
        notes = st.text_area("What happened?", max_chars=1500).strip()
        if st.form_submit_button("Send feedback"):
            if not notes:
                st.error("Enter a short comment.")
            else:
                state["feedback"].append(dict(date=today_key, category=category, rating=rating, notes=notes))
                st.session_state.flash = "Feedback saved."
                commit()
    if seed_days:
        with st.expander("Restore fictional history"):
            confirmed = st.checkbox("Replace all current fitness data in this demo profile")
            if st.button("Reset demo data", disabled=not confirmed):
                replacement = initial_state(state["name"], seed_days, today)
                replacement["feedback"] = state["feedback"]
                state.clear()
                state.update(replacement)
                commit()
    if st.button("Sign out"):
        st.session_state.clear()
        st.rerun()


if not state["onboarded"]:
    heading("Welcome to FitTrack")
    save_profile("onboarding", skippable=True)
else:
    if message := st.session_state.pop("flash", None):
        st.success(message)
    pages = {"Home": home, "Workout": workout_page, "Nutrition": nutrition,
             "Recovery": recovery, "Progress": progress, "Profile": profile}
    section = st.radio("FitTrack navigation", list(pages), horizontal=True,
                       label_visibility="collapsed", key="navigation")
    pages[section]()
