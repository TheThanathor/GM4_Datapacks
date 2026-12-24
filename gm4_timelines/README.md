# Timeline Module

The module works by adding 5 additional Timelines to the vanilla overworld, each contributing to certain environment attributes.

## Fog
Determines how foggy the day is. Higher fog density also darkens stars at night.
Fog will naturally clear up during the day, being most prevalent just after sunrise.
- fog_end_distance
- sky_fog_end_distance
- cloud_fog_end_distance
- star_brightness

## Cloud
Varies the height and visibility of clouds. Days can be clear (30%), somewhat cloudy (30%) and cloudy (40%).
- cloud_height
- cloud_color

## Gloom
Makes certain days darker by lowering the visible sky light (has no effect on monster spawns).
- sky_light_factor
- sky_color
- cloud_color

## Mood
Determines the color of the sunrise/sunset, as well as the general brightness of the day (together with gloom).
- sky_color
- fog_color
- sky_light_color
- sunrise_sunset_color

## Season
Goes through the 4 seasons, applying a light tint to sky and fog, as well as some other changes (see generator.py). Seasons are fairly consistent, blending smoothly between each other.
- sky_color
- fog_color
- sky_light_color
- water_fog_color
- cloud_height
- fog_end_distance
- water_fog_end_distance
- star_brightness
