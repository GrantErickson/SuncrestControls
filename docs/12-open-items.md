# Open items

The church's broader music license settles the licensing question, so these remaining items are checks and small decisions. The [Suncrest Production Racks & Network Reference](https://suncrest-production-racks-and-network-otlb.pages.grok.bot/) is the source of truth for addresses, racks, power, TVs and lighting, so an item it answers is closed here.

## Still open after Grant's answers, 2026-12-13

A [handoff doc for the planning agent](https://claude.ai/artifact/74m2CZr44RM6xNRjPxZuWh) carries these decisions to the Page and asks the questions below there.

- [ ] Add the two UDM rules from the Companion host, 192.168.40.10: to the ATEM at 192.168.30.20 on UDP 9910, and to each TV's VLAN 10 reservation on TCP 20060. See [Network plan](04-network-plan.md#rules-between-vlans)
- [ ] Ask for the Page's Wing boot time to read about 15 seconds, as Grant decided, rather than 20 to 30. Bench test 15 still times it, and `WING_BOOT_S` in build.py goes up if the first levels go missing
- [ ] Check the Juice Goose's sequence delay range in its manual. [Audio setup](06-audio-setup.md) step 6 sets 8 seconds
- [ ] **The iPad lighting app.** Which app is it, and does it send sACN universe 20 at a priority below 150? Companion sends at 150, so it takes the lights back with the app still open, and the app takes over when Companion stops sending. See [How the iPad override works](05-lighting-setup.md#how-the-ipad-override-works)
- [ ] Give the two Kasa EP10 plugs their VLAN 40 reservations on the Page, then put them in `SPEAKER_PLUGS` in build.py, which turns their connections on
- [ ] **The USB audio interface** that carries the music from the Companion Mini PC to the Wing's playlist inputs: choose the model. Class compliant, with balanced line outputs. See [Audio setup](06-audio-setup.md#set-up-the-music-player)
- [ ] **The music folders.** Which SharePoint site and library hold the seven playlist folders? Set up the rclone sync on the Mini PC, and allow the Companion host outbound HTTPS to Microsoft 365 for it, on the Page too
- [ ] Choose VLC's password on the Mini PC, keep it out of the repo, and type it into the `music` connection after every import
- [ ] **The Bluetooth receiver's power.** It plugs into the WING Rack in the Lobby Rack (Grant). It's the Denon DN-200BR in the parts list, which has no network. Which outlet powers it: Juice Goose pod 1, so it goes off with the Wing, or the always-on PDU?
- [ ] Take VLAN 40's gateway address from the Page for the Juice Goose's and the DIN Ethergate's network settings
- [ ] Ask for ports 4, 10 and 11 to be labeled PoE on the Page. The DIN Ethergate and the Network Docks need 802.3af PoE, and the Page lists them as plain RJ45
- [ ] Put the DIN Ethergate (port 4) on the UPS on the Page, beside the switches, which Grant says are all on a UPS
- [ ] Is the DIN Ethergate already bought? The parts list counts it at $270
- [ ] Which door is each Lobby StreamDeck drop at? build.py assumes port 10 (192.168.40.12) is the entry door's, and keeps port 11 (192.168.40.13) free for a second station later
- [ ] Keep the rack deck? The parts list counts a Stream Deck + for the rack, on USB at the Companion host, beside the entry door's
- [ ] Name the Chauvet DMX distro's model, and confirm the always-on CyberPower PDU it's on is on the UPS, since the DMX path stays up all the time
- [ ] Choose the wall-wash fixtures on Chauvet distro lines 2 to 4, with their DMX mode and addresses
- [ ] Assign the dimmer channels as the lighting is worked out: which loads go on the UFMP8 (0-10V, 8 channels), the PD804 (8) and the PD408 (4). Not all will be filled
- [ ] Keep the Soffit and Fireplace light areas? They aren't on the Page's list of candidate loads (chandeliers, 2-inch cans, cafe ceiling lights, entry hall cans and track, wall sconces, outside cans, step and landscape transformers, Christmas plugs, cross lighting)
- [ ] Confirm rows 1 to 3 and 17 of the [DMX patch sheet](../config/network/dmx-patch.csv): they say Area `Auditorium`, though the lobby controls cover only the lobby, and row 3 repeats Linear Right
- [ ] Put each door deck's serial in `NETWORK_DOCKS` in build.py once it's up, so a full reset import puts it back in its group
- [ ] Give each TV its VLAN 10 reservation on the Page, and put it in `TV_IPS` in build.py, which turns its connection on
- [ ] Later: a schedule that switches the TVs from Announcements to Stream when the service starts
- [ ] Later, once the church has lived in the space: the four future TVs. Give them network ports on the Page, set `installed` in `TV_ROSTER`, and choose a layout. See [Screen flow proposals](17-screen-flow-proposals.md), item 7
- [ ] Later, if wanted: Back on the TVs page and Home on the TV pages. Grant is fine to wait. See [Screen flow proposals](17-screen-flow-proposals.md), item 1
- [ ] Later, with the lighting details: the lighting screens. Keys and dials adjust, unsaved; a separate Save screen with a confirmation, probably behind a PIN. Saving is already off Home, and done from Companion's web page until then. See [Screen flow proposals](17-screen-flow-proposals.md), item 3

### Answered by Grant, 2026-12-13

- [x] The Wing is on Juice Goose pod 1, and it's powered down with the audio, to save wear. Turn Audio On boots it, waits about 15 seconds, then brings on the amplifiers and sends its settings. Built: see [Audio setup](06-audio-setup.md#turning-the-audio-on-and-off)
- [x] The gateway is an ENTTEC DIN Ethergate Mk2 PoE (71031), the Lobby sACN DMX Gateway at 192.168.40.20
- [x] iPad Mode turns Companion's sACN stream off, so the iPad's takes over. Leaving it turns Companion's back on at priority 150, above the iPad, so the iPad app needn't be closed. Built
- [x] The DMX path: gateway port 1 to the Chauvet DMX distro, one line on to the pantry dimmers in a daisy chain, three lines to the wall wash, still TBD
- [x] No ADJ Focus Spots for now. Taken off the patch sheet
- [x] The lobby has two UniFi-controlled doors, the outside door and the kitchen door, and one Stream Deck station, at the entry door. More stations later if needed. Door 3 is gone
- [x] Every switch is on a UPS, and the sACN gateway should be too
- [x] The iPads are on DHCP, and the AV access points need no addresses here
- [x] The TV matches are right: the old Main Lobby and Right Lobby are Lobby Main and Lobby Side. There's no Entry Hall TV
- [x] Every TV in the lobby, the kitchen and the meeting room is a Sony
- [x] The two backstage TVs are turned on and managed from the auditorium, so they're out of the lobby controls, with their ATEM outputs, 24 and 17
- [x] Shutdown: a tap on Lights Off shows Hold: All Off and a strip message, and a 3-second hold closes up. Built
- [x] The Wing's boot time of about 15 seconds is fine, and so is the wireless mics not working until the Wing is on
- [x] One ATEM output per TV, as proposed. The confidence feed runs through the attic to a projector on the auditorium's back wall, which belongs to the auditorium
- [x] Every TV comes on showing Announcements
- [x] Stations go back to Home by themselves: built, after 60 seconds untouched. See [Companion setup](07-companion-setup.md)
- [x] TV pages numbered with no gaps
- [x] No night backstop yet: the night schedule stays off
- [x] Saving a look doesn't happen from Home. Lights 1 to 3 only play, and until the Save screen a technician saves from Companion's web page. Built
- [x] The WiiM is replaced: VLC on the Companion Mini PC plays a SharePoint-synced folder a playlist, into the Wing through a USB audio interface. Built: see [Audio setup](06-audio-setup.md#set-up-the-music-player)

## Earlier items


- [x] Choose the playlist source: SharePoint folders, played from the Companion Mini PC (Grant, 2026-12-13)
- [ ] Record the church's music license in the brief
- [x] Choose the door stations. One, at the entry door, for now (Grant, 2026-12-13)
- [ ] Choose which pages the entry door may use, and set them in its surface group. It has every page for now
- [ ] Choose a shelf or angled plate for the Stream Deck + at the entry door
- [ ] Confirm the band doesn't need Wing Rack Local outputs 1 to 7
- [ ] Confirm mounting height with the architect
- [ ] Name a primary and backup technical owner
- [ ] Fill in the [DMX patch sheet](../config/network/dmx-patch.csv) as fixtures are chosen and addressed
- [ ] Fill in the real DMX patch in `22/1/0` Compute DMX, from the patch sheet, including which fixtures belong to each light area: Cafe, Chandeliers, Entry Hall, Sconces, Soffit, Fireplace and Outside
- [ ] Measure a Stream Deck + key and the gap between two keys, and set `KEY_GAP` in build.py so each page's picture lines up across the keys
- [x] The two blank keys on Audio Source stay blank: blank keys are fine (Grant, 2026-12-13)
- [ ] Walk the room and save Lights 1 to 3, from Companion's web page, as [Lighting setup](05-lighting-setup.md#set-the-three-looks) describes
- [ ] Confirm the default zone choices for each whole-room button
- [ ] Ask the fire alarm contractor whether audio must mute on alarm. The Juice Goose has no alarm input, so if it must, plan another way
- [ ] Add up the current draw of everything on the Juice Goose, which is rated 20 A, and give it a 20 A circuit with a NEMA 5-20 receptacle
- [x] What goes on Juice Goose pod 1. Closed by the Page: the WING Rack, the four Shure SLX receivers and a reserved antenna distro. Pod 2 is a buffer, pod 3 the amplifiers
- [ ] Confirm which zone the powered speakers serve, and that the Suncrest_Lobby Wi-Fi reaches their Kasa plugs
- [ ] Finish trying the Kitchen TV, a BRAVIA 3 II tried on a bench network at 192.168.0.60 and due a VLAN 10 reservation, before ordering the rest: it answers Simple IP control and took HDMI 1, so check Remote start turns it on from standby and that it takes HDMI 2. See [TVs](15-tvs.md#setting-up-each-bravia-3-ii)
- [ ] Decide whether a deck key should try to start the Kitchen TV's USB slideshow. If so, work through [What to try, in order](16-sony-usb-control.md#what-to-try-in-order), starting with whether Simple IP control takes remote keys. If not, choose a player on HDMI 2 or slides through the ATEM
- [ ] Fill in the [TV sheet](../config/network/tvs.csv) as the TVs go up: serial, MAC address, reservation and firmware
- [x] How Companion and the Wing app iPad reach the Wing and the Kitchen TV outside 192.168.50. Closed by the Page: the WING Rack is at 192.168.40.31 on VLAN 40 with Companion and the iPads, so it needs no route, and the TVs are VLAN 10 reservations that Companion reaches through a UDM rule on TCP 20060
- [x] The ATEM's real address. Closed by the Page: 192.168.30.20 on VLAN 30, now in the `atem` connection. The UDM rule to it is in the list above
- [ ] Choose the ATEM source for the SDI key, now Black, and whether to give the key a friendlier name
- [ ] Count the ATEM's control connections with production, since Companion adds one
- [x] What each TV shows when it comes on: Announcements, every TV (Grant, 2026-12-13)
- [ ] Decide whether the morning schedules turn the TVs on
- [ ] Later, not yet: one button that turns everything on, the lights, the audio and the TVs
- [ ] Confirm battery lights come on with no help from DMX
- [ ] Confirm the Denon DN-200BR, the Bluetooth receiver that plugs into the WING Rack, is still available, or pick another receiver with line outputs
- [ ] Confirm the starting matrix levels and the seven playlist names, and make a SharePoint folder for each
- [ ] Pass all 18 bench tests, including the first real import of the Stream Deck file and test 4, what the sACN gateway does when Companion stops
- [ ] Set Bus 13's fader so the mic, on channel 1, stays below feedback in every zone with its fader at +10 dB, the top of the Mics dial
- [ ] Choose whether swiping the touch strip turns pages. The setup turns it off
