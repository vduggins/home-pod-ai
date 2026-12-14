// =============================================================================
//  Truncated-sphere desk case for:
//    - Waveshare 3.4" HDMI round touch (SKU 27478 / 3.4inch 800x800 LCD)
//    - Raspberry Pi Zero 2 W
//    - optional cameras (parameter camera = "none" | "cm3" | "mini"):
//        "cm3"  — Raspberry Pi Camera Module 3 in a 12 o'clock front bump
//        "mini" — Pi Zero spy / OV5647 remote head flush in the curved
//                 shell just above the face, no external bump
//      CM3 drawings RP-008153 / RP-008155, fetched 2026-12-02.
//
//  Official dimensions taken from Waveshare 2D PDF + 3D STEP (fetched 2026-12-02):
//    https://www.waveshare.net/w/upload/d/d0/3.4inch_800x800_LCD_2D.pdf
//    https://www.waveshare.net/w/upload/b/b5/3.4inch_800x800_LCD_3D.zip
//
//  Display (drawing + STEP):
//    Circular module  Ø115.00 x 17.10 mm (not a 115 mm square)
//    Lens VA          88.20 ± 0.2 mm    (wiki also lists 87.60 mm active area)
//    Front glass      6.00 mm
//    Frame back       9.10 mm from glass front  (M4 holes live in this frame)
//    4x M4 holes      (±37.50, ±37.50) mm from disc centre, confirmed in STEP
//                     (STEP hole r = 1.65 mm ≈ M4 tap Ø3.3; drawing: 4×M4.00)
//    4x M2.5 on PCB   (±39.25, y = +17 / ±17 / -10) — PCB-to-frame screws,
//                     not used for this enclosure
//    Back PCB         ~85.50 mm wide, ~65 mm tall, connectors inside the 17.10 mm
//
//  Coordinate system (sphere centre = origin):
//    +Z  toward the user (display face)
//    +Y  up
//    +X  right when looking at the front
//    Display HDMI is at the bottom (-Y) so cables drop toward the foot
//
//  Parts: front cap (window on the bed) + rear bowl (rear pole on the bed)
//  Split is 8 mm behind the equator so HDMI/USB cable bends stay in the front half.
//  Halves join with 4 sunken M3 screws through the rear wall into internal
//  front posts (nothing protrudes outside the 145 mm sphere), plus a
//  registration lip / rabbet at the split.
// =============================================================================

/* [Export] */
// front | rear | assembly | exploded | section | fit_check | display | pi | camera
part = "assembly";

/* [Resolution] */
fn_main = 96;
fn_fine = 48;

/* [Sphere] */
outer_d    = 145;
wall       = 2.5;
clearance  = 0.3;

/* [Display] */
display_d      = 115.0;
display_thick  = 17.1;
glass_thick    = 6.0;
frame_back     = 9.10;   // glass front -> back of M4 frame (drawing)
window_d       = 89.0;
lip_thick      = 2.0;
z_face         = 36.0;   // front plane, mm from centre (~125.9 mm face dia)
z_split        = -8.0;   // joint plane (negative = slightly into the rear)

/* [Display M4 bosses] */
m4_r             = 37.50;
m4_clear_d       = 4.3;
m4_boss_od       = 10.0;
m4_boss_face_gap = 0.3;  // air gap from boss to frame

/* [Pi Zero 2 W] */
pi_l          = 65.0;
pi_w          = 30.0;
pi_board_t    = 1.5;
pi_comp_t     = 4.5;
pi_hole_dx    = 58.0;
pi_hole_dy    = 23.0;
pi_standoff_h = 7.8;    // 0.2 mm shy of the PCB underside
pi_standoff_od= 6.8;
pi_insert_d   = 3.2;     // M2.5 heat-set insert or self-tap pilot
pi_cx         = 0;
pi_cy         = -32.0;   // lower rear; ports face +Y toward the display HDMI


/* [Camera] */
// "none" | "cm3" (Module 3 bump) | "mini" (Zero spy head, no protrusion)
camera = "none";   // v3-nocam: no camera hole/pocket/mount. Set "mini" to bring the Zero mini camera back (params mini_* below)
use_camera  = (camera == "cm3");
use_minicam = (camera == "mini");

/* [Camera Module 3] */
// Used when camera = "cm3"
// Official CM3 (RP-008153): board 25.0 x 23.862 x 1.12 mm PCB, overall height
// 11.3–11.5 mm standard / 12.4 mm Wide. M2 holes Ø2.2 on a 21 x 12.5 mm
// pattern. Lens centre is 14.4 mm from the left edge and 12.5 mm from the
// FPC edge. The FPC exits the edge nearest the two holes that are 2.0 mm in.
// Pocket is sized for the Wide so either variant fits.
//
// Why a bump: the 18 mm bezel band above the Ø89 window is mostly over the
// Ø115 disc. Radial gap disc-to-face is only ~5.4 mm, and disc-top to sphere
// north is only 15 mm — both smaller than the 23.86 mm board. The board sits
// just outside the disc at 12 o'clock in a small turret, lens looking +Z.
cam_board_w        = 25.0;
cam_board_h        = 23.862;
cam_pcb_t          = 1.12;
cam_body_h         = 12.6;     // pocket depth, Wide-safe
cam_lens_hole      = 8.5;
cam_hole_dx        = 21.0;
cam_hole_dy        = 12.5;
cam_hole_from_fpc  = 2.0;
cam_lens_from_left = 14.4;
cam_lens_from_fpc  = 12.5;
cam_m2_clear       = 2.3;
cam_standoff_od    = 5.0;
cam_standoff_h     = 1.8;
cam_wall           = 2.5;
cam_gap            = 3.0;      // FPC fold between disc OD and board FPC edge
cam_front_wall     = 2.0;
cam_recess         = 0.4;      // lens slightly behind the front plane
cam_rib_w          = 18.0;
cam_rib_t          = 2.4;


