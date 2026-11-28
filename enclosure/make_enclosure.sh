#!/usr/bin/env bash
# Re-export the enclosure STLs and preview images.
set -euo pipefail

cd "$(dirname "$0")/.."
mkdir -p enclosure previews

if ! command -v openscad >/dev/null 2>&1; then
    echo "error: openscad is not installed" >&2
    exit 1
fi

openscad --export-format binstl -D 'part="base"' -D 'show_mockup=false' \
    -o enclosure/c1101pcb_box_base.stl \
    enclosure/c1101pcb_box.scad

openscad --export-format binstl -D 'part="lid"' -D 'show_mockup=false' \
    -o enclosure/c1101pcb_box_lid.stl \
    enclosure/c1101pcb_box.scad

render_png() {
    local output=$1
    shift

    if command -v xvfb-run >/dev/null 2>&1; then
        xvfb-run -a -s "-screen 0 1600x1100x24" \
            openscad --imgsize=1600,1100 --projection=p "$@" -o "$output" \
            enclosure/c1101pcb_box.scad
    else
        openscad --imgsize=1600,1100 --projection=p "$@" -o "$output" \
            enclosure/c1101pcb_box.scad
    fi
}

# Base with a translucent PCB/module mock-up, viewed from the USB end.
render_png previews/box_base_fit.png \
    -D 'part="base_mockup"' \
    --camera=-95,143,110,27.5,24,10

# The opposite end, showing the CC1101 SMA/antenna opening.
render_png previews/box_base_antenna.png \
    -D 'part="base_mockup"' \
    --camera=-95,-95,110,27.5,24,10

# Lid outside view, showing the vents, LED window, and countersunk screws.
render_png previews/box_lid_preview.png \
    -D 'part="lid"' \
    --camera=-80,-80,90,27.5,24,25

# Exploded assembly view.
render_png previews/box_assembly.png \
    -D 'part="assembly"' -D 'show_mockup=true' -D 'explode=20' \
    --camera=-105,-105,120,27.5,24,16

ls -lh \
    enclosure/c1101pcb_box_base.stl \
    enclosure/c1101pcb_box_lid.stl \
    previews/box_base_fit.png \
    previews/box_base_antenna.png \
    previews/box_lid_preview.png \
    previews/box_assembly.png
