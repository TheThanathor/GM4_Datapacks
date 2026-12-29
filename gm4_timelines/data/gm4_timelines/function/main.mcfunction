schedule function gm4_timelines:main 16t

# cancel if advance_weather is enabled
execute store result score $weather_active gm4_timeline_data run gamerule advance_weather
execute if score $weather_active gm4_timeline_data matches 1 run return 0

# get the values given by cloud and precipitation
execute store result score $overcast_index gm4_timeline_data run time query gm4_timelines:overcast/cloud_height
execute store result score $precipitation_index gm4_timeline_data run time query gm4_timelines:precipitation/cloud_height
execute store result score $season_index gm4_timeline_data run time query gm4_timelines:season/cloud_height
execute store result storage gm4_timelines:temp index.overcast int 1 run scoreboard players operation $overcast_index gm4_timeline_data /= #3000 gm4_timeline_data
execute store result storage gm4_timelines:temp index.precipitation int 1 run scoreboard players operation $precipitation_index gm4_timeline_data /= #3000 gm4_timeline_data
execute store result storage gm4_timelines:temp index.season int 1 run scoreboard players operation $season_index gm4_timeline_data /= #3000 gm4_timeline_data
function gm4_timelines:eval with storage gm4_timelines:temp index
data remove storage gm4_timelines:temp index

scoreboard players operation $score.total gm4_timeline_data = $score.overcast gm4_timeline_data
scoreboard players operation $score.total gm4_timeline_data += $score.precipitation gm4_timeline_data
scoreboard players operation $score.total gm4_timeline_data += $score.season gm4_timeline_data

# dev actionbar
title @a[tag=gm4_timelines_dev] actionbar [{score:{name:"$score.total",objective:"gm4_timeline_data"}}," (",{score:{name:"$score.overcast",objective:"gm4_timeline_data"}},"+",{score:{name:"$score.precipitation",objective:"gm4_timeline_data"}},"+",{score:{name:"$score.season",objective:"gm4_timeline_data"}},")"]

# rain/thunder thresholds
scoreboard players set $weather.current gm4_timeline_data 0
execute if score $score.total gm4_timeline_data > $config.rain_threshold gm4_timeline_data run scoreboard players set $weather.current gm4_timeline_data 1
execute if score $score.total gm4_timeline_data > $config.thunder_threshold gm4_timeline_data run scoreboard players set $weather.current gm4_timeline_data 2

execute if score $weather.current gm4_timeline_data = $weather.before gm4_timeline_data run return 0
scoreboard players operation $weather.before gm4_timeline_data = $weather.current gm4_timeline_data

execute if score $weather.current gm4_timeline_data matches 0 run weather clear
execute if score $weather.current gm4_timeline_data matches 1 run weather rain
execute if score $weather.current gm4_timeline_data matches 2 run weather thunder