/* [Mini / Zero spy camera] */
// Used when camera = "mini". Envelope is Adafruit #3508 (official
// 8.6 x 8.6 x 5.2 mm head, 6.9 mm lens, 52 mm flex). Waveshare
// "RPi Zero V1.3 Camera" and Arducam Zero spy publish 60 x 11.5 x 5 mm
// overall (flex + head) with a ~6 mm neck / just-under-9 mm head.
// Pocket is slightly oversize so those clones fit. Stock flex is too
// short to reach the Pi CSI (~107 mm path); use a 22-pin 0.5 mm
// extension (see README).
mini_head     = 8.6;
mini_thick    = 5.2;
mini_lens_d   = 6.9;
mini_hole     = 7.4;     // lens 6.9 + 0.5
mini_clear    = 0.3;
mini_lip      = 0.9;     // wall remaining in front of the head around the lens
mini_ly       = 63.0;    // v3: lens centre, moved inboard/forward (v2: 65.8) so a screen-normal aim fits
mini_lz       = 29.0;                  // (v2: 25.3)
mini_aim_up   = 10;      // v3: aim measured from the SCREEN NORMAL (+Z), degrees up. v2 was 51
mini_flare_deg = 20;     // half-angle of the outer funnel around the lens hole (0 = v2 straight tube)
mini_flare_len = 8.0;    // funnel depth along the lens axis (mm)
mini_tilt     = -mini_aim_up;   // rot_x deg
mini_flex_w   = 7.5;     // neck is ~6 mm; wide flex is 11.5 mm once in the cavity

/* [Bottom flat] */
flat_height = 7.0;      // v3: 7 mm cap -> 62.1 mm flat (was 8 mm / 66 mm)
// v3: resting tilt. With the case sitting on its flat, the display normal
// (+Z) points this many degrees ABOVE horizontal (35 = screen leaning back,
// facing up toward a seated viewer). 0 reproduces v2 (screen faces straight out).
screen_tilt = 35;
floor_in_front = false;   // true only if the flat ever crosses the seam

/* [Cable / vents] */
cable_d        = 12.0;
cable_from_pole= 15;     // deg from rear pole toward the floor (v3: keep >= ~10 so the hole stays clear of the flat)
vent_count     = 6;
vent_len       = 14;
vent_w         = 2.0;
vent_z         = -40;

/* [Joinery] */
skirt_len    = 11.0;
skirt_thick  = 5.0;
skirt_inset  = 3.3;      // pull skirt in from the wall so rear join pads fit
lip_step     = 2.5;      // v3: registration spigot protrudes this far past the seam (Z)
lip_width    = 1.8;      // v3: spigot wall thickness (radial)
lip_clear    = 0.25;
seam_chamfer = 0.5;      // 45° break on the outer split corner, both halves
seam_gap     = 0.08;     // designed air at the wall butt (lip still registers)

// v3 fusing: every internal feature must be buried this deep in the 2.5 mm
// wall (or in another feature that is) so each half exports as ONE solid.
fuse         = 1.5;      // overlap depth into the wall / into a neighbour (mm)
collar_t     = 3.0;      // thickness of the front seam collar (Z, from the split up)
m4_bosses_on = false;    // v3: the old bosses sat inside the display pocket and were
                         // cut away, leaving floating slivers. Off until redesigned.

// Internal M3 joins: 4 sunken screws, roughly radial, through the rear
// wall just behind the split, into front posts. Heads sit in a ~6.5 mm
// counterbore, flush or slightly below the sphere. No external lugs.
join_angles  = [40, 140, 220, 320];
z_join       = -16.0;
join_post_r  = 60.7;
join_post_d  = 12.0;
join_post_z0 = -21.0;
join_post_z1 = -3.5;
join_pad_in  = 3.5;      // rear pad inward from the inner sphere (mm)
join_gap     = 0.3;      // air between rear pad and front post
m3_d         = 3.3;      // clearance through the rear pad
m3_cbore_d   = 6.5;      // fits an M3 socket-cap (5.5) or button head
m3_cbore_h   = 3.4;      // head 3.0 mm + 0.4 mm below the surface
m3_insert_d  = 4.2;      // M3 heat-set insert pilot
m3_insert_h  = 8.0;

// -----------------------------------------------------------------------------
// Derived
// -----------------------------------------------------------------------------
outer_r    = outer_d / 2;
inner_r    = outer_r - wall;
eps        = 0.05;
z_glass    = z_face - lip_thick;
z_frame    = z_glass - frame_back;
z_disp_back= z_glass - display_thick;

// Pi sits fully in the rear half, components facing the display (+Z)
z_pi_top   = z_split - 1.0;                 // component envelope top
z_pi_pcb_z = z_pi_top - pi_comp_t;          // PCB +Z face
z_pi_pcb_b = z_pi_pcb_z - pi_board_t;       // PCB -Z face (on the standoffs)
z_tray     = z_pi_pcb_b - pi_standoff_h;    // tray +Z face

// Cylindrical inner skirt, sized to clear the rear inner wall at the skirt tip
// and pulled inward so the four rear join pads have a home in the gap.
skirt_z_end      = z_split - skirt_len;
skirt_r_wall     = sqrt(inner_r*inner_r - skirt_z_end*skirt_z_end) - clearance;
skirt_r_outer    = skirt_r_wall - skirt_inset;
skirt_r_inner    = skirt_r_outer - skirt_thick;

// Join screw geometry (axis is the sphere normal at (join_rxy, z_join))
join_rxy         = sqrt(outer_r*outer_r - z_join*z_join);
join_pad_r       = inner_r - join_pad_in;                 // spherical r, pad inner face
join_front_r     = join_pad_r - join_gap;                 // spherical r, post mating face
join_insert_r    = join_front_r - m3_insert_h;            // spherical r, bottom of insert

y_flat           = -(outer_r - flat_height);   // floor plane distance from centre (along the floor normal)
// floor normal (points down/back into the desk) in model coords
y_rib0           = -64;   // tray rib start; the tilted floor trims it (v3)
floor_n          = [0, -cos(screen_tilt), -sin(screen_tilt)];

