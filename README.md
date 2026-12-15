# Weather-Based Packing Planner

## The Plan

Overall inputs/outputs: 
This tool will be used by someone planning to take a trip. It will allow them to enter their itenerary, including which days they are travelling and to which cities, and the tool will output the historical weather data(temperature and precipitation) for those cities on the given dates. The user will then work with an AI agent to determine which clothes they should pack given the predicted weather conditions. 

User interface: 
The user interface will start with one leg, where a drop down menu can be used to select a city and they can enter a date range for that city. There will also be an option to add legs in case their trip spans multiple cities. The output of these selctions will be a table. Each row will be a date, and it'll have a column with the city the user will be in on that date. There will also be a few questions with text entry boxes that are given to the agent to formulate their reply, including "What is the intention of your trip?"

Table that stores real data: 
The tool will start with 25 cities within the United States, listed in a Table called "Cities." Having a table of cities separate from the weather conditions will allow for parameters associated with the city, such as lattitude and longitude, to be stored in one place. I will work with my agent to add 25 cities to that table, with a goal of spanning a range of weather conditions. I will also create a table, called "Daily_Weather," that will include daily weather data from past ten years for each of those 25 cities from Open-Meteo's Historical Weather API. The variables I will include are: weather code, min and max temperature, min and max apparent temperature, precipitation sum, and snowfall sum. These variables are all relevant to what a person would pack for a given trip. The Cities and Daily_Weather tables will be joined on a "city_id" instead of a city name in case there are any changes to the city name in the future. Note: a future iteration of the project could connect directly to the API in order to get data for any city, instead of just the 25 cities with data collected for this tool. It could also pull predicted weather in addition to historical weather. 

Which tables the answer comes from, at least two, and how they connect:
The answer will join three tables. The first will be the data from the user- which cities and which dates their trip is planned for. This will be joined with the "Cities" table on city name to find the associated city_id. The city_id in the resulting table will then be joined with the "Daily_Weather" table so that the weather parameters on the relevant dates are gathered. 

What the AI step does for the user: 
The AI will look at the resulting table and the answer to the question about the intention of their trip. Using that user input along with the weather data, the AI will output a recommended packing list (type of coat, pants or shorts, umbrella, etc.) I will check the AI output by running some test cases of different weather conditions and seeing if its recommendations align with expected outputs. I will also add a step for the model to check that the items in the list generated via the AI agent are valid. 


## How to use it

1. Open this folder in a terminal.
2. `uv sync`
3. Build or refresh the database: `uv run python db/build.py`
4. Start the app: `uv run marimo run app.py`

To enable AI packing recommendations, add `OPENAI_API_KEY=...` to a local `.env` file. The `.env` file is ignored by Git.

## Data sources

- City latitude and longitude: Open-Meteo Geocoding API, https://open-meteo.com/en/docs/geocoding-api. Downloaded 2026-12-13.
- Historical daily weather: Open-Meteo Historical Weather API, https://open-meteo.com/en/docs/historical-weather-api. Downloaded 2026-12-13. The build covers 2016-01-01 through 2025-12-31.
- Weather code meanings: WMO weather interpretation codes, as listed in the Open-Meteo Historical Weather API docs, https://open-meteo.com/en/docs/historical-weather-api. Added 2026-12-13.

Other sections in project description: 

1. How to use it. 

Link to product: https://packing-planner.onrender.com/
After going to the above link, input up to two cities you are travelling to, which dates you will be there, and the intention of your trip (visiting family, business trip, etc.). The tool will output a table of historical weather for those dates in those locations, some graphics showing some weather parameters, and an AI-generated packing list based on the historical weather and your visit intention. 

 Add the link to your walkthrough video when you submit it.

2. The person who tried it. Who they are, what they did with it, and what they asked.

3. How I know these numbers are right. Take at least one number the product shows, compute it again in Python from the same data, with a loop or with polars, and compare it with what your SQL query gives.

I added a block of code that manually loops through the weather data for the first chosen city on the first day. It uses two for loops- the outer one to go through each of the parameters that had been calculated by SQL, and an inner for loop to add together all of the values for each parameter and count the number of years of data. It then divides the total sum by the count of years to get the manual average. That manual average is compared to the average calculated by SQL to confirm the values match. 

4. Your SQL join and your AI step. The SQL query with your join, and your AI step. For each, link to the cell and explain in your own words what it does and why.

5. The verification question. Pick one piece of AI output you did not accept as-is. What did it give you, what did you change, and how did you know? Point to the commit or the cell. If the agent got it right the first time: what did you do to verify that? When I initially tested out the "trip intention" AI categorization, the AI agent returned "other" for every scenario. This was because the number of max tokens in my code was 10, whcih was not enough for the agent to reason about I fixed this by updating the "max tokens" to 50. 

Going further. What you tried. It is required, any direction counts, and it does not have to work.