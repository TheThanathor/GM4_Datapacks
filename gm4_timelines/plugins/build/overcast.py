from ..globals import mix, generate_wave, DAY, RAIN_SAMPLE_FREQ

OVERCAST_DAYS = 79
TICKS = [
    (133, True),
    (6000, True),
    (11867, True),
    (13670, False),
    (18000, False),
    (22330, False)
]

# multipliers for full cloud cover, at no cloud cover there is no effect
SKY_FOG_END_DISTANCE = 0.6
SKY_COLOR = 0.18
SKY_LIGHT_COLOR = "#dcdce2"

HEAVY = { # settings for heavily overcast days
    "share": 0.12, # frequency of heavy overcast
    "fade": 0.06, # length of fading to and from
    "day_alpha": 0.85, # how much darker to make sky during day
    "night_alpha": 0.25, # how much darker to make sky during night
    "cloud_color": "#6a6c74",
    "sky_fog_color": "#62666f",
    "sky_light_color": "#9698a6",
    "sky_fog_end_distance": 0.35,
    "rain_ramp": 0.05
}

RAIN_SCORE = {
    "no_clouds": -40,
    "full_cover": 10,
    "low_clouds": 15,
    "dark_clouds": 20,
    "heavy": 40,
}

def generate_overcast_rain_storage(height, cover, shade, heavy_wave):
    def clamp(x):
        return min(max(x, 0), 1)

    scores = []
    heavy_fraction = 0
    for tick in range(0, OVERCAST_DAYS * DAY, RAIN_SAMPLE_FREQ):
        day, time = divmod(tick + RAIN_SAMPLE_FREQ // 2, DAY)
        heavy = heavy_wave(day, time)

        if heavy > 0:
            heavy_fraction = min(heavy_fraction + HEAVY["rain_ramp"], 1.0)
        else:
            heavy_fraction = 0.0

        amount = max(cover(day, time), heavy)
        low = clamp(1.5 - height(day, time))
        dark = clamp((1 - shade(day, time)) / 0.15)
        score = (
                   RAIN_SCORE["no_clouds"] * (1 - amount)
                 + amount * (RAIN_SCORE["full_cover"]            
                             + RAIN_SCORE["low_clouds"] * low
                             + RAIN_SCORE["dark_clouds"] * dark
                            )
                 + RAIN_SCORE["heavy"] * heavy * heavy_fraction
                )
        scores.append(round(score))
    return f"data modify storage gm4_timelines:weather overcast set value {scores}"


def generate_overcast_timeline():
    def wave(name, layers, shape, ranked=False):
        return generate_wave(OVERCAST_DAYS, layers, shape, name, ranked)

    # cloud height multiplier, 0.5 to 1.5
    height = wave("cloud_height", [(4, 1.0), (11, 0.6), (23, 0.4)],
                  lambda level, tick: 0.5 + level)
    # cover: no clouds 30% of the time, fading 30%, full 40%
    cover = wave("cloud_alpha", [(7, 0.6), (19, 1.0), (37, 0.5)],
                 lambda level, tick: min(max((level - 0.3) / 0.3, 0), 1), ranked=True)
    # cloud brightness, 0.85 to 1
    shade = wave("cloud_shade", [(6, 1.0), (13, 0.6), (29, 0.4)],
                 lambda level, tick: 0.85 + 0.15 * level)
    # add occasional heavy overcast
    start = 1 - HEAVY["share"] - HEAVY["fade"]
    heavy_wave = wave("cloud_heavy", [(7, 1.0), (19, 0.8), (37, 0.4)],
                      lambda level, tick: min(max((level - start) / HEAVY["fade"], 0), 1),
                      ranked=True)

    modifiers = {
        "cloud_height": "multiply",
        "cloud_color": "multiply",
        "sky_fog_end_distance": "multiply",
        "sky_color": "alpha_blend",
        "fog_color": "alpha_blend",
        "sky_light_color": "multiply",
        "star_brightness": "multiply",
    }
    frames = {name: [] for name in modifiers}

    def argb(alpha, color):
        return f"#{int(alpha * 255 + 0.5):02x}{color[1:]}"

    for day in range(OVERCAST_DAYS):
        for tick, is_day in TICKS:
            heavy = heavy_wave(day, tick)
            amount = max(cover(day, tick), heavy)
            cloud = mix(mix("#000000", "#ffffff", shade(day, tick)), HEAVY["cloud_color"], heavy)
            sky_fog = 1 + (SKY_FOG_END_DISTANCE - 1) * amount
            gray = HEAVY["sky_fog_color"] if is_day else "#000000"
            alpha = HEAVY["day_alpha"] if is_day else HEAVY["night_alpha"]
            values = {
                "cloud_height": height(day, tick),
                "cloud_color": argb(amount, cloud),
                "sky_fog_end_distance": round(sky_fog + (HEAVY["sky_fog_end_distance"] - sky_fog) * heavy, 3),
                "sky_color": argb(SKY_COLOR * amount + (alpha - SKY_COLOR) * heavy, mix("#000000", gray, heavy)),
                "fog_color": argb(alpha * heavy, gray),
                "sky_light_color": mix(mix("#ffffff", SKY_LIGHT_COLOR, amount), HEAVY["sky_light_color"], heavy),
                "star_brightness": 1 - heavy,
            }
            for name, value in values.items():
                frames[name].append({"ticks": day * DAY + tick, "value": value})

    timeline = {
        "clock": "minecraft:overworld",
        "period_ticks": OVERCAST_DAYS * DAY,
        "tracks": {
            f"minecraft:visual/{name}": {"modifier": modifiers[name], "keyframes": keys}
            for name, keys in frames.items()
        },
    }
    function = generate_overcast_rain_storage(height, cover, shade, heavy_wave)

    return timeline, function
