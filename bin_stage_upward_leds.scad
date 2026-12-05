// Bin Day Stage - Split Design with Upward-Facing LEDs
// LEDs point up through lid holes near bin positions
// v2: ESP8266 NodeMCU V2 fit, taller base, slide-in LED PCB rail holders

// Bin dimensions (from analysis)
bin_width = 88;
bin_depth = 77;
bin_spacing = 10;

// Stage dimensions
stage_width = bin_width * 2 + bin_spacing + 40;
stage_depth = bin_depth + 30;
base_height = 45;        // increased from 25 — room for cables + ESP with connectors
lid_thickness = 6;
wall_thickness = 3;
base_thickness = 3;

// Connection system
screw_post_diameter = 10;
screw_hole_diameter = 3.2;
countersink_diameter = 6.5;
countersink_depth = 2;

// LED PCB dimensions
led_pcb_width     = 14.8;
led_pcb_height    = 12;      // depth of PCB (y-direction when lying flat)
led_pcb_thickness = 2;
led_hole_diameter = 10;
led_holder_height = 36;      // height of slide-in holder (tuned to new base height)

// LED slide-in rail holder parameters
led_rail_wall      = 3.5;    // rail wall thickness
led_rail_overhang  = 2.0;    // lip above PCB slot that retains the board
led_slot_clear     = led_pcb_thickness + 0.4;   // 2.4 mm slot height

// LED positions (near front edge of bins, pointing up)
led1_x_pos = 20 + bin_width/2;
led1_y_pos = 15;
led2_x_pos = 20 + bin_width + bin_spacing + bin_width/2;
led2_y_pos = 15;

// ESP8266 NodeMCU V2 — PCB 49×26 mm; USB adds ~7 mm to one end
esp_width     = 56;   // 49 mm PCB + USB overhang + 0.5 mm tolerance each side
esp_length    = 30;   // 26 mm PCB + 4 mm component clearance
esp_surround_h = 9;   // height of locating surround walls
esp_wall       = 2.5; // surround wall thickness

// Letter dimensions for front face
letter_height       = 20;
letter_pin_diameter = 2.8;
letter_pin_length   = 8;
letter_hole_diameter = 3;

// Cable management
cable_channel_width = 10;
cable_channel_depth = 5;


// ============================================
// LED SLIDE-IN RAIL HOLDER
// PCB slides in horizontally from the open front (+y direction).
// Two side rails each have a horizontal groove the PCB edges sit in.
// Back wall acts as a hard stop. Front stays open for easy swap.
// ============================================
module led_pcb_slide_holder() {
    slot_z = led_holder_height - led_rail_overhang - led_slot_clear;

    difference() {
        union() {
            // Left rail
            translate([-(led_pcb_width/2 + led_rail_wall), -led_pcb_height/2, 0])
                cube([led_rail_wall, led_pcb_height, led_holder_height]);

            // Right rail
            translate([led_pcb_width/2, -led_pcb_height/2, 0])
                cube([led_rail_wall, led_pcb_height, led_holder_height]);

            // Back stop wall
            translate([-(led_pcb_width/2 + led_rail_wall),
                       -(led_pcb_height/2 + led_rail_wall), 0])
                cube([led_pcb_width + 2*led_rail_wall, led_rail_wall, led_holder_height]);
        }

        // Groove in left rail — cut 2 mm deep from inner face into 3.5 mm rail
        translate([-(led_pcb_width/2 + 2), -led_pcb_height/2, slot_z])
            cube([2.1, led_pcb_height, led_slot_clear]);

        // Groove in right rail — cut 2 mm deep from inner face
        translate([led_pcb_width/2, -led_pcb_height/2, slot_z])
            cube([2.1, led_pcb_height, led_slot_clear]);

        // Through-hole for LED component
        translate([0, 0, -0.1])
            cylinder(d=8, h=led_holder_height + 0.2, $fn=20);
    }
}


