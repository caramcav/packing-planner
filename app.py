import marimo

__generated_with = "0.25.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import os

    import duckdb
    import marimo as mo
    import pandas as pd
    from dotenv import load_dotenv

    import altair as alt

    load_dotenv()
    None
    return alt, duckdb, load_dotenv, mo, os, pd


@app.cell
def _(duckdb, mo):
    mo.md("# Weather-Based Packing Planner")

    connection = duckdb.connect("db/database.duckdb", read_only=True)
    city_names = connection.execute(
        "SELECT city_name FROM Cities ORDER BY city_name"
    ).fetchdf()["city_name"].tolist()

    city_input = mo.ui.dropdown(options=city_names, value=city_names[0], label="City")
    start_input = mo.ui.date(value="2026-06-01", label="Start date")
    end_input = mo.ui.date(value="2026-06-05", label="End date")
    trip_input = mo.ui.text_area(
        label="What is the intention of your trip?",
        value="",
        placeholder="For example: hiking, work meetings, or a beach vacation",
    )
    second_leg_checkbox = mo.ui.checkbox(label="Add a second leg?", value=False)

    mo.vstack([
        mo.md("Choose the first leg of your trip."),
        city_input,
        start_input,
        end_input,
        trip_input,
        second_leg_checkbox
    ])
    return (
        city_input,
        city_names,
        connection,
        end_input,
        second_leg_checkbox,
        start_input,
        trip_input,
    )


@app.cell
def _(city_names, mo):
    second_city_input = mo.ui.dropdown(options=city_names, value=city_names[0], label="City (leg 2)")
    second_start_input = mo.ui.date(value="2026-06-06", label="Start date (leg 2)")
    second_end_input = mo.ui.date(value="2026-06-10", label="End date (leg 2)")

    mo.vstack([
        mo.md("Second leg (only used if the checkbox above is checked)."),
        second_city_input,
        second_start_input,
        second_end_input,
    ])
    return second_city_input, second_end_input, second_start_input


@app.cell
def _(
    city_input,
    connection,
    end_input,
    mo,
    pd,
    second_city_input,
    second_end_input,
    second_leg_checkbox,
    second_start_input,
    start_input,
):
    # Collect leg 1, and leg 2 only if the checkbox is checked
    legs = [{"city": city_input.value, "start": start_input.value, "end": end_input.value}]
    if second_leg_checkbox.value:
        legs.append({"city": second_city_input.value, "start": second_start_input.value, "end": second_end_input.value})

    itinerary_frames = []
    result_frames = []
    itinerary_count = 0
    city_join_count = 0

    for leg in legs:
        leg_dates = pd.date_range(start=leg["start"], end=leg["end"])
        leg_itinerary = pd.DataFrame({
            "city_name": [leg["city"]] * len(leg_dates),
            "date": leg_dates,
        })
        itinerary_frames.append(leg_itinerary)
        itinerary_count += len(leg_itinerary)

        city_rows = connection.execute(
            "SELECT city_id, city_name, state, latitude, longitude FROM Cities WHERE city_name = ?",
            [leg["city"]],
        ).fetchdf()
        city_join_count += len(leg_itinerary.merge(city_rows, on="city_name", how="inner"))

        month_day_rows = [date.strftime("%m-%d") for date in leg_dates]
        placeholders = ",".join(["?" for _ in month_day_rows])

        leg_result = connection.execute(
            f"""
            WITH daily_summary AS (
                SELECT
                    c.city_name,
                    strftime(w.date, '%m-%d') AS month_day,
                    MODE(w.weather_code) AS weather_code,
                    ROUND(AVG(w.temperature_2m_min), 1) AS temperature_2m_min,
                    ROUND(AVG(w.temperature_2m_max), 1) AS temperature_2m_max,
                    ROUND(AVG(w.apparent_temperature_min), 1) AS apparent_temperature_min,
                    ROUND(AVG(w.apparent_temperature_max), 1) AS apparent_temperature_max,
                    ROUND(AVG(w.precipitation_sum), 1) AS precipitation_sum,
                    ROUND(AVG(w.snowfall_sum), 1) AS snowfall_sum,
                    COUNT(*) AS years_of_data
                FROM Cities AS c
                JOIN Daily_Weather AS w ON c.city_id = w.city_id
                WHERE c.city_name = ?
                  AND strftime(w.date, '%m-%d') IN ({placeholders})
                GROUP BY c.city_name, strftime(w.date, '%m-%d')
            )
            SELECT daily_summary.*, wc.description AS weather_description
            FROM daily_summary
            LEFT JOIN Weather_Codes AS wc ON daily_summary.weather_code = wc.weather_code
            ORDER BY month_day
            """,
            [leg["city"]] + month_day_rows,
        ).fetchdf()
        result_frames.append(leg_result)

    itinerary = pd.concat(itinerary_frames, ignore_index=True)
    result = pd.concat(result_frames, ignore_index=True)

    mo.vstack([
        mo.md(
            f"**Before join:** {itinerary_count} itinerary rows.  "
            f"**After city join:** {city_join_count} rows.  "
            f"**After weather join:** {len(result)} rows."
        ),
        mo.md("**Join explanation:** Each leg's itinerary joins to Cities on `city_name` to obtain `city_id`. `city_id` then joins to Daily_Weather, bringing in the weather for each date."),
        mo.ui.table(result) if len(result) else mo.md("No historical rows match these exact dates."),
    ])
    return (result,)


