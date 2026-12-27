from ..globals import mix

DAY = 24000
MOON_LIGHT = [1.0, 0.75, 0.5, 0.25, 0.0, 0.25, 0.5, 0.75]
# time when internal skylight (starts decreasing, lowest, starts increasing, highest)
TICK_TIMES = (12040, 13670, 22331, 23961)

# determines values for (new moon, full moon)
SKY_COLOR = ("#030408", "#141c30")
FOG_COLOR = ("#020205", "#0b0f1a")
SKY_LIGHT_COLOR = ("#0a0a0e", "#262e45")
CLOUD_COLOR = ("#404048", "#ffffff")
STAR_BRIGHTNESS = (1.0, 0.25)


def generate_night_timeline():
    period = len(MOON_LIGHT) * DAY
    info = {
        "sky_color": ("alpha_blend", TICK_TIMES),
        "fog_color": ("alpha_blend", TICK_TIMES),
        "sky_light_color": ("multiply", TICK_TIMES),
        "cloud_color": ("multiply", TICK_TIMES),
        "star_brightness": ("multiply", TICK_TIMES),
    }
    frames = {name: [] for name in info}

    for day, moon in enumerate(MOON_LIGHT):
        sky = mix(*SKY_COLOR, moon)
        fog = mix(*FOG_COLOR, moon)
        # (value by day, value by night)
        values = {
            "sky_color": ("#00" + sky[1:], "#ff" + sky[1:]),
            "fog_color": ("#00" + fog[1:], "#ff" + fog[1:]),
            "sky_light_color": ("#ffffff", mix(*SKY_LIGHT_COLOR, moon)),
            "cloud_color": ("#ffffffff", "#ff" + mix(*CLOUD_COLOR, moon)[1:]),
            "star_brightness": (0.0, round(STAR_BRIGHTNESS[0] + (STAR_BRIGHTNESS[1] - STAR_BRIGHTNESS[0]) * moon, 3)),
        }
        for name, (by_day, by_night) in values.items():
            times = info[name][1]
            for tick, value in zip(times, (by_day, by_night, by_night, by_day)):
                frames[name].append({"ticks": (day * DAY + tick) % period, "value": value})

    return {
        "clock": "minecraft:overworld",
        "period_ticks": period,
        "tracks": {
            f"minecraft:visual/{name}": {
                "modifier": modifier,
                "keyframes": sorted(frames[name], key=lambda k: k["ticks"]),
            }
            for name, (modifier, _) in info.items()
        },
    }
