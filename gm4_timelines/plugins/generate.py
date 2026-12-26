from beet import Context
from beet.library.data_pack import Timeline
import math
import random
from bisect import bisect_left


## | SETTINGS
DAY_DURATION_TICKS: int = 24000
WEATHER_SEED = "WatEenWeertjeHe"

# we use these values to make sure it takes a long time before we get into a loop
LENGTH_FOG = 89
LENGTH_CLOUD = 79
LENGTH_GLOOM = 83
LENGTH_MOOD = 97
LENGTH_SEASON = 73

# these match the vanilla sample points
SUNSET_TICK_SAMPLE_POINTS = [71, 310, 565, 730, 11270, 11397, 11522, 11690, 11929, 12243, 12358, 12512, 12613, 12732, 12841, 13035, 13252, 13775, 13888, 14039, 14192, 21807, 21961, 22112, 22225, 22748, 22965, 23159, 23272, 23488, 23642, 23757]
SUNSET_COLORS = [
    #(sunset color, brightness, weight)
    ("#d85f33", 0.80, 10), # vanilla
    ("#dd6a44", 0.80, 6),
    ("#f0903c", 0.95, 6),
    ("#e8823a", 0.90, 6),
    ("#e3b35e", 0.90, 5),
    ("#e6a04c", 0.95, 5),
    ("#e0705a", 0.85, 5),
    ("#cc5c70", 0.75, 4),
    ("#e8907a", 0.90, 4),
    ("#c98f70", 0.70, 4),
    ("#d77a8c", 0.85, 4),
    ("#d4502f", 0.80, 4),
    ("#c23f2a", 0.70, 4),
    ("#8c74a0", 0.70, 3),
    ("#b05a80", 0.70, 3),
    ("#a8688c", 0.65, 3),
    ("#d9a27a", 0.75, 2),
    ("#a88f78", 0.60, 2),
    ("#b8875c", 0.60, 2),
    ("#9c7a78", 0.55, 2),
    ("#80808a", 0.50, 2),
    ("#8a8894", 0.55, 1),
    ("#7c5a5c", 0.45, 1),
    ("#66606e", 0.35, 1),
]
FOG_CURVE = [
    # (percentage, foggyness) - e.g. the foggiest 25% of days have a foggyness at or below 0.25, foggyness is a multiplier to the fog distance
    (0.00, 0.01),
    (0.10, 0.05),
    (0.15, 0.15),
    (0.25, 0.25),
    (0.55, 0.4),
    (0.75, 0.5),
    (1.00, 0.8)
    ]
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

    ## MOOD
    timeline_mood = generate_mood_timeline(
        generate_mood_track(SUNSET_COLORS)
    )
    ctx.data["gm4_timelines:mood"] = Timeline(timeline_mood)

    ## FOG
    timeline_fog = generate_fog_timeline(
        generate_fog_wave(LENGTH_FOG, FOG_CURVE)
    )
    ctx.data["gm4_timelines:fog"] = Timeline(timeline_fog)

    ## CLOUD
    timeline_cloud = generate_cloud_timeline(
        generate_cloud_height_wave(LENGTH_CLOUD),
        generate_cloud_alpha_wave(LENGTH_CLOUD),
        generate_cloud_shade_wave(LENGTH_CLOUD),
    )
    ctx.data["gm4_timelines:cloud"] = Timeline(timeline_cloud)

    ## GLOOM
    timeline_gloom = generate_gloom_timeline(
        generate_gloom_wave(LENGTH_GLOOM)
    )
    ctx.data["gm4_timelines:gloom"] = Timeline(timeline_gloom)

    ## SEASON
    ctx.data["gm4_timelines:season"] = Timeline(generate_season_timeline())



## | HELPERS
def apply_brightness(color, brightness):
    """
    Scales the R, G and B channels of an RGB or ARGB color and returns it.
    Brightness 1 = unchanged, 0 = black
    """
    digits = color.lstrip("#")
    alpha, rgb = digits[:-6], digits[-6:]
    channels = [int(rgb[i:i + 2], 16) for i in (0, 2, 4)]
    scaled = [min(max(int(c * brightness + 0.5), 0), 255) for c in channels]
    return "#" + alpha + "".join(f"{c:02x}" for c in scaled)

def generate_wave(days, layers, shape, name, ranked=False, default_tick=0):
    """
    Generate a smooth looping wave by stacking sine waves.
    days: loop length
    layers: list of (cycles, strength), where cycles is how often a sine repeats per loop, and strength is how much the sine is weighted in the resulting wave
    shape: function(level, tick) to determine the final value
    name: added to the weather seed to make it different per wave
    ranked: replace value by share of the wave with a lower value
    default_tick: offset for the wave, used to make sure it lines up with noon (6000) or other time
    """
    rng = random.Random(f"{WEATHER_SEED}-{name}")
    waves = [(c, s, rng.uniform(0, math.tau)) for c, s in layers]
    total = sum(s for _, s, _ in waves)

    def level_at(t):
        wave = sum(s * math.sin(math.tau * c * t / days + p) for c, s, p in waves)
        return 0.5 + 0.5 * wave / total

    if ranked:
        samples = sorted(level_at(i * days / 5000) for i in range(5000))

    def sample(day, tick=default_tick):
        level = level_at(day + tick / 24000)
        if ranked:
            level = bisect_left(samples, level) / len(samples)
        return round(shape(level, tick), 3)

    return sample


