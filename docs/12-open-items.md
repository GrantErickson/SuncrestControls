# Open items

The church's broader music license settles the licensing question, so these remaining items are checks and small decisions. The [Suncrest Production Racks & Network Reference](https://suncrest-production-racks-and-network-otlb.pages.grok.bot/) is the source of truth for addresses, racks, power, TVs and lighting, so an item it answers is closed here.

## From the reconcile with the Page, 2026-12-12

- [ ] Add the two UDM rules from the Companion host, 192.168.40.10: to the ATEM at 192.168.30.20 on UDP 9910, and to each TV's VLAN 10 reservation on TCP 20060. See [Network plan](04-network-plan.md#rules-between-vlans)
- [ ] Get these onto the Page, then into build.py, since they have no address yet and their connections come in turned off: the WiiM Pro Plus (was .50.40), the two Kasa EP10 plugs (were .50.46 and .47), the Denon DN-200BR Bluetooth receiver, the AV Wi-Fi access point, and the lighting and Wing app iPads (were .50.70 and .71)
- [ ] The Page puts the Lobby iPads on Suncrest_Lobby with DHCP .100 to .250, while the old plan gave them static addresses. Decide whether either needs a reservation
- [ ] Decide whether to drop Door 3. The Page has two Lobby StreamDeck drops, ports 10 and 11 (192.168.40.12 and .13). Door 3's surface group stays until then, and the parts list still counts three doors
- [ ] Ask for ports 10 and 11 to be labeled PoE on the Page. The Network Docks need 802.3af PoE, and the Page lists them as plain RJ45
- [ ] Take VLAN 40's gateway address from the Page for the Juice Goose's network settings
- [ ] Confirm on the Page that Lobby Pro 24 #1 and the Lobby sACN DMX Gateway are on the always-on UPS, since they carry the lights with Companion
- [ ] **Which gateway is it?** The Page has the Lobby sACN DMX Gateway at 192.168.40.20, on sACN universe 20, but doesn't name its model. Is it the ENTTEC ODE Mk3 the plan had? It speaks sACN. The docs keep the ODE steps marked as such until then
- [ ] Check the gateway's merge setting. Companion sends sACN at priority 100, so iPad Mode works as before only if the gateway merges equal-priority sources by highest level
- [ ] Keep the Soffit and Fireplace light areas? They aren't on the Page's list of candidate loads (chandeliers, 2-inch cans, cafe ceiling lights, entry hall cans and track, wall sconces, outside cans, step and landscape transformers, Christmas plugs, cross lighting)
- [ ] Confirm rows 1 to 3 and 17 of the [DMX patch sheet](../config/network/dmx-patch.csv): they say Area `Auditorium`, which isn't a lobby area, and row 3 repeats Linear Right
- [ ] Choose the DMX mode and addresses of the two planned ADJ Focus Spot 5Z moving spots, and whether Companion or only the iPad runs them
- [ ] Find on the Page how the gateway's DMX reaches the Chauvet DMX distro in the Lobby Rack and the dimmers in the pantry
- [ ] Put each door deck's serial in `NETWORK_DOCKS` in build.py once it's up, so a full reset import puts it back in its group
- [ ] **Decide: the Wing is on Juice Goose pod 1.** As built, Turn Audio Off sequences the pods down 3, 2, 1, so on the Page's wiring it cuts the WING Rack, and Companion can't talk to it until it boots again, 20 to 30 seconds after Turn Audio On. Option A: leave pod 1 out of Companion's sequence, so the Wing and the wireless receivers stay on and only pods 2 and 3 switch. Option B: keep pod 1 in, and wait at least 30 seconds before any Wing command and before pod 3 comes on. A is recommended. The power blocks are unchanged until then. See [Audio power](06-audio-setup.md#waiting-on-grant-the-wing-is-on-pod-1)
- [ ] Confirm where the WiiM and the Bluetooth receiver plug in. The Page's pod map doesn't list them, and the old plan had them on the Juice Goose's unswitched outlet
- [ ] **Confirm the TV matches.** The old Main Lobby and Right Lobby TVs became Lobby Main (`tv1`) and Lobby Side (`tv2`), which looks likely. The old Cafe became Cafe TV #1 (`tv3`), Back Stage became Stage Right (`tv7`), and Stage Left is new (`tv8`). The Page has no Entry Hall TV, so its slot, `tv4`, went to Cafe TV #2: confirm there's no Entry Hall TV
- [ ] **Check the brand of the two backstage TVs**, Jim's donated 75" (Stage Right) and the repurposed Stage Left. Simple IP control needs a Sony BRAVIA, so until they're confirmed they have no connection: the deck picks their ATEM output, and someone turns them on with the remote. If one is a Sony, set its brand to "Sony" in `TV_ROSTER` and rebuild. If not, choose another way to control it, or leave it to the remote
- [ ] Confirm that Lobby Main, Lobby Side and Meeting Room will be Sony BRAVIAs, under the rule that every TV is a Sony, and that the four future TVs will be too
- [ ] **Confirm the ATEM outputs for ten TVs.** The proposal keeps TVs 1 to 7 on outputs 18 to 24 and puts Stage Left on 17, Mission Wall on 16 and Fireplace Mantle on 15. Check them against the ATEM's output list, beside the attic confidence monitor's Aux and the multiview
- [ ] Give each TV its VLAN 10 reservation on the Page, and put it in `TV_IPS` in build.py, which turns its connection on
- [ ] When the four future TVs go in, give them network ports on the Page, set `installed` in `TV_ROSTER`, and choose a layout: TVs holds six TVs, a spare and Home, so ten need a second page or another layout. See [Screen flow proposals](17-screen-flow-proposals.md), item 7
- [ ] Review the [Screen flow proposals](17-screen-flow-proposals.md). None is built until Grant approves it

