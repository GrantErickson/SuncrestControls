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

## Set up the music player

Music plays from the Companion Mini PC, which replaces the WiiM Pro Plus (Grant, 2026-12-13). VLC plays one folder a playlist, synced down to the PC from SharePoint, and Companion drives VLC through VLC's web interface on the PC itself. The PC runs Debian or Ubuntu Server, as [Companion setup](07-companion-setup.md) has it.

1. Make a SharePoint folder for each playlist, named exactly as its key: Morning, Everyday, Evening, Seasonal, Calm, Pop and Upbeat. Put the songs in as audio files, such as MP3, AAC or FLAC. TODO: which SharePoint site and library.
2. On the Mini PC, install VLC (`apt install vlc`; its desktop parts go unused) and [rclone](https://rclone.org/onedrive/). Set up an rclone remote for that SharePoint library, then sync it down to `/srv/lobby-music` every 15 minutes with a systemd timer: `rclone sync <remote>:<folder> /srv/lobby-music`. The sync only reads from SharePoint, so nothing on the PC changes the library. The PC needs outbound internet for it: see [Network plan](04-network-plan.md).
3. Plug a class-compliant USB audio interface with balanced line outputs into the Mini PC, so Linux needs no driver, and run its two outputs to the Wing Rack's playlist inputs. TODO: the interface's model. It stays powered from the PC while the Wing is off.
4. Run VLC as a systemd service that starts at boot, as a user in the `audio` group (VLC won't run as root): `cvlc --intf dummy --extraintf http --http-host 127.0.0.1 --http-port 8080 --http-password <password> --random --loop --no-video --aout alsa --alsa-audio-device <the interface, from aplay -L>`. Choose the password yourself and keep it out of the repo. `--random` and `--loop` give shuffle and repeat, and `127.0.0.1` keeps VLC's web interface on the PC itself.
5. In Companion, open the `music` connection and type the same password. Do it after every import too, because the file carries no password.
6. Test on the Mini PC: `curl -u :<password> "http://127.0.0.1:8080/requests/status.json?command=in_play&input=file:///srv/lobby-music/Morning"` should play Morning. Then press a playlist key.

Companion's Music Play block, `21/0/6`, empties VLC's playlist and plays `$(custom:music_root)/$(custom:music_name)`, the chosen playlist's folder, at VLC's full volume, so the Wing sets the level. If the folders move, change `music_root` on the Variables page. Keep folder names free of spaces and of `&`, `#` and `+`, because the [VLC module](https://github.com/bitfocus/companion-module-videolan-vlc) sends the path as it is.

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
| Pod 1 | The Behringer WING Rack, the Denon DN-200BR Bluetooth receiver, the four existing Shure SLX wireless receivers (two handhelds, two bodypacks), and a reserved future wireless antenna distro | On first and off last. The Wing takes about 15 seconds to boot, as Grant puts it and the Page now carries |
| Pod 2 | A delay buffer, or spare | Comes on with the amplifiers, once the Wing has booted |
| Pod 3 | The Rockville ROCK MATRIX 4, the 70V amplifier, and the existing 500 W outside speaker amplifier | On last and off first, so the speakers don't pop |
| Unswitched | Nothing on the Page. The old plan put the WiiM here, and the WiiM is gone: music plays from the Companion Mini PC, on the UPS (Grant, 2026-12-13) | Always on |

The Bluetooth receiver, the Denon DN-200BR, plugs into a WING Rack input in the Lobby Rack and is powered from pod 1, so it comes on and goes off with the Wing (Grant and the planning doc, 2026-12-13). Its outlet on pod 1 is for the Page to name.

The Page also shows a CyberPower CPS1215RMS always-on PDU in the Lobby Rack, for the Chauvet DMX distro and the rack light. The distro is on the UPS, so the DMX path stays up with the gateway (planning doc, 2026-12-13). Companion doesn't control it.

### Turning the audio on and off

Grant decided on 2026-12-13 that the WING Rack powers down with the audio, so it isn't worn when nobody uses it, and that Companion waits about 15 seconds before sending it anything. So turning on takes two steps:

1. **Turn Audio On**, or any key that plays something, turns on pod 1 alone: the Wing and the wireless receivers. The power key goes grey and says **Audio Starting**, and the audio panels on the touch strip say Starting. A source, playlist or zone picked now is kept, though the Wing can't hear it yet.
2. **About 15 seconds later**, Companion turns on pod 2, then pod 3, the amplifiers, a second after that, then the speaker plugs. The key turns green. Another 1.5 seconds on, Companion sends the Wing every zone's source and level as the deck has them, so whatever was picked plays. Sound starts about 18 seconds after the press.

**Turn Audio Off** turns every zone off, then the speaker plugs, then a second later sequences the pods down, 3 to 1: the amplifiers first and the Wing last. It also stops a start that's under way. When Companion restarts with the audio on, it starts it again from pod 1, so the Wing gets its full boot time; with the audio off, it sequences the pods down.

The amplifiers are never on while the Wing boots or shuts down, so nothing pops. The wireless mics go off with the audio, so nobody can use a mic until the audio is on and the receivers have started.

Time the Wing's boot on the bench: press Turn Audio On and note when the Wing first answers Companion. If it needs longer than 15 seconds, change `WING_BOOT_S` in build.py and rebuild. Check too that its outputs don't thump while it boots, though the amplifiers are off then.

Set up the Juice Goose:

1. Connect it to Lobby Pro 24 #1, port 3, and browse to `http://juicegoose`. If that name doesn't answer, the iP Series manual has its factory address. Sign in as `admin` with the password `juicegoose`, then change both passwords.
2. Under iP Series Management, Network, turn off DHCP and set 192.168.40.65, mask 255.255.255.0, and VLAN 40's gateway. TODO: the gateway's address isn't in the Page values used here, so take it from the Page.
3. On the Configuration tab, enable UDP on its default port, 30333. Leave TCP off.
4. Turn on the Power Loss Feature, so pods that were on sequence back on after an outage.
5. Leave the Power Cycle feature off. It reboots pod 1 when a ping fails, which suits a router, not audio gear.
6. Test from the Control page: set the sequence delay to 8 seconds and press Sequence Up. The pod lights come on in turn, pod 3 about 16 seconds after pod 1. The unit uses this delay for the Power Loss Feature and the front rocker, so after an outage the amplifiers still come on after the Wing has booted. Companion's own commands don't use it. TODO: check that the iP-1520 allows 8 seconds; if its longest delay is shorter, use the longest and tell Grant.

Set up each speaker plug:

1. Plug it in at the powered speaker and add it in the Kasa app on Suncrest_Lobby, the VLAN 40 Wi-Fi, which must offer 2.4 GHz. Name it after the speaker.
2. In the Kasa app's settings, turn on **Third Party Compatibility**. On firmware 1.1.1 and later, [Companion can't find the plug without it](https://github.com/bitfocus/companion-module-tplink-kasasmartplug/issues/58).
3. Reserve its address in DHCP on VLAN 40, as Grant decided on 2026-12-13. TODO: the reservations aren't on the [Page](04-network-plan.md) yet, so neither plug has an address, and their connections, `speaker1` and `speaker2`, come in turned off. Put the addresses in build.py's `SPEAKER_PLUGS`, or set them on the connections and turn them on. The plugs can't set a static address themselves.
4. Make sure Companion can reach the plugs on the Wi-Fi. If the access point isolates wireless clients, allow the plugs through.

Companion sends `DEACTIVATE` before its pod commands, because the manual says the front rocker switch otherwise overrides remote commands. Turn Audio On sends `POD1ON`, then after the Wing's boot `POD2ON` and `POD3ON`. Turn Audio Off sends `SEQDOWN1`. Nothing switches with signal on it.

The manual fallbacks are on the front of the Juice Goose. Its recessed slide switch turns every outlet on if its controller fails. The rocker sequences the pods up or down, but only after `ACTIVATE` is sent from its web console, since Companion turns it off. Each Kasa plug has a button that turns it on or off by hand.

If the fire alarm contractor requires audio to stop on alarm, the Juice Goose has no alarm input, so it needs another way, such as a relay the alarm opens in the amplifiers' power.

## Protect the zones from scene recalls

A snapshot recall can overwrite zone settings, so protect them on purpose.

1. Open [Global Safes](https://drewbrashler.com/?p=43975) and protect Channel 1, Matrix 1 to 5, Bus 13 to 16 and Aux 1 to 3.
2. Recall a band snapshot and confirm the zones didn't change.
3. Tell operators a full restore ignores safes.

It is not yet confirmed that Global Safes cover matrices. If they don't, set each band snapshot's scope to leave these parts out.

When nobody is mixing, try the Wing's surface lock. On the Wing Compact you hold HOME for about 1.5 seconds with buttons of your choice, which become the unlock code. Confirm the steps on the Rack. [Audio and remote control keep working](https://www.adorama.com/col/productManuals/BEHWINGCM.pdf), so Stream Decks are unaffected.