// Camera Module 3 placement (lens on the +Y axis, FPC toward the disc)
cam_x_left      = -cam_lens_from_left;
cam_board_y0    = display_d/2 + cam_gap;                 // FPC edge
cam_lens_y      = cam_board_y0 + cam_lens_from_fpc;
cam_board_y1    = cam_board_y0 + cam_board_h;
cam_z_lens      = z_face - cam_recess;
cam_z_pcb_back  = cam_z_lens - cam_body_h;
cam_z_pcb_front = cam_z_pcb_back + cam_pcb_t;
// CSI is on the official right short edge (SD end). Ports face +Y in this
// case (180° yaw), so official right becomes our -X (left when viewed from
// the front). Flex inserts from the left short edge of the Pi.
pi_csi_x        = pi_cx - pi_l/2;



$fn = fn_main;

// -----------------------------------------------------------------------------
// Helpers
// -----------------------------------------------------------------------------
module sphere_shell() {
    difference() {
        sphere(r=outer_r);
        sphere(r=inner_r);
    }
}

module front_clip() {
    // Keep z_split .. z_face (a little extra on -Z for the skirt)
    translate([-outer_d, -outer_d, z_split - skirt_len - 1])
        cube([outer_d*2, outer_d*2, (z_face - (z_split - skirt_len)) + 2]);
}

module rear_clip() {
    translate([-outer_d, -outer_d, -outer_d - 1])
        cube([outer_d*2, outer_d*2, (z_split - seam_gap + outer_d + 1)]);
}

// v3: the floor plane is the old y = y_flat plane rotated about X by screen_tilt
// (normal -Y -> [0,-cos t,-sin t]), so it lands on the rear/bottom of the sphere.
module bottom_flat_cut() {
    rotate([screen_tilt, 0, 0])
        translate([-outer_d, -outer_d*2 + y_flat, -outer_d*2])
            cube([outer_d*2, outer_d*2, outer_d*4]);
}

module bottom_floor(z0=-outer_d, z1=outer_d) {
    // Solid sitting disc so the flat is a floor, not a hole in the shell.
    // Split at z_split so each half owns its own portion (no overlap).
    intersection() {
        rotate([screen_tilt, 0, 0])
            translate([-outer_d, y_flat, -outer_d*2])
                cube([outer_d*2, wall, outer_d*4]);
        sphere(r=outer_r);
        // model-space Z window: which half owns this part of the floor
        translate([-outer_d, -outer_d, z0])
            cube([outer_d*2, outer_d*2, z1 - z0]);
    }
}

module display_pocket() {
    // Cylindrical well, starts behind the retaining lip
    translate([0, 0, z_face - lip_thick - (display_thick + clearance) - 1])
        cylinder(d=display_d + 2*clearance, h=display_thick + clearance + 1 + eps);
}

module window_cut() {
    translate([0, 0, z_face - lip_thick - 1])
        cylinder(d=window_d, h=lip_thick + 4);
    // slight inside chamfer so the 89 mm window does not visually crop 88.2 mm VA
    translate([0, 0, z_face - 0.8])
        cylinder(d1=window_d, d2=window_d + 2.0, h=0.81);
}

module m4_hole_positions() {
    for (sx = [-1, 1], sy = [-1, 1])
        translate([sx*m4_r, sy*m4_r, 0]) children();
}

module m4_bosses() {
    // Boss stands from the pocket interior up to 0.3 mm short of the frame back
    z_boss_face = z_frame - m4_boss_face_gap;
    z_boss_root = z_disp_back - 4;          // a little past the module for a head seat
    h = z_boss_face - z_boss_root;
    difference() {
        m4_hole_positions()
            translate([0, 0, z_boss_root])
                cylinder(d=m4_boss_od, h=h, $fn=fn_fine);
        m4_hole_positions()
            translate([0, 0, z_boss_root - 1])
                cylinder(d=m4_clear_d, h=h + 2, $fn=fn_fine);
        // screw-head recess on the cavity side
        m4_hole_positions()
            translate([0, 0, z_boss_root - eps])
                cylinder(d=8.0, h=2.2, $fn=fn_fine);
    }
}

module registration_lip_male() {
    // Inner registration lip on the front half, poking into the rear.
    // Sits just inside the wall so the outer seam is a clean butt joint;
    // lip_clear on radius and height so half_check is empty.
    r_out = inner_r - lip_clear;
    r_in  = r_out - lip_width;
    difference() {
        translate([0, 0, z_split - lip_step])
            cylinder(r=r_out, h=lip_step + collar_t - 1.0, $fn=fn_main);  // v3: top buried in the collar
        translate([0, 0, z_split - lip_step - 1])
            cylinder(r=r_in,  h=lip_step + collar_t + 2, $fn=fn_main);
        bottom_flat_cut();
    }
}

module registration_lip_female() {
    // Matching rebate in the rear half, slightly larger than the male lip
    // v3: groove = spigot + lip_clear on every side (0.25 mm). Its outer edge is
    // the rear's bore (r = inner_r); its inner edge is the rim_ledge below.
    r_out = inner_r;
    r_in  = inner_r - lip_clear - lip_width - lip_clear;
    translate([0, 0, z_split - lip_step - lip_clear])
        difference() {
            cylinder(r=r_out, h=lip_step + lip_clear + 0.4, $fn=fn_main);
            translate([0, 0, -1])
                cylinder(r=r_in,  h=lip_step + lip_clear + 3, $fn=fn_main);
        }
}

// v3: inner ledge on the rear rim. The groove above is cut between this ledge
// (inside) and the rear bore (outside), so the spigot is captured on BOTH faces.
// The ledge is one piece with the wall: it is buried `fuse` into the wall and
// sits on a solid floor under the groove (groove bottom is above ledge_z0 + 1.2).
module rim_ledge() {
    ledge_z0 = z_split - lip_step - lip_clear - 1.5;       // 1.5 mm of floor under the groove
    ledge_r_in = inner_r - lip_clear - lip_width - lip_clear - 1.2;   // 1.2 mm thick above the floor
    translate([0, 0, ledge_z0])
        difference() {
            cylinder(r=inner_r + 1.0, h=(z_split - seam_gap) - ledge_z0, $fn=fn_main);
            translate([0, 0, -1])
                cylinder(r=ledge_r_in, h=(z_split - seam_gap) - ledge_z0 + 2, $fn=fn_main);
        }
}

