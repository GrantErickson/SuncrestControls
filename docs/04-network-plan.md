# Network plan

**Source of truth: the [Suncrest Production Racks & Network Reference](https://suncrest-production-racks-and-network-otlb.pages.grok.bot/), "the Page".** It holds the racks, networks, VLANs, addresses, power sequencing, TVs and lighting for the whole building. Where this plan and the Page disagree, the Page wins. This page lists only what the lobby controls use. An address marked TODO isn't on the Page yet, so don't use it until the Page has it.

OSC, sACN and Sony's Simple IP control have no login, so anyone who can reach these devices can control the room. Keep them off the guest network, and let only the rules below cross between VLANs.

## The networks

| VLAN | Name | Subnet | What of ours is on it |
| --- | --- | --- | --- |
| 40 | Lobby | 192.168.40.0/24 | Companion, the stations, the WING Rack, the Juice Goose, the sACN gateway, the Lobby iPads and the rest of the lobby gear. Wi-Fi SSID Suncrest_Lobby. IGMP snooping and IGMP querier on. Static addresses .10 to .99, DHCP .100 to .250 |
| 30 | Auditorium | 192.168.30.0/24 | The production ATEM, in the Backstage Rack |
| 10 | Suncrest | 192.168.10.0/24 | The TVs, as DHCP reservations, so staff can cast to them |
| 50 | Door_Access | 192.168.50.0/24 | Nothing of ours. It holds the UniFi Door Hubs (.10 and .11), the G6 Pro Entry (.12), the G3 Starter Kit Pro (.13) and the Intercom Viewer |

192.168.50 was this plan's old "AV VLAN". It's the door access network now, and VLAN 40 replaces it. Nothing in the lobby controls may use a 192.168.50 address, and build.py checks that its file doesn't.

## Addresses

The switch is Lobby Pro 24 #1, a UniFi USW Pro 24 PoE in the Lobby Rack.

| Device | Address | Where it plugs in | Power |
| --- | --- | --- | --- |
| Companion host, the Companion Mini PC | 192.168.40.10, static | Lobby Pro 24 #1, port 1 | The always-on UPS in the Lobby Rack, an APC BR1000MS |
| Behringer WING Rack | 192.168.40.31, static. OSC on UDP 2223 | Lobby Pro 24 #1, port 2 | Juice Goose pod 1, on the Page. See [Audio power](06-audio-setup.md#audio-power) for the decision this needs |
| Rack power, Juice Goose iP-1520 | 192.168.40.65, static. Console on UDP 30333 | Lobby Pro 24 #1, port 3 | Its own 20 A circuit |
| Lobby sACN DMX Gateway | 192.168.40.20, static. sACN universe 20 | Lobby Pro 24 #1, port 4 | TODO: not in the Page values used here. It carries the lights, so it belongs on the UPS |
| Entry Door station, at the outside door, a Stream Deck + on an Elgato Network Dock | 192.168.40.12, static, set on the dock | Lobby Pro 24 #1, port 10, a Lobby StreamDeck drop | 802.3af PoE from the switch. TODO for the Page: it lists ports 10 and 11 as plain RJ45, and should say PoE |
| Spare Lobby StreamDeck drop, kept for a later station | 192.168.40.13, kept free | Lobby Pro 24 #1, port 11 | 802.3af PoE from the switch, once a station uses it |
| Speaker plug 1, Kasa EP10 | TODO: not on the Page. A DHCP reservation on VLAN 40 | Suncrest_Lobby Wi-Fi, 2.4 GHz | At the speaker |
| Speaker plug 2, Kasa EP10 | TODO: not on the Page. A DHCP reservation on VLAN 40 | Suncrest_Lobby Wi-Fi, 2.4 GHz | At the speaker |
| Denon DN-200BR Bluetooth receiver | None: Companion doesn't talk to it | Lobby Rack, into the WING Rack's inputs | Juice Goose pod 1, with the Wing |
| AV Wi-Fi access point | TODO: not on the Page. The Page has the Suncrest_Lobby SSID, but not the access point that serves the speaker plugs | TODO | PoE |
| Lighting iPad | TODO: the Page puts the Lobby iPads on Suncrest_Lobby, DHCP .100 to .250. The old plan gave it a static address | Suncrest_Lobby Wi-Fi | Battery |
| Wing app iPad | TODO: the same | Suncrest_Lobby Wi-Fi | Battery |
| TVs | TODO: each a DHCP reservation on VLAN 10, 192.168.10.x, not assigned yet. The [TV sheet](../config/network/tvs.csv) has each one | Each TV's own wired drop. [TVs](15-tvs.md) lists the switch ports | At each TV |
| Production ATEM, a 4 M/E Constellation HD, always on | 192.168.30.20, VLAN 30 | Backstage Rack | Backstage Rack |

The Page says the Lobby iPads control the WING Rack and the lobby lights. They and the Wing app reach the Wing on VLAN 40 directly, so they need no rule.

Companion's connections whose address is a TODO are in the file but turned off, so Companion doesn't reach for a made-up address. Once the Page has the address, put it in build.py and rebuild, or set it on the connection in Companion and turn the connection on.

## Rules between VLANs

The UDM routes between the VLANs. Companion needs exactly two rules, and nothing else should cross from VLAN 40 to these devices:

| From | To | Port | Why |
| --- | --- | --- | --- |
| Companion host, 192.168.40.10 | Production ATEM, 192.168.30.20 | UDP 9910 | Picks the source on each TV's ATEM output |
| Companion host, 192.168.40.10 | Each TV's VLAN 10 reservation, 192.168.10.x, TODO | TCP 20060 | Sony's Simple IP control: each TV's power and input |

Video reaches the TVs over SDI, not the network. The WING Rack, the Juice Goose and the sACN gateway are on VLAN 40 with Companion, so they need no rule.

## Steps

1. Set up VLAN 40 as the Page has it: Suncrest_Lobby on it, IGMP snooping and the IGMP querier on, static .10 to .99 and DHCP .100 to .250. Plug each device into the Lobby Pro 24 #1 port in the table.
2. Set the static addresses on the devices themselves: Companion, the WING Rack, the Juice Goose, the sACN gateway and the entry door's Network Dock. Reserve addresses in DHCP for devices that can't set one, such as the Kasa plugs.
3. Give ports 10 and 11 802.3af PoE, which the [Network Docks need](https://www.elgato.com/explorer/products/stream-deck/how-to-set-up-stream-deck-network-dock/). Each dock sits at its deck, with no adapter in the closet.
4. On Suncrest_Lobby, keep a 2.4 GHz band for the Kasa plugs, make sure it reaches the powered speakers, and let wired devices reach its clients, so Companion can reach the plugs.
5. Add the two rules above on the UDM, and no others for these devices.
6. Allow internet for the Kasa plugs while they're set up in the Kasa app. The Companion host now plays the music, synced from SharePoint (Grant, 2026-12-13), so it needs outbound HTTPS to Microsoft 365 all the time. Allow it that, and anything more only during planned updates. TODO: confirm with Grant and add it to the Page.
7. Keep the Companion host on the always-on UPS, as the Page has it. Companion sends the lights, so Lobby Pro 24 #1, the sACN gateway and the Chauvet DMX distro carry them too. Every switch is on a UPS, the gateway takes PoE from Lobby Pro 24 #1, and the distro is on the UPS (Grant, 2026-12-13).
8. Companion sends sACN unicast to the gateway at 192.168.40.20, so it doesn't depend on multicast. The lighting app, Luminair, may send multicast instead, and IGMP snooping keeps that off the other ports.

[ENTTEC recommends wired connections where possible](https://support.enttec.com/dmx/edmx-art-net-sacn-networking/edmx-art-net-sacn-sending-over-wifi). For important events, consider a USB-C Ethernet adapter on the lighting iPad instead of Wi-Fi.
