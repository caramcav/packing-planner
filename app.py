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

    from datetime import timedelta

    return alt, duckdb, load_dotenv, mo, os, pd, timedelta


@app.cell
def _(mo):
    mo.Html("""
    <style>
    .marimo-app {
        background: linear-gradient(180deg, #4A90D9 0%, #A8D8F0 45%, #F5FAFF 100%);
        min-height: 100vh;
    }
    </style>
    """)
    return


@app.cell
def _(mo):
    mo.Html("""
    <div style="background-color:#003459; padding:28px 20px; border-radius:12px; text-align:center; margin-bottom:12px;">
        <h1 style="color:#F5FAFF; margin:0; font-size:2.2em;">Pack Smarter, Not Longer</h1>
        <p style="color:#A8D8F0; margin:8px 0 0 0; font-size:1.1em;">Your personalized, weather-powered packing list — ready before you even open your suitcase.</p>
    </div>
    """)
    return


@app.cell
def _(duckdb, mo):
    #Create user interface, including buttons for adding details for trip (dates and cities)

    mo.md("# Weather-Based Packing Planner")

    connection = duckdb.connect("db/database.duckdb", read_only=True)
    city_names = connection.execute(
        "SELECT city_name FROM Cities ORDER BY city_name"
    ).fetchdf()["city_name"].tolist()

    city_input = mo.ui.dropdown(options=city_names, value=None, label="City")
    start_input = mo.ui.date(value=None, label="Start date")
    trip_input = mo.ui.text_area(
        label="What is the intention of your trip?",
        value="",
        placeholder="For example: hiking, work meetings, or a beach vacation",
    )
    second_leg_checkbox = mo.ui.checkbox(label="Add a second leg?", value=False)
    return (
        city_input,
        city_names,
        connection,
        second_leg_checkbox,
        start_input,
        trip_input,
    )


@app.cell
def _(city_input, mo, second_leg_checkbox, start_input, timedelta, trip_input):
    leg1_default_end = start_input.value + timedelta(days=1) if start_input.value else None
    end_input = mo.ui.date(value=leg1_default_end, label="End date")

    mo.Html(f"""
    <div style="background-color:#eaf4fc; padding:16px; border-radius:12px;">
    {mo.vstack([
        mo.md("**Choose the first leg of your trip.**"),
        city_input,
        start_input,
        end_input,
        trip_input,
        second_leg_checkbox,
    ])}
    </div>
    """)
    return (end_input,)


@app.cell
def _(city_names, mo):
    second_city_input = mo.ui.dropdown(options=city_names, value=None, label="City (leg 2)")
    second_start_input = mo.ui.date(value=None, label="Start date (leg 2)")

    return second_city_input, second_start_input


@app.cell
def _(
    mo,
    second_city_input,
    second_leg_checkbox,
    second_start_input,
    timedelta,
):
    leg2_default_end = second_start_input.value + timedelta(days=1) if second_start_input.value else None
    second_end_input = mo.ui.date(value=leg2_default_end, label="End date (leg 2)")

    if second_leg_checkbox.value:
        second_leg_display = mo.Html(f"""
    <div style="background-color:#eaf4fc; padding:16px; border-radius:12px;">
    {mo.vstack([
        mo.md("**Choose the second leg of your trip.**"),
        second_city_input,
        second_start_input,
        second_end_input,
    ])}
    </div>
    """)
    else:
        second_leg_display = mo.md("")

    second_leg_display
    return (second_end_input,)


@app.cell
def _(mo):
    submit_button = mo.ui.run_button(label="Ready to travel!")
    submit_button
    return (submit_button,)