module seam_chamfer() {
    // 45° break on the outer corner at the split, both halves — hides a
    // slight mismatch and reads as a tidy groove rather than a proud step.
    translate([0, 0, z_split])
        rotate_extrude($fn=fn_main)
            translate([outer_r, 0, 0])
                rotate([0, 0, 45])
                    square(seam_chamfer * sqrt(2) + 0.05, center=true);
}

// v3: seam collar. A flat ring just above the split that is buried `fuse` mm
// into the front wall and carries the skirt, the registration lip and (through
// the skirt) the join posts. Without it those three were floating bodies in v2.
module front_collar() {
    r_in  = skirt_r_inner;
    r_out = inner_r + fuse;          // 1.5 mm into the 2.5 mm wall
    difference() {
        intersection() {
            translate([0, 0, z_split - 0.01])
                difference() {
                    cylinder(r=r_out, h=collar_t + 0.01, $fn=fn_main);
                    translate([0, 0, -1])
                        cylinder(r=r_in, h=collar_t + 3, $fn=fn_main);
                }
            sphere(r=outer_r - 0.8);   // never reaches the outside surface
        }
        bottom_flat_cut();
        // same wide bottom gap as the skirt, but only inside the skirt radius
        // so the outer part of the ring stays closed (keeps it tied to the wall)
        intersection() {
            translate([-36, -outer_d, z_split - 2])
                cube([72, outer_d - 15, collar_t + 4]);
            translate([0, 0, z_split - 2])
                cylinder(r=skirt_r_outer + 0.01, h=collar_t + 4, $fn=fn_main);
        }
    }
}

module inner_skirt() {
    difference() {
        // v3: runs up through the collar (top is buried 2 mm in it)
        translate([0, 0, skirt_z_end])
            cylinder(r=skirt_r_outer, h=(z_split + collar_t - 1.0) - skirt_z_end, $fn=fn_main);
        translate([0, 0, skirt_z_end - 1])
            cylinder(r=skirt_r_inner, h=skirt_len + 3, $fn=fn_main);
        bottom_flat_cut();
        // Wide bottom gap so the Pi (65 mm) and cables clear the skirt
        translate([-36, -outer_d, skirt_z_end - 1])
            cube([72, outer_d - 15, skirt_len + 3]);
    }
}

// +X is the outward sphere-normal at a join hole after this orient
module join_orient() {
    for (a = join_angles)
        rotate([0, 0, a])
            rotate([0, atan2(-z_join, join_rxy), 0])
                children();
}

module join_posts_front() {
    // Vertical posts (print as columns, window-down) unioned with the skirt,
    // clipped at the mating sphere so they do not hit the rear pads.
    intersection() {
        union() {
            for (a = join_angles) rotate([0, 0, a]) {
                translate([join_post_r, 0, join_post_z0])
                    cylinder(d=join_post_d, h=join_post_z1 - join_post_z0, $fn=fn_fine);
                // short rib toward the wall / skirt
                translate([join_post_r - 1, -5, max(join_post_z0, skirt_z_end)])
                    cube([inner_r - join_post_r + 2, 10,
                          min(join_post_z1, z_split + 2) - max(join_post_z0, skirt_z_end)]);
            }
            // a little extra meat along the screw axis, buried in the post
            join_orient()
                translate([join_insert_r, 0, 0])
                    rotate([0, 90, 0])
                        cylinder(d=join_post_d - 1, h=join_front_r - join_insert_r, $fn=fn_fine);
        }
        sphere(r=join_front_r);
    }
}

module join_pads_rear() {
    // Inward pads on the rear wall, tapered toward the pole so they print
    // pole-down without support (grow as Z increases).
    intersection() {
        union() {
            join_orient()
                difference() {
                    // local +X is outward; local -Z points toward the rear pole
                    translate([join_pad_r, -6.5, -7])
                        cube([inner_r - join_pad_r + 1.0, 13, 16]);
                    // 45° undersides on the pole-facing edge
                    translate([join_pad_r - 1, -8, -7])
                        rotate([0, 45, 0])
                            cube([16, 16, 10]);
                }
        }
        sphere(r=inner_r + 1.0);   // v3: bury 1 mm into the wall (was flush at inner_r)
        // do not cross the split (the front owns z >= z_split)
        translate([-outer_d, -outer_d, -outer_d])
            cube([outer_d*2, outer_d*2, outer_d + z_split - seam_gap]);
    }
}

module join_holes_rear() {
    join_orient() {
        // clearance through the pad and wall
        translate([join_pad_r - 1, 0, 0])
            rotate([0, 90, 0])
                cylinder(d=m3_d, h=outer_r - join_pad_r + 5, $fn=fn_fine);
        // counterbore: head flush or 0.4 mm below the sphere
        translate([outer_r - m3_cbore_h, 0, 0])
            rotate([0, 90, 0])
                cylinder(d=m3_cbore_d, h=m3_cbore_h + 2, $fn=fn_fine);
        // slight mouth chamfer
        translate([outer_r - 0.35, 0, 0])
            rotate([0, 90, 0])
                cylinder(d1=m3_cbore_d, d2=m3_cbore_d + 1.2, h=0.9, $fn=fn_fine);
    }
}

module join_insert_holes() {
    join_orient()
        translate([join_insert_r - 0.2, 0, 0])
            rotate([0, 90, 0])
                cylinder(d=m3_insert_d, h=m3_insert_h + 0.8, $fn=fn_fine);
}

module join_post_clearance() {
    // Rear air around the front posts, clipped so we do not eat the pads
    intersection() {
        union() {
            for (a = join_angles)
                rotate([0, 0, a])
                    translate([join_post_r, 0, join_post_z0 - clearance])
                        cylinder(d=join_post_d + 2*clearance,
                                 h=(z_split - join_post_z0) + 2*clearance,
                                 $fn=fn_fine);
        }
        sphere(r=join_front_r + clearance);
    }
}

