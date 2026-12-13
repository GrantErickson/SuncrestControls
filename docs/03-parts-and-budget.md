# Parts list and budget

The control electronics come to about $1,540 for one door station and the rack deck. About $840 comes from retail listings and about $695 is an assumption. Check prices before ordering.

| Item | Qty | Each (USD) | Total (USD) | Job | Price basis |
| --- | --- | --- | --- | --- | --- |
| [Stream Deck +](https://www.bhphotovideo.com/c/product/1972608-REG/elgato_stream_deck_with.html/overview) | 2 | 180 | 360 | Every station: the entry door and the rack, 8 keys and 4 dials each. TODO (Grant): confirm the rack keeps its deck | Listed, older listings show $200 |
| [Elgato Network Dock](https://www.thomannmusic.com/elgato_stream_deck_network_dock.htm) | 1 | 83 | 83 | Puts the entry door's deck on PoE Cat6 | Listed |
| [ENTTEC DIN Ethergate Mk2 PoE, 71031](https://www.enttec.com/sku/71031) | 1 | 270 | 270 | The Lobby sACN DMX Gateway: turns Companion's sACN universe 20 into DMX, and hands over to the iPad by sACN priority. Grant named it on 2026-12-13. TODO: confirm whether it's already bought | Listed by ENTTEC |
| USB audio interface, class compliant, with balanced line outputs | 1 | 100 | 100 | Carries the music from the Companion Mini PC to the Wing's playlist inputs. TODO: choose the model | Assumed |
| [Denon DN-200BR](https://www.markertek.com/product/dn-200br/denon-dn-200br-stereo-bluetooth-audio-receiver) | 1 | 129 | 129 | Bluetooth receiver with XLR outputs | Listed, some retailers show it discontinued |
| Fanless mini PC with SSD | 1 | 250 | 250 | Runs Companion, which now also sends the lights, and VLC, which plays the music | Assumed |
| Managed PoE switch, 8 or more ports | 1 | 170 | 170 | The lobby network, VLAN 40 | Assumed |
| UPS | 1 | 150 | 150 | Keeps controls up through power blips | Assumed |
| [Kasa Smart Plug Mini EP10, 2-pack](https://www.amazon.com/Kasa-Smart-Required-Certified-EP10P2/dp/B091FXQQMQ) | 1 | 25 | 25 | Lets Companion switch the powered speakers | Assumed |

This excludes door faceplates, cables, labor, and an access point if the building doesn't already have one for the lobby network, VLAN 40. The Wing Rack, amps and speakers are already planned separately. The TVs aren't here either: the lobby controls have eight of the Page's ten, four installed first (the Kitchen's 55" BRAVIA 3 II is up) and four pre-wired for later. The two backstage TVs belong to the auditorium. Each has an SDI cable from the production ATEM, a Blackmagic SDI to HDMI converter behind it, which the church already owns, and an HDMI wall plate beside it for Local HDMI. The [TV sheet](../config/network/tvs.csv) lists them. [TVs](15-tvs.md) has what they need.

The [Juice Goose iP-1520](https://goknight.com/juice-goose-ip-1520-web-based-power-controller/) that sequences the rack's power is $659.99 at Knight, against an $870 list price. It belongs with the amps, so it isn't in the total. It's rated 20 A for everything plugged into it.

On 2026-11-21 the Juice Goose replaced the Furman CN-1800S sequencer, about $725, and the Shelly Pro 1 relay that switched it, $70. Companion now sends it commands directly.

Grant wants one door station for now, at the entry door, and more later if needed (2026-12-13). Each more door adds a Stream Deck + and a dock, about $263. The Page also names the switch, Lobby Pro 24 #1, a UniFi USW Pro 24 PoE, and the UPS, an APC BR1000MS. TODO: confirm whether they're bought with the building network and should leave this list.

Plan on one spare Stream Deck + and one spare dock once the design is proven. They are the parts most exposed to the public, and because every station uses the same deck, one spare covers them all.

The WiiM Pro Plus ($219) left the list on 2026-12-13. Music plays from the Companion Mini PC through VLC, which is free, and a USB audio interface.

The ENTTEC S-Play Mini ($380) left the list on 2026-11-15. It can't dim live, which the rack's light dials need, so Companion sends the lights instead.

On 2026-11-15 the doors changed from 15-key Stream Deck MK.2 decks, $150 each, to the Stream Deck +, so every station works the same. That adds about $90.
