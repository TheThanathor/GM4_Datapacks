import math

from ..globals import DAY, RAIN_SAMPLE_FREQ

SEASON_BLEND_DAYS = 5
SEASONS = [
    ("spring", 17, {"sky_add": "#020604", "tint": "#f6fff8", "water": "#f0fff8",
                    "cloud_height": 0.9, "fog": 0.9, "water_fog": 1.2, "stars": 1.0}),
    ("summer", 23, {"sky_add": "#0c0804", "tint": "#fffaf0", "water": "#ffffff",
                    "cloud_height": 1.25, "fog": 1.0, "water_fog": 1.0, "stars": 0.75}),
    ("autumn", 18, {"sky_add": "#080400", "tint": "#f2e6d8", "water": "#d8d0b8",
                    "cloud_height": 1.0, "fog": 0.65, "water_fog": 0.65, "stars": 1.0}),
    ("winter", 15, {"sky_add": "#040a14", "tint": "#e4eeff", "water": "#d8e4ff",
                    "cloud_height": 0.75, "fog": 0.8, "water_fog": 0.8, "stars": 1.5}),
]
LENGTH_SEASON = sum(days for _, days, _ in SEASONS)  # 73

# final score = offset + swing * sine wave that repeats every "cycle" days
SEASON_RAIN = {
    "spring": {"offset": -5, "swing": 35, "cycle": 1.7}, # frequent shorter rains
    "summer": {"offset": -30, "swing": 25, "cycle": 8.0}, # less rain with long dry periods
    "autumn": {"offset": 10, "swing": 10, "cycle": 5.0}, # more rain
    "winter": {"offset": -10, "swing": 15, "cycle": 3.0}, # less rain
}


def season_calendar():
    return [name for name, days, _ in SEASONS for _ in range(days)]


def nearby_days(day):
    half = SEASON_BLEND_DAYS // 2
    return [(day + i) % LENGTH_SEASON for i in range(-half, half + 1)]


def blend(values):
    if isinstance(values[0], str):
        channels = [blend([int(v[i:i + 2], 16) for v in values]) for i in (1, 3, 5)]
        return "#" + "".join(f"{int(c + 0.5):02x}" for c in channels)
    return round(sum(values) / len(values), 3)


def generate_season_rain_storage():
    calendar = season_calendar()
    scores = []
    for tick in range(0, LENGTH_SEASON * DAY, RAIN_SAMPLE_FREQ):
        time = (tick + RAIN_SAMPLE_FREQ // 2) / DAY  # middle of the slot, in days
        values = []
        for day in nearby_days(tick // DAY):
            rain = SEASON_RAIN[calendar[day]]
            wave = math.sin(math.tau * time / rain["cycle"])
            values.append(rain["offset"] + rain["swing"] * wave)
        scores.append(round(sum(values) / len(values)))
    return f"data modify storage gm4_timelines:weather season set value {scores}"


def generate_season_timeline():
    settings = {name: values for name, _, values in SEASONS}
    calendar = [settings[name] for name in season_calendar()]

    daily = {
        "fog_color": ("tint", "multiply"),
        "sky_light_color": ("tint", "multiply"),
        "water_fog_color": ("water", "multiply"),
        "cloud_height": ("cloud_height", "multiply"),
        "fog_end_distance": ("fog", "multiply"),
        "water_fog_end_distance": ("water_fog", "multiply"),
        "star_brightness": ("stars", "multiply"),
    }
    tracks = {
        f"minecraft:visual/{name}": {"modifier": modifier, "keyframes": []}
        for name, (_, modifier) in daily.items()
    }
    sky_keyframes = []

    for day in range(LENGTH_SEASON):
        nearby = [calendar[d] for d in nearby_days(day)]
        today = {key: blend([n[key] for n in nearby]) for key in calendar[0]}
        start = day * DAY

        for name, (key, _) in daily.items():
            tracks[f"minecraft:visual/{name}"]["keyframes"].append(
                {"ticks": start + 6000, "value": today[key]})

        # only add to sky color during the day, not night
        for tick, value in [(133, today["sky_add"]), (11867, today["sky_add"]),
                            (13670, "#000000"), (22330, "#000000")]:
            sky_keyframes.append({"ticks": start + tick, "value": value})

    tracks["minecraft:visual/sky_color"] = {"modifier": "add", "keyframes": sky_keyframes}


    timeline = {
        "period_ticks": LENGTH_SEASON * DAY,
        "clock": "minecraft:overworld",
        "tracks": tracks,
    }
    function = generate_season_rain_storage()

    return timeline, function