@app.cell
def sqlcell(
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
    submit_button,
):
    #Prevent the SQL query from running prior to button being clicked
    mo.stop(not submit_button.value, mo.md("Click **Ready to Travel!** above to get a prediction of trip weather and recommended packing list."))

    missing_leg1 = not city_input.value or not start_input.value or not end_input.value
    missing_leg2 = second_leg_checkbox.value and (not second_city_input.value or not second_start_input.value or not second_end_input.value)
    mo.stop(missing_leg1 or missing_leg2, mo.md("Please fill in city and dates for every leg before submitting."))
    invalid_leg1 = end_input.value <= start_input.value
    invalid_leg2 = second_leg_checkbox.value and second_end_input.value <= second_start_input.value
    mo.stop(invalid_leg1 or invalid_leg2, mo.md("End date must be after start date for each leg."))

    # Collect leg 1, and leg 2 only if the checkbox is checked
    legs = [{"city": city_input.value, "start": start_input.value, "end": end_input.value}]
    if second_leg_checkbox.value:
        legs.append({"city": second_city_input.value, "start": second_start_input.value, "end": second_end_input.value})

    #Creates empty lists that will hold results of SQL query
    result_frames = []

    #For loop that loops through both legs. It starts by converting the date range to a list of each date, month/date without the year, that the itinerary covers. Then it adds placeholders with the correct number of ? that are required in the query to prevent SQL insertion. 
    for leg in legs:
        leg_dates = pd.date_range(start=leg["start"], end=leg["end"])
        month_day_rows = [date.strftime("%m-%d") for date in leg_dates]
        placeholders = ",".join(["?" for _ in month_day_rows])

     #leg_result is function that calls SQL query. The first input is the query, and the second input is a concatenated list of the relevant information- the city and each of the dates for one of the legs. This list will be added to the ?s in the query in the order they appear.
    
    #The first SQL query combines the cities/dates with the averaged weather data(including the mode for weather code) from the past ten years. This is possible since the month_days do not include the year, so all ten years in the data set will be selected as part of the query. Daily weather is joined on the Cities table using the city ID, and the relevant city name and dates are added using the inputted list. The results are grouped by city name and date, so the result of that query is one line per date for that leg of the trip. The weather description table is then joined on that "daily summary" table to add the description of the most likely weather code. A left join is used here to prevent the code from deleting the row if there wasn't a matching weather code in the weather code table. The output of the query is appended to the result_frames table, and if there's a second leg the loop will execute a second time for that leg. 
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

    #fetchdf()- returns results as pandas dataframe instead of another format

    result = pd.concat(result_frames, ignore_index=True)
    return (result,)


@app.cell
def _(connection, mo, result):
    mo.stop(mo.app_meta().mode == "run")

    #add function for rounding the same way as SQL when running python loops 
    from decimal import Decimal, ROUND_HALF_UP

    def round_half_up(value, digits):
        return float(Decimal(str(value)).quantize(Decimal("0." + "0" * digits), rounding=ROUND_HALF_UP))
    
    # Test to confirm numbers are correct for first day/city of the itinerary
    check_row = result.iloc[0]
    check_city = check_row["city_name"]
    check_month_day = check_row["month_day"]

    # Get this city's id
    city_id_row = connection.execute(
        "SELECT city_id FROM Cities WHERE city_name = ?", [check_city]
    ).fetchdf()
    check_city_id = int(city_id_row["city_id"][0])

    # Pull every year's raw data for that same month-day, for that city
    raw_rows = connection.execute(
        "SELECT temperature_2m_min, temperature_2m_max, apparent_temperature_min, "
        "apparent_temperature_max, precipitation_sum, snowfall_sum "
        "FROM Daily_Weather WHERE city_id = ? AND strftime(date, '%m-%d') = ?",
        [check_city_id, check_month_day],
    ).fetchdf()

    # Columns that the SQL query averages and rounds to 1 decimal
    columns_to_check = [
        "temperature_2m_min",
        "temperature_2m_max",
        "apparent_temperature_min",
        "apparent_temperature_max",
        "precipitation_sum",
        "snowfall_sum",
    ]

    print("City / day checked:", check_city, check_month_day)
    print("Years of data found:", len(raw_rows))
    print()

    all_match = True
    for column in columns_to_check:
        total = 0
        count = 0
        for value in raw_rows[column]:
            total += value
            count += 1

        manual_average = round_half_up(total / count, 1)
        sql_average = check_row[column]
        column_match = manual_average == sql_average

        if not column_match:
            all_match = False

        print(column)
        print("  Manual loop average:", manual_average)
        print("  SQL query average:  ", sql_average)
        print("  Match:", column_match)

    print(all_match)
    return


