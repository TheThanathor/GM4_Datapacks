import math
import random
from ..globals import mix, WEATHER_SEED

DAY = 24000
MOOD_DAYS = 97
TICKS = [71, 310, 565, 730, 11270, 11397, 11522, 11690, 11929, 12243, 12358,
         12512, 12613, 12732, 12841, 13035, 13252, 13775, 13888, 14039, 14192,
         21807, 21961, 22112, 22225, 22748, 22965, 23159, 23272, 23488, 23642,
         23757]

# sunrise/sunset tints
SUNRISE_COLORS = [ # (color, weight)
    ("#ffa845", 1)
]
SUNSET_COLORS = [
    ("#d85f33", 1)
]

# how much the tint can influence different attributes at full sunset/sunrise
SKY_COLOR_STRENGTH = 0.35
FOG_COLOR_STRENGTH = 0.5
SKY_LIGHT_COLOR_STRENGTH = 0.75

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
            for name, value in values.items():
                frames[name].append({"ticks": ticks, "value": value})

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
