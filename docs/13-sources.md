# Sources

Checked on 2026-11-04, updated on 2026-11-15 when Companion took over the lights, and on 2026-12-12 when the reference page became the source of truth.

- [Suncrest Production Racks & Network Reference](https://suncrest-production-racks-and-network-otlb.pages.grok.bot/), the source of truth for racks, networks, VLANs, addresses, power sequencing, TVs and lighting. The values used on 2026-12-12 came from Grant's summary of it

- [S-Play Mini manual](https://support.enttec.com/user-manuals/s-play-mini), which showed it can't dim live from outside
- [DIN Ethergate Mk2 manual](https://support.enttec.com/user-manuals/din-ethergate-mk2), for the lobby gateway: PoE, sACN input priority and merging
- [DIN Ethergate Mk2 product page](https://www.enttec.com/sku/71031), for its price
- [ODE Mk3 manual](https://support.enttec.com/user-manuals/ode-mk3), the gateway the plan had before 2026-12-13
- [ENTTEC output merging](https://support.enttec.com/dmx/edmx-art-net-sacn-networking/edmx-art-net-sacn-output-merging)
- [ENTTEC guide to sending over Wi-Fi](https://support.enttec.com/dmx/edmx-art-net-sacn-networking/edmx-art-net-sacn-sending-over-wifi)
- [Companion documentation](https://github.com/bitfocus/companion/tree/main/docs/user-guide)
- [Companion headless install](https://github.com/bitfocus/companion-pi)
- [Companion Wing module](https://github.com/bitfocus/companion-module-behringer-wing)
- [Wing Remote Protocols](https://docs.rs/crate/libwing/latest/source/Wing-Remote-Protocols.pdf)
- [WING Compact quick start](https://www.adorama.com/col/productManuals/BEHWINGCM.pdf), used for screen names
- [Wing snapshots and safes](https://drewbrashler.com/?p=43975)
- [Elgato Network Dock setup](https://www.elgato.com/explorer/products/stream-deck/how-to-set-up-stream-deck-network-dock/)
- [Elgato Network Dock overview](https://www.elgato.com/explorer/products/stream-deck/stream-deck-network-dock-overview/), used for supported models
- [Stream Deck Module 15 Keys](https://www.elgato.com/ww/en/p/stream-deck-module-15-keys)
- [Companion 5.1.3 source](https://github.com/bitfocus/companion/tree/v5.1.3), used for the import format, layered buttons, the image library, expressions and internal actions
- [Generic sACN module](https://github.com/bitfocus/companion-module-generic-sacn/tree/v3.0.3), 3.0.3, the one the lights use: its Set/Fade Values action, config and fade engine, and its listing in the [Companion module store](https://developer.bitfocus.io/api/v1/companion/modules/connection/generic-sacn) (module API 1.12.1). [Generic Art-Net module](https://github.com/bitfocus/companion-module-generic-artnet), used until 2026-12-12, and [generic HTTP module](https://github.com/bitfocus/companion-module-generic-http)
- [Elgato surface plugin for Companion](https://github.com/bitfocus/companion-surface-elgato-stream-deck), used for the touch strip and dial layout
- [DMX Core 100](https://dmxcore.com/dmx-core-100) and its [Integration API](https://docs.dmxcore.com/dmx-core-100/integrations/integration-api/), considered as the lighting engine
- [Stream Deck + control layout](https://github.com/Julusian/node-elgato-stream-deck/blob/main/packages/core/src/models/definitions.ts)
- [Stream Deck MK.2 specifications](https://help.elgato.com/hc/en-us/articles/18208816152333-Elgato-Stream-Deck-MK-2-Technical-Specifications)
- [VideoLAN VLC module for Companion](https://github.com/bitfocus/companion-module-videolan-vlc/tree/v2.7.1), 2.7.1, the one the music uses: its config, actions and upgrade scripts. [WiiM HTTP API](https://www.wiimhome.com/pdf/HTTP%20API%20for%20WiiM%20Products.pdf), used until 2026-12-13
- [rclone OneDrive and SharePoint backend](https://rclone.org/onedrive/), for syncing the music folders
- [Springtree wall station FAQ](https://www.springtree.net/?p=21197)
