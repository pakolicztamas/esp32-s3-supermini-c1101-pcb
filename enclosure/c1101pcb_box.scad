// c1101pcb_box.scad
// Two-piece, print-in-place-free enclosure for the ESP32-S3 SuperMini +
// CC1101 433 MHz carrier board in this repository.
//
// Coordinate system:
//   +X = right, +Z = up, and +Y is the top of the KiCad top view.  KiCad
//   stores +Y downward, so board Y coordinates are mirrored into this model
//   with board_y().  The PCB outline is x=0..55, y=0..48, the ESP32 USB end
//   is at KiCad y=0 (the +Y side here), and the CC1101 antenna is at KiCad
//   y=48 (the -Y side here).  The PCB bottom sits at z=5.
//
// Print:
//   base: floor on the bed
//   lid:  outside/top face on the bed (the 90-degree countersinks print as
//         self-supporting cones; no supports are required)
//
// All dimensions are millimetres.

$fn = 64;

part = "assembly";        // "base", "lid", or "assembly"
show_mockup = true;       // show a translucent PCB/module mockup
explode = 12;             // lid lift for the assembly preview only

// --------------------------------------------------------------------------
// Board / stack-up parameters
// --------------------------------------------------------------------------
pcb_w = 55.0;
pcb_h = 48.0;
pcb_t = 1.6;

// KiCad board coordinates have +Y downward in the top view, while OpenSCAD
// has +Y upward.  Mirror the board Y coordinate so the enclosure is modelled
// from the PCB top side (the USB end stays at the same end as the KiCad top
// view).  Without this, the USB and antenna openings end up on the wrong
// short walls.
function board_y(y) = pcb_h - y;

// The PCB sits on 5 mm standoffs.  The current module stack uses 10.5 mm
// female headers (a common tall variant); the module PCBs are ~1.2 mm thick.
standoff_h = 5.0;
pcb_top = standoff_h + pcb_t;             // 6.6 mm
header_h = 10.5;
module_pcb_t = 1.2;
module_pcb_bottom = pcb_top + header_h;   // 17.1 mm
module_pcb_top = module_pcb_bottom + module_pcb_t; // 18.3 mm
usb_center_z = module_pcb_top + 1.7;      // 20.0 mm
sma_center_z = module_pcb_bottom + 0.6;   // 17.7 mm

// --------------------------------------------------------------------------
// Box parameters
// --------------------------------------------------------------------------
clearance = 2.0;          // PCB edge to inside wall
wall = 3.2;
floor_t = 2.4;
inner_h = 26.0;           // floor top to base rim

// PCB mounting holes (same coordinates as the KiCad board, mirrored to the
// enclosure coordinate system).  The set is symmetric, but keeping the
// transform here documents the mapping.
pcb_holes_ki = [[4.0, 4.0], [51.0, 4.0], [4.0, 44.0], [51.0, 44.0]];
pcb_holes = [for (p = pcb_holes_ki) [p[0], board_y(p[1])]];
standoff_od = 6.0;
standoff_pilot_d = 2.7;   // M3 self-tapping screw pilot
standoff_pilot_depth = 5.0;

// Inside cavity and outside envelope
cav_x0 = -clearance;
cav_y0 = -clearance;
cav_x1 = pcb_w + clearance;
cav_y1 = pcb_h + clearance;
outer_x0 = cav_x0 - wall;
outer_y0 = cav_y0 - wall;
outer_x1 = cav_x1 + wall;
outer_y1 = cav_y1 + wall;

cav_w = cav_x1 - cav_x0;
cav_h = cav_y1 - cav_y0;
outer_w = outer_x1 - outer_x0;
outer_h = outer_y1 - outer_y0;
cx = (outer_x0 + outer_x1) / 2;
cy = (outer_y0 + outer_y1) / 2;

// Lid
lid_t = 3.0;
lid_overhang = 2.0;
lid_w = outer_w + 2 * lid_overhang;
lid_h = outer_h + 2 * lid_overhang;
lid_r = 6.0;
lip_t = 2.0;
lip_h = 2.0;
lip_gap = 0.2;            // clearance between lip and cavity wall