## | GLOOM
def generate_gloom_wave(days):
    def shape(level, tick):
        # gloom ranges from 0.75 to 1 at noon and 0.01 to 0.5 at midnight.
        noon = 0.75 + 0.25 * level
        midnight = 0.01 + 0.49 * level
        # daylight is a cosine with value 1 at noon, 0 at midnight
        daylight = 0.5 + 0.5 * math.cos(math.tau * (tick - 6000) / 24000)
        return midnight + (noon - midnight) * daylight

    return generate_wave(days, [(5, 0.6), (17, 1.0), (31, 0.7)], shape, "gloom", default_tick=6000)

def generate_gloom_timeline(gloom_wave):
    keyframes = [
    {"ticks": day * DAY_DURATION_TICKS + tick, "value": gloom_wave(day, tick)}
    for day in range(LENGTH_GLOOM)
    for tick in range(0, DAY_DURATION_TICKS, 6000)]

    sky_keyframes = []
    cloud_keyframes = []
    for keyframe in keyframes:
        sky_keyframes.append({
            "ticks": keyframe["ticks"],
            "value": apply_brightness("#ffffff", keyframe["value"])
        })
        cloud_keyframes.append({
            "ticks": keyframe["ticks"],
            "value": apply_brightness("#ffffffff", keyframe["value"])
        })

    return {
        "period_ticks": LENGTH_GLOOM * DAY_DURATION_TICKS,
        "clock": "minecraft:overworld",
        "tracks": {
            "minecraft:visual/sky_light_factor": {
                "modifier": "multiply",
                "keyframes": keyframes
            },
            "minecraft:visual/sky_color": {
                "modifier": "multiply",
                "keyframes": sky_keyframes
            },
            "minecraft:visual/cloud_color": {
                "modifier": "multiply",
                "keyframes": cloud_keyframes
            }
        }
    }


## | CLOUD
def generate_cloud_height_wave(days):
    def shape(level, tick):
        # range between 0.5 and 1.5, applied to cloud height
        return 0.5 + level

    return generate_wave(days, [(4, 1.0), (11, 0.6), (23, 0.4)], shape, "cloud_height")

def generate_cloud_alpha_wave(days):
    def shape(level, tick):
        # level below 0.3 > 0 no clouds
        # level 0.3 to 0.6 > 0..1 fading clouds
        # level above 0.6 > 1 normal clouds
        return min(max((level - 0.3) / 0.3, 0), 1)

    return generate_wave(days, [(7, 0.6), (19, 1.0), (37, 0.5)], shape, ranked=True, name="cloud_alpha")

def generate_cloud_shade_wave(days):
    def shape(level, tick):
        # range between 0.85 and 1, applied to cloud shade
        return 0.85 + 0.15 * level

    return generate_wave(days, [(6, 1.0), (13, 0.6), (29, 0.4)], shape, name="cloud_shade")

def generate_cloud_timeline(height_wave, alpha_wave, shade_wave):
    height_keyframes = []
    color_keyframes = []

    for day in range(LENGTH_CLOUD):
        for tick in range(0, DAY_DURATION_TICKS, 6000):
            ticks = day * DAY_DURATION_TICKS + tick
            height_keyframes.append({"ticks": ticks, "value": height_wave(day, tick)})

            alpha = int(alpha_wave(day, tick) * 255 + 0.5)
            color = apply_brightness(f"#{alpha:02x}ffffff", shade_wave(day, tick))
            color_keyframes.append({"ticks": ticks, "value": color})

    return {
        "period_ticks": LENGTH_CLOUD * DAY_DURATION_TICKS,
        "clock": "minecraft:overworld",
        "tracks": {
            "minecraft:visual/cloud_height": {
                "modifier": "multiply",
                "keyframes": height_keyframes
            },
            "minecraft:visual/cloud_color": {
                "modifier": "multiply",
                "keyframes": color_keyframes
            }
        }
    }


## | FOG
def generate_fog_wave(days, curve):
    def shape(level, tick):
        # interpolate linearly: value = y0 + (y1 - y0) * (how far level is from x0 to x1)
        for (x0, y0), (x1, y1) in zip(curve, curve[1:]):
            if level <= x1:
                value = y0 + (y1 - y0) * (level - x0) / (x1 - x0)
                break
        # add a daily cycle, 1.0 at tick 23000 (before sunrise), and 0.2 at tick 11000,
        # this is applied to the foggyness, so it tends to lift during the day.
        morning = 0.6 + 0.4 * math.cos(math.tau * (tick - 23000) / 24000)
        return max(value, 0.01) ** morning

    return generate_wave(days, [(5, 0.6), (13, 1.0), (29, 0.8)], shape, "fog", ranked=True, default_tick=23000)