## Earlier items


- [ ] Choose the playlist source, SharePoint folders or Spotify, and record the church's music license in the brief
- [ ] Choose two or three door stations
- [ ] Choose which pages each door may use, and set them in its surface group
- [ ] Choose a shelf or angled plate for the Stream Deck + at each door
- [ ] Confirm the band doesn't need Wing Rack Local outputs 1 to 7
- [ ] Confirm mounting height with the architect
- [ ] Name a primary and backup technical owner
- [ ] Fill in the [DMX patch sheet](../config/network/dmx-patch.csv) as fixtures are chosen and addressed
- [ ] Fill in the real DMX patch in `22/1/0` Compute DMX, from the patch sheet, including which fixtures belong to each light area: Cafe, Chandeliers, Entry Hall, Sconces, Soffit, Fireplace and Outside
- [ ] Measure a Stream Deck + key and the gap between two keys, and set `KEY_GAP` in build.py so each page's picture lines up across the keys
- [ ] Decide what goes on the two blank keys on Audio Source, if anything
- [ ] Walk the room and save Lights 1 to 3 by holding each key
- [ ] Confirm the default zone choices for each whole-room button
- [ ] Ask the fire alarm contractor whether audio must mute on alarm. The Juice Goose has no alarm input, so if it must, plan another way
- [ ] Add up the current draw of everything on the Juice Goose, which is rated 20 A, and give it a 20 A circuit with a NEMA 5-20 receptacle
- [x] What goes on Juice Goose pod 1. Closed by the Page: the WING Rack, the four Shure SLX receivers and a reserved antenna distro. Pod 2 is a buffer, pod 3 the amplifiers
- [ ] Confirm which zone the powered speakers serve, and that the AV Wi-Fi reaches their Kasa plugs
- [ ] Finish trying the Kitchen TV, a BRAVIA 3 II tried on a bench network at 192.168.0.60 and due a VLAN 10 reservation, before ordering the rest: it answers Simple IP control and took HDMI 1, so check Remote start turns it on from standby and that it takes HDMI 2. See [TVs](15-tvs.md#setting-up-each-bravia-3-ii)
- [ ] Decide whether a deck key should try to start the Kitchen TV's USB slideshow. If so, work through [What to try, in order](16-sony-usb-control.md#what-to-try-in-order), starting with whether Simple IP control takes remote keys. If not, choose a player on HDMI 2 or slides through the ATEM
- [ ] Fill in the [TV sheet](../config/network/tvs.csv) as the TVs go up: serial, MAC address, reservation and firmware
- [x] How Companion and the Wing app iPad reach the Wing and the Kitchen TV outside 192.168.50. Closed by the Page: the WING Rack is at 192.168.40.31 on VLAN 40 with Companion and the iPads, so it needs no route, and the TVs are VLAN 10 reservations that Companion reaches through a UDM rule on TCP 20060
- [x] The ATEM's real address. Closed by the Page: 192.168.30.20 on VLAN 30, now in the `atem` connection. The UDM rule to it is in the list above
- [ ] Choose the ATEM source for the SDI key, now Black, and whether to give the key a friendlier name
- [ ] Count the ATEM's control connections with production, since Companion adds one
- [ ] Confirm what each TV shows when it comes on. The proposal: the stream in the Kitchen and on both backstage TVs, announcements everywhere else
- [ ] Decide whether the morning schedules turn the TVs on
- [ ] Later, not yet: one button that turns everything on, the lights, the audio and the TVs
- [ ] Confirm battery lights come on with no help from DMX
- [ ] Confirm the Denon DN-200BR is still available, or pick another receiver with line outputs
- [ ] Confirm the starting matrix levels and the seven playlist names, and that the WiiM holds seven presets
- [ ] Pass all 16 bench tests, including the first real import of the Stream Deck file and test 4, what the sACN gateway does when Companion stops
- [ ] Set Bus 13's fader so the mic, on channel 1, stays below feedback in every zone with its fader at +10 dB, the top of the Mics dial
- [ ] Choose whether swiping the touch strip turns pages. The setup turns it off