@app.cell
def _(alt, result):
    # Reshape result so min and max temps are stacked into one column, labeled by type.
    # This lets a single scatterplot show both min and max points, colored differently.
    temps_long = result.melt(
        id_vars=["city_name", "month_day", "weather_description"],
        value_vars=["temperature_2m_min", "temperature_2m_max"],
        var_name="temp_type",
        value_name="temperature",
    )

    scatter = alt.Chart(temps_long).mark_circle(size=80, opacity=0.8).encode(
        x=alt.X("month_day:N", title="Date (MM-DD)"),
        y=alt.Y("temperature:Q", title="Temperature (\u00b0F)"),
        color=alt.Color("temp_type:N", title="Min/Max"),
        shape=alt.Shape("city_name:N", title="City"),
        tooltip=["city_name", "month_day", "temp_type", "temperature"],
    ).properties(title="Average Min/Max Temperatures by Day", width=600, height=300)

    # One box per day per city, colored by the most common weather description.
    weather_boxes = alt.Chart(result).mark_rect().encode(
        x=alt.X("month_day:N", title="Date (MM-DD)"),
        y=alt.Y("city_name:N", title="City"),
        color=alt.Color("weather_description:N", title="Weather"),
        tooltip=["city_name", "month_day", "weather_description"],
    ).properties(title="Most Likely Weather", width=600, height=100)

    # Rainfall = total precipitation minus the snow portion, but never below zero.
    rainfall_sum = result["precipitation_sum"] - result["snowfall_sum"]
    rainfall_sum = rainfall_sum.clip(lower=0)
    precip_source = result.assign(rainfall_sum=rainfall_sum)

    # Reshape precip_source so rain and snow are stacked into one column, labeled by type.
    precip_long = precip_source.melt(
        id_vars=["city_name", "month_day"],
        value_vars=["rainfall_sum", "snowfall_sum"],
        var_name="precip_type",
        value_name="amount",
    )

    precip_chart = alt.Chart(precip_long).mark_bar().encode(
        x=alt.X("month_day:N", title="Date (MM-DD)"),
        y=alt.Y("amount:Q", title="Avg precipitation (mm)", stack=None),
        color=alt.Color(
            "precip_type:N",
            title="Rain vs. Snow",
            scale=alt.Scale(domain=["rainfall_sum", "snowfall_sum"], range=["#1f77b4", "#7f7f7f"]),
        ),
        xOffset="precip_type:N",
        tooltip=["city_name", "month_day", "precip_type", "amount"],
    ).properties(title="Average Rain and Snow by Day", width=600, height=200)

    alt.vconcat(scatter, weather_boxes, precip_chart).resolve_scale(color="independent")
    return


@app.cell
def _(load_dotenv, mo, os):
    _env_file = mo.notebook_dir() / ".env"
    _gitignore = mo.notebook_dir() / ".gitignore"

    if not os.environ.get("OPENROUTER_API_KEY"):
        mo.stop(
            not _gitignore.exists() or ".env" not in _gitignore.read_text().split(),
            "Add the line .env to .gitignore in the root folder and commit it, as step 2 describes.",
        )
        mo.stop(not _env_file.exists(), "Make .env in the root folder, as step 3 describes.")
        load_dotenv(_env_file, override=True)

    mo.stop(
        not os.environ.get("OPENROUTER_API_KEY"),
        "Add the line to .env, as step 3 describes.",
    )

    load_dotenv(_env_file, override=True)
    mo.stop(
        not os.environ.get("OPENROUTER_API_KEY"),
        "Add the line to .env, as step 3 describes.",
    )
    import anthropic

    MODEL = "deepseek/deepseek-v4.1-flash-1017"
    client = anthropic.Anthropic(
        api_key=os.environ["OPENROUTER_API_KEY"],
        base_url="https://openrouter.ai/api",
    )
    "The client is ready."
    return MODEL, client


@app.cell
def _(MODEL, client, mo, os, result, trip_input):
    packing_text = ""

    if trip_input.value and len(result) and os.environ.get("OPENROUTER_API_KEY"):
        # Sends the weather summary and trip intention to the model.
        weather_summary = result.to_string(index=False)
        response = client.messages.create(
            model=MODEL,
            max_tokens=1024,
            system="Create a concise packing list from the supplied historical weather and trip intention. Return broad categories and item types, and say when an item is conditional.",
            messages=[
                {
                    "role": "user",
                    "content": f"Trip intention: {trip_input.value}\n\nHistorical weather:\n{weather_summary}",
                },
            ],
        )
        # Reasoning models like this one return multiple block types (e.g. ThinkingBlock); we find the TextBlock.
        for _block in response.content:
            if _block.type == "text":
                packing_text = _block.text
                break

    if not trip_input.value:
        ai_output = mo.md("Enter a trip intention to prepare the AI packing recommendation.")
    elif len(result) == 0:
        ai_output = mo.md("Weather rows are needed before the AI packing recommendation can be created.")
    elif not os.environ.get("OPENROUTER_API_KEY"):
        ai_output = mo.md("Set OPENROUTER_API_KEY in `.env` to enable the AI packing recommendation.")
    else:
        ai_output = mo.md(f"## Packing recommendation\n\n{packing_text}")

    ai_output
    return


if __name__ == "__main__":
    app.run()