module join_screw_dummy() {
    // Preview only: M3 socket cap in the counterbore, shaft into the insert
    join_orient() {
        color("silver") {
            translate([outer_r - m3_cbore_h + 0.15, 0, 0])
                rotate([0, 90, 0])
                    cylinder(d=5.5, h=m3_cbore_h - 0.35, $fn=fn_fine);
            translate([join_insert_r + 0.4, 0, 0])
                rotate([0, 90, 0])
                    cylinder(d=3.0,
                             h=(outer_r - m3_cbore_h + 0.15) - (join_insert_r + 0.4),
                             $fn=fn_fine);
        }
    }
}

module pi_hole_positions() {
    for (sx = [-1, 1], sy = [-1, 1])
        translate([pi_cx + sx*pi_hole_dx/2, pi_cy + sy*pi_hole_dy/2, 0])
            children();
}

module pi_tray() {
    // Thin plate + 4 standoffs, tied to the rear wall with a short rib
    tray_t  = 2.5;
    tray_x  = pi_l + 10;
    tray_y  = pi_w + 10;
    difference() {
        union() {
            translate([pi_cx - tray_x/2, pi_cy - tray_y/2, z_tray - tray_t])
                cube([tray_x, tray_y, tray_t]);
            // standoffs
            pi_hole_positions()
                translate([0, 0, z_tray - 0.1])
                    cylinder(d=pi_standoff_od, h=pi_standoff_h - clearance, $fn=fn_fine);
            // rib back to the rear wall (along -Z)
            translate([pi_cx - 8, pi_cy - 6, -inner_r])
                cube([16, 12, z_tray + inner_r]);
            // short rib toward the foot
            translate([pi_cx - 5, y_rib0, z_tray - tray_t])
                cube([10, (pi_cy - tray_y/2) - y_rib0 + 0.1, tray_t + 4]);
        }
        // insert holes
        pi_hole_positions()
            translate([0, 0, z_tray - 1])
                cylinder(d=pi_insert_d, h=pi_standoff_h + tray_t + 2, $fn=fn_fine);
        // keep the rib from sticking out of the sphere: already inside inner_r
        // cable / airflow slots in the tray
        translate([pi_cx - 18, pi_cy - 6, z_tray - tray_t - 1])
            cube([36, 12, tray_t + 2]);
        // CSI flex notch on the -X short edge (official SD/CSI end after yaw)
        if (use_camera || use_minicam)
            translate([pi_cx - tray_x/2 - 1, pi_cy - 10, z_tray - tray_t - 1])
                cube([7.5, 20, tray_t + 4]);
        bottom_flat_cut();
    }
}

module vent_slots() {
    // Gill slots on the ±X sides, placed on the actual sphere surface at each z
    for (side = [-1, 1])
        for (i = [0 : vent_count - 1]) {
            zpos = vent_z + (i - (vent_count - 1)/2) * 7.5;
            r_out = sqrt(max(0, outer_r*outer_r - zpos*zpos));
            translate([side * (r_out - wall/2), 0, zpos])
                cube([wall + 8, vent_len, vent_w], center=true);
        }
}

module cable_exit() {
    // Hole on the lower-back of the rear bowl, aimed toward the desk (-Y)
    rotate([-cable_from_pole, 0, 0])
        translate([0, 0, -outer_r - 5])
            cylinder(d=cable_d, h=wall + 16, $fn=fn_fine);
    // (v2's desk-level mouse-hole behind the flat was removed in v3: the flat is
    //  now tilted onto the rear/bottom and the cable leaves via the hole above)
}

// -----------------------------------------------------------------------------
// Parts
// -----------------------------------------------------------------------------

// -----------------------------------------------------------------------------
// Camera Module 3 bump (12 o'clock turret)
// -----------------------------------------------------------------------------
module cam_hole_positions() {
    // Holes measured from the bottom-left of the board (FPC edge = y0, left = x_left)
    for (sx = [0, 1], sy = [0, 1])
        translate([cam_x_left + cam_hole_from_fpc + sx*cam_hole_dx,
                   cam_board_y0 + cam_hole_from_fpc + sy*cam_hole_dy,
                   0])
            children();
}

module camera_housing_solid() {
    r  = 3.0;
    x0 = cam_x_left - cam_wall - clearance;
    x1 = cam_x_left + cam_board_w + cam_wall + clearance;
    y0 = display_d/2 - 2.0;                 // overlaps the bezel for a solid union
    y1 = cam_board_y1 + cam_wall + clearance;
    z0 = cam_z_pcb_back - cam_wall;
    z1 = z_face;
    hull() {
        for (x = [x0 + r, x1 - r], y = [y0 + r, y1 - r])
            translate([x, y, z0])
                cylinder(r=r, h=z1 - z0, $fn=fn_fine);
        // blend the bump into the circular front face at 12 o'clock
        translate([0, sqrt(max(0, outer_r*outer_r - z_face*z_face)) - 4, z_face - 0.2])
            cylinder(d=28, h=0.2, $fn=fn_fine);
    }
}

module camera_standoffs() {
    // Leave a 0.15 mm air gap under the PCB (same idea as the Pi tray)
    cam_hole_positions()
        translate([0, 0, cam_z_pcb_back - cam_standoff_h])
            cylinder(d=cam_standoff_od, h=cam_standoff_h - 0.15, $fn=fn_fine);
}

module camera_bump() {
    difference() {
        union() {
            difference() {
                camera_housing_solid();
                camera_cuts();
            }
            camera_standoffs();
        }
        cam_hole_positions()
            translate([0, 0, cam_z_pcb_back - cam_wall - 1])
                cylinder(d=cam_m2_clear, h=cam_wall + cam_standoff_h + 3, $fn=fn_fine);
    }
}

