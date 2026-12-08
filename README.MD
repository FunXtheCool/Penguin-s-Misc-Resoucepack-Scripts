# Penguin's Resource-pack Program:
## About:
> Meant to be a simple program that did simple bulk recoloring and other small things I needed.... Originally AI slop python files but I don't trust AI long term so was just remaking it in something I know~ with proper GUI~ 

NOT EVEN CLOSE TO THAT CURRENTLY Features I needed don't even work YvY
Don't build and use and expect much at all SOB but feel free to contribute!! If i know you a tiny bit~ YvY

As for why I'm making a stand-alone program and not some funky visual studio code extension: I really only been in okay practice with C# and I only trust something I made myself
## AI USAGE:
While I'm not opposed to usage of AI this project uses as little as possible as there's no good need, The most I ask of it is to review something I made that I cannot debug myself But all GUI, project planning, visual design, poorly worded things are Human made, If something is fully made by AI it's commented as such, and Noted to Be remade. All Core features that are essenal to make the program work Should not and Will not Be made by AI for stability in the future.

## Goals: (New WHY NEW)
> Goals are separated into a few sections: File explorer, Image editor, Source-Control, and finally extra tools I WANTED TO START WITH!!!

### File Explorer:
> Taken inspiration from Visual Studio Code in looks/feel with future plans to add similar functions specifically to help in resource-pack making, Ordered by Things I want to add first to Least of my priorities:
- Get working folder opening/showing to visualize files
- Allow opening & editing of Image files (.png, .tga, .jpg) (See Image editing for more info)
- Allow opening & editing of Text files (mcmeta, json, core shader files etc.)
- Search function for the open folder (Quite useful in finding specific strings in text files and incorrect file names)
- Json lint 
- Custom lint for mcmeta, along with helpful things for figuring out pack version and animation overlay to show visually for animated textures
- Shader files lint
- Audio player for sounds: although kind of on your own in adding and such feel free to suggest some features I guess :3 
### Source Control:
>  Simply allows git control and such to help in reducing file-loss, mistakes and other useful features I found myself using
- Figure out what this fully entails!
### Image editor
> THE THING I"M DREADING THE MOST Mainly Required to be made because I'm broke to buy a proper art program~ and what I was using previously sucks ass~ :sob:
- Figure-out what this fully entails
- VISALIZING THE ACTAL IMAGE!!! (To be editable rah) This includes adding layers
- pen (No color variation)
- pencil (Color variation)
- eraser
- Color picker (ALT KEYBIND)
- Color Wheal thing: (Translation between rgb, hsl, hsv and hex as main)
- Bucket Fill (local, Global, merged layers & single layered)
- Select tools: lasso, ellipse, rectangle, and fuzzy select tool!
### Extra Tools (WHY THIS STARTED)
> THIS is stuff that was AI slop I wanted to move into something I made and know how it works.
- Image optimizer: Find pixels at 0% transparency and deletes them
- Bulk PNG indexing for a entire pack
- Recoloring program to switch color-pallets (Induvial and bulk)
- Automatic Block Model Optimizations
> - Applys cullfaces to the edges of blocks.
> - Removes un-viewable Faces for flat planes.
> - Removes Faces covered by other blocks (Logs and opens What Models This is done to incase of a error)
> - Fixes Rotation Errors to cause problems for Java (Anything that's a 90 degree turn will be reshaped to do that and UV's fixed for this)