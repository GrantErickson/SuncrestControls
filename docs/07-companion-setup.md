# Companion setup

Companion holds the button layouts, the logic and the lights. Every page, artwork image and action comes from one file you import, so nothing runs custom code at the church.

[Stream Deck pages](14-stream-deck-pages.md) lists every key and what runs behind it.

## Install it

1. Install Debian or Ubuntu Server on the mini PC.
2. In the BIOS, set the PC to power on after AC power returns.
3. Set its static address to 192.168.40.10, on VLAN 40. It plugs into Lobby Pro 24 #1, port 1, and runs from the always-on UPS in the Lobby Rack. [Network plan](04-network-plan.md) has the rest.
4. As root, run the [official headless install script](https://github.com/bitfocus/companion-pi): `curl https://raw.githubusercontent.com/bitfocus/companion-pi/main/install.sh | bash`
5. Run `sudo companion-update` and choose the current stable release. That was v5.1.3 on 2026-11-15.
6. Browse to `http://192.168.40.10:8000`.
7. Turn on the [Admin UI Password](https://github.com/bitfocus/companion/blob/main/docs/user-guide/3_config/settings.md). It only stops casual browsing, which is why keeping VLAN 40 off the guest network matters.
8. On the Protocols page, turn off remote protocols you aren't using.

## Import the configuration

1. Open [Import/Export](https://github.com/bitfocus/companion/blob/main/docs/user-guide/3_config/import-export.md) and choose [lobby.companionconfig](../config/stream-deck/lobby.companionconfig).
2. On the **Full Import** tab, leave every available category selected, including the **Image Library** and all three under **Surfaces**, and choose **Full Reset & Import**. It replaces everything in Companion with the file, so do the same each time you load a rebuilt file. See [Loading a rebuilt file](#loading-a-rebuilt-file).
3. Open Connections and confirm the eleven below. Companion uses the newest installed version of each module, so if one reports a missing module, install it from the Modules page. A connection whose address isn't on the [Page](04-network-plan.md) yet comes in turned off: see the table.
4. Run [bench test 13](09-testing.md).

| Connection | Module | Settings in the file |
| --- | --- | --- |
| `wing` | [behringer-wing](https://github.com/bitfocus/companion-module-behringer-wing), a stable release, 2.2 or 2.3 | Desk IP 192.168.40.31, desk type Wing Rack |
| `dmx` | [generic-sacn](https://github.com/bitfocus/companion-module-generic-sacn), 3.0 or newer | Transmit sACN universe 20, unicast to 192.168.40.20, the Lobby sACN DMX Gateway (an ENTTEC DIN Ethergate Mk2), priority 150, above the iPad app |
| `music` | [videolan-vlc](https://github.com/bitfocus/companion-module-videolan-vlc), 2.7 | VLC's web interface on the Companion Mini PC itself, 127.0.0.1 port 8080. It plays the music, which replaces the WiiM (Grant, 2026-12-13). The password is empty in the file: type it in after every import. See [Audio setup](06-audio-setup.md#set-up-the-music-player) |
| `power` | [generic-tcp-udp](https://github.com/bitfocus/companion-module-generic-tcp-udp) | UDP to 192.168.40.65, port 30333, the Juice Goose iP-1520 that sequences the rack's switched outlets |
| `speaker1`, `speaker2` | [tplink-kasasmartplug](https://github.com/bitfocus/companion-module-tplink-kasasmartplug) | Plug IP 192.168.40.x for both, network scan off, polling on. The Kasa plugs on the powered speakers. **Off**: TODO, the plugs aren't on the Page yet |
| `atem` | [bmd-atem](https://github.com/bitfocus/companion-module-bmd-atem) | 192.168.30.20 on VLAN 30, model 4 M/E Constellation HD. The production ATEM, which feeds each TV from its own output. Needs the UDM rule from 192.168.40.10 on UDP 9910 |
| `tv1`, `tv2`, `tv5`, `tv6` | [generic-tcp-udp](https://github.com/bitfocus/companion-module-generic-tcp-udp) | TCP to 192.168.10.x, port 20060, Sony's Simple IP control, for Lobby Main, Lobby Side, Kitchen and Meeting Room. **Off**: TODO, each TV's VLAN 10 reservation isn't assigned yet. Needs the UDM rule from 192.168.40.10 on TCP 20060. The four TVs still to come get none until they're installed. The two backstage TVs are turned on and managed from the auditorium, so they're not in the file (Grant, 2026-12-13) |

The Wing module's stable releases can't take expressions in their options, so every dial sets its fader from a variable instead: the level box's **Use Variables** is ticked, with a variable such as `$(custom:mic_level)`. Leave it that way. Version 2.4 converts these by itself when it's installed.

The file holds pages, variables, triggers, connections, 161 artwork images, the Elgato Stream Deck surface integration, and two surface groups, Rack and Entry Door. It doesn't hold the decks themselves or passwords, so add those next, including VLC's password on the `music` connection. The TVs need no key. [TVs](15-tvs.md#setting-up-each-bravia-3-ii) has the settings on each TV, and the [TV sheet](../config/network/tvs.csv) lists them.

Companion 5 drives USB Stream Decks through a surface integration. A full reset replaces the integrations with the ones in the file, which is why the file carries the Elgato one. An import that resets surfaces from a file without it leaves every Stream Deck showing Offline.

The artwork lives in Companion's image library, and each key refers to it by name, such as `$(image:dawn_r0c2_level2_active)`. To change a picture everywhere it appears, replace that one image in the library.

## Add the surfaces

Every station is a Stream Deck +, and they all share the same pages. There are two for now: the rack deck on USB at the Companion host, and the entry door's deck on an Elgato Network Dock at the deck itself, on the Page's first Lobby StreamDeck drop, Lobby Pro 24 #1 port 10, with no adapter in the closet. Grant wants one door station for now, and more later if needed (2026-12-13). The Page's second drop, port 11, 192.168.40.13, is kept for a later station. The file includes a surface group for each deck, with its startup page and page permissions already set. Each door has its own group, because the decks in a group always show the same page. Companion knows decks by serial number, so a deck joins its group only once you add it, or once its serial is in build.py.

| Group | Station | Starts on | Can use |
| --- | --- | --- | --- |
| Rack | USB on the Companion host | Page 1, Home | Every deck page |
| Entry Door | Network Dock at 192.168.40.12, Lobby Pro 24 #1 port 10. TODO: confirm with the Page that this drop is the one at the entry door | Page 1, Home | Every deck page, until you lock it out of some |

The file also carries a remote surface connection to the entry door's dock, at its address above, so a full reset import brings it back. Its deck's serial goes into `NETWORK_DOCKS` in build.py once it's up, and then the deck lands in its group by itself. A later door gets its own line in `DOOR_STATIONS` in build.py, and with it a group and a dock connection.

1. Plug the rack Stream Deck + into the Companion host by USB. The install script handles Linux USB permissions.
2. Power the entry door's dock from its switch port, which must give 802.3af PoE, then set its static address on the dock itself: 192.168.40.12.
3. In Companion, open [Surfaces, then Remote Surfaces](https://github.com/bitfocus/companion/blob/main/docs/user-guide/3_config/surfaces.md). The file already has a connection to each door's dock. If one isn't listed, click **Add Connection** beside it in the **Discover Surfaces** panel, or use **Add Remote Surface Connection**, choose **elgato**, and type its address. A dock has no row on the Surfaces page until it has a connection. [Elgato's guide](https://www.elgato.com/explorer/products/stream-deck/how-to-set-up-stream-deck-network-dock/) covers the dock itself.
4. In the Configured Surfaces list, click each deck and set **Surface Group** to its group. The rack goes in Rack, and the entry door's deck in Entry Door. Then put the door deck's serial in `NETWORK_DOCKS` in build.py, so the next import keeps it.
5. On each Stream Deck +, turn off page turning by swiping the touch strip, so a stray swipe can't move a volunteer to another page.

Groups also make a spare easy to swap in: put the new deck in the old one's group, and nothing else changes. Because every station is the same deck, one spare covers them all.

## Lock a door out of pages

Every station starts with every page. To keep a door to the basics, open **Surfaces**, click that door's group, and take pages out of its allowed pages. Page restriction is already on in the file. Do this for each door group.

| Page | Holds | Locking it out stops |
| --- | --- | --- |
| 1, Home | Lights Off, Lights 1 to 3, the audio power key, Auditorium, Music, and the four dials | Keep it. Every station needs it |
| 2, More | Light Control, Audio Source, Audio Zones, Playlists, iPad Mode, Turn TVs On or Off, and TVs | Leaving iPad Mode, and the pages below, which are only reached from More |
| 3, Playlists | Seven playlists | Changing the playlist |
| 4, Light Control | Each light area on its own | Setting single areas |
| 5, Audio Source | Auditorium, Music, Bluetooth, Lobby Stage and the Bluetooth level | Playing Bluetooth or the Lobby Stage, and setting the Bluetooth level |
| 6, Audio Zones | Each zone on or off, and its volume | Changing a single zone |
| 7, TVs | A key for each TV, opening its page | Reaching any single TV. Turn TVs On and Off stays on More |
| 8, 9 and 12 to 15, one for each installed TV | That TV on or off, and what it shows | Changing that TV. Take out the pages of TVs a door has no business with |

A key that opens a page the group can't use sends that deck to its first allowed page instead, which is Home. So on a door locked out of More, **More** simply stays on Home. Companion 5.1.3's surface groups work this way.

Keys on Home and the four dials can't be locked by page. No key saves a look (Grant, 2026-12-13): Lights 1 to 3 only play, and saving is done from Companion's web page, so no station can change the saved looks.

## Trying the file on a Windows PC

You can try the whole file at a desk before the church hardware exists. Lights and audio won't respond, but every key, dial and display works.

1. Quit the Elgato Stream Deck app from the system tray. While it runs, it holds the deck and Companion can't draw on it.
2. Import the file as above.
3. Connect the deck:
   - **On USB:** open **Surfaces**. If the + shows **Offline**, check the right-hand panel (**Show Settings** on a narrow window): **Elgato Stream Deck** must be listed under surface integrations and turned on. If it's missing, choose **Add Surface Integration** and add it. Then press **Rescan USB**.
   - **On a Network Dock:** the file connects to the bench dock at 192.168.0.138 by itself and puts its + in the **Rack** group, so there's nothing to do. For another dock, open **Surfaces, then Remote Surfaces**, find it in **Discover Surfaces**, and click **Add Connection**, then add it to `NETWORK_DOCKS` in build.py so the next import keeps it.
4. On the Surfaces page, check the + is in the **Rack** group, or set its **Surface Group** to **Rack**. It shows page 1, Home.

A deck outside any group also starts on page 1, so it shows Home before you assign it.

To try a door's group, set the +'s **Surface Group** to **Entry Door**. It works exactly like the rack until you take pages out of that group. Set it back to **Rack** when you finish.

## Loading a rebuilt file

Each time build.py changes the file, load it with **Full Reset & Import**, as in [Import the configuration](#import-the-configuration). Don't use **Import Preserving Unselected** for this. It never resets connections, so an existing connection keeps its old settings, such as an old address, and a connection whose module changed comes in again as a copy (`tv1_2`, `tv1_3` and so on).

A full reset clears the rest of Companion as well, so the file carries what would otherwise be lost:

- **Connections** come from the file, so a change you made in Companion's Connections page is lost unless it's also in build.py.
- **Network Docks** are in the file (`NETWORK_DOCKS` in build.py) with the group each one's deck joins. Resetting surfaces also deletes remote surface connections, so a dock that isn't listed there has to be added again.
- **Settings** go back to Companion's defaults, and the file can't carry them. This install uses the defaults, so nothing changes, though the first-run wizard may open once. Once the church install has an admin password or protocol changes, note them so they can be set again.

## How the pages are arranged

| Page | Name | Used by |
| --- | --- | --- |
| 1 | Home | Every station |
| 2 | More | Every station, unless locked out |
| 3 | Playlists | Every station, unless locked out |
| 4 | Light Control | Every station, unless locked out |
| 5 | Audio Source | Every station, unless locked out |
| 6 | Audio Zones | Every station, unless locked out |
| 7 | TVs | Every station, unless locked out |
| 8 to 11 | Lobby Main TV, Lobby Side TV, Kitchen TV, Meeting Room TV | Every station, unless locked out |
| 20 to 27 | Library, the shared building blocks | No surface |

The Library is why this stays maintainable. Each real key runs a Library block with **Button: Trigger press and release**, so a change happens in one place. The TV pages follow TVs in roster order, with no gaps, so when one of the four TVs still to come is installed, the pages after it move along. Pages 12 to 19 are empty.

## The main page

| Top row | Lights Off | Lights 1 | Lights 2 | Lights 3 |
| --- | --- | --- | --- | --- |
| **Bottom row** | **Turn Audio Off**, or **Turn Audio On** | **Auditorium** | **Music** | **More** |
| **Dials** | **All Lights** | **Linear** | **Volume** | **Mics** |

**Closing up** (Grant, 2026-12-13). A tap on **Lights Off** fades the lights out. For the next 10 seconds the key reads **Hold: All Off**, and the touch strip spells it out across its four panels: HOLD Lights Off, FOR 3 seconds, TURNS OFF lights, audio, AND the TVs. Holding Lights Off for 3 seconds runs Close Up: the lights, every TV and the audio go off, iPad Mode ends, and the key shows a check and says **All Off** for two seconds. Another tap starts the 10 seconds again. The hint shows only on Home, and works in iPad Mode too.

The touch strip shows each dial's value and a level bar above it. The first two dials and the last one do the same thing on every page. The third dial follows the page: Volume on Home, More, Playlists and the TV pages, the picked area on Light Control, Bluetooth on Audio Source, and the picked zone on Audio Zones.

| Dial | Turn | Push |
| --- | --- | --- |
| All Lights | Every light, 5% a click | Lights off, or back on |
| Linear | Just the linear lights, 5% a click | Back to the look's level |
| Volume | Whatever is playing, along the Wing fader's own scale, from -60 to +10 dB. The panel names it and reads its fader level as the Wing does | What's playing back to normal, -20 dB |
| Area, on Light Control | The picked area, 5% a click. With the lights off, turning up brings that area on by itself | That area back to the look's level |
| Bluetooth, on Audio Source | Bluetooth's level, playing or not, along the Wing fader's own scale like Volume | Bluetooth back to normal, -20 dB |
| Zone, on Audio Zones | The picked zone, 1 dB a click | That zone back to its normal level |
| Mics | The mic, Wing channel 1, along the Wing fader's own scale like Volume, from -80 to +10 dB. One more click down mutes it, and turning up from muted brings it back at -80 dB | Mute the mic, or unmute it at the level it had |

Every dial speeds up when it's turned quickly. A slow click moves one step, as above. Clicks less than 120 ms apart move 2 steps each, and less than 50 ms apart move 4. Turning the other way, or another dial, starts slow again, and levels still stop at their limits. Each turn works this out from Companion's `$(this:delta)`, the clicks the deck reported, and the time since the last click.

While the audio system is off, the Volume, Mics, Bluetooth and Zone dials do nothing, and their panels say Off and go grey.

To change the feel, set `turn_medium_ms` and `turn_fast_ms` on the Variables page. Raise them to speed up sooner, or set both to 0 for one step a click. [Stream Deck pages](14-stream-deck-pages.md#dial-speed) has the details.

The Wing module reports a level only once the Wing has been quiet for a tenth of a second, so while a dial turns, the Wing's report is behind the clicks already sent. So once a dial starts turning, its clicks work from Companion's own copy of the level, and its panel shows that copy. That lasts until the **Wing refresh** trigger next runs after the dial has been still for `turn_settle_ms`, 1000 ms to start. Every 2 seconds, the refresh asks the Wing for each level and mute the panels show, waits half a second for the answers, and then hands the panels back to the Wing. So a change made on the Wing shows on the deck within about 2 seconds of the dial going still, and at once after that. If the Wing's fader still jumps back during a turn, raise `turn_settle_ms`.

Tapping a Lights key plays it. Holding one for 3 seconds saves the lights as they are now into it, and the key turns green and says Saved.

The Volume dial controls whatever is playing, as the source of the first zone that's on: the auditorium feed on Bus 14, music on Bus 15, Bluetooth on Bus 16, or the lobby stage on Main 1. The panel's title names it. The dial follows the Wing fader's own scale, so turning it is like sliding that fader: each click moves the same distance along the fader's travel, which is 1 dB above -10 dB, 2 dB from -10 to -30 dB and 4 dB from -30 to -60 dB. It stops at +10 dB, the top of the fader, and at -60 dB. The panel shows the fader's level as the Wing does, such as -20 dB or +3 dB, and fills its bar to where the Wing's fader sits. The white tick marks normal, -20 dB. The Bluetooth dial works the same way. Room buttons put Bus 14 and 15 back to normal. They leave Bus 16 at the level the Bluetooth dial set, and Main 1 to whoever is mixing the band.

Companion keeps its own copy of every zone level, each source fader, the mic level and the mic mute, and moves the Wing in step. When the Wing reports a level, the panels show the Wing's, except while their dial is turning. When it doesn't, as on a desk with no Wing, the dials still move and the panels show Companion's copy, with an orange **NO WING** badge on the Volume and Mics panels.

The keys don't show Companion's status marks, such as the red ! for a device it can't reach or the green arrow while a key's actions run. The NO WING badge and the Connections page cover that instead.

## More, and the pages below it

More is the jumping-off point. Its dials match Home's, and **Home** is in the bottom-right corner of every page.

| Top row | Light Control | Audio Source | Audio Zones | Playlists |
| --- | --- | --- | --- | --- |
| **Bottom row** | **iPad Mode** | **Turn TVs Off**, or **Turn TVs On** | **TVs** | **Home** |

- **Light Control** has a key for each light area: Cafe, Chandeliers, Entry Hall, Sconces, Soffit, Fireplace and Outside. Tap one to pick it, and the third dial, Area, sets it. Each key is lit while its area is on, with its level along the bottom, and the picked one has a white ring. The looks hold every area's level, so Lights 1 to 3 reset them all and holding a Lights key saves them all. With the lights off, turning an area up brings it on by itself.
- **Playlists** has Morning, Everyday, Evening, Seasonal, Calm, Pop and Upbeat, and Home. A playlist key is lit while it plays. In a silent room it starts music inside, like Music on Home. For music outside too, switch the entries on in Audio Zones.
- **Audio Source** shows Auditorium, Music, Bluetooth and Lobby Stage, each lit while it plays. They toggle like the keys on Home. The third dial sets the Bluetooth level, playing or not, and keeps it.
- **Audio Zones** has a key for each zone: Lobby, Main Entry, North Entry, Bathrooms and Vestibule. Tap one to pick it. The switch beside Vestibule names the picked zone and turns it on or off: green and saying Turn Off while it plays, red and saying Turn On while it's off. A zone switched on plays what the other zones are playing, or the source played last if nothing is, and turns the audio system on if it's off. The third dial, Zone, sets the picked zone's volume.

- **Turn TVs Off** or **Turn TVs On** switches every TV at once. It's green while any TV is on, saying Turn TVs Off, with how many are on when it isn't all of them. It's red while they're all off, saying Turn TVs On, and a press turns each TV on showing its default.
- **TVs** opens a page with a key for each installed TV: Lobby Main and Lobby Side on the top row, then Kitchen, Meeting Room and Home. The other three keys are blank. Each is green while that TV is on, with what it shows above its name, and red while it's off. Tap one to open that TV's page.
- **Each TV's page** starts with a switch that names the TV: green and saying Turn Off while it's on, red and saying Turn On while it's off. The next six keys choose what it shows: Stream, Announcements, Custom, SDI, USB and Local HDMI. The one it shows is lit, and choosing one turns the TV on. Back returns to TVs, whose last key is Home. [TVs](15-tvs.md) has the defaults and how the TVs connect.

Blank keys show their piece of the page's picture and do nothing.

## Audio power

The bottom row of Home turns the audio system on and off, as well as choosing what plays. The first key shows the state by its color, and its label says what a press does. A Juice Goose iP-1520 powers the rack gear that turns off with the audio, the amplifiers among them, through the `power` connection. Kasa smart plugs power the powered speakers, through `speaker1` and `speaker2`. [Audio setup](06-audio-setup.md#audio-power) has the setup.

| Key | While the audio is off | While it starts | While it's on |
| --- | --- | --- | --- |
| Audio power key | Red, saying Turn Audio On. Press to turn the system on, with nothing playing | Grey, saying Audio Starting. A press does nothing | Green, saying Turn Audio Off. Press to turn every zone off, stop the music, then turn the amplifiers and the Wing off |
| Auditorium, Music, Bluetooth, Lobby Stage | Press to turn the system on and play that source | Lit at once, and play once the Wing is up | Lit while its source plays anywhere. Press a lit key to turn its source off, leaving the system on. Press another to swap to it |
| A playlist, the zone switch | Press to turn the system on and play | Kept, and played once the Wing is up | Plays, as before |
| Volume, Mics, Bluetooth and Zone dials | Do nothing. Their panels say Off and go grey | Do nothing. Their panels say Starting | Work as usual |
| The night schedule | Stays off | Turns it off | Turns the lights, every TV and the audio system off |

`audio_power` holds the state: 1 for on, 0 for off, and 2 then 3 while it starts. Only the Library blocks on row 3 of page 21 talk to the Juice Goose and the plugs, `21/3/0` Power On, `21/3/6` Power Ready and `21/3/1` Power Off, so a different power switch means editing those and the startup trigger.

The WING Rack is on pod 1 and powers down with the audio (Grant, 2026-12-13). Power On turns on pod 1 alone. The Audio starting trigger checks every second, and once the Wing has had 15 seconds (`WING_BOOT_S` in build.py), it runs Power Ready: pod 2, then pod 3, the amplifiers, then the speaker plugs, and then `21/3/7` Wing Resend sends the Wing every zone's source and level, so a source picked while it booted plays. Sound starts about 18 seconds after the press. Turning off goes the other way: speakers first, then the pods, the amplifiers first and the Wing last. [Audio setup](06-audio-setup.md#turning-the-audio-on-and-off) has the details.

## The whole-room buttons

Each one runs one Library block per zone and resets every matrix fader to its normal level. Because they set every zone, pressing any of them resets the room. Auditorium, Music, Bluetooth and Lobby Stage also toggle, as [Audio power](#audio-power) describes. These zone choices are starting points, and you change one by editing its block on row 2 of page 21. The mics reach every zone that's on, whatever its source.

| Button | Lobby | Main Entry | North Entry | Bathrooms | Vestibule |
| --- | --- | --- | --- | --- | --- |
| Auditorium | Auditorium | Off | Off | Auditorium | Auditorium |
| Music, Inside | Playlist | Off | Off | Playlist | Playlist |
| Music Everywhere, a Library block with no key, for schedules | Playlist | Playlist | Playlist | Playlist | Playlist |
| Lobby Stage | Lobby Stage | Off | Off | Lobby Stage | Lobby Stage |
| Bluetooth | Bluetooth | Off | Off | Bluetooth | Bluetooth |
| Turn Audio Off, before the amplifiers go off | Off | Off | Off | Off | Off |

The player follows the zones. It starts when the first zone goes to Playlist, and it stops when the last zone leaves. Pressing a playlist in a silent room also runs Music, Inside, so a volunteer always hears a result.

## iPad Mode

Hold **iPad Mode** on the More page for 1 second. The hold stops a stray press from blacking out the lobby.

**Entering iPad Mode** sets `light_mode` to `ipad`, fades Companion's lighting output to zero over 2 seconds, then turns off the `dmx` connection, so Companion stops sending sACN and the gateway follows the iPad.

**Leaving iPad Mode** sets `light_mode` to `deck`, turns the `dmx` connection back on, and fades the last look back in, unless the lights were off. Companion sends at sACN priority 150, above the iPad app's usual 100, so it takes the lights back at once with the iPad app still open. [How the iPad override works](05-lighting-setup.md#how-the-ipad-override-works) has the details.

Every lighting key and dial checks `light_mode` before it acts, and the check lives in the Library. In iPad Mode the lighting keys go grey with a lock, the light dials stop, and the touch strip says **iPad** on every station. A station that restarts during an event locks too, because nothing is stored on the deck.

Any station that can open More can leave iPad Mode. Lock a door out of More to keep your rule that the iPad overrides the doors. The iPad operator doesn't need to close the lighting app first.

## Close Up

**Close Up** is a Library block, `22/2/6`, that leaves iPad Mode, turning the `dmx` connection back on, then turns off the lights, every TV and the audio system, so the doors can't stay locked. Holding **Lights Off** on Home for 3 seconds runs it, through the `22/3/1` Close Up Now block, which also shows the check on the key. The `22/3/0` Close Hint block shows the hint after a tap. The night schedule runs Close Up too.

## The startup and Wing refresh triggers

Companion sends the lights, so a restart matters. Five seconds after Companion starts, the **Startup recovery** trigger turns the `dmx` connection on and fades the lights back to where they were. In iPad Mode it keeps the connection off instead, so the iPad keeps the lights. It also sends the audio power state to the Juice Goose and the speaker plugs again, so they agree: with the audio on, it starts it again from pod 1, so the Wing gets its boot time.

The **Audio starting** trigger runs every second. While the audio is starting, it waits until the Wing has had 15 seconds since pod 1 came on, then runs Power Ready, as [Audio power](#audio-power) describes. Leave it on.

The **Return to Home** trigger sends a station back to Home once nobody has touched a key or dial for 60 seconds (Grant, 2026-12-13). The **Key pressed** trigger notes the time of every key press and dial push in `last_press`, and each dial notes its turns in `turn_ms`. Every 10 seconds, Return to Home checks both, and sets any station that's on another page back to Home. The timer counts touches on every station together, which is fine with one door station; with more, a busy rack keeps an idle door on its page. Change the 60 seconds with `HOME_AFTER_S` in build.py.

The **Wing refresh** trigger runs every 2 seconds. Unless an audio dial is turning, it asks the Wing for the mic's level and mute, each source fader and each zone fader. That keeps the panels following the Wing even if the Wing's own report of a change goes missing. Leave it on.

## Turn on the schedule after launch

The file includes three time-of-day triggers, turned off. Set their times, then turn them on. The first two skip themselves during iPad Mode, so a schedule never interrupts an event.

| When | Action |
| --- | --- |
| Sunday, before first arrivals | Lights 3 and the auditorium feed |
| Weekday opening time | Lights 2 and music inside |
| Every night | Close Up, which also turns the audio system off and leaves iPad Mode |

## Set up backups

In Settings, open [Backups](https://github.com/bitfocus/companion/blob/main/docs/user-guide/3_config/settings.md) and add a weekly backup rule. After any planned change, also [export the configuration](https://github.com/bitfocus/companion/blob/main/docs/user-guide/3_config/import-export.md) as YAML and commit it to the repo. From then on, that export is the live record.

Saving a look writes it into its variables' startup values, so exports carry the current looks. To save, select Save 1, 2 or 3 on Library page 22 (`22/0/5` to `22/0/7`) and press **Test** in the button editor, as [Lighting setup](05-lighting-setup.md#set-the-three-looks) describes.
