# Home Pod AI: a round Home Assistant touch panel

**Home Pod AI** is a desk-sized, 3D-printed sphere that turns a round 800×800 touch display and a Raspberry Pi Zero 2 W into a [Home Assistant](https://www.home-assistant.io/) control panel: clock and weather, two thermostats, ceiling fans, a garage door, a Life360-style family map, a photo frame, and a pair of Grok-style animated eyes that take over when nobody is using it.

The panel is a single native GTK3 + cairo app (no browser, no Lovelace) that talks to Home Assistant's REST API, so it runs happily on a $15 Pi Zero 2 W.

[![The real Home Pod showing the Grok-style eyes](docs/eyes-filmed.gif)](docs/eyes-filmed.mp4)

*Filmed on the real device. Tap the GIF for the [full-quality video](docs/eyes-filmed.mp4) (no audio).*

<p align="center">
  <img src="hardware/previews/preview-side-v3.png" width="360" alt="3D model of the sphere case, tilted 35 degrees">
</p>

> The eyes are a "Grok-style" animation drawn from scratch (flat grey face, dark pill / circle / slit eyes that follow your finger). There are no Grok or xAI logos or assets in this repo.
>
> **Built with Grok Bot.** The panel code, the case and this write-up were designed and iterated with Grok Bot.

## Screens

| | | |
|---|---|---|
| ![Home](docs/screenshots/01-home.png) | ![Thermostat (auto)](docs/screenshots/02-thermostat-auto.png) | ![Thermostat (cool)](docs/screenshots/03-thermostat-cool.png) |
| Home: clock, weather, both thermostats | Thermostat, heat/cool range | Thermostat, single set point |
| ![Fans](docs/screenshots/04-fans.png) | ![Garage](docs/screenshots/05-garage.png) | ![Garage confirm](docs/screenshots/06-garage-confirm.png) |
| Ceiling fans (6 speeds) | Garage door and light | Open/close asks for confirmation |
| ![Family map](docs/screenshots/07-family-map.png) | ![Family map zoom](docs/screenshots/08-family-map-zoom.png) | ![Photos](docs/screenshots/09-photos.png) |
| Family map (dark OpenStreetMap tiles; **demo data**) | Tap a person to zoom; pinch to zoom | Photo slideshow (placeholder photo) |
| ![Eyes](docs/screenshots/10-eyes.png) | ![Eyes tilted](docs/screenshots/11-eyes-tilt.png) | |
| Idle "eyes" screensaver | The eyes morph between pills, circles, tilts and slits | |

Swipe left/right to change screens. After `idle_secs` (default 30 s) the panel falls asleep into the eyes; **tap once** and they look at your finger (and follow it if you drag), **double-tap** to wake the panel. After ~3.5 s the eyes go back to wandering by themselves.

The animation at the top of this page was filmed on the real Home Pod. For a pixel-exact screen capture of the eyes (wandering plus three taps) there is also [docs/eyes.mp4](docs/eyes.mp4) with a [GIF](docs/eyes.gif); that capture was grabbed from the Pi at only ~5 fps and frame-blended, so it looks softer than the panel does.

All screenshots were taken on the real Pi in **demo mode** (see below): the people, places, temperatures and the photo are made up.

## Requirements: Home Assistant

You need a running Home Assistant that the Pi can reach over the network (HTTP, default port 80; set `ha_port` for 8123).

1. **A long-lived access token.** In Home Assistant open your profile (bottom-left) -> *Security* -> *Long-lived access tokens* -> *Create token*. Save the token string to `~/.config/homepod-panel/token` on the Pi and `chmod 600` it. The token is only ever sent to your own Home Assistant; it is never logged and is git-ignored.
2. **These entities** (all configurable in `config.json`):
   | Screen | Entity | What the panel does |
   |---|---|---|
   | Thermostats (2) | `climate.*` | reads current / target temperature, humidity, HVAC action; sets mode (heat / cool / auto = heat_cool / off) and set point (or low/high range) |
   | Fans (2) | `fan.*` with `percentage` support | reads/sets speed in 6 steps, off |
   | Garage | `cover.*` (door) and `light.*` (opener light) | open / close (with a confirm dialog), light toggle |
   | Home | `weather.*` | condition, temperature, humidity, wind |
   | Family map | `person.*`, `device_tracker.life360_*`, `zone.home` | map of people (Life360 integration via HACS or core), battery, driving, "time ago" |
3. Optional: no Life360? The map screen simply shows `zone.home` and any `person.*` that has GPS attributes.

If the config or token is missing the panel starts in **demo mode** with fake data, so you can try it before wiring anything up.

## Parts and cost (December 2026 Amazon prices)

| Part | Link / ASIN | Price |
|---|---|---|
| Waveshare 3.4" round HDMI touch display, 800×800 | [B0D5HDRNRG](https://www.amazon.com/dp/B0D5HDRNRG) ($82.39 direct from Waveshare) | $105.99 |
| Raspberry Pi Zero 2 W | about $15 alone, or the CanaKit Starter MAX kit [B0CT1NWTHY](https://www.amazon.com/dp/B0CT1NWTHY) at $109.99 | ~$15 |
| Kework right-angle mini-HDMI cable | [B0D9YBL49J](https://www.amazon.com/dp/B0D9YBL49J) | $17.99 |
| Right-angle micro-USB OTG adapter (display touch -> Pi) | [B0FZST43QB](https://www.amazon.com/dp/B0FZST43QB) | $9.98 |
| SUNGUY right-angle micro-USB power cable | [B0CNP82SSF](https://www.amazon.com/dp/B0CNP82SSF) | $6.99 |
| Mardatt M3 heat-set insert + screw kit (4× inserts, 4× M3×12 used) | [B0DRVJVQSD](https://www.amazon.com/dp/B0DRVJVQSD) | $15.41 |
| PLA filament (about 250 g for both halves) | any | ~$5 |
| Double-sided foam tape (or hot glue) behind the screen | any | pennies |
| **Total** (Amazon display price, Pi Zero 2 W alone) | | **about $177** |
| Total with the display bought direct | | about $154 |

You also need a microSD card and a 5 V USB power supply (not counted).

*Optional, shorter-cable route:* if you want a tighter internal cable run, 2× [B01LYO44KM](https://www.amazon.com/dp/B01LYO44KM) plus 1× [B0C36LYCV1](https://www.amazon.com/dp/B0C36LYCV1) (short flat-cable parts) is **$19.17** extra. The printed case was designed around the right-angle cables above.

## The case

`hardware/` contains everything to print it:

| File | What it is |
|---|---|
| `stl/print-front-v3-nocam.stl` | **Current front half** (window / face), no camera |
| `stl/print-rear-v4.stl` | **Current rear half**, flat floor |
| `stl/print-rear-v3-nocam.stl` | Earlier rear (v3), kept for reference |
| `Home-Pod-AI-v3.3mf` | Bambu Studio project: v4 rear plate with print settings (my slicer account ID was blanked) |
| `sphere_case.scad` | Parametric OpenSCAD source (sphere diameter, tilt, wall, optional cameras) |
| `previews/` | Renders: side, cross-section, seam |

Design notes

- 145 mm truncated sphere, 2.5 mm walls; the flat floor (about 62 mm across) tilts the screen **35° upward**, so it reads from a desk or nightstand.
- Two halves join with **four sunken M3×12 screws** (nothing protrudes) into **M3 heat-set inserts**, plus a keyed seam spigot / registration groove so the halves can only go together one way.
- The display is held from behind with **foam tape** (or hot glue); right-angle HDMI/USB cables drop toward the foot, and the split is 8 mm behind the equator so cable bends stay in the front half.
- Display data: Ø115 × 17.1 mm module, 88.2 mm active area, 4× M4 holes at ±37.5 mm (not used; the foam tape does the job).

Print settings

- PLA, **0.2 mm** layer height, 3-4 walls, 15-20 % gyroid infill.
- **Supports (tree) and a brim ON.**
- Front half: **window face down**. Rear half: **flat floor down** on the bed.
- Printed on a Bambu Lab A2L (profile "0.20mm Standard @BBL A2L", 5 mm brim); any printer with about 150 mm of bed should do.

Assembly: press the four heat-set inserts into the front posts with a soldering iron, stick the display in from the inside with foam tape, plug in the right-angle cables (HDMI + touch USB + power), lay the Pi Zero 2 W in the rear half, close the seam and drive the four M3×12 screws through the rear wall.

## Software setup (Raspberry Pi OS "trixie", with the labwc desktop)

1. Flash **Raspberry Pi OS (64-bit, with desktop, Debian 13 "trixie")**, enable SSH and Wi-Fi in the imager, set an autologin to the desktop (the default `rpd-labwc` Wayland session).
2. Tell the Pi about the round panel. Add to `/boot/firmware/config.txt` (under `[all]`) the timings from the [Waveshare wiki](https://www.waveshare.com/wiki/3.4inch_800x800_LCD), then reboot:

   ```
   # Waveshare 3.4in round 800x800 HDMI
   hdmi_group=2
   hdmi_mode=87
   hdmi_force_hotplug=1
   hdmi_timings=800 0 68 32 200 800 0 68 32 200 0 0 0 60 0 59400000 0
   ```
3. Install packages:

   ```
   sudo apt install python3-gi gir1.2-gtk-3.0 python3-cairo python3-numpy python3-pil grim fonts-cantarell
   ```
4. **Touch.** The display's touch controller is a USB HID/"multitouch" device (it shows up as `/dev/input/event0`). Two things make it work well:
   - Map it to the round output in `~/.config/labwc/rc.xml` (find the exact name with `libinput list-devices`; the output name with `wlr-randr`):
     ```xml
     <openbox_config xmlns="http://openbox.org/3.4/rc">
       <touch deviceName="wch.cn USB2IIC_CTP_CONTROL (USB 1-1)" mapToOutput="HDMI-A-1" mouseEmulation="yes"/>
     </openbox_config>
     ```
   - Pinch-zoom on the map and the reliable double-tap in the eyes screensaver read the raw multitouch events from `/dev/input/event*`, so the user must be in the `input` group: `sudo usermod -aG input $USER` (log out/in or reboot).
5. Get the code, configure, and try it by hand:

   ```
   git clone https://github.com/vduggins/home-pod-ai.git ~/home-pod-ai
   mkdir -p ~/.config/homepod-panel
   cp ~/home-pod-ai/config.example.json ~/.config/homepod-panel/config.json   # edit it
   nano ~/.config/homepod-panel/token                                        # paste the HA token
   chmod 600 ~/.config/homepod-panel/token
   ~/home-pod-ai/src/run.sh      # logs to ~/homepod-panel.log
   ```
6. Start it at login as a kiosk: copy `src/labwc-autostart.example` to `~/.config/labwc/autostart` (fix the path inside). `lwrespawn` restarts the panel if it ever dies. To restart just the panel: `pkill -f "[p]ython3 panel.py"`. To get your normal desktop back, delete that autostart file.

## Configuration

`~/.config/homepod-panel/config.json` (override the location with `HOMEPOD_CONFIG`); the real file is git-ignored, `config.example.json` is the template.

| Key | Meaning |
|---|---|
| `ha_hosts` | Hostnames / IPs to try, in order |
| `ha_port` | Home Assistant HTTP port (80 or 8123) |
| `token_path` | File with your long-lived token |
| `data_dir` | Where photos, photo cache and map tiles live (empty = next to `panel.py`) |
| `climates` | Two `{entity, label}` thermostats |
| `fans` | Two `{entity, label}` fans |
| `garage_door`, `garage_light` | Cover and light entity IDs |
| `weather` | Weather entity |
| `map_contact` | Contact (email or URL) put in the User-Agent for OpenStreetMap tile requests, as the tile policy asks |
| `idle_mode` | `eyes`, `photos` or `alternate` |
| `idle_secs` | Seconds of no touch before the screensaver |
| `photo_fill` | `false`: each photo is fitted inside the circle on a blurred backdrop. `true`: edge-to-edge crop that fills the whole circle |
| `demo` | `true`: ignore Home Assistant and serve fake entities (Alex, Sam and Jordan in a public park) |

### Photos

Drop pictures into `<data_dir>/photos`; `prep-photos.py` pre-renders 800×800 versions into `photos-cache` (low priority) and the slideshow cross-fades every 15 s in shuffled order. `scripts/photo-sync.sh` (+ the `.plist` launchd template) is an optional Mac helper that mirrors a folder (HEIC converted) to the Pi over ssh every 10 minutes. `scripts/make-demo-photos.py` makes neutral placeholder landscapes; `docs/sample-photo.jpg` is the sample photo used for the screenshot.

### Trying demo mode

```
python3 scripts/make-demo-photos.py ~/homepod-demo/photos
printf '{"demo": true, "data_dir": "~/homepod-demo", "photo_fill": true}' > ~/.config/homepod-panel/config.json
```

For testing there is also a tiny debug hook: write a command to `/tmp/hp-goto` (`page0`-`page6`, `idle`, `tap X Y`, `zoom Name`); it is read once a second.

## Known limits

- The eyes screen redraws at about 15 fps and uses a good part of one Pi Zero 2 W core while showing.
- Map tiles come from OpenStreetMap (recoloured dark and cached on disk). Please respect the [tile usage policy](https://operations.osmfoundation.org/policies/tiles/).
- Written for one house: two thermostats, two fans, one garage door. The code is plain Python, so adding more is a matter of copy-paste.

## License

[MIT](LICENSE). Printed parts and renders are shared under the same terms.
