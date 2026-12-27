execute unless score timelines gm4_modules matches 1 run data modify storage gm4:log queue append value {type:"install",module:"Timelines"}
execute unless score timelines gm4_earliest_version < timelines gm4_modules run scoreboard players operation timelines gm4_earliest_version = timelines gm4_modules
scoreboard players set timelines gm4_modules 1

scoreboard objectives add gm4_timeline_data dummy

scoreboard players set #3000 gm4_timeline_data 3000

# disable weather
execute unless score $weather_disabled gm4_timeline_data matches 1 run gamerule advance_weather false
execute unless score $weather_disabled gm4_timeline_data matches 1 run data modify storage gm4:log queue append value {type:"text",message:{"text":"[INFO] Timelines changed gamerule advance_weather to false"}}
scoreboard players set $weather_disabled gm4_timeline_data 1

function gm4_timelines:register_rain
schedule function gm4_timelines:main 16t

#$moduleUpdateList