@app.cell
def _():
    weather_icons = {
        "clear": "☀️",
        "sun": "☀️",
        "cloud": "⛅",
        "overcast": "☁️",
        "fog": "🌫️",
        "drizzle": "🌦️",
        "rain": "🌧️",
        "snow": "❄️",
        "thunderstorm": "⛈️",
    }

    def get_weather_icon(description):
        description_lower = description.lower()
        for keyword in weather_icons:
            if keyword in description_lower:
                return weather_icons[keyword]
        return "🌡️"

    return (get_weather_icon,)


@app.cell
def _(mo, result):
    mo.stop(len(result) == 0)

    mo.md("""
    <h2 style="background-color:#7594AA; color:#eaf4fc; text-align:center; padding:10px; border-radius:8px;">Daily Weather Snapshot</h2>
    """)
    return


@app.cell
def _(get_weather_icon, mo, result):
    day_cards = []

    for _, row in result.iterrows():
        icon = get_weather_icon(row["weather_description"])
        card_html = f"""
        <div style="background-color:white; border-radius:12px; padding:14px; width:140px;
                    box-shadow:0 2px 6px rgba(0,0,0,0.15); text-align:center; margin:6px;">
            <div style="font-weight:bold; font-size:0.9em;">{row['city_name']}</div>
            <div style="color:#555; font-size:0.85em;">{row['month_day']}</div>
            <div style="font-size:2em; margin:6px 0;">{icon}</div>
            <div style="font-size:0.85em; color:#333;">{row['weather_description']}</div>
            <div style="font-size:1.1em; font-weight:bold; margin-top:4px;">
               {row['temperature_2m_min']}°F / {row['temperature_2m_max']}°F
            </div>
            <div style="font-size:0.75em; color:#666; margin-top:4px;">
                Precip: {row['precipitation_sum']} mm
            </div>
        </div>
        """
        day_cards.append(card_html)

    mo.Html(f"""
    <div style="display:flex; flex-wrap:wrap; justify-content:center;">
    {''.join(day_cards)}
    </div>
    """)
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

    _status = "The client is ready."
    return MODEL, client


@app.cell
def ai_trip_intention(MODEL, client):
    #Creating list of overall categories for trips that AI model will classify via classify_trip function
    TRIP_CATEGORIES = ["beach", "business", "hiking", "winter_sports", "sightseeing", "wedding","family","other"]

    def classify_trip(trip_intention):
        category_list = ", ".join(TRIP_CATEGORIES)
        response = client.messages.create(
            model=MODEL,
            max_tokens=1000,
            system=f"Reply with one or more comma-separated words from this list, and nothing else: {category_list}.",
            messages=[
                {"role": "user", "content": f"Trip intention: {trip_intention}"},
            ],
        )
        text = ""
        for block in response.content:
            if block.type == "text":
                text = block.text.strip().lower()
                break
        #print("RAW MODEL REPLY:", text)   # add this line temporarily, use to check raw output of categorization

        categories = []
        for word in text.split(","):
            word = word.strip()
            if word in TRIP_CATEGORIES:
                categories.append(word)

        non_other = []
        for c in categories:
            if c != "other":
                non_other.append(c)

        if non_other:
            categories = non_other
        elif not categories:
            categories = ["other"]

        return categories

    return TRIP_CATEGORIES, classify_trip