module camera_cuts() {
    // Lens aperture: Ø8.5 lip on the face, wider counterbore behind it
    translate([0, cam_lens_y, z_face - 0.8])
        cylinder(d=cam_lens_hole, h=2.0, $fn=fn_fine);
    translate([0, cam_lens_y, z_face - 0.6])
        cylinder(d1=cam_lens_hole, d2=cam_lens_hole + 1.6, h=0.7, $fn=fn_fine);
    translate([0, cam_lens_y, z_face - cam_front_wall - 1])
        cylinder(d=11.4, h=cam_front_wall - 0.7 + 1, $fn=fn_fine);
    // Board + lens-body pocket. Starts 0.2 mm behind the PCB back so the
    // board does not boolean-kiss the floor; standoffs are re-added after.
    translate([cam_x_left - clearance,
               cam_board_y0 - clearance,
               cam_z_pcb_back - 0.2])
        cube([cam_board_w + 2*clearance,
              cam_board_h + 2*clearance,
              cam_body_h + cam_front_wall + 0.4]);
    // Extra clearance around the lens housing (~Ø11)
    translate([0, cam_lens_y, cam_z_pcb_front - 0.2])
        cylinder(d=11.2, h=cam_body_h, $fn=fn_fine);
    // M2 clearance through the standoffs and back wall
    cam_hole_positions()
        translate([0, 0, cam_z_pcb_back - cam_wall - 1])
            cylinder(d=cam_m2_clear, h=cam_wall + cam_standoff_h + 3, $fn=fn_fine);
    // Ribbon slot: FPC edge -> short tunnel through the bezel into the cavity
    // (behind the display, z < z_disp_back), staying outside the Ø115 disc
    translate([-cam_rib_w/2,
               display_d/2 + 0.5,
               cam_z_pcb_back - 12])
        cube([cam_rib_w, cam_board_y0 - (display_d/2 + 0.5) + 1.8, 14]);
}

module camera_dummy(for_collision=false) {
    // PCB
    color(for_collision ? "red" : "ForestGreen")
        translate([cam_x_left, cam_board_y0, cam_z_pcb_back])
            cube([cam_board_w, cam_board_h, cam_pcb_t]);
    // Lens stack (Wide-safe envelope)
    color(for_collision ? "red" : "YellowGreen")
        translate([0, cam_lens_y, cam_z_pcb_front])
            cylinder(d=10.8, h=cam_z_lens - cam_z_pcb_front, $fn=fn_fine);
    if (!for_collision) {
        // lens glass
        color("Black")
            translate([0, cam_lens_y, cam_z_lens - 0.15])
                cylinder(d=4.8, h=0.2, $fn=fn_fine);
    }
}

module ribbon_dummy() {
    // Visual 22-to-15 flex route: out of the bump, through the bezel slot,
    // around the left (-X) of the disc, down to the Pi CSI on the -X edge.
    color("Gold") {
        // stub at the FPC edge, heading into the slot
        translate([-8, display_d/2 + 0.6, cam_z_pcb_back - 0.4])
            cube([16, cam_board_y0 - (display_d/2 + 0.6) + 0.5, 0.4]);
        // tunnel into the cavity (back along -Z)
        translate([-8, display_d/2 + 0.8, z_disp_back - 2])
            cube([16, 0.4, cam_z_pcb_back - (z_disp_back - 2)]);
        // run left around the disc
        hull() {
            translate([-8, display_d/2 + 1.0, z_disp_back - 2])
                cube([0.4, 0.4, 8]);
            translate([pi_csi_x - 4, display_d/2 + 1.0, 2])
                cube([0.4, 0.4, 8]);
        }
        // down the left inner wall to the Pi
        hull() {
            translate([pi_csi_x - 4, display_d/2 + 1.0, 2])
                cube([0.4, 0.4, 8]);
            translate([pi_csi_x - 4, pi_cy + 2, z_pi_pcb_z - 1])
                cube([0.4, 0.4, 6]);
        }
        // into the CSI connector
        hull() {
            translate([pi_csi_x - 4, pi_cy + 2, z_pi_pcb_z - 1])
                cube([0.4, 0.4, 6]);
            translate([pi_csi_x - 1, pi_cy - 6, z_pi_pcb_z])
                cube([2.0, 12, 0.4]);
        }
    }
}


// -----------------------------------------------------------------------------
// Mini / Zero spy camera (flush in the curved shell, no bump)
// -----------------------------------------------------------------------------
module mini_place() {
    translate([0, mini_ly, mini_lz])
        rotate([mini_tilt, 0, 0])
            children();
}

module mini_cuts() {
    mini_place() {
        // Lens aperture through the wall, slightly chamfered on the outside
        translate([0, 0, -3])
            cylinder(d=mini_hole, h=14, $fn=fn_fine);
        // v3: flared (countersunk) mouth so a lens that is now aimed near the screen
        // normal (shallow to the curved shell) is not vignetted by the tube walls
        translate([0, 0, 0.2])
            cylinder(d1=mini_hole, d2=mini_hole + 2*mini_flare_len*tan(mini_flare_deg),
                     h=mini_flare_len, $fn=fn_fine);
        // Head pocket. Front lip (~1.0 mm) remains around the lens barrel;
        // the 8.6 mm square body sits behind that lip.
        translate([-(mini_head/2 + mini_clear),
                   -(mini_head/2 + mini_clear),
                   -mini_thick - mini_clear])
            cube([mini_head + 2*mini_clear,
                  mini_head + 2*mini_clear,
                  mini_thick + mini_clear - 1.0]);
        // Flex exit: open the back of the pocket into the cavity (not toward
        // the display disc — a long downward slot would notch the bezel).
        translate([-mini_flex_w/2, -3.0, -mini_thick - mini_clear - 2.0])
            cube([mini_flex_w, 6.0, 2.0 + 0.15]);
    }
}

module mini_clips() {
    // Side rails just outside the 8.6 mm head, plus small snap hooks that
    // reach 0.4 mm over the PCB back at the ±X edges. Collision dummy is
    // inset so the hook contact is not reported as a clash.
    mini_place() {
        for (sx = [-1, 1]) {
            translate([sx*(mini_head/2 + mini_clear), -3.0, -mini_thick - 0.2])
                translate([sx > 0 ? 0 : -1.0, 0, 0])
                    cube([1.0, 6.0, mini_thick - 1.2]);
            // hook over the back face
            translate([sx*(mini_head/2 - 0.35), -2.0, -mini_thick - 0.45])
                cube([0.5, 4.0, 0.55]);
        }
    }
}

