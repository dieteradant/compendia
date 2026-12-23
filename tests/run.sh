#!/bin/bash
# usage: run.sh "<lua steps>" outdir     needs PCSX=/path/to/PCSX-Redux
here=$(cd "$(dirname "$0")" && pwd); out=$2; mkdir -p "$out/portable"
{ echo "OUT='$out'; STEPS={$1}"; cat "$here/drive.lua"; } > "$out/drive.lua"
"$PCSX" -no-ui -portable "$out/portable" -stdout -lua_stdout -testmode -fastboot -interpreter -loadiso "${DISC:-$here/../disc/compendia.cue}" -run -dofile "$out/drive.lua" > "$out/log.txt" 2>&1 &
p=$!; ( sleep ${LIMIT:-60}; kill $p 2>/dev/null ) & w=$!; wait $p; echo "exit $?"; kill $w 2>/dev/null
grep -E 'SHOT|DONE|LUAERR' "$out/log.txt"
grep '^SHOT' "$out/log.txt" | while read _ name w h bpp _; do
  fmt=bgr555le; [ "$bpp" = 1 ] && fmt=rgb24
  ffmpeg -loglevel error -y -f rawvideo -pixel_format $fmt -video_size ${w}x$h -i "$out/$name.raw" -vf scale=960:720:flags=lanczos "$out/$name.png"; done