@app.cell
def _(mo, packing_text):
    mo.md("_Please wait as the agent prepares your personalized packing list..._") if not packing_text else mo.md("")
    return


@app.cell
def ai_packing_list(MODEL, client, mo, os, result, trip_input):
    packing_text = ""

    def call_packing_list(trip_intention=None, weather_df=None):
        if trip_intention is None:
            trip_intention = trip_input.value
        if weather_df is None:
            weather_df = result

        if trip_intention and len(weather_df) and os.environ.get("OPENROUTER_API_KEY"):
            weather_summary = weather_df.to_string(index=False)
            response = client.messages.create(
                model=MODEL,
                max_tokens=10000,
                system="Create a packing list from the supplied historical weather and trip intention. "
                    "Respond with ONLY valid JSON, no other text, shaped like this: "
                    '{"Clothing": ["item 1", "item 2"], "Footwear": ["item 3"]}. '
                    "Use broad categories (Clothing, Footwear, Accessories, Gear, etc.). "
                    "If an item is conditional, say so inside the item text, e.g. 'light jacket (if evening is cool)"
                    "Based on the total number of days in the trip, calculate and provide one specific number for each item (e.g., '4 t-shirts'), not a range or a per-day guideline."
                    "For items that can be ambiguous (i.e. rain vs beach umbrella), specify which type you recommend but don't add extra explanation for the item(i.e. you don't need to say not a beach umbrella)"
                    "For jackets, specify whether they should be light, medium, or heavy",
                messages=[
                    {
                        "role": "user",
                        "content": f"Trip intention: {trip_intention}\n\nHistorical weather:\n{weather_summary}",
                    },
                ],
            )
            for _block in response.content:
                if _block.type == "text":
                    return _block.text
        return ""

    packing_text = call_packing_list()

    _packing_heading = """<h2 style="background-color:#7594AA; color:#eaf4fc; text-align:center; padding:10px; border-radius:8px;">Recommended Packing List</h2>"""

    if not trip_input.value:
        ai_output = mo.md("Enter a trip intention to prepare the AI packing recommendation.")
    elif len(result) == 0:
        ai_output = mo.md("Weather rows are needed before the AI packing recommendation can be created.")
    elif not os.environ.get("OPENROUTER_API_KEY"):
        ai_output = mo.md("Set OPENROUTER_API_KEY in `.env` to enable the AI packing recommendation.")
    else:
        ai_output = mo.md(_packing_heading)
    return ai_output, call_packing_list, packing_text


@app.cell
def _(packing_text):
    import json

    packing_items = {}
    if packing_text:
        try:
            packing_items = json.loads(packing_text)
        except json.JSONDecodeError:
            packing_items = {}
    return (packing_items,)


@app.cell
def _(ai_output):
    ai_output
    return


@app.cell
def _(classify_trip, mo, os, submit_button, trip_input):
    #Have classify trip button wait to until submit button is pushed
    trip_category = []

    if trip_input.value and os.environ.get("OPENROUTER_API_KEY"):
        trip_category = classify_trip(trip_input.value)

    if submit_button.value and not trip_input.value:
        _trip_category_message = mo.md("Enter a trip intention to classify it.")
    elif trip_category:
        _trip_category_message = mo.md(f"**Your trip category/categories were identified as:** {', '.join(trip_category)}")
    else:
        _trip_category_message = mo.md("")

    _trip_category_message
    return


@app.cell
def _(mo, packing_items):
    #Creates lit with checkboxes in file
    packing_list_html = ""
    for category in packing_items:
        items = packing_items[category]
        items_html = ""
        for item in items:
            items_html = items_html + f"<label style='font-size:0.95em;'><input type='checkbox'> {item}</label><br>"
        packing_list_html = packing_list_html + f"<h3 style='font-size:1.4em; font-weight:bold; margin-top:16px;'>{category}</h3>{items_html}"

    mo.Html(packing_list_html)
    return


