# Lab 3: API data page
# TODO: Rename this file to fit your page. Keep the number at the front, since it sets the
#       page's order in the sidebar (for example, 2_Pokedex.py).
#
# This page shows data from your API, processed with your own Python code. No AI on this page.
# It should have:
#   - at least 2 meaningful user inputs (for example st.selectbox, st.text_input, st.slider)
#   - at least 2 dynamic visuals that change based on the user's input: charts, displays of
#     images, or other visualizations (see the example website for examples!)

import requests
import json
import streamlit as st

# Friendly names for the most common owner codes in the satcat data.
# Any code not listed here just shows up as the code itself.
COUNTRY_NAMES = {
    "US": "United States",
    "PRC": "China",
    "CIS": "Russia / Soviet Union",
    "UK": "United Kingdom",
    "JPN": "Japan",
    "FR": "France",
    "IND": "India",
    "IT": "Italy",
    "GER": "Germany",
    "ESA": "European Space Agency",
    "SKOR": "South Korea",
    "CA": "Canada",
    "SPN": "Spain",
    "TURK": "Turkey",
    "AUS": "Australia",
    "ARGN": "Argentina",
    "FIN": "Finland",
}


def country_name(code):
    """Turn an owner code like 'GER' into a readable name like 'Germany'."""
    if code in COUNTRY_NAMES:
        return COUNTRY_NAMES[code]
    return code


def orbit_band(altitude):
    """Sort a satellite into an orbit band based on its altitude in km.
    The numbers at the start keep the bars in order on the chart."""
    if altitude < 2000:
        return "1. LEO (under 2,000 km)"
    elif altitude < 35286:
        return "2. MEO (2,000 - 35,286 km)"
    elif altitude <= 36286:
        return "3. GEO (about 35,786 km)"
    else:
        return "4. High orbit (above GEO)"


# ---- load the data made by Analyze.py ----
with open("Data.json") as file:
    data = json.load(file)

# count satellites per owner, so the dropdowns can list the biggest owners first
owner_counts = {}
for sat_id in data:
    owner = data[sat_id]["owner"]
    if owner in owner_counts:
        owner_counts[owner] = owner_counts[owner] + 1
    else:
        owner_counts[owner] = 1

owners_sorted = sorted(owner_counts, key=owner_counts.get, reverse=True)

# find the first and last launch year in the data
years = []
for sat_id in data:
    years.append(data[sat_id]["launch_year"])
first_year = min(years)
last_year = max(years)


# ---- page title ----
st.title("Satellites Still in Orbit")
st.write("Data from CelesTrak's satellite catalog. Only active payloads that have not "
         "fallen back to Earth are included.")


# =========================================================
# VISUALIZATION 1: satellites launched per year, by country
# =========================================================
st.header("Launches per Year by Country")

chosen_countries = st.multiselect(
    "Pick countries to compare:",
    options=owners_sorted,
    default=["US", "PRC", "CIS", "GER"],
    format_func=country_name,
)

year_range = st.slider(
    "Pick a range of launch years:",
    min_value=first_year,
    max_value=last_year,
    value=(1990, last_year),
)
start_year = year_range[0]
end_year = year_range[1]

if len(chosen_countries) == 0:
    st.write("Pick at least one country to see the chart.")
else:
    # counts looks like: {"United States": {1990: 3, 1991: 5, ...}, "China": {...}}
    counts = {}
    for code in chosen_countries:
        counts[country_name(code)] = {}

    for sat_id in data:
        sat = data[sat_id]
        year = sat["launch_year"]
        if sat["owner"] in chosen_countries and start_year <= year <= end_year:
            name = country_name(sat["owner"])
            if year in counts[name]:
                counts[name][year] = counts[name][year] + 1
            else:
                counts[name][year] = 1

    # build the chart data as a dictionary of lists:
    # {"Year": [1990, 1991, ...], "United States": [3, 5, ...], "China": [...]}
    chart1 = {"Year": []}
    for name in counts:
        chart1[name] = []

    for year in range(start_year, end_year + 1):
        chart1["Year"].append(year)
        for name in counts:
            # .get(year, 0) gives 0 for years with no launches
            chart1[name].append(counts[name].get(year, 0))

    st.line_chart(chart1, x="Year", x_label="Launch year", y_label="Satellites launched")


# =========================================================
# VISUALIZATION 2: orbit band breakdown
# =========================================================
st.header("Orbit Band Breakdown")

band_options = ["All countries"] + owners_sorted
chosen_owner = st.selectbox(
    "Pick a country:",
    options=band_options,
    format_func=country_name,
)

# start every band at 0 so empty bands still show on the chart
band_counts = {
    "1. LEO (under 2,000 km)": 0,
    "2. MEO (2,000 - 35,286 km)": 0,
    "3. GEO (about 35,786 km)": 0,
    "4. High orbit (above GEO)": 0,
}

for sat_id in data:
    sat = data[sat_id]
    if chosen_owner == "All countries" or sat["owner"] == chosen_owner:
        band = orbit_band(sat["altitude_km"])
        band_counts[band] = band_counts[band] + 1

# build the chart data as a dictionary of lists:
# {"Orbit band": ["1. LEO ...", ...], "Satellites": [90, ...]}
chart2 = {"Orbit band": [], "Satellites": []}
for band in band_counts:
    chart2["Orbit band"].append(band)
    chart2["Satellites"].append(band_counts[band])

st.bar_chart(chart2, x="Orbit band", y="Satellites", x_label="Orbit band", y_label="Number of satellites")

total = sum(band_counts.values())
st.write("Total satellites for", country_name(chosen_owner), ":", total)