def generate_fog_timeline(fog_wave):
    keyframes = [
    {"ticks": day * DAY_DURATION_TICKS + tick, "value": fog_wave(day, tick)}
    for day in range(LENGTH_FOG)
    for tick in range(0, DAY_DURATION_TICKS, 3000)]

    return {
        "period_ticks": LENGTH_FOG * DAY_DURATION_TICKS,
        "clock": "minecraft:overworld",
        "tracks": {
            "minecraft:visual/fog_end_distance": {
                "modifier": "multiply",
                "keyframes": keyframes
            },
            "minecraft:visual/sky_fog_end_distance": {
                "modifier": "multiply",
                "keyframes": keyframes
            },
            "minecraft:visual/cloud_fog_end_distance": {
                "modifier": "multiply",
                "keyframes": keyframes
            },
            "minecraft:visual/star_brightness": {
                "modifier": "multiply",
                "keyframes": keyframes
            }
        }
    }


## | MOOD
def generate_mood_track(options):
    # check which moods are eligible (weight above 0)
    eligible = [option for option in options if option[2] > 0]

    # fill with random moods, at least 1 of each entry.
    rng = random.Random(f"{WEATHER_SEED}-mood")
    weights = [weight for _, _, weight in eligible]
    picks = eligible + rng.choices(eligible, weights=weights, k=LENGTH_MOOD - len(eligible))
    rng.shuffle(picks)

    return picks

def generate_mood_timeline(mood_track):
    period = len(mood_track) * DAY_DURATION_TICKS
    sunrise_sunset_keyframes = []
    sky_light_keyframes = []
    fog_keyframes = []
    sky_keyframes = []

    def horizon_factor(tick):
        day_fraction = (tick / DAY_DURATION_TICKS - 0.25) % 1
        # add some easing to make sun slower at noon, faster at midnight (to match vanilla)
        ease = 0.5 - math.cos(day_fraction * math.pi) / 2
        angle = (2 * day_fraction + ease) / 3
        # find the height of the sun, 1 at noon, -1 midnight
        sun_height = math.cos(angle * 2 * math.pi)
        # stretch the sun_height value, <=-0.4 = 0, 0 = 0.5, >=0.4 = 1
        factor = min(max(sun_height / 0.4 * 0.5 + 0.5, 0), 1)
        return factor

    def by_tick(keyframe):
        return keyframe["ticks"]

    for day, data in enumerate(mood_track):
        # sunset/sunrise colors, these override vanilla values instead of using multiplication
        color = data[0]
        base = [int(color.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
 
        for tick in SUNSET_TICK_SAMPLE_POINTS:
            g = horizon_factor(tick)
            # alpha is high at sunset/sunrise, low at noon/midnight
            alpha = (1 - 0.99 * (1 - math.sin(g * math.pi))) ** 2
            # hue shift to match vanilla
            rgb = [base[0] + 0.3 * (g - 0.5),
                   base[1] + 0.7 * (g * g - 0.25),
                   base[2]]
            argb = [int(min(max(c, 0), 1) * 255) for c in [alpha, *rgb]]

            # sunrise/sunset of a day technically falls on different days, so we wrap them backwards
            offset = tick - DAY_DURATION_TICKS if tick > 18000 else tick
            sunrise_sunset_keyframes.append({
                "ticks": (day * DAY_DURATION_TICKS + offset) % period,
                "value": "#" + "".join(f"{c:02x}" for c in argb),
            })

        brightness = data[1]
        shade = apply_brightness("#ffffff", brightness)
        keyframes_timing_sky_light = [
            {"ticks": day * DAY_DURATION_TICKS + tick, "value": shade}
            for tick in (730, 11270, 13140, 22860)
        ]
        keyframes_timing = [
            {"ticks": day * DAY_DURATION_TICKS + tick, "value": shade}
            for tick in (133, 11867, 13670, 22330)
        ]

        sky_light_keyframes.extend(keyframes_timing_sky_light)
        fog_keyframes.extend(keyframes_timing)
        sky_keyframes.extend(keyframes_timing)

    return {
        "period_ticks": period,
        "clock": "minecraft:overworld",
        "tracks": {
            "minecraft:visual/sunrise_sunset_color": {
                "keyframes": sorted(sunrise_sunset_keyframes, key=by_tick)
            },
            "minecraft:visual/sky_light_color": {
                "modifier": "multiply",
                "keyframes": sorted(sky_light_keyframes, key=by_tick)
            },
            "minecraft:visual/fog_color": {
                "modifier": "multiply",
                "keyframes": sorted(fog_keyframes, key=by_tick)
            },
            "minecraft:visual/sky_color": {
                "modifier": "multiply",
                "keyframes": sorted(sky_keyframes, key=by_tick)
            },
        },
    }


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