module mini_dummy(for_collision=false) {
    // Real head: 8.6 x 8.6 x 4.0 mm body + ~1.2 mm lens barrel (Adafruit
    // #3508 envelope is 8.6 x 8.6 x 5.2 mm overall). Collision dummy is
    // inset 0.6 mm in X and 0.4 mm at the back so intentional clip contact
    // is not a fit_check hit.
    hx = mini_head/2 - (for_collision ? 0.6 : 0);
    back = for_collision ? 0.4 : 0;
    mini_place() {
        color(for_collision ? "red" : "ForestGreen") {
            translate([-hx, -mini_head/2, -mini_thick + back])
                cube([2*hx, mini_head, mini_thick - 1.2 - back]);
            translate([0, 0, -1.2])
                cylinder(d=mini_lens_d - (for_collision ? 0.2 : 0),
                         h=1.25, $fn=fn_fine);
        }
        if (!for_collision) {
            color("Black")
                translate([0, 0, 0.0])
                    cylinder(d=mini_lens_d - 1.0, h=0.15, $fn=fn_fine);
        }
    }
}

module mini_ribbon_dummy() {
    // Visual route: out of the mini pocket, around the left of the disc, to CSI
    color("Gold") {
        hull() {
            translate([0, mini_ly - 6, mini_lz - 6])
                cube([0.4, 0.4, 4], center=true);
            translate([pi_csi_x - 4, display_d/2 + 1.5, 6])
                cube([0.4, 0.4, 6]);
        }
        hull() {
            translate([pi_csi_x - 4, display_d/2 + 1.5, 6])
                cube([0.4, 0.4, 6]);
            translate([pi_csi_x - 4, pi_cy + 2, z_pi_pcb_z - 1])
                cube([0.4, 0.4, 6]);
        }
        hull() {
            translate([pi_csi_x - 4, pi_cy + 2, z_pi_pcb_z - 1])
                cube([0.4, 0.4, 6]);
            translate([pi_csi_x - 1, pi_cy - 6, z_pi_pcb_z])
                cube([2.0, 12, 0.4]);
        }
    }
}

module front_body() {
    difference() {
        union() {
            difference() {
                union() {
                    // Thin spherical wall for the front of the orb (z >= z_split)
                    intersection() {
                        sphere_shell();
                        translate([-outer_d, -outer_d, z_split - 0.01])
                            cube([outer_d*2, outer_d*2, outer_d]);
                    }
                    // Solid bezel / pocket region only (does not close the split)
                    intersection() {
                        sphere(r=outer_r);
                        translate([-outer_d, -outer_d, z_frame - 2])
                            cube([outer_d*2, outer_d*2, z_face - (z_frame - 2) + eps]);
                    }
                    if (m4_bosses_on) m4_bosses();
                    front_collar();
                    registration_lip_male();
                    inner_skirt();
                    join_posts_front();
                    // v3: floor lives entirely in the rear half (bottom_floor not needed here)
                    if (floor_in_front) bottom_floor(z_split, outer_d);
                    if (use_camera) camera_housing_solid();
                }
                // front plane
                translate([-outer_d, -outer_d, z_face])
                    cube([outer_d*2, outer_d*2, 40]);
                window_cut();
                display_pocket();
                // M4 screw holes live only in the bosses — they must NOT pierce the face
                if (m4_bosses_on) m4_hole_positions()
                    translate([0, 0, z_disp_back - 8])
                        cylinder(d=m4_clear_d,
                                 h=(z_frame - m4_boss_face_gap) - (z_disp_back - 8) + 0.15,
                                 $fn=fn_fine);
                bottom_flat_cut();
                seam_chamfer();
                join_insert_holes();
                // Pocket / lens / ribbon must also cut the existing bezel solid
                if (use_camera) camera_cuts();
                if (use_minicam) mini_cuts();
            }
            // Standoffs / clips added after the pocket cuts so they are not eaten
            if (use_camera) camera_standoffs();
            if (use_minicam) mini_clips();
        }
        if (use_camera)
            cam_hole_positions()
                translate([0, 0, cam_z_pcb_back - cam_wall - 1])
                    cylinder(d=cam_m2_clear, h=cam_wall + cam_standoff_h + 3, $fn=fn_fine);
    }
}

module rear_body() {
    difference() {
        union() {
            intersection() {
                sphere_shell();
                rear_clip();
            }
            join_pads_rear();
            rim_ledge();
            bottom_floor(-outer_d, z_split - seam_gap);
            intersection() {
                pi_tray();
                sphere(r=inner_r + 1.0);   // v3: bury 1 mm into the wall
            }
        }
        registration_lip_female();
        vent_slots();
        cable_exit();
        bottom_flat_cut();
        seam_chamfer();
        join_holes_rear();
        join_post_clearance();
        // skirt clearance bore so the front skirt can enter the rear
        translate([0, 0, skirt_z_end - clearance])
            difference() {
                cylinder(r=skirt_r_outer + clearance, h=skirt_len + clearance + 1, $fn=fn_main);
                translate([0, 0, -1])
                    cylinder(r=skirt_r_inner - clearance, h=skirt_len + 4, $fn=fn_main);
            }
    }
}

// -----------------------------------------------------------------------------
// Electronics dummies (preview + fit check)
// -----------------------------------------------------------------------------
module display_dummy(for_collision=false) {
    // Body: Ø115 x 17.1 disc, glass at +Z
    color(for_collision ? "red" : "black")
        translate([0, 0, z_disp_back])
            cylinder(d=display_d, h=display_thick, $fn=fn_main);
    if (!for_collision) {
        // visible active area
        color("navy")
            translate([0, 0, z_glass - 0.05])
                cylinder(d=87.6, h=0.2, $fn=fn_main);
        // PCB (back, about 85.5 x 65)
        color("navy")
            translate([-42.75, -32.5, z_disp_back + 0.2])
                cube([85.5, 65.0, 1.6]);
        // HDMI keep-out, bottom of disc, slightly to -X when viewed from the front
        // (rear drawing shows HDMI slightly right, which flips)
        color("silver")
            translate([-16, -52, z_disp_back - 18])
                cube([24, 14, 18]);
    }
}