// Four lid screws, placed at the middle of each wall, outside the PCB area.
boss_od = 6.0;
boss_pilot_d = 2.7;       // M3 self-tapping screw pilot
boss_pilot_depth = 12.0;
boss_x = outer_x0 + wall / 2;       // left
boss_y = outer_y0 + wall / 2;       // top
boss_x2 = outer_x1 - wall / 2;      // right
boss_y2 = outer_y1 - wall / 2;      // bottom
// The top/bottom screws are shifted slightly off-centre so the USB-C
// opening can be generous without leaving a very thin wall next to a boss.
boss_top_x = 29.0;
boss_bottom_x = 29.0;
boss_positions = [
    [boss_x,  (cav_y0 + cav_y1) / 2],
    [boss_x2, (cav_y0 + cav_y1) / 2],
    [boss_top_x, boss_y],
    [boss_bottom_x, boss_y2]
];

screw_clearance_d = 3.4;  // M3 clearance
screw_head_d = 6.2;       // M3 flat-head countersink
countersink_depth = 1.8;

// Openings
usb_x = 17.54;            // ESP32-S3 USB-C centreline
usb_z = usb_center_z;
usb_w = 14.0;
usb_h = 7.5;
usb_r = 2.0;

sma_x = 39.5;             // CC1101 SMA centreline
sma_z = sma_center_z;
sma_hole_d = 12.0;

// --------------------------------------------------------------------------
// Helpers
// --------------------------------------------------------------------------
module rounded_rect_2d(w, h, r) {
    hull() {
        for (x = [-w/2 + r, w/2 - r])
            for (y = [-h/2 + r, h/2 - r])
                translate([x, y]) circle(r = r);
    }
}

// Rounded slot through a wall perpendicular to Y.  The slot is centred at
// (cx, cz) and spans y0..y1.
module y_slot(cx_, cz_, w, h, r, y0, y1) {
    translate([cx_, (y0 + y1) / 2, cz_])
        rotate([90, 0, 0])
            linear_extrude(height = abs(y1 - y0), center = true)
                rounded_rect_2d(w, h, r);
}

// Place a box using a KiCad-space Y origin and Y size.  The box is mirrored
// into enclosure space so its top-view orientation matches the PCB top side.
module board_box(x, y_ki, w, h_y, z, h_z) {
    translate([x, board_y(y_ki + h_y), z])
        cube([w, h_y, h_z]);
}

// --------------------------------------------------------------------------
// Base
// --------------------------------------------------------------------------
module base() {
    difference() {
        union() {
            // Shell: floor, outer walls, and cavity
            difference() {
                translate([cx, cy, -floor_t])
                    linear_extrude(height = inner_h + floor_t)
                        rounded_rect_2d(outer_w, outer_h, 4.0);

                translate([cx, cy, 0])
                    linear_extrude(height = inner_h + 1.0)
                        rounded_rect_2d(cav_w, cav_h, 1.0);
            }

            // PCB standoffs
            for (p = pcb_holes)
                translate([p[0], p[1], 0])
                    cylinder(d = standoff_od, h = standoff_h);

            // Lid-screw bosses.  These are added after the cavity cut so
            // they form a local inward bulge; the 0.6 mm board clearance
            // and the notched lid lip are sized around that bulge.
            for (p = boss_positions)
                translate([p[0], p[1], 0])
                    cylinder(d = boss_od, h = inner_h);
        }

        // PCB standoff pilot holes
        for (p = pcb_holes)
            translate([p[0], p[1], standoff_h - standoff_pilot_depth])
                cylinder(d = standoff_pilot_d,
                         h = standoff_pilot_depth + 0.2);

        // Lid-screw pilot holes
        for (p = boss_positions)
            translate([p[0], p[1], inner_h - boss_pilot_depth])
                cylinder(d = boss_pilot_d,
                         h = boss_pilot_depth + 0.2);

        // USB-C opening.  With the board Y mirrored, the ESP32 USB end is
        // on the +Y wall.
        y_slot(usb_x, usb_z, usb_w, usb_h, usb_r,
               cav_y1 - 0.5, outer_y1 + 0.5);

        // CC1101 SMA/antenna opening on the -Y wall.
        translate([sma_x, (outer_y0 + cav_y0) / 2, sma_z])
            rotate([90, 0, 0])
                cylinder(d = sma_hole_d, h = wall + 1.0, center = true);
    }
}

