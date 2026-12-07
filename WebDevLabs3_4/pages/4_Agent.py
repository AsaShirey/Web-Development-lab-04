

# Lab 4: Agent page
# TODO: Rename this file to fit your page. Keep the number at the front.
#
# Your chatbot again, but now the agent can call your own Python functions as tools
# (see "Giving Your Agent Tools" on Canvas).
# It should:
#   - include at least 2 data-processing functions for your API, written by you, with type
#     hints and docstrings (the agent reads these to decide when to use each tool)
#   - include at least 2 extra tools, which you may build with help from AI. Base these tools
#     on the "cool things to do" in your Dream Project Plan (see "Building Tools for Your Plan" on Canvas)
#   - leave a comment on each tool, and any other code, that AI helped you write
#   - give your tools to a Pydantic AI Agent with tools=[...]
#   - use Streamlit's chat elements, remember the conversation, and use try/except
#   - show what the agent did: which tools it called, and a display of their results
#     (see "Displaying What the Agent Does" on Canvas)
import csv
import requests
import streamlit as st
from pydantic_ai import Agent
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.providers.google import GoogleProvider

st.title("🛰️ OrbitBot: Satellite Agent")
st.markdown("""
Ask me about satellites in your own words. I can:

- 🛰️ **Look up a satellite** by name or catalog number: *"Tell me about the ISS"*
- 🔍 **Find satellites** by country, altitude, launch year and more: *"Find German satellites in geostationary orbit"*
- 🌍 **Compare countries** by how many satellites they have in orbit: *"Compare the US and China"*
- 🚀 **Count launches** in a given year: *"How many satellites were launched in 2020?"*

""")



# Your tools go here (You must define your tools before your agent!):
st.write("Capabilities of the agent: It can look up a specific satellite by name or NORAD catalog number, and it can find satellites that match a description.")


# ---- load the satellite catalog once, when the page starts ----
# AI helped write this
with open("satcat.csv") as file:
    SATCAT_ROWS = list(csv.DictReader(file))


def satelite_launch_year(year: int) -> int:
    """Find how many satellites were launched in a specific year
    Use this when the user wants to see how many sattelites were launched in a specific year.

    Args:
        year: The year that a satelite was launched.
    
    
    Returns:
        an int containing how many satellites launched in the specified year.
    
    """
    count = 0
    for row in SATCAT_ROWS:
        if int(row["LAUNCH_DATE"][0:4]) == year:
            count += 1

    return count

def country_comparison(country1: str, country2: str) -> dict:
    """Compare how many satellites two countries own.
    Use this when the user wants to compare satellite counts between two countries.

    Args:
        country1: Owner country code of the first country, like "GER" (Germany),
            "US", "PRC" (China), "CIS" (Russia), "JPN", "IND", "UK", "FR", "ESA".
        country2: Owner country code of the second country, same format as country1.

    Returns:
        A dictionary with each country code and how many satellites (payloads still in orbit) it owns.
    """
    code1 = country1.strip().upper()
    code2 = country2.strip().upper()

    if code1 == "" or code2 == "":
        return {"error": "Please give two country codes, like GER and US."}

    country1_count = 0
    country2_count = 0

    for row in SATCAT_ROWS:
        # only count real satellites that are still in orbit (skip debris, rocket bodies, decayed objects)
        if row["OBJECT_TYPE"] != "PAY" or row["DECAY_DATE"] != "":
            continue
        if row["OWNER"] == code1:
            country1_count += 1
        if row["OWNER"] == code2:
            country2_count += 1

    return {code1: country1_count, code2: country2_count}



    

