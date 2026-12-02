Two scripts so far, 
One for baking in rotation in block models into the models themselfs as minecraft java dosn't like rotations in block models :3 (like 90 degree rotations)
``` python ./bake_block_model_rotations.py 'path/model.json' ```
note if you have negitive values in your block model it'll make it positive UvU (I just kept encountering the issue in my things so I asked a Local LLM (deepseak code) to make a python script for it)
SO DON'T use it on something you don't have a copy of YvY LIKE I DON'T TRUST THE SCRIPT WHY SHOULD YOU?

and Two requires Pillow, that searches for non-indexed pngs and then indexes them for you! Same warnings as before but the input is a folder path! :D Review the files afterwards for any colours that might be missing YvY
If you trust the text generator that created it suposidly it trys to keep every colour upto 252 colours or so~ 
``` python ./index_pngs 'path' ```

find_grass_colors: as simple as it's name useful for polytone grass colors. just get the world genration datapack from a mod via source code or whatever~ and direct it to that data and it'll read it all and turn it into easly formated indexed colormap, along with json info to direct the correct colors