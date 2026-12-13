# System design

Every button talks to Companion. Companion sends the lights itself as sACN universe 20 to the Lobby sACN DMX Gateway, and sends simple messages to the audio devices, which run on their own. If Companion stops, the buttons stop and the audio stays as it is. The lights depend on how the gateway handles a lost source, which bench test 4 settles. The [Suncrest Production Racks & Network Reference](https://suncrest-production-racks-and-network-otlb.pages.grok.bot/) is the source of truth for the parts and addresses here.

![Lobby control system, showing control paths and signal paths](images/system-design.png)

Companion holds the looks, the Wing Rack holds the zones, and the iPad takes over lighting through the sACN gateway. The diagram's source is [system-design.svg](images/system-design.svg).

The TVs are on the deck too: the lobby controls have eight of the Page's ten, four installed first and four pre-wired for later, and only the four are in the file. The two backstage TVs are turned on and managed from the auditorium (Grant, 2026-12-13). Companion keeps whether each is on and what it shows, and a TV that comes on shows its default. Each is on VLAN 10 'Suncrest' with a DHCP reservation, and fed by its own output on the production ATEM, a 4 M/E Constellation HD in the Backstage Rack, over SDI. Companion turns each Sony on or off and picks its input over the network with Sony's Simple IP control, and picks the source on its ATEM output. The diagram leaves them out. [TVs](15-tvs.md) has the plan.

## Design rules

- **Buttons set a known state.** Whole-room buttons set every zone, which makes reset reliable after someone uses the Wing app. Auditorium, Music, Bluetooth and Lobby Stage also toggle, so pressing a lit one turns its source off. The audio power key turns the whole system off and back on, and is green while it's on and red while it's off.
- **Lay people never open Companion.** They save a light look by holding its key, and change playlists outside Companion.
- **Each job has one home.** A look lives in two Companion variables, the patch lives in one block, and each room scene lives in one block. Every key points at those blocks.

## What happens when a part fails

| Part that fails | What people notice | How to carry on |
| --- | --- | --- |
| Companion host | Buttons stop responding. Lights hold or go dark, depending on bench test 4 | Lighting iPad straight to the gateway, Wing app for audio |
| The door station | The entry door stops responding | Lighting iPad and Wing app, or Companion's web page on a laptop. There's no second station for now |
| Lobby sACN DMX Gateway | Lighting control is lost | A spare ENTTEC DIN Ethergate Mk2 |
| Wing Rack | All lobby audio stops | No fallback. It's on Juice Goose pod 1 and powers down with the audio; if the Juice Goose fails, its slide switch turns every outlet on |
| The music player, VLC on the Companion Mini PC | Playlist stops | Use Bluetooth or the auditorium feed |
| Network switch, Lobby Pro 24 #1 | All stations stop responding, and the lights follow the gateway's lost-source behavior | Replace it, and keep it on the UPS |
| Juice Goose | The audio power key and the source keys can't turn the amplifiers on or off | Its recessed slide switch turns every outlet on. Unplug the amplifiers at night |
| A speaker plug | That powered speaker stays as it was | Press the plug's own button |

The Companion host and the switch now carry the lights, so both stay on the UPS. The startup trigger brings the last look back 5 seconds after Companion starts.

A Juice Goose iP-1520 sequences the rack's switched outlets, and Kasa smart plugs switch the powered speakers. Companion commands both over the network. The [Page](04-network-plan.md) sets the pods: pod 1 is the WING Rack and the wireless receivers, on first and off last, pod 2 is a buffer, and pod 3 is the amplifiers, on last and off first.

The Wing powers down with the audio, so it isn't worn when nobody uses it (Grant, 2026-12-13). Turn Audio On turns on pod 1, waits about 15 seconds for the Wing to boot, then turns on the amplifiers and sends the Wing whatever was picked meanwhile. The power key shows Audio Starting until then. [Audio power](06-audio-setup.md#turning-the-audio-on-and-off) has the steps.

## Why not Springtree

A [Springtree SMD-8](https://www.springtree.net/?p=21197) master with two satellites costs about $760 and needs no network. Its master even has a [built-in console switch](https://www.springtree.net/?p=21197). It remains the fallback if the bench tests fail.

The matching parts here cost about $530 for the one door station Grant wants now: its Stream Deck + and dock, and the gateway that turns Companion's sACN into DMX. That's less than the Springtree, and it buys changeable labels, live levels and dials at the door, audio at the door, saved looks, and a schedule. Each more door adds about $263. It also keeps a single system when the audio already needs Stream Decks.

## Why Companion runs the lights

The rack's light dials need live dimming. The S-Play Mini, the first plan, can only start and stop stored looks, so it couldn't drive them. Three other routes were considered on 2026-11-15:

| Option | Why not, for now |
| --- | --- |
| [DMX Core 100](https://dmxcore.com/dmx-core-100) | A good fit with its own Companion module, at $599 or more. Companion alone does the job for less |
| Lumen, your own app | Its head is close, but it doesn't take commands from Companion yet, and it would put code you maintain in the daily lights |
| Pharos or QLC+ | Pharos is integrator-level and quote-only. QLC+ is free but technical to edit |

Any of these can replace Companion's lighting later by changing only the lighting blocks on page 22.