# AI helped write this tool
def get_satellite_info(name_or_id: str) -> dict:
    """Look up the full details of ONE specific satellite by its name or NORAD catalog number.
    Use this when the user asks about a particular satellite, like "Tell me about Hubble".

    Args:
        name_or_id: The satellite's name (or part of it), like "HUBBLE" or "ISS",
            or its NORAD catalog number, like "25544". Not case sensitive.
            Catalog names are often short codes: the Hubble Space Telescope is "HST" (20580),
            and the International Space Station is "ISS (ZARYA)" (25544).

    Returns:
        A dictionary with the satellite's details. If several satellites match the name,
        it also lists up to 10 other matches. If nothing matches, it returns an error message.
    """
    search = name_or_id.strip().upper()
    exact_match = None
    partial_matches = []

    for row in SATCAT_ROWS:
        name = row["OBJECT_NAME"].upper()

        # an exact catalog number or exact name is the best possible match
        if row["NORAD_CAT_ID"] == search or name == search:
            exact_match = row
            break

        # otherwise remember satellites whose name contains the search text
        if search in name:
            partial_matches.append(row)

    # pick the satellite to describe
    if exact_match is not None:
        sat = exact_match
    elif len(partial_matches) > 0:
        # rank the partial matches so "ISS" finds "ISS (ZARYA)", not "UME (ISS)":
        # 0 = name starts with the search and it's a real satellite (payload)
        # 1 = name starts with the search
        # 2 = it's a payload
        # 3 = anything else
        best_rank = 4
        sat = None
        for row in partial_matches:
            starts = row["OBJECT_NAME"].upper().startswith(search)
            payload = row["OBJECT_TYPE"] == "PAY"
            if starts and payload:
                rank = 0
            elif starts:
                rank = 1
            elif payload:
                rank = 2
            else:
                rank = 3
            if rank < best_rank:
                best_rank = rank
                sat = row
        # move the chosen one to the front so the "other matches" list skips it
        partial_matches.remove(sat)
        partial_matches.insert(0, sat)
    else:
        return {"error": "No satellite found matching " + name_or_id}

    # turn the number columns from text into numbers (None if blank)
    period = None
    if sat["PERIOD"] != "":
        period = float(sat["PERIOD"])

    inclination = None
    if sat["INCLINATION"] != "":
        inclination = float(sat["INCLINATION"])

    altitude = None
    if sat["APOGEE"] != "" and sat["PERIGEE"] != "":
        altitude = (float(sat["APOGEE"]) + float(sat["PERIGEE"])) / 2

    rcs = None
    if sat["RCS"] != "":
        rcs = float(sat["RCS"])

    info = {
        "name": sat["OBJECT_NAME"],
        "norad_cat_id": sat["NORAD_CAT_ID"],
        "international_id": sat["OBJECT_ID"],
        "object_type": sat["OBJECT_TYPE"],
        "status": sat["OPS_STATUS_CODE"],
        "owner": sat["OWNER"],
        "launch_date": sat["LAUNCH_DATE"],
        "launch_site": sat["LAUNCH_SITE"],
        "decay_date": sat["DECAY_DATE"],
        "period_minutes": period,
        "inclination_deg": inclination,
        "apogee_km": sat["APOGEE"],
        "perigee_km": sat["PERIGEE"],
        "altitude_km": altitude,
        "rcs_m2": rcs,
        "orbit_center": sat["ORBIT_CENTER"],
        "orbit_type": sat["ORBIT_TYPE"],
    }

    # if the name was ambiguous, tell the agent what else matched
    if exact_match is None and len(partial_matches) > 1:
        other_names = []
        for row in partial_matches[1:11]:
            other_names.append(row["OBJECT_NAME"] + " (" + row["NORAD_CAT_ID"] + ")")
        info["other_matches"] = other_names
        info["total_name_matches"] = len(partial_matches)

    return info


