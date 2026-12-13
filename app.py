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

    load_dotenv()
    return duckdb, mo, os, pd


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

    mo.vstack([
        mo.md("Choose the first leg of your trip."),
        city_input,
        start_input,
        end_input,
        trip_input,
    ])
    return city_input, connection, end_input, start_input, trip_input


@app.cell
def _(city_input, connection, end_input, mo, pd, start_input):
    itinerary_dates = pd.date_range(start=start_input.value, end=end_input.value)
    itinerary = pd.DataFrame({
        "city_name": [city_input.value] * len(itinerary_dates),
        "date": itinerary_dates,
    })

    # The itinerary is the first table in the join. It has one row per date.
    itinerary_count = len(itinerary)

    # User values are parameters: ? protects the query and keeps names out of SQL text.
    city_rows = connection.execute(
        """
        SELECT city_id, city_name, state, latitude, longitude
        FROM Cities
        WHERE city_name = ?
        """,
        [city_input.value],
    ).fetchdf()

    city_join_count = len(itinerary.merge(city_rows, on="city_name", how="inner"))

    month_day_rows = [date.strftime("%m-%d") for date in itinerary_dates]
    placeholders = ",".join(["?" for _ in month_day_rows])

    result = connection.execute(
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
                ROUND(AVG(w.snowfall_sum),1) AS snowfall_sum,
                COUNT(*) AS years_of_data
            FROM Cities AS c
            JOIN Daily_Weather AS w ON c.city_id = w.city_id
            WHERE c.city_name = ?
              AND strftime(w.date, '%m-%d') IN ({placeholders})
            GROUP BY c.city_name, strftime(w.date, '%m-%d')
        )
        -- weather_code joins to Weather_Codes to turn the number into a description
        SELECT daily_summary.*, wc.description AS weather_description
        FROM daily_summary
        LEFT JOIN Weather_Codes AS wc ON daily_summary.weather_code = wc.weather_code
        ORDER BY month_day
        """,
        [city_input.value] + month_day_rows,
    ).fetchdf()

    # The result can cover only dates that exist in the ten-year historical database.
    mo.vstack([
        mo.md(
            f"**Before join:** {itinerary_count} itinerary rows.  "
            f"**After city join:** {city_join_count} rows.  "
            f"**After weather join:** {len(result)} rows."
        ),
        mo.md("**Join explanation:** Itinerary data joins to Cities on `city_name` to obtain `city_id`. `city_id` then joins to Daily_Weather, bringing in the weather for each date."),
        mo.ui.table(result) if len(result) else mo.md("No historical rows match these exact dates."),
    ])
    return (result,)


@app.cell
def _(mo, os, result, trip_input):
    packing_text = ""

    if trip_input.value and len(result) and os.getenv("OPENAI_API_KEY"):
        from openai import OpenAI

        # This AI step sends the weather summary and trip intention to the model.
        # The model is asked only for practical packing items, not medical advice.
        weather_summary = result.to_string(index=False)
        client = OpenAI()
        response = client.chat.completions.create(
            model="gpt-4.1-mini",
            messages=[
                {
                    "role": "system",
                    "content": "Create a concise packing list from the supplied historical weather and trip intention. Return broad categories and item types, and say when an item is conditional.",
                },
                {
                    "role": "user",
                    "content": f"Trip intention: {trip_input.value}\n\nHistorical weather:\n{weather_summary}",
                },
            ],
        )
        packing_text = response.choices[0].message.content

    if not trip_input.value:
        ai_output = mo.md("Enter a trip intention to prepare the AI packing recommendation.")
    elif len(result) == 0:
        ai_output = mo.md("Weather rows are needed before the AI packing recommendation can be created.")
    elif not os.getenv("OPENAI_API_KEY"):
        ai_output = mo.md("Set OPENAI_API_KEY in `.env` to enable the AI packing recommendation.")
    else:
        ai_output = mo.md(f"## Packing recommendation\n\n{packing_text}")

    ai_output
    return


if __name__ == "__main__":
    app.run()