// ============================================
// BASE PART
// ============================================
module stage_base() {
    difference() {
        // Main base body
        cube([stage_width, stage_depth, base_height]);

        // Hollow interior
        translate([wall_thickness, wall_thickness, base_thickness])
            cube([stage_width - 2*wall_thickness,
                  stage_depth - 2*wall_thickness,
                  base_height + 1]);

        // Letter mounting holes on front face — raised to match new height
        letter_positions = [
            stage_width * 0.15,   // B
            stage_width * 0.25,   // I
            stage_width * 0.35,   // N
            stage_width * 0.55,   // D
            stage_width * 0.65,   // A
            stage_width * 0.75    // Y
        ];

        for (x = letter_positions) {
            translate([x - 5, -0.1, base_height * 0.5])
                rotate([-90, 0, 0])
                    cylinder(d=letter_hole_diameter,
                             h=wall_thickness + letter_pin_length, $fn=20);
            translate([x + 5, -0.1, base_height * 0.5])
                rotate([-90, 0, 0])
                    cylinder(d=letter_hole_diameter,
                             h=wall_thickness + letter_pin_length, $fn=20);
        }

        // Cable channels in floor: LED 1 → centre
        translate([led1_x_pos - cable_channel_width/2, led1_y_pos, 0])
            cube([cable_channel_width,
                  stage_depth/2 - led1_y_pos,
                  cable_channel_depth]);

        // LED 2 → centre
        translate([led2_x_pos - cable_channel_width/2, led2_y_pos, 0])
            cube([cable_channel_width,
                  stage_depth/2 - led2_y_pos,
                  cable_channel_depth]);

        // Central cross-channel between LEDs → ESP area
        translate([led1_x_pos, stage_depth/2 - cable_channel_width/2, 0])
            cube([led2_x_pos - led1_x_pos, cable_channel_width, cable_channel_depth]);

        // USB cable access slot — rear centre, taller than v1 for cable bundle
        translate([stage_width/2 - 12, stage_depth - wall_thickness - 0.1, 4])
            cube([24, wall_thickness + 0.2, 14]);

        // Side ventilation slots
        for (i = [0:3]) {
            translate([-0.1, 20 + i*20, base_height * 0.4])
                cube([wall_thickness + 0.2, 10, 5]);
            translate([stage_width - wall_thickness - 0.1, 20 + i*20, base_height * 0.4])
                cube([wall_thickness + 0.2, 10, 5]);
        }
    }

    // ── LED slide-in holders ────────────────────────────────────────────────
    translate([led1_x_pos, led1_y_pos, base_thickness])
        led_pcb_slide_holder();

    translate([led2_x_pos, led2_y_pos, base_thickness])
        led_pcb_slide_holder();

    // ── ESP8266 NodeMCU V2 locating surround (3-sided, open at front) ───────
    // Drop the board in from above; 3 walls hold it on back and sides.
    // The existing USB slot in the rear wall handles power cable routing.
    esp_x = stage_width/2 - esp_width/2;
    esp_y = stage_depth/2 - esp_length/2;

    // Back wall
    translate([esp_x - esp_wall, esp_y - esp_wall, base_thickness])
        cube([esp_width + 2*esp_wall, esp_wall, esp_surround_h]);

    // Left wall
    translate([esp_x - esp_wall, esp_y - esp_wall, base_thickness])
        cube([esp_wall, esp_length + esp_wall, esp_surround_h]);

    // Right wall
    translate([esp_x + esp_width, esp_y - esp_wall, base_thickness])
        cube([esp_wall, esp_length + esp_wall, esp_surround_h]);

    // ── Corner screw posts ──────────────────────────────────────────────────
    for (x = [12, stage_width - 12]) {
        for (y = [12, stage_depth - 12]) {
            translate([x, y, base_thickness])
                difference() {
                    cylinder(d=screw_post_diameter,
                             h=base_height - base_thickness, $fn=30);
                    translate([0, 0, base_height - base_thickness - 10])
                        cylinder(d=screw_hole_diameter, h=11, $fn=16);
                }
        }
    }

    // Mid-point screw posts
    for (y = [12, stage_depth - 12]) {
        translate([stage_width/2, y, base_thickness])
            difference() {
                cylinder(d=screw_post_diameter,
                         h=base_height - base_thickness, $fn=30);
                translate([0, 0, base_height - base_thickness - 10])
                    cylinder(d=screw_hole_diameter, h=11, $fn=16);
            }
    }
}


// ============================================
// LID PART
// Pressure rings removed — slide-in rails hold PCBs now.
// ============================================
module stage_lid() {
    difference() {
        union() {
            // Main lid plate
            cube([stage_width, stage_depth, lid_thickness]);

            // Bin position guides — left bin
            translate([20 - 2, 10, lid_thickness])
                cube([2, bin_depth - 20, 3]);
            translate([20 + bin_width, 10, lid_thickness])
                cube([2, bin_depth - 20, 3]);

            // Bin position guides — right bin
            translate([20 + bin_width + bin_spacing - 2, 10, lid_thickness])
                cube([2, bin_depth - 20, 3]);
            translate([20 + bin_width*2 + bin_spacing, 10, lid_thickness])
                cube([2, bin_depth - 20, 3]);

            // Front and back stops for both bin positions
            for (x_offset = [20, 20 + bin_width + bin_spacing]) {
                translate([x_offset, 8, lid_thickness])
                    cube([bin_width, 2, 3]);
                translate([x_offset, bin_depth + 8, lid_thickness])
                    cube([bin_width, 2, 3]);
            }
        }

        // LED holes
        translate([led1_x_pos, led1_y_pos, -0.1])
            cylinder(d=led_hole_diameter, h=lid_thickness + 0.2, $fn=30);

        translate([led2_x_pos, led2_y_pos, -0.1])
            cylinder(d=led_hole_diameter, h=lid_thickness + 0.2, $fn=30);

        // Decorative recessed rings around LED holes
        translate([led1_x_pos, led1_y_pos, lid_thickness - 1])
            cylinder(d=led_hole_diameter + 6, h=1.1, $fn=30);

        translate([led2_x_pos, led2_y_pos, lid_thickness - 1])
            cylinder(d=led_hole_diameter + 6, h=1.1, $fn=30);

        // Screw holes with countersinks — corners
        for (x = [12, stage_width - 12]) {
            for (y = [12, stage_depth - 12]) {
                translate([x, y, -0.1]) {
                    cylinder(d=screw_hole_diameter, h=lid_thickness + 0.2, $fn=16);
                    translate([0, 0, lid_thickness - countersink_depth])
                        cylinder(d1=screw_hole_diameter, d2=countersink_diameter,
                                 h=countersink_depth + 0.1, $fn=16);
                }
            }
        }

        // Screw holes — mid-points
        for (y = [12, stage_depth - 12]) {
            translate([stage_width/2, y, -0.1]) {
                cylinder(d=screw_hole_diameter, h=lid_thickness + 0.2, $fn=16);
                translate([0, 0, lid_thickness - countersink_depth])
                    cylinder(d1=screw_hole_diameter, d2=countersink_diameter,
                             h=countersink_depth + 0.1, $fn=16);
            }
        }

        // Ventilation grid (avoids LED areas)
        for (x = [30:25:stage_width - 30]) {
            for (y = [30:25:stage_depth - 30]) {
                if (sqrt(pow(x - led1_x_pos, 2) + pow(y - led1_y_pos, 2)) > 15 &&
                    sqrt(pow(x - led2_x_pos, 2) + pow(y - led2_y_pos, 2)) > 15) {
                    translate([x, y, -0.1])
                        cylinder(d=6, h=lid_thickness + 0.2, $fn=6);
                }
            }
        }
    }
}


