import math
import random
from ..globals import mix, WEATHER_SEED, DAY

MOOD_DAYS = 97
TICKS = [71, 310, 565, 730, 11270, 11397, 11522, 11690, 11929, 12243, 12358,
         12512, 12613, 12732, 12841, 13035, 13252, 13775, 13888, 14039, 14192,
         21807, 21961, 22112, 22225, 22748, 22965, 23159, 23272, 23488, 23642,
         23757]
DAY_TICKS = [2000, 3500, 5000, 6000, 7000, 8500, 10000]

# sunrise/sunset tints
SUNRISE_COLORS = [  # (color, weight)
    ("#ffa845", 8), # from summit timeline
    ("#ffd27a", 7),
    ("#ffbe98", 6),
    ("#ff9e8a", 5),
    ("#f58cb0", 4),
    ("#ffe3b0", 4),
    ("#ff6f4e", 2),
    ("#c99ad8", 1),
]
SUNSET_COLORS = [  # (color, weight)
    ("#d85f33", 8), # from summit timeline
    ("#f08c32", 7),
    ("#e8b45a", 5),
    ("#e2554a", 5),
    ("#d9607a", 4),
    ("#c2321f", 3),
    ("#c9966e", 3),
    ("#b0486e", 2),
    ("#8c5a9e", 1),
]
DAYTIME_COLORS = [  # (color, weight)
    ("#78a7ff", 10), # vanila color
    ("#6db4ff", 6),
    ("#8fbcff", 5),
    ("#5c92ff", 5),
    ("#8cd0ff", 4),
    ("#4d7cff", 3), # from summit timeline
    ("#3d6ae8", 3),
    ("#a3c4ff", 3),
    ("#55c4f0", 2),
    ("#8a9cff", 1),
    ("#b8cdf5", 1),
]

# how much the tint can influence different attributes at full sunset/sunrise
SKY_COLOR_STRENGTH = 0.35
FOG_COLOR_STRENGTH = 0.5
SKY_LIGHT_COLOR_STRENGTH = 0.75

DAYTIME_SKY_STRENGTH = 0.8
DAYTIME_FOG_STRENGTH = 0.33

def pick_days(options, seed):
    # add each color at least once, the rest are picked based on weight
    rng = random.Random(seed)
    colors = [c for c, _ in options]
    picks = colors + rng.choices(colors, [w for _, w in options], k=MOOD_DAYS - len(colors))
    rng.shuffle(picks)
    return picks


def horizon_strength(tick):
    # try to match vanilla, returns 1 when sun is on the horizon, 0 when it's noon/midnight
    d = (tick / DAY - 0.25) % 1
    e = 0.5 - math.cos(d * math.pi) / 2
    height = math.cos((2 * d + e) / 3 * math.tau)
    g = min(max(height / 0.4 * 0.5 + 0.5, 0), 1)
    return (1 - 0.99 * (1 - math.sin(g * math.pi))) ** 2


def argb(alpha, color):
    return f"#{int(alpha * 255 + 0.5):02x}{color[1:]}"


def generate_mood_timeline():
    period = MOOD_DAYS * DAY
    sunsets = pick_days(SUNSET_COLORS, f"{WEATHER_SEED}-sunset")
    sunrises = pick_days(SUNRISE_COLORS, f"{WEATHER_SEED}-sunrise")
    daytimes = pick_days(DAYTIME_COLORS, f"{WEATHER_SEED}-daytime")

    modifiers = {
        "sky_color": "alpha_blend",
        "fog_color": "alpha_blend",
        "sky_light_color": "multiply",
        "sunrise_sunset_color": "override",
    }
    frames = {name: [] for name in modifiers}

    for day in range(MOOD_DAYS):
        for tick in TICKS:
            morning = tick < 6000 or tick > 18000
            color = (sunrises if morning else sunsets)[day]
            strength = horizon_strength(tick)
            offset = tick - DAY if tick > 18000 else tick
            ticks = (day * DAY + offset) % period

            values = {
                "sky_color": argb(SKY_COLOR_STRENGTH * strength, color),
                "fog_color": argb(FOG_COLOR_STRENGTH * strength, color),
                "sky_light_color": mix("#ffffff", color, SKY_LIGHT_COLOR_STRENGTH * strength),
                "sunrise_sunset_color": argb(strength, color),
            }

            # swap from sunset to daytime color while both are invisible
            clear = argb(0, daytimes[day])
            if tick == 11270:
                frames["sky_color"].append({"ticks": ticks, "value": clear})
                frames["fog_color"].append({"ticks": ticks, "value": clear})
            for name, value in values.items():
                frames[name].append({"ticks": ticks, "value": value})
            if tick == 730:
                frames["sky_color"].append({"ticks": ticks, "value": clear})
                frames["fog_color"].append({"ticks": ticks, "value": clear})
 
        # apply daytime color
        for tick in DAY_TICKS:
            strength = math.sin(math.pi * (tick - 730) / (11270 - 730))
            frames["sky_color"].append({
                "ticks": day * DAY + tick,
                "value": argb(DAYTIME_SKY_STRENGTH * strength, daytimes[day]),
            })
            frames["fog_color"].append({
                "ticks": day * DAY + tick,
                "value": argb(DAYTIME_FOG_STRENGTH * strength, daytimes[day]),
            })

    return {
        "clock": "minecraft:overworld",
        "period_ticks": period,
        "tracks": {
            f"minecraft:visual/{name}": {
                "modifier": modifier,
                "keyframes": sorted(frames[name], key=lambda k: k["ticks"]),
            }
            for name, modifier in modifiers.items()
        },
    }
