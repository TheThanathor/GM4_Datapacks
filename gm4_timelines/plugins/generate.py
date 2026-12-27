from beet import Context
from beet.library.data_pack import Timeline, TimelineTag

from .build.mood import generate_mood_timeline
from .build.night import generate_night_timeline
from .build.overcast import generate_overcast_timeline
from .build.precipitation import generate_precipitation_timeline


## | SETTINGS
DAY_DURATION_TICKS: int = 24000

# seasons are custom defined as they're more consistent during their duration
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



## | MAIN
def beet_default(ctx: Context) -> None:

    add_timeline(ctx, "mood", generate_mood_timeline())
    ctx.data["gm4_timelines:night"] = Timeline(generate_night_timeline())
    add_timeline(ctx, "precipitation", generate_precipitation_timeline())
    add_timeline(ctx, "overcast", generate_overcast_timeline())

    ## SEASON
    # ctx.data["gm4_timelines:season"] = Timeline(generate_season_timeline())

def add_timeline(ctx, name, timeline):
    """Save each track as its own timeline, grouped under a tag."""
    ids = []
    for track, data in timeline["tracks"].items():
        timeline_id = f"gm4_timelines:{name}/{track.split('/')[-1]}"
        ctx.data[timeline_id] = Timeline({**timeline, "tracks": {track: data}})
        ids.append(timeline_id)
    ctx.data[f"gm4_timelines:{name}"] = TimelineTag({"values": ids})

# | SEASONS
def blend(values):
    """
    Average a list of numbers or "#rrggbb" colors.
    """
    if isinstance(values[0], str):
        channels = [blend([int(v[i:i + 2], 16) for v in values]) for i in (1, 3, 5)]
        return "#" + "".join(f"{int(c + 0.5):02x}" for c in channels)
    return round(sum(values) / len(values), 3)
 
def generate_season_timeline():
    calendar = [settings for _, days, settings in SEASONS for _ in range(days)]
    half = SEASON_BLEND_DAYS // 2
 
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
        # blend when between seasons
        nearby = [calendar[(day + i) % LENGTH_SEASON] for i in range(-half, half + 1)]
        today = {key: blend([n[key] for n in nearby]) for key in calendar[0]}
        start = day * DAY_DURATION_TICKS
 
        for name, (key, _) in daily.items():
            tracks[f"minecraft:visual/{name}"]["keyframes"].append(
                {"ticks": start + 6000, "value": today[key]})
 
        # added to the sky color by day, nothing added at night
        for tick, value in [(133, today["sky_add"]), (11867, today["sky_add"]),
                            (13670, "#000000"), (22330, "#000000")]:
            sky_keyframes.append({"ticks": start + tick, "value": value})
 
    tracks["minecraft:visual/sky_color"] = {"modifier": "add", "keyframes": sky_keyframes}
 
    return {
        "period_ticks": LENGTH_SEASON * DAY_DURATION_TICKS,
        "clock": "minecraft:overworld",
        "tracks": tracks,
    }
