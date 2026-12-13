# Starting a USB slideshow on a Sony

Can a deck key start a slideshow from a USB stick in a Sony BRAVIA? This page collects every way to control the TV and what each can do with the stick. It was researched on 2026-11-28 against the Kitchen TV, a BRAVIA 3 II (K-55XR30M2) on Google TV, then on a bench network at 192.168.0.60 (it now gets a VLAN 10 reservation), by querying the TV itself and reading Sony's and Google's documents. [TVs](15-tvs.md#usb) has how the deck's USB key works today and how to prepare a stick.

## The short answer

None of Sony's control interfaces can play a file from the stick. Sony's commands pick HDMI inputs and apps, and Sony documents that its "play this" command doesn't play USB media.

A key could still start the slideshow by opening the TV's photo app, **Media Player**, and then pressing the remote keys a person would. There are three ways to do that from Companion. Each needs something turned on at the TV first, and none has been tried yet. A slideshow app that starts playing a USB folder as soon as it opens would cut the key presses down to one step, if one can be found that does.

Anything built on key presses works only when the stick is in, the folder is where it was, and the TV's software hasn't moved its menus. When it fails, nothing tells the volunteer why. For a slideshow that must start every time, the dependable ways are still a player on HDMI 2 (the Local HDMI key) or slides through the ATEM (Announcements, Custom or SDI).

## What the Kitchen TV offers

Checked on the TV unless the last column says otherwise.

| Interface | Where | On this TV | Can it start the slideshow? |
| --- | --- | --- | --- |
| Simple IP control | TCP 20060 | On. `tv5` uses it | No USB input. It can press remote keys |
| Sony REST API | HTTP, port 80, `/sony/...` | Answers over plain HTTP. Without a key, only the read-only calls work | Its sources are only TV and HDMI. With a key, it can open Media Player |
| IRCC-IP | HTTP, `/sony/ircc` | Needs the pre-shared key | Remote keys only |
| Google TV remote service | TCP 6466, pairing on 6467 | Open | Remote keys, and opening apps by link, once paired |
| ADB | TCP 5555 | Closed, as it is until Developer options are on | Opens apps and files directly, and presses keys |
| Google Cast | TCP 8008, 8009, 8443 | Open | Plays pictures from a web address, not from the stick |
| DLNA renderer | SSDP, TCP 52323 | Didn't answer | Not available |
| Pro mode: USB drive auto run, BRAVIA Signage | Pro settings | Sony's professional displays only, from Sony's documents | Not on this TV |
| HDMI-CEC | From a device on HDMI | Not checked | Power and inputs only |
| An infrared blaster | Infrared | Not checked | The same keys as Simple IP, with no advantage |

The TV's app list (from the REST API) includes **Media Player**, its photo and video app, as `com.mediatek.wwtv.mediaplayer`. It has no Album app.

## Simple IP control

This is what `tv5` already speaks, so it needs nothing new. Its input command takes HDMI (1), Composite (3), Component (4) and Screen mirroring (5), with no USB or media player.

It also has an IRCC command that presses remote keys: `*SCIRCC` and the key's number in sixteen digits, ending with a line feed. A reply of `*SAIRCC0000000000000000` means it took the key, and sixteen F's mean it refused. From Sony's table:

| Key | Number | Key | Number |
| --- | --- | --- | --- |
| Display | 5 | Left | 12 |
| Home | 6 | Confirm | 13 |
| Options | 7 | Green | 15 |
| Return | 8 | Input | 101 |
| Up | 9 | HDMI 1 | 121 |
| Down | 10 | HDMI 2 | 124 |
| Right | 11 | TV Power | 98 |

Sony documents Simple IP for its professional displays, and doesn't say whether consumer TVs take every key. One test on the Kitchen TV, Display, was inconclusive: the TV switched off at the same moment, most likely from the deck, which was in use, and the reply wasn't read. Test it again with nobody else using the TV.

The TV also announces changes made with its own remote, such as `*SNPOWR0000000000000001` when it comes on. Companion shows the latest in `$(tv5:tcp_response)`, so a trigger could keep the deck's idea of the TV in step with the remote. That isn't built.

## Sony REST API and IRCC-IP

The Kitchen TV answers Sony's REST API over plain HTTP, so Companion's Sony Bravia module, or the generic HTTP module, could reach it. Newer firmware may require HTTPS, which the module can't speak (see [TVs](15-tvs.md#how-companion-talks-to-the-tvs)).

- **Sources.** The TV lists only `tv` and `extInput` (HDMI). It rejects `storage`, so there is nothing to browse or play on the stick.
- **Playing content.** Sony's reference says `setPlayContent` doesn't play media files in USB storage, such as JPEG, MP3 or MP4.
- **Opening an app.** `setActiveApp` opens an app by the address `getApplicationList` gives. For Media Player that's `com.mediatek.wwtv.mediaplayer-com.mediatek.wwtv.mediaplayer.mmp.MediaMainActivity`. Sony's other forms, `localapp://webappruntime?...`, run HTML5 apps on its professional displays, and this TV doesn't list that runtime.
- **Keys.** IRCC-IP presses the same remote keys as Simple IP, as base64 codes the TV lists in `getRemoteControllerInfo`. Home is `AAAAAQAAAAEAAABgAw==`.
- **The key.** Opening apps and IRCC-IP need a pre-shared key in an `X-Auth-PSK` header. On the TV: **Settings**, **Network & Internet**, then **Home network** or **Local network setup**, **IP control**, **Authentication**, **Normal and Pre-Shared Key**, then set the key. Keep the key out of the repo.

So the REST API can open Media Player, which leaves fewer key presses than starting from Home.

## Google TV remote service

This is the service the Google TV app on a phone uses. It's open on the Kitchen TV, needs no developer settings, and pairs once with a PIN shown on the TV.

Companion's [Android TV module](https://github.com/bitfocus/companion-module-android-tv) (`android-tv` 2.1.4, from Bitfocus) speaks it: pairing, power, volume, remote keys, and opening app links. An app link can be a web address an app handles, or, on many TVs, an app's package name. Reports differ by brand: on some TVs a package name opens the app, and on others its Play Store page. Media Player is built into the TV rather than from the Play Store, so whether it opens this way needs trying. Without that, the module still offers keys like Simple IP's.

## ADB

Android's debugging connection gives the most control: it can open an app directly, open a picture with the TV's viewer, press any key, and run shell commands. It needs **Developer options** on the TV (**Settings**, **System**, **About**, press OK seven times on **Android TV OS build**). Then turn on **USB debugging** and network debugging, and approve the Companion host on screen once.

A community module, [androidtv-adb](https://github.com/shiham-dev/companion-module-androidtv-adb) 0.3.1, speaks ADB from Companion without extra software, and its author tested it on Companion 5.1.3. It isn't in Companion's module store. You import its package by hand, and one developer maintains it. Its **Run shell command** action could open Media Player with `am start`, or try opening the stick's first picture directly. How Media Player answers either is untested.

The costs: developer mode stays on in a church TV, a module from outside the store, and each TV to approve. Anyone who can reach the TV still needs an approved key, so ADB isn't open to the whole network.

## A slideshow app

Media Player needs key presses to reach the folder and start the slideshow. An app from the Play Store that starts a slideshow of a chosen USB folder as soon as it opens would make it one step, opened by any of the three ways above. [Photo Gallery and Screensaver](https://www.apkmirror.com/apk/furnaghan/photo-gallery-and-screensaver-android-tv/) reads USB sticks and runs as the TV's screensaver. Whether it starts playing when opened isn't documented. Installing from the Play Store needs a Google account on the TV, which the plan's **Basic TV** setup leaves out.

## Not useful here

- **Google Cast** shows pictures from a web address. Companion could serve slides itself and cast them, but there's no Companion module for Cast, and it doesn't use the stick.
- **DLNA.** The TV didn't answer as a renderer. Media Player can browse a media server on the network, but that still means key presses, as with the stick.
- **Pro mode.** USB drive auto run and BRAVIA Signage start content from a stick by themselves, but only on Sony's professional displays, such as the BZ series.
- **HDMI-CEC** comes from a device on HDMI and has no command for the TV's own USB player.
- **An infrared blaster** sends the same keys as Simple IP control, and only adds sense when network control is off.

## What to try, in order

Do these with the stick in, the TV on, and nobody else using it.

1. **Find the shortest key path by hand.** With the TV's remote, go from **Input** or **Home** to the slideshow, and note every press. Count how many presses it takes, and whether the path stays the same after turning the TV off and on.
2. **Check that Simple IP takes keys.** Send Display (`*SCIRCC0000000000000005`) and read the reply. If it's `*SAIRCC0000000000000000`, the path from step 1 can become a Library block on `tv5` with no other setup. Wait about a second between keys.
3. **If the path is long, open Media Player first.** Set the pre-shared key and open Media Player with `setActiveApp`, then send only the keys inside it.
4. **If keys aren't taken,** pair the Google TV remote module, or turn on ADB and try the community module.
5. **For one step,** try a slideshow app that starts its folder when opened.

Whichever works, the key stays the USB key and keeps its limits: a missing stick or a firmware update stops it silently.

## Sources

- Sony: [Simple IP control](https://pro-bravia.sony.net/remote-display-control/simple-ip-control/), [IRCC-IP](https://pro-bravia.sony.net/remote-display-control/ircc-ip/), [REST API reference](https://pro-bravia.sony.net/remote-display-control/rest-api/reference), [setPlayContent](https://pro-bravia.sony.net/develop/integrate/rest-api/spec/service/avcontent/v1_0/setPlayContent/), [setActiveApp](https://pro-bravia.sony.net/develop/integrate/rest-api/spec/service/appcontrol/v1_0/setActiveApp/), [USB drive auto run in Pro settings](https://pro-bravia.sony.net/guides/references/prosettings/android_latest/2_settings/2-24_usb_drive_auto_run/)
- Google TV remote service: [androidtvremote2](https://github.com/tronikos/androidtvremote2), [Home Assistant's Android TV Remote integration](https://www.home-assistant.io/integrations/androidtv_remote) and its [app links guide](https://community.home-assistant.io/t/android-tv-remote-app-links-deep-linking-guide/567921)
- Companion modules: [android-tv](https://github.com/bitfocus/companion-module-android-tv), [androidtv-adb](https://github.com/shiham-dev/companion-module-androidtv-adb), [sony-bravia](https://github.com/bitfocus/companion-module-sony-bravia)
- ADB on Android TV: [Google's Cast on Android TV debugging page](https://developers.google.com/cast/docs/android_tv_receiver/debugging)
- Slideshow app: [Photo Gallery and Screensaver](https://www.apkmirror.com/apk/furnaghan/photo-gallery-and-screensaver-android-tv/)
- The Kitchen TV itself, queried read-only from the dev PC on 2026-11-28: open ports, `getSchemeList`, `getSourceList`, `getApplicationList`, `getSupportedApiInfo` and `getRemoteControllerInfo`