# AI helped write this tool
def find_satellites(
    name_contains: str = "",
    norad_cat_id: str = "",
    object_id: str = "",
    object_type: str = "PAY",
    ops_status: str = "",
    owner: str = "",
    launch_site: str = "",
    launch_year_min: int = None,
    launch_year_max: int = None,
    only_in_orbit: bool = True,
    min_period_minutes: float = None,
    max_period_minutes: float = None,
    min_inclination_deg: float = None,
    max_inclination_deg: float = None,
    min_altitude_km: float = None,
    max_altitude_km: float = None,
    min_rcs_m2: float = None,
    max_rcs_m2: float = None,
    orbit_center: str = "",
    orbit_type: str = "",
    max_results: int = 10,
) -> dict:
    """Find satellites in the CelesTrak catalog that match a description.
    Only fill in the filters the user actually mentions. Leave the rest at their defaults.

    Args:
        name_contains: Part of the satellite's name, like "STARLINK" or "HUBBLE". Not case sensitive.
        norad_cat_id: NORAD catalog number, like "25544" for the ISS.
        object_id: International designator, like "1998-067A".
        object_type: "PAY" for satellites, "R/B" for rocket bodies, "DEB" for debris, "UNK" for unknown. Use "" for all types.
        ops_status: Operational status code: "+" operational, "-" not operational, "P" partially operational,
            "B" backup, "S" spare, "X" extended mission, "D" decayed. Leave empty for any status.
        owner: Owner country code, like "US", "PRC" (China), "CIS" (Russia), "GER" (Germany), "JPN", "IND", "UK", "FR", "ESA".
        launch_site: Launch site code, like "AFETR" (Cape Canaveral, Florida), "AFWTR" (Vandenberg, California),
            "TYMSC" (Baikonur), "PLMSC" (Plesetsk), "FRGUI" (Kourou, French Guiana), "JSC" (Jiuquan, China).
        launch_year_min: Earliest launch year to include, like 2015.
        launch_year_max: Latest launch year to include, like 2020.
        only_in_orbit: True to skip objects that have already fallen back to Earth (have a decay date).
        min_period_minutes: Shortest orbital period to include, in minutes (the ISS is about 92).
        max_period_minutes: Longest orbital period to include, in minutes (GEO is about 1436).
        min_inclination_deg: Lowest orbit inclination to include, in degrees (0 = over the equator, 90 = over the poles).
        max_inclination_deg: Highest orbit inclination to include, in degrees.
        min_altitude_km: Lowest average altitude to include, in km. LEO is under 2,000 km, GEO is about 35,786 km.
        max_altitude_km: Highest average altitude to include, in km.
        min_rcs_m2: Smallest radar size (radar cross section) to include, in square meters.
        max_rcs_m2: Largest radar size to include, in square meters.
        orbit_center: What the object orbits: "EA" Earth, "MO" Moon, "SU" Sun, "MA" Mars. Leave empty for any.
        orbit_type: "ORB" orbiting, "LAN" landed, "IMP" impacted, "DOC" docked. Leave empty for any.
        max_results: How many matching satellites to list (the total count is always given). At most 25.

    Returns:
        A dictionary with the total number of matches and a list of up to max_results matching satellites.
    """
    matches = []

    for row in SATCAT_ROWS:
        # ---- text filters: an empty filter means "don't check this one" ----
        if name_contains != "" and name_contains.upper() not in row["OBJECT_NAME"].upper():
            continue
        if norad_cat_id != "" and row["NORAD_CAT_ID"] != norad_cat_id:
            continue
        if object_id != "" and row["OBJECT_ID"].upper() != object_id.upper():
            continue
        if object_type != "" and row["OBJECT_TYPE"] != object_type.upper():
            continue
        if ops_status != "" and row["OPS_STATUS_CODE"] != ops_status.upper():
            continue
        if owner != "" and row["OWNER"] != owner.upper():
            continue
        if launch_site != "" and row["LAUNCH_SITE"] != launch_site.upper():
            continue
        if orbit_center != "" and row["ORBIT_CENTER"] != orbit_center.upper():
            continue
        if orbit_type != "" and row["ORBIT_TYPE"] != orbit_type.upper():
            continue
        if only_in_orbit and row["DECAY_DATE"] != "":
            continue

        # ---- turn the number columns from text into numbers (None if blank) ----
        launch_year = None
        if row["LAUNCH_DATE"] != "":
            launch_year = int(row["LAUNCH_DATE"][0:4])

        period = None
        if row["PERIOD"] != "":
            period = float(row["PERIOD"])

        inclination = None
        if row["INCLINATION"] != "":
            inclination = float(row["INCLINATION"])

        # altitude = average of apogee and perigee, the same as Analyze.py
        altitude = None
        if row["APOGEE"] != "" and row["PERIGEE"] != "":
            altitude = (float(row["APOGEE"]) + float(row["PERIGEE"])) / 2

        rcs = None
        if row["RCS"] != "":
            rcs = float(row["RCS"])

        # ---- number filters ----
        # each check is (value, lowest allowed, highest allowed). None means "no limit".
        checks = [
            (launch_year, launch_year_min, launch_year_max),
            (period, min_period_minutes, max_period_minutes),
            (inclination, min_inclination_deg, max_inclination_deg),
            (altitude, min_altitude_km, max_altitude_km),
            (rcs, min_rcs_m2, max_rcs_m2),
        ]

        passed = True
        for value, low, high in checks:
            # no limits set for this one, so skip the check
            if low is None and high is None:
                continue
            # a limit was set but this satellite has no value, so it can't match
            if value is None:
                passed = False
            elif low is not None and value < low:
                passed = False
            elif high is not None and value > high:
                passed = False

        if not passed:
            continue

        # passed every filter, so save the useful info
        matches.append({
            "name": row["OBJECT_NAME"],
            "norad_cat_id": row["NORAD_CAT_ID"],
            "owner": row["OWNER"],
            "launch_date": row["LAUNCH_DATE"],
            "launch_site": row["LAUNCH_SITE"],
            "status": row["OPS_STATUS_CODE"],
            "period_minutes": period,
            "inclination_deg": inclination,
            "altitude_km": altitude,
            "rcs_m2": rcs,
        })

    # keep the answer small so the agent isn't flooded with thousands of satellites
    if max_results > 25:
        max_results = 25

    return {
        "total_matches": len(matches),
        "satellites": matches[0:max_results],
    }

        




# Your agent goes here:
    

st.title("OrbitBot")

provider = GoogleProvider(api_key=st.secrets["GOOGLE_API_KEY"])
model = GoogleModel("gemini-3.5-flash", provider=provider)
agent = Agent(
    model,
    instructions="You are OrbitBot, a friendly guide to satellites, orbits and space careers "
                 "on a website about an internship at German Orbital Systems. Keep answers short. "
                 "You have no live data, so if asked for exact numbers, say you can't look that up. "
                 "If asked about something unrelated, steer back to space.",
    tools = [get_satellite_info, find_satellites, country_comparison, satelite_launch_year]
)

# Streamlit reruns the file on every action, so the chat is saved in session_state
if "messages" not in st.session_state:
    st.session_state.messages = []
    st.session_state.history = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])

prompt = st.chat_input("Ask about satellites...")

if prompt:
    with st.chat_message("user"):
        st.write(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    try:
        result = agent.run_sync(prompt, message_history=st.session_state.history)
        reply = result.output
        st.session_state.history = result.all_messages()
    except Exception:
        reply = "Sorry, something went wrong. Please try again."

    with st.chat_message("assistant"):
        st.write(reply)
    st.session_state.messages.append({"role": "assistant", "content": reply})

