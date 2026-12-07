import csv
import json

# empty dictionary for the results
results = {}

# open the satcat CSV file
with open("satcat.csv") as file:
    reader = csv.DictReader(file)

    for row in reader:
        # only keep payloads (actual satellites, not rocket bodies or debris)
        if row["OBJECT_TYPE"] != "PAY":
            continue

        # skip satellites that have already fallen back to Earth
        if row["DECAY_DATE"] != "":
            continue

        # skip rows that are missing apogee or perigee
        if row["APOGEE"] == "" or row["PERIGEE"] == "":
            continue

        # convert apogee and perigee from text to numbers
        apogee = float(row["APOGEE"])
        perigee = float(row["PERIGEE"])

        # height = average of apogee and perigee (in km)
        height = (apogee + perigee) / 2

        # launch year = first 4 characters of the date, e.g. "1958-03-17" -> 1958
        year = int(row["LAUNCH_DATE"][0:4])

        # small dictionary with the info we need for the charts
        info = {
            "name": row["OBJECT_NAME"],
            "owner": row["OWNER"],
            "launch_year": year,
            "launch_site": row["LAUNCH_SITE"],
            "altitude_km": height
        }

        # use the catalog number as the key, since some satellites share a name
        results[row["NORAD_CAT_ID"]] = info

# write the results dictionary into Data.json
with open("Data.json", "w") as outfile:
    json.dump(results, outfile, indent=4)

print("Saved", len(results), "satellites to Data.json")
