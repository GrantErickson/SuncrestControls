# Lighting setup

Companion runs the lights. It keeps each look as a level for the linear house lights and one for each light area, and sends them as sACN (E1.31) universe 20 to the Lobby sACN DMX Gateway at 192.168.40.20, which turns them into DMX. There is no separate preset player. The [Suncrest Production Racks & Network Reference](https://suncrest-production-racks-and-network-otlb.pages.grok.bot/), "the Page", is the source of truth for the gateway, the universe and the dimming gear.

Companion's own [sACN module](https://github.com/bitfocus/companion-module-generic-sacn), `generic-sacn` 3.0, does the sending, so this is configuration, not code. Its Set/Fade Values action fades every channel together, so the looks still fade over 2 seconds and the dials still update in 0.15 seconds, as they did on Art-Net. [Stream Deck pages](14-stream-deck-pages.md#lighting-math) shows the exact math.

Until 2026-12-12 the plan sent Art-Net universe 0 to an ENTTEC ODE Mk3 on the old AV VLAN. The Page has an sACN gateway on VLAN 40 instead, and doesn't name its model. TODO for Grant: is the gateway the ODE Mk3? The ODE Mk3 speaks sACN, so the steps below that are specific to it say so.

## What people control

| Control | What it does |
| --- | --- |
| Lights 1, 2 and 3 | Fade to that look over 2 seconds. Lights 1 is the dimmest |
| Lights Off | Fades everything out, and remembers the look |
| All Lights dial | Dims or brightens every light together, 5% a click, more when turned quickly. Turning it from off brings the look back. Push it to turn the lights off or on |
| Linear dial | Sets just the linear house lights, 5% a click, more when turned quickly. Push it to put them back to the look |
| Dimmer and Brighter, at the doors | Move every light 10% |
| Hold a Lights key on the rack for 3 seconds | Saves the lights as they are now into that key. The key turns green and says Saved |

## The dimmers

Every light in the lobby is a dimmer channel on one of three controllers, all on universe 20. They take 20 channels. All three are in the pantry off the kitchen, next to the service panel. The Page says the PD804 and PD408 replace the old ETC UFD 600W line. Their addresses, DMX modes and the circuit mapping are still to be decided.

| Controller | Channels | Outputs | How it dims | Limit per output |
| --- | --- | --- | --- | --- |
| [ETC UFMP8](https://www.etcconnect.com/Products/Architectural-Systems/Foundry/Mini-Panels/Features.aspx) Foundry Mini Panel | 1 to 8 | 8 zones, each a relay and a 0-10V output: the lobby linear lights plus a few other 0-10V zones. The electrician's list has 3 lobby linear zones on 2 circuits and 2 Outside zones on 2 circuits | The relay switches the circuit and 0-10V dims the drivers, one DMX channel a zone | See the relay rating in ETC's manual |
| [DLS PD804-DMX-120](https://www.digitallighting.com/animationfolder/pd804%20dmx%20dimmers.htm) | 9 to 16, proposed | 8 line-voltage dimmers | Forward phase (leading edge) | 4 A. The Page says 500 W, DLS also lists 480 W at 120 V |
| [DLS PD408-DMX-120](https://www.digitallighting.com/animationfolder/pd408%20dmx%20dimmers.htm) | 17 to 20, proposed | 4 line-voltage dimmers | Forward phase (leading edge) | 8 A. The Page says 1000 W, DLS also lists 960 W at 120 V |

The two DLS packs dim incandescent, MLV, ELV and LED loads, and any output can be set to switch only. LEDs on them must be TRIAC (forward phase) dimmable. Size each output to the lower wattage until DLS confirms it, and leave headroom for LED inrush. They take DMX in and out on RJ45, and set their start address on hex rotary switches, so check the DLS manual for how channel 9 and 17 are dialed in.

Two ADJ Focus Spot 5Z moving spots are also planned for the lobby. Each has its own DMX channels, set by its DMX mode, which is still to be chosen. Their pan, tilt, color and gobo channels don't follow a single level, so they need fixed values in the patch or to be left to the iPad. They're on the patch sheet with their channels blank.

## The patch sheet

[config/network/dmx-patch.csv](../config/network/dmx-patch.csv) has one row for each thing being dimmed, which is one row a controller output, and a row for each moving spot. Open it in Excel and fill in each output as its circuit is assigned. Channels 481 to 512 are kept free for temporary lights.

| Column | What goes in it |
| --- | --- |
| ID | A short number for the row, to label the circuit |
| Controller, Output | The controller and which of its outputs this is |
| Universe | The sACN universe: 20 for everything in the lobby, from the Page |
| Start channel, Channels, End channel | The DMX channel. A dimmer output takes one, so all three match. A fixture with its own DMX, such as a moving spot or a temporary color light, takes a range |
| Dimming | 0-10V, or forward phase for the line-voltage packs, or its own DMX for a fixture |
| Light | What's on this output, such as Cafe pendants |
| Area | The control it follows: Linear, or a Light Control area (Cafe, Chandeliers, Entry Hall, Sconces, Soffit, Fireplace or Outside). None for lights only the iPad runs |
| Location | Where those lights are |
| Make and model | The fixtures on this output |
| Fixtures | How many fixtures are on this output |
| Load (W) | Their total wattage. Keep it under Max load |
| Max load (W) | The controller's limit for one output |
| Channel use | `Dimmer` for every output here. A fixture with its own DMX lists each channel in order, separated by semicolons |
| Status | Open until a light is assigned, then Assigned, then Confirmed once it's wired and tested |

In Channel use, a plain name such as `Dimmer` follows the area's level from 0 to 255. `Red up to 200` follows the level but tops out at 200, which sets a color mix that still dims. `Strobe = 0` holds a channel at that value. A dimmer output set to switch only can say `Switch`.

Rows 1 to 3 and 17 already name some lights, with the Area `Auditorium`, which isn't one of the lobby's areas. TODO for Grant: confirm those rows, and whether row 3 should be Linear Left rather than a second Linear Right.

## Wire the DMX

1. Set the UFMP8's start address to 1, the PD804's to 9 and the PD408's to 17, and record any change on the [patch sheet](../config/network/dmx-patch.csv). The addresses for the PD804 and PD408 are proposals until the patch is settled.
2. Run the gateway's DMX output to the UFMP8, then on to the PD804 and the PD408, and terminate the end of the line. The DLS packs take DMX on RJ45 in and out connectors, with XLR as an order option, so match the connectors to the gateway and the UFMP8's DMX terminals.
3. The Page has a Chauvet DMX distro in the Lobby Rack, on the always-on CyberPower PDU, while the dimmers are in the pantry off the kitchen. TODO: how the gateway's output reaches the distro and the pantry isn't in the Page values used here. Take it from the Page.
4. Leave any second gateway port free. It can carry a second universe later.

## Set up the gateway

Give it 192.168.40.20, fixed, on VLAN 40, on Lobby Pro 24 #1 port 4, and have it output sACN universe 20 as DMX. Companion sends to it unicast, so it doesn't need multicast.

If the gateway is the ODE Mk3 the plan had, the steps follow the [ODE Mk3 manual](https://support.enttec.com/user-manuals/ode-mk3):

1. Connect the ODE alone and browse to its address. Without DHCP it falls back to 192.168.0.10, which can clash with other new devices, so set it up on its own.
2. On the Settings tab, turn off DHCP and set 192.168.40.20.
3. Set Port 1 to DMX OUT, sACN, universe 20, merge HTP.
4. Save, then record the settings in the repo.

ENTTEC [advises against unicast to DHCP-assigned addresses](https://support.enttec.com/user-manuals/ode-mk3) in long-term installs, which is why the gateway's address is fixed.

## Set the patch in Companion

The imported file still has **placeholder channels** from before the controllers were chosen: the linear lights on 1 to 8, then the seven areas on channels 9 to 32, though only 9 to 20 exist. They now go out on universe 20. They line up once each output's Area is filled in on the patch sheet. Each group of channels follows one level.

| Channels | Follows | What they are |
| --- | --- | --- |
| 1 to 8 | The Linear dial and each look's linear level | Placeholder: every ETC UFMP8 0-10V zone, until the patch sheet says which are the linear lights |
| 9 to 12 | Cafe | Placeholder |
| 13 to 16 | Chandeliers | Placeholder |
| 17 to 20 | Entry Hall | Placeholder |
| 21 to 24 | Sconces | Placeholder |
| 25 to 28 | Soffit | Placeholder |
| 29 to 30 | Fireplace | Placeholder |
| 31 to 32 | Outside | Placeholder |

The Page's list of candidate loads is: chandeliers (7), 2-inch cans (14), the cafe ceiling lights (2 sets), the entry hall cans and track, wall sconces (7), the outside cans, step and landscape transformers, Christmas plugs, and cross lighting. Soffit and Fireplace aren't on it. TODO for Grant: keep those two areas, or replace them?

Each area has its own level, which the Area dial on Light Control sets and each look saves. All Lights scales every area and the linear lights together. When the fixtures are chosen, list on the patch sheet which ones belong to each area.

1. In Companion, open page 22, key `22/1/0` **Compute DMX**.
2. Edit its expression to match the patch sheet. It works out each group's value once, as `g0`, `g1` and so on, then lists one value for every channel from 1, separated by spaces, with `0` for a channel nobody uses. The sACN module needs every channel in that list, in order.
3. If a fixture needs a channel held at a fixed value, such as a color mix or mode, put that number in its place in the list.
4. Press a Lights key and check each fixture.

Before the first import, it's easier to change `LIGHT_AREAS`, `LIGHT_GROUPS` and `STATIC_CHANNELS` in [build.py](../config/stream-deck/build.py) and rebuild. It writes the list for you.

## Set the three looks

The file starts with Lights 1 at 35%, Lights 2 at 65% and Lights 3 at full. Set them in the real room:

1. Stand at the rack and press **Lights 2**.
2. Turn **All Lights** and **Linear**, and set single areas on **More**, then **Light Control**, until the room looks right.
3. Hold **Lights 2** for 3 seconds, until it turns green and says **Saved**.
4. Repeat for Lights 1 and 3.

Doors, the rack and the schedule all use the saved looks at once. Saving also writes the look into Companion's startup values, so exports and backups keep it.

## Connect the iPad

The Page says the Lobby iPads are on Suncrest_Lobby, the VLAN 40 Wi-Fi, and control the lobby lights. For Luminair:

1. Join Suncrest_Lobby.
2. Tap the status icon in the upper right and select sACN.
3. Set the universe to 20 and confirm output is enabled.
4. Send it unicast to the gateway at 192.168.40.20 if Luminair offers that. Multicast also works, and IGMP snooping on VLAN 40 keeps it off the other ports.

For your own app, send sACN universe 20 to 192.168.40.20.

## How the iPad override works

The gateway merges two sources, Companion and the iPad. Companion sends at sACN priority 100, the module's default. If the gateway merges sources of equal priority by highest level, as the ODE Mk3 does with merge HTP, the plan works as before: holding **iPad Mode** fades Companion's output to zero over 2 seconds, so the iPad's levels are the only ones left. Companion also locks every lighting key and dial. Leaving iPad Mode fades the last look back in. TODO: check the gateway's merge setting once its model is known.

- **One iPad at a time.** A gateway merges only a few sources. The ODE Mk3 [ignores any third source](https://support.enttec.com/user-manuals/ode-mk3).
- **If the iPad drops.** sACN drops a source it hasn't heard from for 2.5 seconds. What the lights do next is a bench test.
- **Priority instead.** sACN lets the iPad send at a higher priority than Companion, so it wins whenever it's sending, with no need for iPad Mode. That was Plan B on Art-Net. It needs nothing new now, only a priority setting in the app and, if wanted, a lower `SACN_PRIORITY` in build.py. Use it only if Luminair's sACN proves stable on the Wi-Fi.

## If Companion stops

Companion sends the lights continuously, so the lights depend on it. The sACN module repeats the levels every 0.8 seconds, and the startup trigger fades the last look back 5 seconds after Companion starts.

If Companion shuts down cleanly, the module tells the gateway its stream has ended. If the host fails, the gateway stops hearing it and drops it after 2.5 seconds. Whether the gateway then holds the last look or goes dark is [bench test 4](09-testing.md). Either way, the lighting iPad can run the lights straight through the gateway, with no Companion involved.

## Temporary lights

Put special-occasion fixtures on unused addresses at the end of universe 20. The looks leave those channels at 0, and the iPad controls them.

## Adding active looks later

Companion's looks are static levels. For moving or color-changing looks, run them from the iPad in iPad Mode. If they become part of everyday use, a dedicated controller can take over the lighting by changing only the lighting blocks on page 22. [DMX Core 100](https://dmxcore.com/dmx-core-100) and your own Lumen were both considered, and both can do it.
