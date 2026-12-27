import math
import random
from bisect import bisect_left

WEATHER_SEED = "WatEenWeertjeHe"
DAY = 24000
RAIN_SAMPLE_FREQ = 3000

def mix(a, b, t):
    """Blend two "#rrggbb" colors; t=0 gives a, t=1 gives b."""
    pairs = [(int(a[i:i + 2], 16), int(b[i:i + 2], 16)) for i in (1, 3, 5)]
    return "#" + "".join(f"{int(x + (y - x) * t + 0.5):02x}" for x, y in pairs)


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
