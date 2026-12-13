# Audio setup

Speaker zones live in Wing Rack matrices, so no extra audio processor is needed. Each source has its own bus, and each zone picks one source by turning sends on and off. Companion only changes sends, mutes and faders, so the operator's mix stays untouched.

The mic is the exception to one source per zone. It's on channel 1, and its own bus, Bus 13, feeds it to every zone all the time, so someone can talk over the music or the auditorium feed. The rack's Mics dial moves channel 1's fader from -80 to +10 dB, along the fader's own scale, and pushing the dial mutes channel 1. Turning it down past -80 dB mutes channel 1 too, and turning it up from muted brings the mic back at -80 dB, so it fades in as the dial turns.

The [Wing Rack](https://thomannmusic.com/behringer_wing_rack.htm) has 8 matrices and 8 analog outputs. These zones use 7 outputs, which leaves 1 spare.

| Source | Comes in on | Wing channel | Feeds matrices from |
| --- | --- | --- | --- |
| Auditorium feed | Two line inputs | Aux 1 | Bus 14 |
| Playlist | Two line inputs | Aux 2 | Bus 15 |
| Bluetooth | Two line inputs | Aux 3 | Bus 16 |
| Lobby stage | Band | Normal channels | Main 1 |
| Mic | Its receiver | Channel 1 | Bus 13, always on |

| Zone | Matrix | Format | Wing output | Amp channel |
| --- | --- | --- | --- | --- |
| Lobby, the main pair | MX1 | Stereo | Local 1 and 2 | Own pair |
| Main Entry, the courtyard pair | MX2 | Stereo | Local 3 and 4 | Own pair |
| North Entry, 70V under the soffit | MX3 | Mono | Local 5 | Own channel |
| Bathrooms | MX4 | Mono | Local 6 | Own channel |
| Vestibule | MX5 | Mono | Local 7 | Own channel |

Adjust the input numbers and buses to fit the band plan. Screen names below come from the [Wing manual](https://www.adorama.com/col/productManuals/BEHWINGCM.pdf) and may differ slightly on newer firmware.

## Bring in the auditorium feed

1. On the auditorium Wing, create a dedicated lobby feed on its own bus or matrix, so room mix changes don't move it.
2. Patch it to a pair of analog outputs and use the balanced run to the lobby.
3. Connect it to two Wing Rack inputs with phantom power off.
4. Set the trim from a real service, not a test tone.
5. If you hear hum, add a line isolation transformer at the Wing Rack end.

## Set up the playlist player

1. Connect the WiiM to Lobby Pro 24 #1 and set it up in the WiiM Home app.
2. Sign in to the streaming account.
3. Run its RCA outputs to two Wing Rack inputs. Use a stereo DI if the unbalanced connection hums.
4. Save each playlist to a WiiM preset. Presets 1 to 7 match the playlist keys: Morning, Everyday, Evening, Seasonal, Calm, Pop and Upbeat. Name them for how people use them, such as Morning or Christmas.
5. Give it its address on VLAN 40, TODO: the WiiM isn't on the [Page](04-network-plan.md) yet, so it has no address. Put the address in build.py's `WIIM_IP` and rebuild, or set it on the `wiim` connection and turn the connection on.
6. Test a preset from a browser, with the WiiM's address in place of `<wiim>`: `https://<wiim>/httpapi.asp?command=MCUKeyShortClick:1`

The [WiiM HTTP API](https://www.wiimhome.com/pdf/HTTP%20API%20for%20WiiM%20Products.pdf) documents this command. The device uses a self-signed certificate, so expect a browser warning.

Downloaded music needs no extra hardware. Play it from a phone or iPad over Bluetooth.

## Set up Bluetooth

1. Mount the receiver at the front of the rack, clear of metal doors. Its range is [listed at about 100 ft](https://www.markertek.com/product/dn-200br/denon-dn-200br-stereo-bluetooth-audio-receiver).
2. Run its XLR outputs to two Wing Rack inputs.
3. Pair devices at the rack.

No zone listens to Bluetooth by default, so a stray pairing plays nowhere.

## Configure the Wing Rack

1. Update to current firmware and record the version in the repo.
2. In SETUP, open NETWORK and set the IP to 192.168.40.31, fixed, on VLAN 40, as the [Page](04-network-plan.md) has it. It plugs into Lobby Pro 24 #1, port 2. Companion's `wing` connection looks for it there, on UDP 2223.
3. On the ROUTING screen, assign the three input pairs to Aux 1, 2 and 3 as stereo. Name them AUD FEED, PLAYLIST and BLUETOOTH.
4. Take Aux 1 to 3 out of Main 1. The operator's mix should not contain them.
5. Send Aux 1 to Bus 14, Aux 2 to Bus 15 and Aux 3 to Bus 16, each at 0 dB.
6. Name those buses SRC AUD, SRC MUSIC and SRC BT. Set their faders to -20 dB and take them out of Main 1. -20 dB is normal. The Volume dial can take a source fader from -60 dB up to +10 dB, the top of the fader. The Volume dial moves the fader of whichever is playing, and room buttons put the auditorium and music buses back to -20 dB. Bluetooth keeps the level its own dial on Audio Source set.
7. Send channel 1, the mic, to Bus 13, post-fader, and take it out of Main 1. Name Bus 13 MICS. Set channel 1's fader to -10 dB, where the Mics dial starts. Step 14 sets Bus 13's fader, and Companion never moves it. While the Lobby Stage plays, the band reaches the zones through Main 1 and the mic through Bus 13, so it never arrives twice.
8. Name Matrix 1 to 5 after the zones above. Set Matrix 3, 4 and 5 to mono.
9. On every zone matrix, set the sends from Bus 14, Bus 15, Bus 16 and Main 1 to 0 dB, then turn them off. That is 20 sends.
10. On every zone matrix, set the send from Bus 13 to 0 dB and leave it on. Companion never touches these 5 sends. A zone that is off is muted, so its mics go quiet too.
11. On the ROUTING screen, assign Local outputs 1 to 7 as listed above.
12. Add zone EQ, delay and a limiter on each matrix. The two entries will need different tuning from the lobby.
13. Play the Wing's oscillator as pink noise through each zone. With the matrix fader at 0 dB, set the amp gain to the loudest level you would ever accept.
14. With the mic in the room and channel 1's fader at +10 dB, the top of the Mics dial, set Bus 13's fader just below feedback in the loudest zone, and leave it there. The Mics dial stops channel 1 at +10 dB, so a volunteer can't push the mic into feedback.
15. Save this as a snapshot called Lobby Base, and keep a copy in the repo.

## Audio power

A [Juice Goose iP-1520](https://goknight.com/juice-goose-ip-1520-web-based-power-controller/) powers the rack gear that turns off with the audio, the amplifiers among them. [TP-Link Kasa EP10](https://www.tp-link.com/us/support/download/ep10/) smart plugs power the powered speakers. Companion talks to the Juice Goose over UDP and to each plug through the Kasa module. These steps follow the [iP Series manual](https://goknight.com/content/documentation/iP_Series_Manual_Rev_6_2023%20(3).pdf).

The iP-1520 has three switched pods, each a duplex receptacle, and one unswitched outlet, 20 A in all. It plugs into a 20 A circuit with a NEMA 5-20 receptacle. Turning on, it sequences pod 1, then 2, then 3. Turning off, it goes 3, 2, 1.

The [Page](04-network-plan.md) sets what goes on each pod:

| Outlet | Plug in, from the Page | Order |
| --- | --- | --- |
| Pod 1 | The Behringer WING Rack, the four existing Shure SLX wireless receivers (two handhelds, two bodypacks), and a reserved future wireless antenna distro | On first and off last. The Wing takes about 20 to 30 seconds to boot and settle |
| Pod 2 | A delay buffer, or spare | Gives 15 to 30 seconds between pod 1 and the amplifiers |
| Pod 3 | The Rockville ROCK MATRIX 4, the 70V amplifier, and the existing 500 W outside speaker amplifier | On last and off first, so the speakers don't pop |
| Unswitched | Not on the Page. The old plan put the WiiM and the Bluetooth receiver here, so they never turn off. TODO: confirm with the Page where they go | Always on |

The Page also shows a CyberPower CPS1215RMS always-on PDU in the Lobby Rack, for the Chauvet DMX distro and the rack light. Companion doesn't control it.

### Waiting on Grant: the Wing is on pod 1

The deck's power blocks were built for an older plan: the Wing Rack, the WiiM and the Bluetooth receiver on the unswitched outlet, so Companion never lost them, the amplifiers on pods 2 and 3, pod 1 optional, and the pods a second apart. The Page puts the Wing on pod 1 and wants 15 to 30 seconds before the amplifiers. Until Grant chooses, the deck behaves as before: Turn Audio On sends `SEQUP1`, Turn Audio Off sends `SEQDOWN1`, and the startup trigger repeats whichever matches the state.

Wired as the Page has it, that means:

- **Turn Audio Off cuts the Wing.** It sequences the pods down 3, 2, 1, so the WING Rack and the wireless receivers lose power. Companion can't talk to the Wing again until it has booted, about 20 to 30 seconds after Turn Audio On. Until then the zone, source, Volume, Mics and Wing refresh commands go nowhere, so the source that turned the audio on may not play, and the panels show NO WING.
- **Turn Audio On is too quick.** The pods come on a second apart, so the amplifiers start about 2 seconds after the Wing, not 15 to 30 seconds later.
- **A restart does it too.** When Companion restarts with the audio off, the startup trigger sends `SEQDOWN1`, which also cuts the Wing.
- **The wireless mics go off with the audio.** Nobody can use a mic until the audio is on and the receivers have started.

There are two ways to settle it:

| Option | What changes | Good | Cost |
| --- | --- | --- | --- |
| A. Leave pod 1 out of Companion's sequence | Pod 1 stays on, so the WING Rack and the wireless receivers never lose power. Turn Audio On and Off switch only pods 2 and 3, with the manual's pod commands (`POD2ON`, `POD3ON`, then `POD3OFF`, `POD2OFF`) in place of `SEQUP` and `SEQDOWN`, and the startup trigger does the same | Companion never loses the Wing. Sound starts a few seconds after a source key, as now, and the mics are always ready. Only the two power blocks and the startup trigger change | The Wing and the receivers draw power around the clock. Pod 2's 15 to 30 second gap only matters when the Juice Goose itself powers up |
| B. Keep pod 1 in the sequence | Turn Audio On sequences 1, 2, 3 with the Page's gap, and Companion waits at least 30 seconds after pod 1 before any Wing command and before pod 3 comes on. Turn Audio Off stays 3, 2, 1 | Everything in the rack is off overnight | A source key takes 30 seconds or more to play, so every scene, playlist and zone key has to wait for the Wing, and the deck needs to show that the audio is starting. Whether the iP-1520 takes a 30 second sequence delay needs checking in its manual. Much more to build and test |

A is the smaller change and keeps the deck responsive, so it's the recommendation. B saves standby power. Either way, check on the bench that the Wing's outputs don't thump while it boots.

Set up the Juice Goose:

1. Connect it to Lobby Pro 24 #1, port 3, and browse to `http://juicegoose`. If that name doesn't answer, the iP Series manual has its factory address. Sign in as `admin` with the password `juicegoose`, then change both passwords.
2. Under iP Series Management, Network, turn off DHCP and set 192.168.40.65, mask 255.255.255.0, and VLAN 40's gateway. TODO: the gateway's address isn't in the Page values used here, so take it from the Page.
3. On the Configuration tab, enable UDP on its default port, 30333. Leave TCP off.
4. Turn on the Power Loss Feature, so pods that were on sequence back on after an outage.
5. Leave the Power Cycle feature off. It reboots pod 1 when a ping fails, which suits a router, not audio gear.
6. Test from the Control page: set the sequence to 1 second and press Sequence Up. The pod lights come on in turn.

Set up each speaker plug:

1. Plug it in at the powered speaker and add it in the Kasa app on Suncrest_Lobby, the VLAN 40 Wi-Fi, which must offer 2.4 GHz. Name it after the speaker.
2. In the Kasa app's settings, turn on **Third Party Compatibility**. On firmware 1.1.1 and later, [Companion can't find the plug without it](https://github.com/bitfocus/companion-module-tplink-kasasmartplug/issues/58).
3. Reserve its address in DHCP on VLAN 40. TODO: the plugs aren't on the [Page](04-network-plan.md) yet, so neither has an address, and their connections, `speaker1` and `speaker2`, come in turned off. Put the addresses in build.py's `SPEAKER_PLUGS`, or set them on the connections and turn them on. The plugs can't set a static address themselves.
4. Make sure Companion can reach the plugs on the Wi-Fi. If the access point isolates wireless clients, allow the plugs through.

Companion sends `DEACTIVATE` before each sequence, because the manual says the front rocker switch otherwise overrides remote commands. As built, until the pod 1 decision above, Turn Audio On sequences the pods up a second apart, then turns the speaker plugs on 2.5 seconds later. Turn Audio Off turns every zone off first, then the speaker plugs, then a second later sequences the pods down. Nothing switches with signal on it.

The manual fallbacks are on the front of the Juice Goose. Its recessed slide switch turns every outlet on if its controller fails. The rocker sequences the pods up or down, but only after `ACTIVATE` is sent from its web console, since Companion turns it off. Each Kasa plug has a button that turns it on or off by hand.

If the fire alarm contractor requires audio to stop on alarm, the Juice Goose has no alarm input, so it needs another way, such as a relay the alarm opens in the amplifiers' power.

## Protect the zones from scene recalls

A snapshot recall can overwrite zone settings, so protect them on purpose.

1. Open [Global Safes](https://drewbrashler.com/?p=43975) and protect Channel 1, Matrix 1 to 5, Bus 13 to 16 and Aux 1 to 3.
2. Recall a band snapshot and confirm the zones didn't change.
3. Tell operators a full restore ignores safes.

It is not yet confirmed that Global Safes cover matrices. If they don't, set each band snapshot's scope to leave these parts out.

When nobody is mixing, try the Wing's surface lock. On the Wing Compact you hold HOME for about 1.5 seconds with buttons of your choice, which become the unlock code. Confirm the steps on the Rack. [Audio and remote control keep working](https://www.adorama.com/col/productManuals/BEHWINGCM.pdf), so Stream Decks are unaffected.