@app.cell
def ai_trip_intention_test():
    #Testing AI categorization of trip intention
    category_test_cases = [
        {"trip_intention": "lying on the beach all day", "expected_category": ["beach"]},
        {"trip_intention": "walking around a city downtown", "expected_category": ["sightseeing"]},
        {"trip_intention": "work meetings and some sightseeing", "expected_category": ["business", "sightseeing"]},
        {"trip_intention": "going through trails in the mountains", "expected_category": ["hiking"]},
        {"trip_intention": "exploring historic sites in the cities", "expected_category": ["sightseeing"]},
        {"trip_intention": "seeing my grandmother", "expected_category": ["family"]},
        {"trip_intention": "hanging out by the ocean", "expected_category": ["beach"]},
        {"trip_intention": "meeting with potential investors", "expected_category": ["business"]},
        {"trip_intention": "going to Vail Resorts", "expected_category": ["winter_sports"]},
        {"trip_intention": "going to see my friends get married", "expected_category": ["wedding"]},
    ]


    return (category_test_cases,)


@app.cell
def _(TRIP_CATEGORIES, category_test_cases, classify_trip, mo, pd):
    mo.stop(mo.app_meta().mode == "run")

    category_test_results = []

    for case in category_test_cases:
        predicted = classify_trip(case["trip_intention"])
        valid_predicted = []
        for p in predicted:
            if p in TRIP_CATEGORIES:
                valid_predicted.append(p)
        if not valid_predicted:
            valid_predicted = ["other"]
        predicted = valid_predicted

        passed = any(p in case["expected_category"] for p in predicted)    

        category_test_results.append({
            "trip_intention": case["trip_intention"],
            "expected": case["expected_category"],
            "predicted": predicted,
            "passed": passed,
        })

    pd.DataFrame(category_test_results)
    return


@app.cell
def ai_weather_scenarios(mo):
    #test scenarios to make sure recommended items make sense for specific weather
    mo.stop(mo.app_meta().mode == "run")

    test_scenarios = [
        {
            "name": "hot_sunny",
            "trip_intention": "lying on the beach all day",
            "weather": {
                "city_name": "TestCity",
                "month_day": "07-01",
                "weather_code": 0,
                "temperature_2m_min": 75.0,
                "temperature_2m_max": 95.0,
                "apparent_temperature_min": 78.0,
                "apparent_temperature_max": 100.0,
                "precipitation_sum": 0.0,
                "snowfall_sum": 0.0,
                "years_of_data": 10,
                "weather_description": "Clear sky",
            },
            "expect_present": ["sunscreen", "sunglasses", "shorts"],
            "expect_absent": ["rain umbrella"],
        },
        {
            "name": "cold_snowy",
            "trip_intention": "walking around a city downtown",
            "weather": {
                "city_name": "TestCity",
                "month_day": "01-15",
                "weather_code": 71,
                "temperature_2m_min": 10.0,
                "temperature_2m_max": 25.0,
                "apparent_temperature_min": 0.0,
                "apparent_temperature_max": 15.0,
                "precipitation_sum": 5.0,
                "snowfall_sum": 5.0,
                "years_of_data": 10,
                "weather_description": "Snow fall",
            },
            "expect_present": ["coat", "gloves", "boots"],
            "expect_absent": ["shorts"],
        },
        {
            "name": "rainy",
            "trip_intention": "work meetings and some sightseeing",
            "weather": {
                "city_name": "TestCity",
                "month_day": "04-10",
                "weather_code": 61,
                "temperature_2m_min": 55.0,
                "temperature_2m_max": 65.0,
                "apparent_temperature_min": 52.0,
                "apparent_temperature_max": 63.0,
                "precipitation_sum": 20.0,
                "snowfall_sum": 0.0,
                "years_of_data": 10,
                "weather_description": "Rain",
            },
            "expect_present": ["rain umbrella", "raincoat"],
            "expect_absent": ["shorts"],
        },
        {
            "name": "mixed",
            "trip_intention": "hiking in the mountains",
            "weather": {
                "city_name": "TestCity",
                "month_day": "10-05",
                "weather_code": 3,
                "temperature_2m_min": 35.0,
                "temperature_2m_max": 60.0,
                "apparent_temperature_min": 30.0,
                "apparent_temperature_max": 58.0,
                "precipitation_sum": 3.0,
                "snowfall_sum": 1.0,
                "years_of_data": 10,
                "weather_description": "Overcast",
            },
            "expect_present": ["jacket"],
            "expect_absent": ["shorts"],
        },
        {
            "name": "mild",
            "trip_intention": "casual sightseeing",
            "weather": {
                "city_name": "TestCity",
                "month_day": "05-15",
                "weather_code": 1,
                "temperature_2m_min": 60.0,
                "temperature_2m_max": 72.0,
                "apparent_temperature_min": 58.0,
                "apparent_temperature_max": 70.0,
                "precipitation_sum": 0.0,
                "snowfall_sum": 0.0,
                "years_of_data": 10,
                "weather_description": "Mainly clear",
            },
            "expect_present": ["light jacket"],
            "expect_absent": ["snow boots", "heavy coat"],
        },
    ]
    return (test_scenarios,)