module display_collision_volume() {
    // Everything that must NOT hit the shell, except the glass rim under the lip
    difference() {
        union() {
            translate([0, 0, z_disp_back])
                cylinder(d=display_d, h=display_thick);
            // cable bend keep-out behind the module
            translate([-30, -55, z_disp_back - 26])
                cube([60, 70, 26]);
        }
        // lip overlap is intentional (annulus, front lip_thick of the glass)
        translate([0, 0, z_glass + eps])
            difference() {
                cylinder(d=display_d + 1, h=lip_thick);
                translate([0,0,-1]) cylinder(d=window_d, h=lip_thick + 2);
            }
    }
}

module pi_dummy(for_collision=false) {
    color(for_collision ? "red" : "green")
        translate([pi_cx - pi_l/2, pi_cy - pi_w/2, z_pi_pcb_b])
            cube([pi_l, pi_w, pi_board_t + pi_comp_t]);
    if (!for_collision) {
        // port block on the +Y edge (mini-HDMI + 2x micro-USB)
        color("silver")
            translate([pi_cx - 24, pi_cy + pi_w/2 - 1, z_pi_pcb_z - 1])
                cube([48, 8, 4]);
        // CSI 22-pin on the -X short edge
        color("goldenrod")
            translate([pi_cx - pi_l/2 - 0.5, pi_cy - 7, z_pi_pcb_z])
                cube([3.5, 14, 1.6]);
    }
}

// -----------------------------------------------------------------------------
// Fit check (non-empty red solid = a real collision)
// -----------------------------------------------------------------------------
module fit_check() {
    color("red") intersection() {
        union() { front_body(); rear_body(); }
        union() {
            display_collision_volume();
            pi_dummy(true);
            if (use_camera) camera_dummy(true);
            if (use_minicam) mini_dummy(true);
        }
    }
}

// -----------------------------------------------------------------------------
// Assembly / section
// -----------------------------------------------------------------------------
module assembly(explode=0) {
    translate([0, 0, explode]) {
        color([0.82, 0.82, 0.85]) front_body();
        display_dummy();
        if (use_camera) camera_dummy();
        if (use_minicam) mini_dummy();
    }
    translate([0, 0, -explode]) {
        color([0.78, 0.78, 0.80]) rear_body();
        pi_dummy();
    }
    if (use_camera) ribbon_dummy();
    if (use_minicam) mini_ribbon_dummy();
    join_screw_dummy();
}

module section_view() {
    // Rotate so a join screw lies on +X, then cut the +X half away.
    // The cut face shows the counterbore, pad, gap, insert post, and lip.
    rotate([0, 0, -join_angles[0]])
        difference() {
            union() {
                color([0.82, 0.82, 0.85]) front_body();
                color([0.78, 0.78, 0.80]) rear_body();
                display_dummy();
                pi_dummy();
                if (use_camera) {
                    camera_dummy();
                    ribbon_dummy();
                }
                if (use_minicam) {
                    mini_dummy();
                    mini_ribbon_dummy();
                }
                join_screw_dummy();
            }
            translate([0, -outer_d, -outer_d])
                cube([outer_d, outer_d*2, outer_d*2]);
        }
}

// Intersection of the two halves (should be empty: lip and posts have clearance)
module half_check() {
    color("red") intersection() {
        front_body();
        rear_body();
    }
}

// -----------------------------------------------------------------------------
echo("==== sphere-case derived ====");
echo("outer_d/r/inner_r", outer_d, outer_r, inner_r);
echo("front face dia", 2*sqrt(outer_r*outer_r - z_face*z_face));
echo("z_face / z_glass / z_frame / z_disp_back / z_split", z_face, z_glass, z_frame, z_disp_back, z_split);
echo("cable gap in front half (mm)", z_disp_back - z_split);
echo("y_flat / flat chord", y_flat, 2*sqrt(outer_r*outer_r - y_flat*y_flat));
echo("pi z_top / pcb_b / tray", z_pi_top, z_pi_pcb_b, z_tray);
echo("skirt r inner/outer / tip z", skirt_r_inner, skirt_r_outer, skirt_z_end);
echo("join z / rxy / pad_r / front_r / insert_r", z_join, join_rxy, join_pad_r, join_front_r, join_insert_r);
echo("M3 cbore d/h, insert d/h, screw path (under head to insert floor)",
     m3_cbore_d, m3_cbore_h, m3_insert_d, m3_insert_h,
     (outer_r - m3_cbore_h) - join_insert_r);
echo("camera / use_cm3 / use_minicam", camera, use_camera, use_minicam);
echo("use_camera / board y0-y1 / lens y / pcb_back", use_camera, cam_board_y0, cam_board_y1, cam_lens_y, cam_z_pcb_back);
echo("mini lens y,z / tilt / hole", mini_ly, mini_lz, mini_tilt, mini_hole);
echo("bump outer y / protrusion past face", cam_board_y1 + cam_wall + clearance,
     cam_board_y1 + cam_wall + clearance - sqrt(outer_r*outer_r - z_face*z_face));

// -----------------------------------------------------------------------------
// Entry
// -----------------------------------------------------------------------------
if (part == "front")      front_body();
else if (part == "rear")  rear_body();
else if (part == "assembly") assembly(0);
else if (part == "rest")     rotate([-screen_tilt, 0, 0]) assembly(0);   // case sitting on its floor
else if (part == "exploded") assembly(28);
else if (part == "section")  section_view();
else if (part == "fit_check") fit_check();
else if (part == "half_check") half_check();
else if (part == "display")  display_dummy();
else if (part == "pi")       pi_dummy();
else if (part == "camera")  { if (use_minicam) mini_dummy(); else camera_dummy(); }
else assembly(0);
