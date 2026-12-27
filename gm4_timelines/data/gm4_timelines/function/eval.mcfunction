
$execute store result score $score.overcast gm4_timeline_data run data get storage gm4_timelines:weather overcast[$(overcast)]
$execute store result score $score.precipitation gm4_timeline_data run data get storage gm4_timelines:weather precipitation[$(precipitation)]
$execute store result score $score.season gm4_timeline_data run data get storage gm4_timelines:weather season[$(season)]