// ============================================
// LETTER MODULES
// ============================================
module letter_B() {
    union() {
        difference() {
            cube([15, 4, 20]);
            translate([4, -0.1, 3])  cube([7, 4.2, 4]);
            translate([4, -0.1, 10]) cube([7, 4.2, 4]);
        }
        translate([2, 0, 0]) cube([3, 4, 20]);
        translate([4,  4, 10]) rotate([-90,0,0]) cylinder(d=2.8, h=8, $fn=20);
        translate([11, 4, 10]) rotate([-90,0,0]) cylinder(d=2.8, h=8, $fn=20);
    }
}

module letter_I() {
    union() {
        translate([2, 0, 0]) cube([4, 4, 20]);
        cube([8, 4, 3]);
        translate([0, 0, 17]) cube([8, 4, 3]);
        translate([2, 4, 10]) rotate([-90,0,0]) cylinder(d=2.8, h=8, $fn=20);
        translate([6, 4, 10]) rotate([-90,0,0]) cylinder(d=2.8, h=8, $fn=20);
    }
}

module letter_N() {
    union() {
        cube([3, 4, 20]);
        translate([12, 0, 0]) cube([3, 4, 20]);
        translate([3, 0, 0]) rotate([0, 30, 0]) cube([3, 4, 24]);
        translate([4,  4, 10]) rotate([-90,0,0]) cylinder(d=2.8, h=8, $fn=20);
        translate([11, 4, 10]) rotate([-90,0,0]) cylinder(d=2.8, h=8, $fn=20);
    }
}

module letter_D() {
    union() {
        difference() {
            cube([15, 4, 20]);
            translate([4, -0.1, 3]) cube([8, 4.2, 14]);
        }
        translate([2, 0, 0]) cube([3, 4, 20]);
        translate([4,  4, 10]) rotate([-90,0,0]) cylinder(d=2.8, h=8, $fn=20);
        translate([11, 4, 10]) rotate([-90,0,0]) cylinder(d=2.8, h=8, $fn=20);
    }
}

module letter_A() {
    union() {
        translate([2,  0, 0]) rotate([0, -15, 0]) cube([3, 4, 22]);
        translate([10, 0, 0]) rotate([0,  15, 0]) cube([3, 4, 22]);
        translate([3, 0, 8]) cube([9, 4, 3]);
        translate([4,  4, 10]) rotate([-90,0,0]) cylinder(d=2.8, h=8, $fn=20);
        translate([11, 4, 10]) rotate([-90,0,0]) cylinder(d=2.8, h=8, $fn=20);
    }
}

module letter_Y() {
    union() {
        translate([2,  0, 10]) rotate([0, -20, 0]) cube([3, 4, 12]);
        translate([10, 0, 10]) rotate([0,  20, 0]) cube([3, 4, 12]);
        translate([5.5, 0, 0]) cube([3, 4, 12]);
        translate([4,  4, 10]) rotate([-90,0,0]) cylinder(d=2.8, h=8, $fn=20);
        translate([11, 4, 10]) rotate([-90,0,0]) cylinder(d=2.8, h=8, $fn=20);
    }
}


// ============================================
// GENERATE PARTS
// ============================================

// Show base (default)
stage_base();

// Show lid (comment out base and uncomment for lid export)
// stage_lid();

// Full assembly preview
// stage_base();
// color("lightblue", 0.7) translate([0, 0, base_height]) stage_lid();
