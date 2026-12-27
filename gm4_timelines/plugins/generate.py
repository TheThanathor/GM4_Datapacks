from beet import Context, Function
from beet.library.data_pack import Timeline, TimelineTag

from .build.mood import generate_mood_timeline
from .build.night import generate_night_timeline
from .build.overcast import generate_overcast_timeline
from .build.precipitation import generate_precipitation_timeline
from .build.season import generate_season_timeline


## | MAIN
def beet_default(ctx: Context) -> None:

    add_timeline(ctx, "mood", generate_mood_timeline())

    ctx.data["gm4_timelines:night"] = Timeline(generate_night_timeline())

    precipitation_timeline, precipitation_function = generate_precipitation_timeline()
    add_timeline(ctx, "precipitation", precipitation_timeline)

    overcast_timeline, overcast_function = generate_overcast_timeline()
    add_timeline(ctx, "overcast", overcast_timeline)

    season_timeline, season_function = generate_season_timeline()
    add_timeline(ctx, "season", season_timeline)

    weather_function = overcast_function + "\n" + precipitation_function + "\n" + season_function
    ctx.data["gm4_timelines:register_rain"] = Function(weather_function)

# we split the timelines into 1 file per track to keep the files smaller
def add_timeline(ctx, name, timeline):
    ids = []
    for track, data in timeline["tracks"].items():
        timeline_id = f"gm4_timelines:{name}/{track.split('/')[-1]}"
        ctx.data[timeline_id] = Timeline({**timeline, "tracks": {track: data}})
        ids.append(timeline_id)
    ctx.data[f"gm4_timelines:{name}"] = TimelineTag({"values": ids})