@app.cell
def _(call_packing_list, mo, pd, test_scenarios):
    mo.stop(mo.app_meta().mode == "run")

    weather_test_results = []

    #Check for synonyms of clothing items when recommending items to bring
    synonym_groups = {
        "coat": ["coat", "jacket", "parka"],
        "winter boots": ["snow boots"],
        "raincoat": ["rain coat", "rain jacket", "rainjacket"],
    }

    for scenario in test_scenarios:
        weather_df = pd.DataFrame([scenario["weather"]])

        packing_text_result = call_packing_list(
            trip_intention=scenario["trip_intention"],
            weather_df=weather_df,
        )

        packing_text_lower = packing_text_result.lower()

        present_found = []
        for word in scenario["expect_present"]:
            options = synonym_groups.get(word.lower(), [word.lower()])
            match = any(option in packing_text_lower for option in options)
            if match:
                present_found.append(word)

        absent_found = []
        for word in scenario["expect_absent"]:
            options = synonym_groups.get(word.lower(), [word.lower()])
            match = any(option in packing_text_lower for option in options)
            if match:
                absent_found.append(word)

        _passed = (len(present_found) == len(scenario["expect_present"])) and (len(absent_found) == 0)

        weather_test_results.append({
            "scenario": scenario["name"],
            "expect_present": scenario["expect_present"],
            "found_present": present_found,
            "expect_absent": scenario["expect_absent"],
            "found_unexpectedly": absent_found,
            "passed": _passed,
            "ai_output": packing_text_result,
        })

    pd.DataFrame(weather_test_results)
    return


@app.cell
def _(mo, submit_button):
    explore_raw_data_button = mo.ui.run_button(label="Click here to explore the raw data for the historical weather!")
    explore_raw_data_button if submit_button.value else mo.md("")
    return (explore_raw_data_button,)


@app.cell
def _(explore_raw_data_button, mo):
    mo.stop(not explore_raw_data_button.value)

    mo.md("""
    <h2 style="background-color:#7594AA; color:#eaf4fc; text-align:center; padding:10px; border-radius:8px;">Historical Weather Data</h2>
    """)
    return


@app.cell
def _(explore_raw_data_button, mo, result):
    mo.stop(not explore_raw_data_button.value)

    mo.vstack([
        mo.md("**Historical weather for dates of trip**"),
        mo.ui.table(result) if len(result) else mo.md("No historical rows match these exact dates."),
    ])
    return


@app.cell
def _(alt, explore_raw_data_button, mo, result):
    mo.stop(not explore_raw_data_button.value)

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


if __name__ == "__main__":
    app.run()
