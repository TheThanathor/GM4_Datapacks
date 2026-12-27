import math

from ..globals import mix, generate_wave, DAY, RAIN_SAMPLE_FREQ

PRECIPITATION_DAYS = 89
TICKS = [
    (133, True),
    (6000, True),
    (11867, True),
    (13670, False),
    (18000, False),
    (22330, False)
]

RAIN_SCORE = {
    "dense": -50,
    "nearby": 40,
}

FOG_CURVE = [
    # (percentage, foggyness) - e.g. the foggiest 25% of days have a foggyness at or below 0.25, foggyness is a multiplier to the fog distance
    (0.00, 0.01),
    (0.10, 0.05),
    (0.15, 0.15),
    (0.25, 0.25),
    (0.55, 0.4),
    (0.75, 0.5),
    (0.90, 1.0),
    (1.00, 1.0)
    ]

# effects at the thickest fog, scaled down for thinner fog
CLOUD_HEIGHT_DROP = 0.3
CLOUD_COLOR = "#8c8e98"
SKY_COLOR_ALPHA = 0.7
SKY_COLOR = "#7c828c"
FOG_COLOR_ALPHA = 0.8
FOG_TINT = {
    "day": "#9ea4ae",
    "night": "#0c0e14",
    "bright": "#dce2ec", # used to brighten dense fog sometimes, can also happen at night
    "dark": "#3a3e48", # used to brighten from pure black during the day if fog is dark
}



def argb(alpha, color):
    return f"#{int(alpha * 255 + 0.5):02x}{color[-6:]}"


def generate_precipitation_rain_storage(fog_wave, start_wave):
    def clamp(x):
        return min(max(x, 0), 1)

    def at(tick):
        day, time = divmod(tick % (PRECIPITATION_DAYS * DAY), DAY)
        value = fog_wave(day, time)
        density = clamp((0.4 - value) / 0.35)
        return density, (1 - value) * start_wave(day, time)

    scores = []
    for tick in range(0, PRECIPITATION_DAYS * DAY, RAIN_SAMPLE_FREQ):
        middle = tick + RAIN_SAMPLE_FREQ // 2
        density, start = at(middle)
        nearby = max(at(middle + d)[0] for d in (-6000, -3000, 3000, 6000))
        approaching = max(nearby - density, 0)
        high_start = clamp(start / 0.5)
        score = (RAIN_SCORE["dense"] * density * (1 - high_start)
                 + RAIN_SCORE["nearby"] * approaching * high_start)
        scores.append(round(score))
    return f"data modify storage gm4_timelines:weather precipitation set value {scores}"

def generate_precipitation_timeline():
    def fog_shape(level, tick):
        for (x0, y0), (x1, y1) in zip(FOG_CURVE, FOG_CURVE[1:]):
            if level <= x1:
                value = y0 + (y1 - y0) * (level - x0) / (x1 - x0)
                break
        # thickest before sunrise (tick 23000), lifting during the day
        morning = 0.6 + 0.4 * math.cos(math.tau * (tick - 23000) / DAY)
        return max(value, 0.01) ** morning

    def tint_shape(level, tick):
        if level > 0.75:
            return min((level - 0.75) / 0.1, 1)
        if level < 0.25:
            return -min((0.25 - level) / 0.1, 1)
        return 0

    fog_wave = generate_wave(PRECIPITATION_DAYS, [(5, 0.6), (13, 1.0), (29, 0.8)],
                             fog_shape, "fog", True)
    tint_wave = generate_wave(PRECIPITATION_DAYS, [(7, 0.8), (17, 1.0), (41, 0.5)],
                              tint_shape, "fog_tint", True)
    start_wave = generate_wave(PRECIPITATION_DAYS, [(9, 0.7), (19, 1.0), (43, 0.5)],
                               lambda level, tick: 0.25 + 0.75 * level,
                               "fog_start", True)

    distances = ["fog_end_distance", "fog_start_distance", "sky_fog_end_distance",
                 "cloud_fog_end_distance", "star_brightness", "cloud_height", "cloud_color"]
    modifiers = {name: "multiply" for name in distances}
    modifiers.update({"sky_color": "alpha_blend", "fog_color": "alpha_blend"})
    frames = {name: [] for name in modifiers}

    for day in range(PRECIPITATION_DAYS):
        for tick, is_day in TICKS:
            value = fog_wave(day, tick)
            fog = 1 - value

            tint = tint_wave(day, tick)

            normal = mix(FOG_TINT["night"], FOG_TINT["day"], is_day)
            if tint > 0:
                dense = min(max((0.3 - value) / 0.1, 0), 1)
                tint *= is_day + (1 - is_day) * dense
            if tint >= 0:
                fog_color = mix(normal, FOG_TINT["bright"], tint)
            else:
                dark = mix("#000000", FOG_TINT["dark"], is_day)
                fog_color = mix(normal, dark, -tint)
            values = {name: value for name in distances}
            values.update({
                "fog_start_distance": round(fog * start_wave(day, tick), 3),
                "cloud_height": round(1 - CLOUD_HEIGHT_DROP * fog, 3),
                "cloud_color": argb(1, mix("#ffffff", CLOUD_COLOR, fog)),
                # gray by day, black by night, so the night sky never brightens
                "sky_color": argb(SKY_COLOR_ALPHA * fog, mix("#000000", SKY_COLOR, is_day)),
                "fog_color": argb(FOG_COLOR_ALPHA * fog, fog_color)
            })
            for name, v in values.items():
                frames[name].append({"ticks": day * DAY + tick, "value": v})

    timeline = {
        "clock": "minecraft:overworld",
        "period_ticks": PRECIPITATION_DAYS * DAY,
        "tracks": {
            f"minecraft:visual/{name}": {"modifier": modifiers[name], "keyframes": keys}
            for name, keys in frames.items()
        },
    }
    function = generate_precipitation_rain_storage(fog_wave, start_wave)

    return timeline, function