// --------------------------------------------------------------------------
// Lid
// --------------------------------------------------------------------------
module lid() {
    difference() {
        union() {
            // Top plate
            translate([cx, cy, inner_h])
                linear_extrude(height = lid_t)
                    rounded_rect_2d(lid_w, lid_h, lid_r);

            // Locating lip
            translate([cx, cy, inner_h - lip_h])
                linear_extrude(height = lip_h + 0.01)
                    difference() {
                        rounded_rect_2d(cav_w - 2 * lip_gap,
                                        cav_h - 2 * lip_gap, 0.8);
                        rounded_rect_2d(cav_w - 2 * lip_gap - 2 * lip_t,
                                        cav_h - 2 * lip_gap - 2 * lip_t,
                                        0.4);
                    }
        }

        // Clearance notches for the four screw bosses
        for (p = boss_positions)
            translate([p[0], p[1], inner_h - lip_h - 0.2])
                cylinder(d = boss_od + 1.0, h = lip_h + 0.4);

        // Screw clearance holes + countersinks
        for (p = boss_positions) {
            translate([p[0], p[1], inner_h - 0.5])
                cylinder(d = screw_clearance_d, h = lid_t + 1.0);

            translate([p[0], p[1], inner_h + lid_t - countersink_depth])
                cylinder(h = countersink_depth + 0.01,
                         d1 = screw_clearance_d, d2 = screw_head_d);
        }

        // Ventilation slots above the ESP32-S3 antenna area
        for (x = [12.0, 15.0, 18.0, 21.0, 24.0])
            translate([x, board_y(27.0), inner_h - 0.5])
                linear_extrude(height = lid_t + 1.0)
                    rounded_rect_2d(2.0, 10.0, 1.0);

        // Ventilation slots above the CC1101 module
        for (x = [34.5, 37.5, 40.5, 43.5])
            translate([x, board_y(25.0), inner_h - 0.5])
                linear_extrude(height = lid_t + 1.0)
                    rounded_rect_2d(2.0, 10.0, 1.0);

        // Power-LED window (D1, KiCad x=31.9, y=7) with a shallow lens recess
        translate([31.9, board_y(7.0), inner_h - 0.5])
            cylinder(d = 3.0, h = lid_t + 1.0);
        translate([31.9, board_y(7.0), inner_h + lid_t - 0.8])
            cylinder(d = 5.0, h = 0.81);
    }
}

// --------------------------------------------------------------------------
// Optional translucent mock-up of the PCB and plugged-in modules
// --------------------------------------------------------------------------
module mockup() {
    color([0.15, 0.55, 0.25, 0.35])
        translate([0, 0, standoff_h])
            cube([pcb_w, pcb_h, pcb_t]);

    // ESP32-S3 SuperMini female headers (two 1x9 strips)
    color([0.1, 0.1, 0.1, 0.5]) {
        board_box(8.65, 6.86, 2.54, 20.32, pcb_top, header_h);
        board_box(23.89, 6.86, 2.54, 20.32, pcb_top, header_h);
    }

    // ESP32-S3 module PCB and USB-C connector
    color([0.1, 0.35, 0.8, 0.35]) {
        board_box(8.54, 5.27, 18.0, 23.5, module_pcb_bottom, module_pcb_t);
        board_box(13.0, 4.67, 9.0, 7.0, module_pcb_top, 3.5);
    }

    // CC1101 2x4 female header
    color([0.1, 0.1, 0.1, 0.5])
        board_box(34.42, 12.33, 10.16, 5.08, pcb_top, header_h);

    // CC1101 module PCB and SMA barrel.  The barrel projects 5.7 mm from the
    // module edge (KiCad y=42..47.7) toward the antenna opening in the -Y wall.
    color([0.2, 0.2, 0.75, 0.35]) {
        board_box(32.0, 12.0, 15.0, 30.0, module_pcb_bottom, module_pcb_t);
        translate([sma_x, board_y(47.7), sma_center_z - 3.1])
            rotate([-90, 0, 0])
                cylinder(d = 6.2, h = 5.7);
    }
}

// --------------------------------------------------------------------------
// Output selection
// --------------------------------------------------------------------------
if (part == "base") {
    base();
} else if (part == "lid") {
    lid();
} else if (part == "base_mockup") {
    base();
    mockup();
} else if (part == "mockup") {
    mockup();
} else {
    base();
    if (show_mockup) mockup();
    translate([0, 0, explode]) lid();
}
