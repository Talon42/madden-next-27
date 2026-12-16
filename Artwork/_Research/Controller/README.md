# Controller artwork

This is the art for Xbox prompts, not the button mapping. To change the art, start with the [Xbox replacement guide](Xbox/README.md) and the root Artwork scripts. The [Controller Config package](../../../Controller%20Config/README.md) installs it.

Play Call's shared circle texture (64Ã—64, FNV-1a identity `44fc6ce217d89f05`) is filtered while the game draws gray and white command rings. Green formation markers still draw normally. The failed offline edit to scene 11/11 in `data0/UIS_GRP_ALL.dat` does **not** ship. On-field receiver icons are separate: they're in the PASSICON bank in `data1/STADATA.dat`.

[Technical notes](TECHNICAL.md) explain which draw calls are filtered and what was tested.
