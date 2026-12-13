# TVs

**Source of truth:** the [Suncrest Production Racks & Network Reference](https://suncrest-production-racks-and-network-otlb.pages.grok.bot/) ("the Page") has the TV roster, drops and network. Where this page and the Page disagree, the Page wins.

The Page has ten TVs: six go in first, and four more are pre-wired with network and SDI but not installed yet. Every TV is on VLAN 10 'Suncrest' with a DHCP reservation and a wired drop, so staff can cast to it, and has an SDI run back to the Backstage Rack. The production ATEM there, a 4 M/E Constellation HD, feeds each TV from its own output, over SDI to a Blackmagic SDI to HDMI converter behind the TV (the church already owns them), which feeds the TV's HDMI 1. Companion turns each Sony on or off and picks its input over the network, using Sony's Simple IP control. For Stream, Announcements, Custom and SDI, it also picks the source on that TV's ATEM output.

Simple IP control works only on a Sony BRAVIA. Every TV in the lobby, the kitchen and the meeting room is a Sony (Grant, 2026-12-13). The two backstage TVs are turned on by hand for now, so they get no connection and no Simple IP messages, whatever their brand: their keys still pick what their ATEM output carries, and someone turns them on and picks the input with the remote. Stage Right happens to be a Sony too, so it can join Simple IP control later.

[Stream Deck pages](14-stream-deck-pages.md#tvs) has every key and block, and [Everyday use](10-everyday-use.md#the-tvs) has the volunteer version. The TV sheet, [config/network/tvs.csv](../config/network/tvs.csv), lists each TV's address, ATEM output, model, serial and MAC address. Fill it in as the TVs go up.

## What the deck does

- **More** has **Turn TVs On** and **Turn TVs Off**, which switch every TV at once, and **TVs**, which opens the list of TVs.
- **TVs** has a key for each of the six installed TVs, a blank spare and **Home**. A key is green while that TV is on, with what it shows above its name, and red while it's off. Tapping one opens that TV's page. The four TVs still to come have no key until they're installed. Then the page needs a second TVs page or a new layout, which waits until the church has lived in the space a while (Grant, 2026-12-13): see [Screen flow proposals](17-screen-flow-proposals.md).
- **Each TV's page** has a switch that names the TV and turns it on or off, then a key for each of the six things it can show, then **Back** to the list of TVs, whose last key is **Home**. Choosing one turns the TV on if it's off.
- The night schedule turns every TV off with the lights and the audio. Five seconds after Companion starts, it sends every TV its state again.

A TV that comes on shows its default, not what it showed last, so it's always predictable. Every TV's default is Announcements for now (Grant, 2026-12-13). Later, a schedule is likely to switch the TVs to Stream when the service starts. A single button that turns on everything, lights, audio and TVs, is planned for later.

## The TVs

The number is the TV's in `build.py`: its variable is `tv<n>_src` and its connection `tv<n>`. A TV kept its old number where the Page has its match. The TV pages follow TVs, from page 8, in roster order, with no gaps. Grant confirmed the matches, the brands and one ATEM output per TV on 2026-12-13. No TV has its VLAN 10 reservation yet, so every address is a placeholder and every `tv` connection is in the file turned off.

| # | TV | Size | Network drop | Brand | Page | Address | ATEM output | Shows when it comes on | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Lobby Main | 100" | Lobby Pro 24 #1 port 21 | Sony BRAVIA 3 II, planned | 8 | 192.168.10.x, TODO | 18 | Announcements | Where most people wait. Was Main Lobby |
| 2 | Lobby Side | 75" | Lobby Pro 24 #1 port 22 | Sony BRAVIA 3 II, planned | 9 | 192.168.10.x, TODO | 19 | Announcements | Was Right Lobby |
| 5 | Kitchen | 55" | Lobby Pro 24 #1 port 20 | Sony BRAVIA 3 II K-55XR30M2, installed | 10 | 192.168.10.x, TODO | 22 | Announcements | |
| 6 | Meeting Room | 65" | Backstage Pro 24 #2 port 18 | Sony BRAVIA 3 II, planned | 11 | 192.168.10.x, TODO | 23 | Announcements | A meeting picks Local HDMI for a laptop |
| 7 | Stage Right | 75" | Backstage Pro 24 #2 port 19 | Sony, donated by Jim. Model TODO | 12 | 192.168.10.x, TODO | 24 | Announcements | Turned on by hand for now. Was Back Stage |
| 8 | Stage Left | | Backstage Pro 24 #2 port 20 | An existing TV repurposed. Brand doesn't matter | 13 | 192.168.10.x, TODO | 17 | Announcements | Turned on by hand for now |

Still to come, pre-wired but not installed. They're defined in `build.py` with `installed` set to False, so they have no key, page, Library block, variable or connection until it's True. Each takes the next page after the others when it's installed:

| # | TV | Network drop | ATEM output | Note |
| --- | --- | --- | --- | --- |
| 3 | Cafe TV #1 | TBD | 20 | Was Cafe |
| 4 | Cafe TV #2 | TBD | 21 | Takes the old Entry Hall slot. There's no Entry Hall TV (Grant, 2026-12-13) |
| 9 | Mission Wall TV | TBD | 16 | |
| 10 | Fireplace Mantle TV | TBD | 15 | |

The Kitchen TV is up: a 55" BRAVIA 3 II, K-55XR30M2. On 2026-11-28, on a bench network at 192.168.0.60, it answered Simple IP control from the dev PC and switched to HDMI 1 on command. That address is gone: it gets a VLAN 10 reservation for its MAC, 58:18:62:c4:a5:35, which goes in `TV_IPS` in build.py. Turning it on from standby, which needs Remote start, is still to try. Its HDMI inputs aren't wired yet.

**The outputs.** One per TV (Grant, 2026-12-13). TVs 1 to 7 keep outputs 18 to 24, the last seven of the Constellation's 24, which were confirmed for the old seven TVs on 2026-11-22. TVs 8, 9 and 10 count down from 17. The auditorium's own feeds, such as the confidence feed that runs through the attic to the projector on the auditorium's back wall, and the multiview, use other outputs and aren't part of the lobby controls.

To change a default after import, edit that TV's On block in the Library, the second block on its first row, and point it at another Show block on its second row. Before the first import, change `TV_ROSTER` in [build.py](../config/stream-deck/build.py). To install a TV, set its `installed` to True there, give it a key on TVs, the last field of its line, and rebuild. Keep the TV sheet the same as `build.py`, because `build.py` doesn't read it.

## The six things a TV shows

| Key | What it is | The ATEM | The TV |
| --- | --- | --- | --- |
| Stream | The live stream of the service | The TV's output takes M/E 1 Program, source 10010, from `atem_stream` | HDMI 1 |
| Announcements | The announcement slides | The TV's output takes input 20, from `atem_announcements` | HDMI 1 |
| Custom | A custom signal for every TV, such as an event's graphics | The TV's output takes input 19, from `atem_custom` | HDMI 1 |
| SDI | Another ATEM source, to be chosen | The TV's output takes the source in `atem_sdi`: Black until its input is chosen | HDMI 1 |
| USB | Whatever is on a USB stick in the TV | Nothing | Nothing. See [USB](#usb) |
| Local HDMI | A laptop or player plugged in at the TV | Nothing | HDMI 2, from an HDMI wall plate beside it |

The four source numbers are custom variables, so a technician changes them on Companion's Variables page and every TV follows. An ATEM numbers its inputs from 1. 10010 is M/E 1 Program, 10020 is M/E 2 Program, and so on. ATEM Software Control shows each source's name, and the ATEM connection's dropdowns show the numbers.

## How Companion talks to the TVs

Each `tv` connection holds a TCP connection to its TV's Simple IP control port, 20060, through Companion's generic TCP/UDP module, the same one the Juice Goose uses. Every message is 24 bytes: `*S`, `C` for a command, four letters, sixteen digits and a line feed.

| Message | Does |
| --- | --- |
| `*SCPOWR0000000000000001` | Turns the TV on |
| `*SCPOWR0000000000000000` | Turns the TV off |
| `*SCINPT0000000100000001` | HDMI 1, the ATEM |
| `*SCINPT0000000100000002` | HDMI 2, the wall plate |

Companion's Sony Bravia module isn't used. It sends Sony's REST API over plain HTTP only. Sony requires HTTPS on TVs released since August 1, 2025 to meet Europe's radio rules, and owners of newer models report the module's kind of HTTP control failing. It isn't clear whether US models are affected, and the BRAVIA 3 II is newer than that date, though the Kitchen TV, a BRAVIA 3 II, still answers REST over plain HTTP on its firmware. Simple IP control works either way and needs no key, so there's nothing secret to keep out of the repo. The cost is that anything that can reach a TV can command it. The TVs are on VLAN 10 'Suncrest' so staff can cast to them, which means any staff device can also send them Simple IP commands. Companion reaches them from VLAN 40 through the UDM rule in [Network plan](04-network-plan.md#rules-between-vlans), TCP 20060. Keep them off the guest Wi-Fi.

A `tv` connection is green once its TCP connection is open. That shows the TV is reachable, not that it obeyed. The TV's last reply shows on Companion's Variables page as `$(tv1:tcp_response)` for TV 1, and so on: `*SA` and sixteen zeros means it obeyed, `*SA` and sixteen F's means it refused, and `*SN` is the TV reporting a change, such as `*SNPOWR0000000000000001` when it comes on. If the TV drops the connection, the module opens it again by itself.

## Which TVs work reliably

Every TV the church buys is a Sony, and every TV in the lobby, the kitchen and the meeting room is one. A Samsung home TV was tried as the Main Lobby TV and dropped on 2026-12-02. Of the backstage TVs, Stage Right is a Sony, and Stage Left, an existing TV, may not be: both are turned on by hand for now. A TV that isn't a Sony can still show the ATEM's picture, but Companion can't turn it on or off or pick its input.

| TV | With Companion | Why |
| --- | --- | --- |
| Sony BRAVIA Professional Display, such as the BZ30P, BZ35P or BZ40P | Yes. The most dependable | Sony documents its control for these displays. Pro mode locks the menus, they're built for long hours, and their BRAVIA Signage app plays a USB stick |
| Sony BRAVIA home TV, such as the BRAVIA 3 II | Yes, with the settings below | The same Simple IP control. Home firmware can bring update prompts, sign-in screens and changed settings, and Sony documents Simple IP control for its professional displays, so try it on the first TV before ordering the rest |

## Setting up each BRAVIA 3 II

Sony moves these menus between firmware versions, so the names may differ a little.

1. **Setup.** When Google TV asks, choosing **Basic TV** skips the Google account and the apps, which leaves fewer prompts on screen. Check on the first TV that the network settings below still work that way.
2. **Address.** Reserve its VLAN 10 address in DHCP by its MAC address, put it on the Page, and write both in the TV sheet. Then set it in `TV_IPS` in build.py, which turns its connection on.
3. **Remote start.** Under **Network & Internet**, turn **Remote start** on, so Companion can turn the TV on over the network. On newer firmware it's **Remote device settings**, **Control remotely**. It uses a little more power in standby.
4. **Simple IP control.** Under **Network & Internet**, **IP control**, turn **Simple IP control** on. Some firmware puts IP control under **Home network** or **Local network**. Sony also recommends it to keep a TV answering in deep standby.
5. **Staying on.** Under **Power and energy**, turn off **Idle TV standby** and anything else that turns the TV off by itself, such as after a while with no signal. Companion turns the TVs off at night.
6. **HDMI-CEC.** Turn **BRAVIA Sync** off, so a laptop on the wall plate can't switch the TV or turn it off.
7. **Record it.** Put the serial number and firmware version in the TV sheet.

Then turn the TV off and on from the deck, and try each input.

## The ATEM

- **The model.** It's a 4 M/E Constellation HD, in the Backstage Rack, which has 24 outputs. The ten TVs take ten, and the auditorium's attic projector feed and the multiview take more. The `atem` connection is set to that model, so its dropdowns show every output before it connects.
- **The outputs belong to the TVs.** Production shouldn't route them, and the lobby keys never touch any other output. Name them in ATEM Software Control, such as "TV Kitchen". The TV sheet has a name for each.
- **The ATEM is always on.** Stream, Announcements, Custom and SDI come from it, so if it's ever off, those TVs go black. Local HDMI and USB still work.
- **Companion must reach it.** The ATEM is at 192.168.30.20 on VLAN 30 'Auditorium', and Companion is on VLAN 40, so the UDM needs a rule from the Companion host, 192.168.40.10, to 192.168.30.20 on UDP 9910. [Network plan](04-network-plan.md#rules-between-vlans) has it. Until the rule is in, the connection stays red and the TVs' ATEM outputs don't change.
- **Connections are limited.** An ATEM takes only a few control connections at once. Users report about five on some models. Companion takes one, beside ATEM Software Control and any panels or other Companions production uses.
- **Each TV needs its cable and converter.** That's an SDI cable from its ATEM output and a powered SDI to HDMI converter behind the TV. The church already has Blackmagic converters. The Constellation HD works in HD, so a 3G-SDI converter is enough, and the TV scales 1080p up to its 4K screen.

## How the Send block works

Each TV has two rows in the Library, two installed TVs to a page from page 25: TVs 1 and 2 on 25, 5 and 6 on 26, and 7 and 8 on 27. Page 28 holds the All TVs blocks. A TV not installed has no rows, and when one is installed, the pages after it move along. The first row holds its Send, On and Off blocks, and the second a Show block for each thing it can show. The Send block is the first on the first row. Every key, the night schedule and the startup trigger set the TV's variable, such as `tv5_src`, then run it. It's the only block that talks to the TV or the ATEM.

1. If the variable says Off, it turns the TV off. Nothing else.
2. Otherwise it turns the TV on. Sending on to a TV that's already on does nothing.
3. For Stream, Announcements, Custom or SDI, it sets the TV's ATEM output to that source, then the TV to HDMI 1. For Local HDMI, it sets the TV to HDMI 2.
4. Three seconds later it does step 3 again, because a TV that was off may ignore an input change while it wakes. If the TV was turned off meanwhile, it sends nothing.

For a TV turned on by hand, the two backstage TVs for now, the Send block only sets its ATEM output, once, for Stream, Announcements, Custom or SDI. Off, Local HDMI and USB send nothing.

[Bench test 16](09-testing.md) checks it.

## USB

USB is the one key that doesn't reach the TV. It turns the TV on and lights the key, and someone picks the USB stick with the TV's remote. Simple IP control can choose HDMI inputs but not the USB player, and the BRAVIA 3 II has no signage app to start playback by itself.

The key stays. For content that has to start without the remote, the SDI key brings in another ATEM source.

No Sony interface plays a file from the stick. A key could still open Media Player and press the remote keys a person would, over Simple IP control, Sony's REST API, the Google TV remote service or ADB, but that breaks when the stick, its folders or the TV's software differ. [Starting a USB slideshow on a Sony](16-sony-usb-control.md) compares every interface, with what was checked on the Kitchen TV and what to try. A slideshow a key can start reliably comes from a player that starts by itself on HDMI 2 (the Local HDMI key) or from the ATEM (Announcements, Custom or SDI).

### Putting photos on a stick

For a slideshow started with the TV's remote, on the Sony BRAVIA 3 II:

1. **Format.** exFAT, or FAT32 for the widest support. Sony lists FAT16, FAT32 and exFAT, and its newer TVs also read NTFS. Plug the stick straight into the TV, not through a hub, which Sony doesn't support.
2. **Images.** JPEG (`.jpg`), 16:9, at 3840 x 2160 for these 4K TVs. JPEG is the one photo format Sony lists everywhere, so use it even though other formats may play. Slides from PowerPoint, Keynote or Canva export straight to JPEG at that size.
3. **One folder.** Put them all in one folder at the top of the stick, such as `Slides`, with nothing else in it and no folders inside.
4. **Order.** Number the names with leading zeros, such as `01 Welcome.jpg`, `02 Events.jpg`, up to `99`. PowerPoint names its exports `Slide1.JPG`, `Slide2.JPG` and so on, which put `Slide10` before `Slide2`, so rename them. Copy them onto the stick in that order too, in case the TV sorts by date rather than name. A Mac leaves hidden `._` files on a stick, which can show up as blank photos, so eject it properly.
5. **On the Sony.** Press **HOME**, then plug in the stick and choose **Media Player**, the BRAVIA 3 II's photo and video app (it has no Album app). On some BRAVIAs, **Input** lists the stick as **USB** instead. Open the `Slides` folder, and in the thumbnails press the green button to start the slideshow. **OPTIONS**, then the playback options, set its speed and effect, and **BACK** stops it. It also stops when the TV turns off or the deck picks another input.

## Still to decide

These are in [Open items](12-open-items.md):

- The UDM rules from Companion to the ATEM, UDP 9910, and to the TVs, TCP 20060
- Each TV's VLAN 10 reservation
- When the backstage TVs join Simple IP control. Stage Right is a Sony and can; Stage Left's brand is to check
- Which ATEM source SDI shows, and whether to give the key a friendlier name
- The schedule that switches the TVs to Stream when the service starts
- Whether the morning schedules turn the TVs on
- Later: one button that turns everything on

## Sources

- [Sony's Simple IP control protocol](https://pro-bravia.sony.net/remote-display-control/simple-ip-control/) and [Sony's IP control changes for Europe's radio rules](https://pro-bravia.sony.net/setup/device-settings/red-da/)
- [A BRAVIA 3 owner's thread on the HTTPS change, Home Assistant forum](https://community.home-assistant.io/t/unable-to-add-bravia-k-55s30-to-bravia-tv-integration/919669)
- [The Sony Bravia module's HTTP-only client](https://github.com/bitfocus/companion-module-sony-bravia/blob/master/src/api.js), the [generic TCP/UDP module](https://github.com/bitfocus/companion-module-generic-tcp-udp) and the [ATEM module](https://github.com/bitfocus/companion-module-bmd-atem)
- [ATEM connection limits on the Blackmagic forum](https://forum.blackmagicdesign.com/viewtopic.php?p=777096)
- [The K-55XR30M2 is a BRAVIA 3 II, Sony support](https://www.sony.ca/en/electronics/support/lcd-tvs-android-bravia-3-ii-xr30m2-/k-55xr30m2)
- [Playing photos from USB on a BRAVIA, Sony support article 00114478](https://www.sony.co.th/en/electronics/support/televisions-projectors/articles/00114478) and [USB file systems on BRAVIA TVs](https://www.sony.ca/en/electronics/support/articles/00117502)
