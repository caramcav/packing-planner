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

To enable AI packing recommendations, add `OPENROUTER_API_KEY=...` to a local `.env` file. The `.env` file is ignored by Git.

## Data sources

- City latitude and longitude: Open-Meteo Geocoding API, https://open-meteo.com/en/docs/geocoding-api. Downloaded 2026-12-13.
- Historical daily weather: Open-Meteo Historical Weather API, https://open-meteo.com/en/docs/historical-weather-api. Downloaded 2026-12-13. The build covers 2016-01-01 through 2025-12-31.
- Weather code meanings: WMO weather interpretation codes, as listed in the Open-Meteo Historical Weather API docs, https://open-meteo.com/en/docs/historical-weather-api. Added 2026-12-13.

Other sections in project description: 

2. How to use it. 

Link to product: https://packing-planner.onrender.com/
After going to the above link, input up to two cities you are travelling to, which dates you will be there, and the intention of your trip (visiting family, business trip, etc.). The tool will output weather cards showcasing the average historical weather parameters for those cities on those dates, an AI-generated packing list based on the historical weather and your visit intention, and the option to view the raw data and charts from the historical weather data. 

3. The person who tried it. Who they are, what they did with it, and what they asked.

A male, aged 36, with occupation of chef tried out the application. He pointed out when he was selecting trip dates that he was able to choose an end date that happened prior to the start date. The AI outputted list also required the user to do calculations(ex. one pair per 2-3 trip days). Finally, he noted that the graphs confused him, and he'd rather have those hidden or visualized in a more user friendly way. All of these recommendations were incorporated into the app. 

4. How I know these numbers are right. Take at least one number the product shows, compute it again in Python from the same data, with a loop or with polars, and compare it with what your SQL query gives.

I added a block of code that manually loops through the weather data for the first chosen city on the first day. It uses two for loops- the outer one to go through each of the parameters that had been calculated by SQL, and an inner for loop to add together all of the values for each parameter and count the number of years of data. It then divides the total sum by the count of years to get the manual average. That manual average is compared to the average calculated by SQL to confirm the values match. I also discovered through this exercise that SQL and python rounding rules are slightly different. In order to confirm the same rounding method was being used for both calculations, I added a function that rounds python numbers the same way as SQL. 

5. Your SQL join and your AI step. The SQL query with your join, and your AI step. For each, link to the cell and explain in your own words what it does and why.

SQL cell: http://localhost:2727/?file=app.py#scrollTo=sqlcell
The app allows the user to select however long their trip is and which cities they are travelling to, so each leg is a dictionary that holds the city, start and end date. The SQL cell first takes the data input by the user in dictionary format- cities and dates- and adds them to parameters "city," "start," and "end." It drops the years when they are converted to "start" and "end" dates so the query pulls results from all available years. It also creates an empty list for "result_frames." The code then has a for loop to go through both legs of the trip, if applicable. Prior to running the SQL query, the code converts the start and end dates to a list of all of the dates within the leg. The city name, along with that list of dates, is input into the SQL query. Additionally, the code creates a "Placeholder" varaible that inserts the correct number of "?"s into the SQL query. Using the ?s combined with the inputted list of variables prevents SQL injection. Inside the SQL query, the code first joins the Daily_Weather tables on the Cities table, and calcualtes the average values(and mode for the weather code) for the weather criteria. The "Where" filter below the query is where the specific city and dates come into account. The output of that query is a list that includes each date for the leg, the city and the average weather criteria for each date, and a weather code. The second query retains all of those columns but left joins the weather description on the existing daily_summary table. The left join ensures each of the dates is maintained in the table, even if there is no corresponding weather code. The results are appended to the "result_frames" list and the loop then gathers the data for the second leg, if it was included. 

AI step: I used two AI steps in my product. The first categorizes the trip intention based on the user input (ex. beach, business, hiking, sightseeing, etc.)(). It does this by sending a message to the DeepSeek AI model that includes the user message and instructs the model to "Reply with one or more comma separated values from the list, and nothing else."  The code then uses a for loop to create a list of the relevant category descriptions, however many were mentioned in the user's initial input. I created scenarios for the model to test (http://localhost:2727/?file=app.py#scrollTo=ai_trip_intention_test) and it answered all of them correctly. Currently, the only function of this categorization is to give the user a chance to check that their trip intention was understood correctly. It could also be used for additional features such as adding some specific items depending on the category.

The second AI feature(http://localhost:2727/?file=app.py#scrollTo=ai_packing_list) also uses a message to the DeepSeek model that instructs it to return a packing list based on the trip location, given dates, city, and historical weather. I refined the instructions being sent to the agent, such as providing specific quantities of items. I tested the responses by creating different weather scenarios(hot_sunny, cold_snow, rainy, etc.) (http://localhost:2727/?file=app.py#scrollTo=ai_weather_scenarios) and listing which items I expected to be included for those scenarios (ex. umbrella for rainy weather, and no umbrella for sunny weather.) This testing failed originally for two main reasons. First, umbrella was listed for the sunny scenario because it recommended a "beach umbrella." I tried to fix this by asking the agent to call out which specific types of items (i.e. rain umbrella) that is was recommending. It also failed because it might have used a different terminology for the same clothing item (ex. coat vs jacket). I tried to fix this by adding a list of synonyms for some frequently referenced clothing items that is used as part of the model testing. Additionally, as part of the message I asked the model to respond in Json with certain formatting so the results could then be converted into a list with checkboxes within my code. As I continued adding instructions to the model, I needed to increase the max number of tokens as the requests were becoming longer. 


6. The verification question. Pick one piece of AI output you did not accept as-is. What did it give you, what did you change, and how did you know? Point to the commit or the cell. If the agent got it right the first time: what did you do to verify that? 

When I initially tested out the "trip intention" AI categorization, the AI agent returned "other" for every scenario. This was because the number of max tokens in my code was 10, which was not enough for the agent to run its full evaluation. I fixed this by updating the "max tokens" to 50. 

7. Going further. What you tried. It is required, any direction counts, and it does not have to work.

I created some visuals to show the results of the weather query. I had originally created charts and listed the raw date on the page. Based on input from a test user who said he was confused by the graphs/thought it took away by seeing them, I moved them to the bottom of the page and added a button that could be pressed for them to be visualized. I also created weather cards that consolidate and show the predicted weather data in a more aesthetically pleasing way. 