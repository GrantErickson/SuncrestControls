# Lighting setup

Companion runs the lights. It keeps each look as a level for the linear house lights and one for each light area, and sends them as sACN (E1.31) universe 20 to the Lobby sACN DMX Gateway at 192.168.40.20, which turns them into DMX. There is no separate preset player. The [Suncrest Production Racks & Network Reference](https://suncrest-production-racks-and-network-otlb.pages.grok.bot/), "the Page", is the source of truth for the gateway, the universe and the dimming gear.

Companion's own [sACN module](https://github.com/bitfocus/companion-module-generic-sacn), `generic-sacn` 3.0, does the sending, so this is configuration, not code. Its Set/Fade Values action fades every channel together, so the looks still fade over 2 seconds and the dials still update in 0.15 seconds, as they did on Art-Net. [Stream Deck pages](14-stream-deck-pages.md#lighting-math) shows the exact math.

The gateway is an [ENTTEC DIN Ethergate Mk2 PoE](https://support.enttec.com/user-manuals/din-ethergate-mk2), part 71031 (Grant, 2026-12-13): two DMX/RDM ports, powered by 802.3af PoE. Until 2026-12-12 the plan sent Art-Net universe 0 to an ENTTEC ODE Mk3 on the old AV VLAN.

## What people control

| Control | What it does |
| --- | --- |
| Lights 1, 2 and 3 | Fade to that look over 2 seconds. Lights 1 is the dimmest |
| Lights Off | Fades everything out, and remembers the look |
| All Lights dial | Dims or brightens every light together, 5% a click, more when turned quickly. Turning it from off brings the look back. Push it to turn the lights off or on |
| Linear dial | Sets just the linear house lights, 5% a click, more when turned quickly. Push it to put them back to the look |
| Save 1, 2 or 3 on Library page 22, from Companion's web page | Saves the lights as they are now into that look. Its key on Home turns green and says Saved. No key on the station saves (Grant, 2026-12-13) |

## The dimmers

Every light in the lobby is a dimmer channel on one of three controllers, all on universe 20: an 8-channel 0-10V dimmer and two line-voltage dimmers, one of 8 channels and one of 4. They take 20 channels, and Grant expects some to stay unused. All three are in the pantry off the kitchen, next to the service panel. The Page says the PD804 and PD408 replace the old ETC UFD 600W line. The lobby's lighting zones, the addresses, the DMX modes and the circuit mapping aren't worked out yet.

| Controller | Channels | Outputs | How it dims | Limit per output |
| --- | --- | --- | --- | --- |
| [ETC UFMP8](https://www.etcconnect.com/Products/Architectural-Systems/Foundry/Mini-Panels/Features.aspx) Foundry Mini Panel | 1 to 8 | 8 zones, each a relay and a 0-10V output: the lobby linear lights plus a few other 0-10V zones. The electrician's list has 3 lobby linear zones on 2 circuits and 2 Outside zones on 2 circuits | The relay switches the circuit and 0-10V dims the drivers, one DMX channel a zone | See the relay rating in ETC's manual |
| [DLS PD804-DMX-120](https://www.digitallighting.com/animationfolder/pd804%20dmx%20dimmers.htm) | 9 to 16, proposed | 8 line-voltage dimmers | Forward phase (leading edge) | 4 A. The Page says 500 W, DLS also lists 480 W at 120 V |
| [DLS PD408-DMX-120](https://www.digitallighting.com/animationfolder/pd408%20dmx%20dimmers.htm) | 17 to 20, proposed | 4 line-voltage dimmers | Forward phase (leading edge) | 8 A. The Page says 1000 W, DLS also lists 960 W at 120 V |

The two DLS packs dim incandescent, MLV, ELV and LED loads, and any output can be set to switch only. LEDs on them must be TRIAC (forward phase) dimmable. Size each output to the lower wattage until DLS confirms it, and leave headroom for LED inrush. They take DMX in and out on RJ45, and set their start address on hex rotary switches, so check the DLS manual for how channel 9 and 17 are dialed in.

Three DMX lines from the Chauvet distro go to wall-wash lighting, still to be chosen. When it is, give its fixtures addresses after channel 20 and add them to the patch sheet. The two ADJ Focus Spot 5Z moving spots the Page listed are left out for now (Grant, 2026-12-13).

## The patch sheet

[config/network/dmx-patch.csv](../config/network/dmx-patch.csv) has one row for each thing being dimmed, which is one row a controller output. A fixture with its own DMX, such as a wall wash, gets a row of its own. Open it in Excel and fill in each output as its circuit is assigned. Channels 481 to 512 are kept free for temporary lights.

| Column | What goes in it |
| --- | --- |
| ID | A short number for the row, to label the circuit |
| Controller, Output | The controller and which of its outputs this is |
| Universe | The sACN universe: 20 for everything in the lobby, from the Page |
| Start channel, Channels, End channel | The DMX channel. A dimmer output takes one, so all three match. A fixture with its own DMX, such as a wall wash or a temporary color light, takes a range |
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

Rows 1 to 3 and 17 name the first lights. They used to say Area `Auditorium`, but these are the lobby's units: the lobby and the auditorium each have their own ETC UFMP8, on separate DMX, and the DLS packs are the lobby's only (planning doc, 2026-12-13). So rows 1 to 3 now follow Linear, and row 17 Chandeliers. Label each UFMP8 with its room, and never patch an auditorium unit on universe 20. TODO for Grant: row 3 repeats Linear Right; should it be Linear Left?

## Wire the DMX

Grant set the DMX path on 2026-12-13: the gateway feeds the Chauvet DMX distro in the Lobby Rack, one distro line runs to the pantry and daisy-chains through the three dimmers, and three lines go to the wall-wash lighting.

1. Set the UFMP8's start address to 1, the PD804's to 9 and the PD408's to 17, and record any change on the [patch sheet](../config/network/dmx-patch.csv). The addresses for the PD804 and PD408 are proposals until the patch is settled.
2. Connect the gateway's DMX port 1, universe 20, to the Chauvet distro's input. Its model isn't on the Page yet.
3. Run distro line 1 to the pantry: into the UFMP8, then on to the PD804 and the PD408, and terminate the end of the line. The DLS packs take DMX on RJ45 in and out connectors, with XLR as an order option, so match the connectors to the distro and the UFMP8's DMX terminals.
4. Run distro lines 2 to 4 to the wall-wash lighting once it's chosen, and terminate the end of each line.
5. Leave the gateway's port 2 free. It can carry a second universe later.

## Set up the gateway

The DIN Ethergate Mk2 takes power only from 802.3af PoE, so Lobby Pro 24 #1 port 4 must supply PoE. Every switch is on a UPS, so the gateway stays up through an outage, as Grant wants for the DMX infrastructure. These steps follow the [DIN Ethergate Mk2 manual](https://support.enttec.com/user-manuals/din-ethergate-mk2):

1. Connect it alone and browse to its address. Out of the box it asks for DHCP, and without an answer it falls back to 192.168.0.10, which can clash with other new devices, so set it up on its own.
2. Turn off DHCP and set 192.168.40.20, mask 255.255.255.0, and VLAN 40's gateway. TODO: the gateway's address isn't in the Page values used here, so take it from the Page.
3. Set port 1 to DMX OUT, protocol sACN, universe 20. It comes set to Art-Net, universe 0.
4. Set port 1's merging to HTP, so it accepts two sources, Companion and the iPad. sACN priority decides between them, as [the iPad override](#how-the-ipad-override-works) explains.
5. Save, then record the settings in the repo.

Companion sends to it unicast, so it doesn't need multicast. ENTTEC [advises against unicast to DHCP-assigned addresses](https://support.enttec.com/user-manuals/ode-mk3) in long-term installs, which is why the gateway's address is fixed.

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

The file starts with Lights 1 at 35%, Lights 2 at 65% and Lights 3 at full. Set them in the real room. No key on a station saves a look (Grant, 2026-12-13: saving isn't on Home), so save from Companion's web page until the lighting screens bring a Save screen, with a confirmation and probably a PIN:

1. At a station, press **Lights 2**.
2. Turn **All Lights** and **Linear**, and set single areas on **More**, then **Light Control**, until the room looks right.
3. In Companion's web page, open Buttons, go to Library page 22, select **Save 2** (`22/0/6`) and press **Test**. Lights 2 on the station turns green and says **Saved**.
4. Repeat for Lights 1 (`22/0/5`) and Lights 3 (`22/0/7`).

Every station and the schedule use the saved looks at once. Saving also writes the look into Companion's startup values, so exports and backups keep it.

## Connect the iPad

The Page says the Lobby iPads are on Suncrest_Lobby, the VLAN 40 Wi-Fi, and control the lobby lights. The lighting app is Luminair (planning doc, 2026-12-13). It can send sACN or Art-Net, so set it to sACN:

1. Join Suncrest_Lobby.
2. Tap the status icon in the upper right and select sACN.
3. Set the universe to 20 and confirm output is enabled.
4. Send it unicast to the gateway at 192.168.40.20 if Luminair offers that. Multicast also works, and IGMP snooping on VLAN 40 keeps it off the other ports.
5. Keep Luminair's sACN priority under Companion's 150. The sACN default is 100. Check it on the bench, in [test 5](09-testing.md).

For your own app, send sACN universe 20 to 192.168.40.20 at a priority under 150. It must send sACN, not Art-Net, since port 1 listens for sACN.

## How the iPad override works

The gateway follows the highest-priority sACN stream on universe 20. Companion sends at priority 150, and the iPad app at its default, usually 100. Grant asked on 2026-12-13 for a Stream Deck button that makes Companion stop sending, so the iPad can take over:

- **While Companion sends, it runs the lights**, even with the iPad app open and sending.
- **Hold iPad Mode**, on More, for 1 second. Companion fades its output out over 2 seconds, then turns off its `dmx` connection, which stops its stream. The gateway drops Companion's stream, after holding it about 4 seconds, and follows the iPad. Companion locks every lighting key and dial meanwhile.
- **Hold iPad Mode again.** Companion turns the connection back on, its stream outranks the iPad's at once, and the last look fades in. The iPad app doesn't need to be closed first.

Some limits:

- **One iPad at a time.** With merging on HTP, the gateway takes two sources, and its manual warns that more can make the lights flicker.
- **The iPad's priority must stay under 150.** An app sending at 150 or more would win over Companion, and iPad Mode wouldn't be needed to hand over. If that's ever wanted, raise the app's priority instead.
- **If the iPad drops.** sACN drops a source it hasn't heard from for 2.5 seconds. What the lights do next is a bench test.

## If Companion stops

Companion sends the lights continuously, so the lights depend on it. The sACN module repeats the levels every 0.8 seconds, and the startup trigger fades the last look back 5 seconds after Companion starts.

If Companion shuts down cleanly, the module tells the gateway its stream has ended. If the host fails, the gateway stops hearing it and drops it after 2.5 seconds. Whether the gateway then holds the last look or goes dark is [bench test 4](09-testing.md). Either way, once Companion's stream is gone the gateway follows the lighting iPad's, so the iPad can run the lights with no Companion involved.

## Temporary lights

Put special-occasion fixtures on unused addresses at the end of universe 20. The looks leave those channels at 0, and the iPad controls them.

## Adding active looks later

Companion's looks are static levels. For moving or color-changing looks, run them from the iPad in iPad Mode. If they become part of everyday use, a dedicated controller can take over the lighting by changing only the lighting blocks on page 22. [DMX Core 100](https://dmxcore.com/dmx-core-100) and your own Lumen were both considered, and both can do it.
