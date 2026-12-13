#!/usr/bin/env python3
"""Builds the lobby Stream Deck configuration from one definition.

Run:  python config/stream-deck/build.py

Produces, from the tables in this file:
  config/stream-deck/lobby.companionconfig   importable Companion 5.1 file
  config/stream-deck/icons/*.svg, *.png      key and touch-strip artwork
  docs/14-stream-deck-pages.md               page-by-page reference
  docs/images/stream-deck-pages.png          the pages, drawn from the real buttons

It needs only Python and an installed Chrome or Edge, which draws the artwork.
Nothing here runs at the church. Once the file is imported, Companion is the
live copy, and this script is only for rebuilding before that point.

Every button is a Companion 5 layered button: artwork, a live label, and for the
touch strip, bars drawn from variables. Every expression
in the file is parsed and run by the small evaluator below before anything is written.
"""
import base64
import hashlib
import html
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import uuid
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
ICONS = HERE / "icons"
DOC = ROOT / "docs" / "14-stream-deck-pages.md"
IMAGES = ROOT / "docs" / "images"

# ---------------------------------------------------------------- the system
# Source of truth: the Suncrest Production Racks & Network Reference, "the Page"
# (https://suncrest-production-racks-and-network-otlb.pages.grok.bot/). Where this file and the Page disagree, the Page
# wins. The lobby controls live on VLAN 40 'Lobby', 192.168.40.0/24: static .10 to .99, DHCP .100 to .250, Wi-Fi SSID
# Suncrest_Lobby. 192.168.50.0/24 is VLAN 50 'Door_Access' now, so nothing here may use it.
# An address with an x in it is a TODO: the Page doesn't place that device yet, so its connection is in the file but
# turned off (see placeholder()). Put the real address here once the Page has it, and the connection turns on.
WING_IP = "192.168.40.31"   # Behringer WING Rack, Lobby Pro 24 #1 port 2 (the Page)
GATEWAY_IP = "192.168.40.20"  # Lobby sACN DMX Gateway, Lobby Pro 24 #1 port 4 (the Page): an ENTTEC DIN Ethergate Mk2
                              # PoE, part 71031 (Grant, 2026-12-13). Port 1, universe 20, feeds the Chauvet DMX distro
# Music: VLC on the Companion Mini PC plays a folder a playlist, synced from SharePoint. It replaces the WiiM Pro Plus
# (Grant, 2026-12-13). VLC's web interface listens on the PC itself only, so Companion reaches it at 127.0.0.1. Its
# password isn't in this file: type it into the music connection after an import
MUSIC_HOST, MUSIC_PORT = "127.0.0.1", 8080
MUSIC_ROOT = "file:///srv/lobby-music"  # where rclone syncs the SharePoint folders on the Mini PC, which runs Debian
                                        # or Ubuntu Server (docs/07). It starts the music_root variable, which can
                                        # change without a rebuild. TODO: the SharePoint library and folder
POWER_IP = "192.168.40.65"  # Juice Goose iP-1520, Lobby Pro 24 #1 port 3 (the Page): sequences the rack's switched pods
POWER_PORT = 30333          # the iP-1520's UDP console port. UDP is off until it's enabled on the unit's web page
SEQ_SECONDS = 1             # seconds between the iP-1520's pods as it sequences them off, 3 to 1
WING_BOOT_S = 15            # Grant, 2026-12-13: the WING Rack powers down with the audio, and takes about 15 s after
                            # pod 1 comes on before it takes commands. The Page carries 15 s too (planning doc), so
                            # time it on the bench and change this if it needs longer
AMPS_AFTER_MS = 1000        # pod 3, the amplifiers, comes on this long after pod 2, both after the Wing has booted
SPEAKER_PLUGS = [  # Companion connection, address: TP-Link Kasa EP10 plugs that power the powered speakers
    ("speaker1", "192.168.40.x"),  # TODO: a DHCP reservation on VLAN 40 (Grant, 2026-12-13). Not on the Page yet
    ("speaker2", "192.168.40.x"),  # TODO: a DHCP reservation on VLAN 40 (Grant, 2026-12-13). Not on the Page yet
]
SPEAKERS_AFTER_MS = 500     # the speaker plugs come on this long after the amplifiers
WING_SEND_AFTER_MS = 1500   # once the amplifiers are up, Companion sends the Wing the zones this long after
# The lights: Companion sends sACN (E1.31) universe 20 unicast to the gateway (the Page), through Companion's sACN
# module, generic-sacn 3.0. It replaced Art-Net universe 0 to an ODE Mk3 on the old AV VLAN
SACN_UNIVERSE = 20
SACN_PRIORITY = 150  # above the 100 most apps send at. The DIN Ethergate Mk2 takes the highest-priority stream on a
                     # universe (1 to 200), so while Companion sends, it overrides the iPad, and when iPad Mode stops
                     # Companion's stream, the iPad's takes over. Leaving iPad Mode takes the lights straight back,
                     # with the iPad app still open. The iPad app must send sACN universe 20 at a priority under this
SACN_NAME = "Suncrest Lobby Companion"  # the source name the gateway shows
SACN_UUID = str(uuid.uuid5(uuid.NAMESPACE_DNS, "dmx.lobby.suncrest"))  # fixed, so the gateway sees the same source
                                                                       # across restarts and rebuilds
# The production ATEM, a 4 M/E Constellation HD, always on, in the Backstage Rack on VLAN 30 'Auditorium' (the Page).
# Companion is on VLAN 40, so the UDM needs a rule from the Companion host, 192.168.40.10, to it on UDP 9910
ATEM_IP = "192.168.30.20"
ATEM_MODEL = 20    # the 4 M/E Constellation HD in the ATEM module's list (atem-connection's Model 0x14): 24 outputs
# The TVs are on VLAN 10 'Suncrest', 192.168.10.0/24, as DHCP reservations, each on its own wired drop, so staff can
# cast to them (the Page). Companion is on VLAN 40, so the UDM needs a rule from the Companion host to the TV
# reservations on TCP 20060. None is assigned yet, so every TV has the placeholder and its connection is off
TV_IP = "192.168.10.x"  # TODO: each TV's VLAN 10 reservation, once it's on the Page
TV_IPS = {}  # TV number: its reservation. The Kitchen TV's bench address, 192.168.0.60, is gone: it gets a VLAN 10 one
TV_PORT = 20060    # Sony's Simple IP control: plain TCP, no key. Sony's REST API can require HTTPS on TVs launched
                   # since August 2025, which the Sony Bravia module can't speak. Simple IP works either way
TV_ATEM_HDMI = 1   # the TV input the ATEM feeds, through the converter
TV_LOCAL_HDMI = 2  # the TV input the HDMI wall plate beside it feeds
TV_WAKE_MS = 3000  # a TV that was off may ignore an input change while it wakes, so its input is sent again this
                   # long after it's told to come on
# Every TV is a Sony on Simple IP control (the user, 2026-12-02). The Samsung home TV tried as TV 1 was dropped

ZONES = [  # number, name, matrix, normal fader in dB, icon. Audio Zones shows them in this order
    (1, "Lobby", 1, -6, "lobby"),
    (2, "Main Entry", 2, -10, "entry"),    # the courtyard speakers
    (3, "North Entry", 3, -10, "north"),   # the 70V speakers under the soffit
    (4, "Bathrooms", 4, -12, "restroom"),
    (5, "Vestibule", 5, -12, "door"),
]
SOURCES = [  # name, Wing send source, label in Library blocks, icon
    ("Auditorium", "/bus/14", "Auditorium", "church"),
    ("Playlist", "/bus/15", "Playlist", "note"),
    ("Bluetooth", "/bus/16", "Bluetooth", "bluetooth"),
    ("Lobby Stage", "/main/1", "Lobby Stage", "stage"),
]
MIC_CH = 1  # the mic's Wing channel. The Mics dial moves its fader, and pushing the dial mutes it. The Wing sends it to
            # every zone matrix through Bus 13, whose fader is fixed at the feedback ceiling. Companion never moves Bus 13
LOOKS = [  # number, linear %, every light area's %. Starting points: holding a Lights key saves over them
    (1, 35, 35),
    (2, 65, 65),
    (3, 100, 100),
]
# PLACEHOLDER channel map, on sACN universe 20. It keeps the old layout, 1 to 8 linear on the ETC UFMP8 and then the
# areas, until config/network/dmx-patch.csv assigns each dimmer output. The Page's candidate loads don't list Soffit
# or Fireplace: TODO (Grant), keep those two areas?
LIGHT_AREAS = [  # number, name, icon, DMX channels. The channels are placeholders until the fixtures are chosen
    (1, "Cafe", "cup", "9-12"),
    (2, "Chandeliers", "chandelier", "13-16"),
    (3, "Entry Hall", "hall", "17-20"),
    (4, "Sconces", "sconce", "21-24"),
    (5, "Soffit", "soffit", "25-28"),
    (6, "Fireplace", "flame", "29-30"),
    (7, "Outside", "lamppost", "31-32"),
]


def slug(name):
    return name.lower().replace(" ", "_")


LIGHT_GROUPS = [  # DMX channels, level that drives them, DMX value at 100%, what they are
    ("1-8", "lt_linear", 255, "Linear house lights, placeholder: all eight ETC UFMP8 0-10V zones, until the patch "
                              "sheet says which are linear"),
    *[(channels, f"lt_{slug(name)}", 255, f"{name}, placeholder channels until its outputs are assigned on the patch sheet")
      for _, name, _, channels in LIGHT_AREAS],
]
STATIC_CHANNELS = []  # (DMX channels, value), for channels that never change, like a fixture's mode
PLAYLISTS = [  # number, name, which is also its folder's name under music_root, icon
    (1, "Morning", "sunrise"), (2, "Everyday", "calendar"), (3, "Evening", "sunset"), (4, "Seasonal", "star"),
    (5, "Calm", "waves"), (6, "Pop", "headphones"), (7, "Upbeat", "bolt"),
]
SCENES = [  # name, label on key, icon, source per zone
    ("Auditorium", "Auditorium", "church", ["Auditorium", "Off", "Off", "Auditorium", "Auditorium"]),
    ("Music Inside", "Inside", "home", ["Playlist", "Off", "Off", "Playlist", "Playlist"]),
    ("Music Everywhere", "Everywhere", "broadcast", ["Playlist"] * 5),
    ("Lobby Stage", "Lobby Stage", "stage", ["Lobby Stage", "Off", "Off", "Lobby Stage", "Lobby Stage"]),
    ("Bluetooth", "Bluetooth", "bluetooth", ["Bluetooth", "Off", "Off", "Bluetooth", "Bluetooth"]),
    ("All Audio Off", "Audio Off", "mute", ["Off"] * 5),
]
TV_CONTENT = [  # what a TV can show: name and label, icon, and what it is
    ("Stream", "stream", "the live stream"),
    ("Announcements", "megaphone", "the announcement slides"),
    ("Custom", "sparkle", "the custom global signal"),
    ("SDI", "bnc", "another ATEM source"),
    ("USB", "usb", "the USB stick in the TV"),
    ("Local HDMI", "hdmi", "the HDMI input at the TV"),
]
# The TVs (the Page): ten, each with a VLAN 10 reservation, a wired drop and an SDI run to the ATEM in the Backstage
# Rack. Six go in first. The other four are pre-wired but not installed: they stay defined here and hidden, with no
# key, page, Library block, variable or connection, until installed is True. A TV keeps its old number where the
# Page has its match, so its variable, connection, page and Library rows stay where they were.
# Simple IP control works only on a Sony BRAVIA, and every TV here is one (the user, 2026-12-02; Grant, 2026-12-13)
TV_ROSTER = [  # number, name, icon, what it shows when it comes on, installed, its key on TVs
    (1, "Lobby Main", "tv_lobby", "Announcements", True, "7/0/0"),         # 100", the old Main Lobby
    (2, "Lobby Side", "tv_lobby_right", "Announcements", True, "7/0/1"),   # 75", the old Right Lobby
    (3, "Cafe 1", "tv_cafe", "Announcements", False, None),               # future, the old Cafe
    (4, "Cafe 2", "tv_cafe", "Announcements", False, None),               # future. No Entry Hall TV
    (5, "Kitchen", "tv_kitchen", "Announcements", True, "7/1/0"),         # 55" BRAVIA 3 II K-55XR30M2, tested
    (6, "Meeting Room", "tv_meeting", "Announcements", True, "7/1/1"),    # 65"
    (9, "Mission Wall", "tv_mission", "Announcements", False, None),      # future
    (10, "Fireplace Mantle", "tv_mantle", "Announcements", False, None),  # future
]
# Grant, 2026-12-13: the matches with the old TVs are right, and there is no Entry Hall TV. Every TV here is a Sony, and
# every one comes on showing Announcements. A timer may later switch them to the stream when the service starts. The
# two backstage TVs, Stage Right (was tv7) and Stage Left (tv8), are turned on and managed from the auditorium, so
# they're not here, and the lobby doesn't touch their ATEM outputs, 24 and 17. The numbers of the rest stay as they were
TVS = [(n, name, icon, default) for n, name, icon, default, installed, _ in TV_ROSTER if installed]  # on the TVs page
TV_KEY = {n: key for n, *_, installed, key in TV_ROSTER if installed}
# The ATEM output feeding each TV, one each (Grant, 2026-12-13). Outputs 24 and 17 feed the backstage TVs, which the
# auditorium manages, and the auditorium's own feeds, such as the attic projector, use others
TV_AUX = {1: 18, 2: 19, 3: 20, 4: 21, 5: 22, 6: 23, 9: 16, 10: 15}
ATEM_SOURCES = {  # what the ATEM sends a TV for each kind of content: the variable that holds its source number, the
                  # number to start with and what that is (the user, 2026-11-22)
    "Stream": ("atem_stream", "10010", "M/E 1 Program"),
    "Announcements": ("atem_announcements", "20", "Input 20"),
    "Custom": ("atem_custom", "19", "Input 19"),
    "SDI": ("atem_sdi", "0", "Black, a placeholder until its input is chosen"),
}
LIGHT_STEP = 5         # percent per dial step
TURN_MEDIUM_MS, TURN_FAST_MS = 120, 50  # starting values: clicks closer together than these count as a quicker turn
TURN_MEDIUM, TURN_FAST = 2, 4           # steps per click when the dial turns at medium or fast speed
TURN_MAX = 8                            # the most steps one report from the dial can make
TURN_SETTLE_MS = 1000  # starting value: a dial clicked again within this many ms works from Companion's copy of its level
WING_POLL_S = 2        # how often Companion asks the Wing for the levels and mutes the panels show
WING_POLL_WAIT_MS = 500  # how long after asking it waits for the Wing's answers to reach the module's variables
AUDIO_DIALS = ("vol", "bt", "zone", "mic")
FADE_MS, QUICK_MS = 2000, 150
DMX_START_MS = 1500  # how long the dmx connection gets to start once it's turned on, before Companion sends a look
IPAD_HOLD_MS = 1000
HOME_AFTER_S = 60  # Grant, 2026-12-13: a station goes back to Home by itself. A starting value: once no key or dial
                   # has been touched on any station for this long, a station on another page goes back to Home
HOME_CHECK_S = 10  # how often the Return to Home trigger checks, so a station goes home 60 to 70 s after the last touch
SAVED_MS = 2000
# Grant, 2026-12-13, shutdown option A: a tap on Lights Off turns the lights off and shows how to close up, and holding
# it turns everything off. A hold has to show itself, so for HINT_MS after a tap the key reads Hold: All Off and Home's
# touch strip spells it out across its four panels
CLOSE_HOLD_MS = 3000
HINT_MS = 10000
CLOSE_HINT_STRIP = [("HOLD", "Lights Off"), ("FOR", f"{CLOSE_HOLD_MS // 1000} seconds"), ("TURNS OFF", "Lights, audio"),
                    ("AND", "the TVs")]  # each Home panel's title and value while the hint shows, read left to right
VOL_MIN, VOL_MAX = -60, 0          # every zone fader stays inside this range
SRC_MIN, SRC_MAX = -60, 10         # the Volume and Bluetooth dials keep a source fader inside this range. +10 dB is the
                                   # top of the Wing's fader, and -60 dB its lowest mark above -oo
SRC_NORMAL = -20                   # a source fader's normal level, marked on its panel's bar
FADER_STEP = 2.5                   # percent of the fader's travel a source dial moves for each step, like sliding the
                                   # Wing's fader: 1 dB near the top, 2 dB from -10 to -30 dB, 4 dB from -30 to -60 dB


# The Wing's fader law, as the Wing module uses it for fades (transitions.ts, dbToFloat and floatToDb): where a level
# sits along the fader's travel, 0 at the bottom and 1 at the top. +10 to -10 dB fill the top half, -10 to -30 dB the
# next quarter, -30 to -60 dB the next 3/16, and -60 to -90 dB the last 1/16, below which it reads -oo
def dbs(x):
    """A level in words, with its sign: +10, 0, -20."""
    return f"+{x:g}" if x > 0 else f"{x:g}"


def fader_pos(db):
    return ((db + 90) / 480 if db < -60 else (db + 70) / 160 if db < -30 else (db + 50) / 80 if db < -10
            else (db + 30) / 40)


def fader_pos_x(level):
    """fader_pos as a Companion expression. `level` should be a short name, since it appears seven times."""
    return (f"({level} < -60 ? ({level} + 90) / 480 : ({level} < -30 ? ({level} + 70) / 160 : "
            f"({level} < -10 ? ({level} + 50) / 80 : ({level} + 30) / 40)))")


def fader_db_x(f):
    """The level at a point along the fader's travel, as a Companion expression."""
    return (f"({f} >= 0.5 ? {f} * 40 - 30 : ({f} >= 0.25 ? {f} * 80 - 50 : "
            f"({f} >= 0.0625 ? {f} * 160 - 70 : {f} * 480 - 90)))")
VOLUME_SOURCES = [  # zone source, its Wing fader, the variable that keeps it, panel title, color
    ("Auditorium", "/bus/14", "aud_level", "AUDITORIUM", "audio"),
    ("Playlist", "/bus/15", "music_level", "MUSIC", "music"),
    ("Bluetooth", "/bus/16", "bt_level", "BLUETOOTH", "audio"),
    ("Lobby Stage", "/main/1", "lobby_level", "LOBBY STAGE", "audio"),
]
MIC_MIN, MIC_MAX = -80, 10  # the Mics dial's range (the user, 2026-11-23). +10 dB is the top of the Wing's fader.
                            # Turning down past MIC_MIN mutes the mic, and turning up while it's muted brings it back
                            # at MIC_MIN. The dial moves along the fader's travel, so the quiet end goes by quickly
MIC_START = -10                    # channel 1's level in the Lobby Base snapshot

ACCENTS = {  # one color per kind of key. Every tile, bar and ring color is worked out from these
    "light": "#ffb52e", "linear": "#f2d49b", "audio": "#4aa8ff", "music": "#a888ff", "mic": "#3fd6c2",
    "off": "#ff6b57", "nav": "#9aa6b5", "ipad": "#c27bff", "save": "#3fd68a", "power": "#38c172",
    "tv": "#ff4fd8",
}


def mix(a, b, t):
    """Blend two #rrggbb colors, t=0 gives a and t=1 gives b."""
    ca, cb = [[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (a, b)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(ca, cb))


PALETTE = {  # rest top, rest bottom, glyph at rest, active top, active bottom, accent for bars and rings
    cat: (mix(c, "#000000", 0.62), mix(c, "#000000", 0.82), mix(c, "#ffffff", 0.22),
          c, mix(c, "#000000", 0.40), c)
    for cat, c in ACCENTS.items()
}
TRACK = "#262b32"
DIM = "#59616b"
BADGE = "#ff9d3c"
TEXT_REST, TEXT_ACTIVE, TEXT_DIM = 0xF2F5F8, 0xFFFFFF, 0x6B7480
LABEL_OUTLINE = "rgba(0,0,0,0.45)"


def accent(cat):
    return PALETTE[cat][5]


# ---------------------------------------------------------------- entities
_counter = [0]


def nid(prefix="e"):
    _counter[0] += 1
    return f"{prefix}{_counter[0]:05d}"


def val(v):
    return {"isExpression": False, "value": v}


def expr(s):
    return {"isExpression": True, "value": s}


def is_wrapped(v):
    return isinstance(v, dict) and "isExpression" in v


def wrap(o):
    return {k: (v if is_wrapped(v) else val(v)) for k, v in o.items()}


SACN_UPGRADE = 0  # generic-sacn 3.0 has one upgrade script (Set Values to Set/Fade Values), and these are already current


def action(conn, definition, children=None, upgrade=None, **options):
    e = {"type": "action", "id": nid(), "definitionId": definition, "connectionId": conn,
         "options": wrap(options)}
    if upgrade is not None:
        e["upgradeIndex"] = upgrade
    if children:
        e["children"] = children
    return e


def press(loc):
    return action("internal", "button_pressrelease", location=loc, force=True, duration=0)


def wait(ms):
    return action("internal", "wait", time=expr(str(ms)))


def setvar(name, value):
    return action("internal", "custom_variable_set_value", name=name, create=False,
                  value=value if is_wrapped(value) else str(value))


def keep(name):
    """Writes a variable's current value to its startup value, so exports and backups carry it."""
    return action("internal", "custom_variable_sync_to_default", name=name)


def setexpr(name, expression):
    return setvar(name, expr(expression))


def dmx_output(on):
    """Turns the dmx connection on or off, which starts or stops Companion's sACN stream to the gateway."""
    return action("internal", "instance_control", instance_id="dmx", enable="true" if on else "false")


def take_back_lights():
    """Leaves iPad Mode: Companion's sACN stream starts again, overriding the iPad's, and the look fades in."""
    return [setvar("light_mode", "deck"), dmx_output(True), wait(DMX_START_MS), press(APPLY_FADE)]


def group_page_var(gid):
    """The internal variable that holds a surface group's page, as Companion names it."""
    return f"surface_group_{gid.split(':', 1)[1]}_page"


def setpage(n):
    return action("internal", "set_page", surfaceId="self", page=n)


def check(expression):
    return {"type": "feedback", "id": nid(), "definitionId": "check_expression",
            "connectionId": "internal", "options": {"expression": expr(expression)}}


def when(expression, then, otherwise=None):
    return action("internal", "logic_if", children={
        "condition": [check(expression)], "actions": then, "else_actions": otherwise or []})


VLC_UPGRADE = 3  # videolan-vlc 2.7.1 has four upgrade scripts, and these actions are already current


def music(definition, **options):
    """An action for VLC on the Companion Mini PC, through the VideoLAN VLC module."""
    return action("music", definition, upgrade=VLC_UPGRADE, **options)


# The Wing module's stable releases, 2.2 and 2.3, are built on Companion's 1.x module API, so Companion doesn't work
# out expressions in their options: an expression reaches the module as its text, which it can't read as a number, and
# the action does nothing. A computed value reaches them as a variable, through an option's Use Variables box, the
# <id>_use_variables and <id>_variables pair. They have one upgrade script. The 2.4 alpha adds a second that turns those
# pairs into expressions, so the index stays at 0 for that script to run when 2.4 is installed
WING_UPGRADE = 0


def wing_send(src, mx, on):
    return action("wing", "set-send-mute", upgrade=WING_UPGRADE, src=src, dest=f"/mtx/{mx}", mainDest=f"/mtx/{mx}",
                  mute="0" if on else "1")


def wing_mute(sel, muted):
    return action("wing", "set-mute", upgrade=WING_UPGRADE, sel=sel,
                  mute={True: "1", False: "0", None: "-1"}[muted])


FADE = dict(fadeDuration=0, fadeAlgorithm="linear", fadeType="ease-in-out")


def wing_level(sel, db):
    return action("wing", "set-fader", upgrade=WING_UPGRADE, sel=sel, level=db, **FADE)


def wing_query(path):
    """Asks the Wing for a value. A path with no argument is a question, and the Wing's answer updates the module's
    variable, as when it fetches them at startup."""
    return action("wing", "send-command", upgrade=WING_UPGRADE, cmd=path)


def wing_level_from(sel, var):
    """Sets a fader to the level in a custom variable, which Companion fills in before the module sees it. Unlike the
    module's Adjust Fader Level, it doesn't need the module to know the fader's level already: the stable releases
    never fetch the buses' levels by themselves."""
    return action("wing", "set-fader", upgrade=WING_UPGRADE, sel=sel, level=0, level_use_variables=True,
                  level_variables=f"$(custom:{var})", **FADE)


def dmx_send(ms):
    """Fades every channel from 1 to the values in dmx_cmd over `ms`, through the sACN module's Set/Fade Values
    (multiple). Its options are text boxes that take variables, since the module is on the 1.x module API."""
    return action("dmx", "fadeValues", upgrade=SACN_UPGRADE, duration=str(ms), start="1", values="$(custom:dmx_cmd)")


def goose(command):
    """One console command to the Juice Goose over UDP. Its manual ends each command with a carriage return."""
    return action("power", "send", id_send=command, id_end="\r")


# The Juice Goose's pods, as the Page has them:
#   Pod 1: the WING Rack, the four Shure SLX receivers and a reserved future antenna distro. On first, off last
#   Pod 2: a delay buffer or spare, between pod 1 and the amplifiers
#   Pod 3: the Rockville ROCK MATRIX 4 (70V) and the existing 500 W outside speaker amp. On last, off first
# Grant, 2026-12-13: the Wing powers down with the audio, so it isn't worn when nobody uses it, and Companion waits
# about 15 s (WING_BOOT_S) before sending it anything. So Turn Audio On is in two steps. Power On turns on pod 1 alone
# and sets audio_power to 2, starting. The Audio starting trigger checks every second, and once the Wing has had
# WING_BOOT_S, it runs Power Ready: pods 2 and 3, the amplifiers last, then the speaker plugs, then Wing Resend sends
# the Wing every zone as the deck has it, so a source picked while the Wing booted plays. Turn Audio Off sequences the
# pods down, 3 to 1, the amplifiers first and the Wing last
AUDIO_OFF, AUDIO_ON, AUDIO_BOOTING, AUDIO_AMPS = "0", "1", "2", "3"  # audio_power's values. 2 and 3 are starting:
                                                                     # the Wing booting, then the amplifiers coming on


def rack_power_down():
    """The Juice Goose sequences its switched pods off, 3 to 1. DEACTIVATE comes first, because its manual says the
    front rocker switch otherwise overrides remote commands."""
    return [goose("DEACTIVATE"), goose(f"SEQDOWN{SEQ_SECONDS}")]


def speakers(on):
    """Every powered speaker's Kasa plug, on or off."""
    return [action(conn, "on" if on else "off") for conn, _ in SPEAKER_PLUGS]


def wing_power_on():
    """Pod 1 alone: the WING Rack and the wireless receivers start to boot."""
    return [goose("DEACTIVATE"), goose("POD1ON")]


def power_down():
    """The powered speakers first, then the rack outlets, amplifiers first among them and the Wing last."""
    return speakers(False) + [wait(1000)] + rack_power_down()


ATEM_UPGRADE = 10  # bmd-atem 4.5.0 has eleven. Its expression upgrade renumbers aux outputs, so it must not run on these
TV_CONNS = {f"tv{n}": n for n, *_ in TVS}
TV_POWER = {"power_on": "*SCPOWR0000000000000001", "power_off": "*SCPOWR0000000000000000"}


def sony(n, command):
    """One Simple IP control message to TV n: 23 characters and a line feed, 24 bytes in all."""
    return action(f"tv{n}", "send", id_send=command, id_end="\n")


def tv_ip(n):
    return TV_IPS.get(n, TV_IP)


def placeholder(ip):
    """True for an address the Page doesn't give yet, such as 192.168.40.x. Its connection goes in the file turned off,
    so Companion doesn't try to reach a made-up address."""
    return "x" in ip


def addr(ip):
    """An address for the reference doc, marked when it's a placeholder."""
    return f"{ip} (TODO, off)" if placeholder(ip) else ip


def tv_power(n, on):
    """Turns TV n on or off."""
    return sony(n, TV_POWER["power_on" if on else "power_off"])


def tv_input(n, port):
    """HDMI is input type 1, then the port, each in eight digits."""
    return sony(n, f"*SCINPT00000001{port:08d}")


def tv_said(options):
    """What a TV action tells a TV, in words: power_on, power_off or hdmi<port>. Anything else, or a Simple IP message
    that isn't 24 bytes with its line feed, comes back as itself so a check fails."""
    cmd, end = options["id_send"], options["id_end"]
    if len(cmd + end) != 24 or end != "\n":
        return cmd
    if cmd.startswith("*SCINPT00000001"):
        return f"hdmi{int(cmd[-8:])}"
    return {v: k for k, v in TV_POWER.items()}.get(cmd, cmd)


def from_atem(n):
    """True while TV n shows something the ATEM sends it."""
    return " || ".join(f"$(custom:tv{n}_src) == '{c}'" for c in ATEM_SOURCES)


def tv_picture(n):
    """Sends TV n's picture for what tv<n>_src says: an ATEM source on the ATEM's output to it and the TV on the ATEM's
    input, or the TV on its local HDMI input. Nothing for Off, or for USB, which waits until it's tried on a TV."""
    src = f"$(custom:tv{n}_src)"
    *rest, last = ATEM_SOURCES
    pick = f"$(custom:{ATEM_SOURCES[last][0]})"
    for c in reversed(rest):
        pick = f"{src} == '{c}' ? $(custom:{ATEM_SOURCES[c][0]}) : ({pick})"
    route = action("atem", "aux", upgrade=ATEM_UPGRADE, aux=TV_AUX[n], input=expr(pick))
    return when(f"{src} == 'Local HDMI'", [tv_input(n, TV_LOCAL_HDMI)], [
        when(from_atem(n), [route, tv_input(n, TV_ATEM_HDMI)])])


def tv_send(n):
    """Everything TV n's Send block does: off, or on and showing what tv<n>_src says, then the picture again once
    a TV that was off has woken."""
    return [when(f"$(custom:tv{n}_src) == 'Off'", [tv_power(n, False)],
                 [tv_power(n, True), tv_picture(n), wait(TV_WAKE_MS), tv_picture(n)])]


# ---------------------------------------------------------------- expressions
class X(str):
    """Marks an expression part inside tmpl()."""


def tmpl(*parts):
    """A Companion template string. Plain parts are text, X() parts are expressions."""
    return "`" + "".join("${" + p + "}" if isinstance(p, X) else p for p in parts) + "`"


IPAD = "$(custom:light_mode) == 'ipad'"
DECK = "$(custom:light_mode) == 'deck'"
HINTING = "$(custom:close_hint) == 1"  # for a few seconds after a tap on Lights Off, while Home shows how to close up
CLOSED = "$(custom:closed_up) == 1"    # for two seconds after a hold on Lights Off closed everything up
ALL, LIN, LOOK = "$(custom:lt_all)", "$(custom:lt_linear)", "$(custom:lt_look)"
AREA = {n: f"$(custom:lt_{slug(name)})" for n, name, *_ in LIGHT_AREAS}
AREA_PICK, ZONE_PICK = "$(custom:lt_pick)", "$(custom:zone_pick)"


def pick_chain(picked, values, otherwise):
    """An expression giving the value for whichever number is picked."""
    chain = otherwise
    for n, value in reversed(list(values.items())):
        chain = f"{picked} == {n} ? {value} : ({chain})"
    return f"({chain})"
LIGHTS_ON = f"{ALL} > 0"
TURN_N = "$(custom:turn_n)"  # steps for the dial click being handled, set by the dial before its block runs


def turn_speed(key):
    """Steps for one dial report: the clicks it reports, times more when they come quickly in one direction."""
    return ("d = $(this:delta);\n"
            "c = isNumber(d) ? max(1, abs(d)) : 1;\n"
            "g = unixNow() - $(custom:turn_ms);\n"
            f"f = $(custom:turn_key) != '{key}' ? 1 : (g < $(custom:turn_fast_ms) ? {TURN_FAST} : "
            f"(g < $(custom:turn_medium_ms) ? {TURN_MEDIUM} : 1));\n"
            f"min({TURN_MAX}, c * f)")


def last_dial(*dials):
    """True while one of these dials, either way, was the last to click."""
    return "(" + " || ".join(f"$(custom:turn_key) == '{d}{way}'" for d in dials for way in "+-") + ")"


def recent(*dials):
    """True while one of these dials, either way, was the last to click, within `turn_settle_ms`. It reads the clock,
    so it belongs only where Companion runs it fresh: in a set expression, or a condition inside actions. A panel or a
    trigger's condition is worked out again only when a variable it read changes, never because time passed."""
    return f"({last_dial(*dials)} && unixNow() - $(custom:turn_ms) < $(custom:turn_settle_ms))"


def turned(key):
    """The first actions of every dial turn: work out its speed and whether it carries on a turn of the same dial,
    one the Wing refresh hasn't run since, then remember when and which way it turned."""
    return [setexpr("turn_n", turn_speed(key)), setexpr("turn_held", f"{copied(key[:-1])} ? 1 : 0"),
            setexpr("turn_ms", "unixNow()"), setvar("turn_key", key)]


SAID = {}  # plain words for the long expressions the helpers below build, for the generated reference


def said(expression, words):
    SAID[expression] = words
    return expression


def plays(source):
    """True while any zone plays this source."""
    return " || ".join(f"$(custom:z{z}_src) == '{source}'" for z, *_ in ZONES)


NONE_PLAYLIST = " && ".join(f"$(custom:z{z}_src) != 'Playlist'" for z, *_ in ZONES)
ANY_PLAYLIST = plays("Playlist")
POWERED = f"$(custom:audio_power) == {AUDIO_ON}"  # the Wing is up and the amplifiers are on
UNPOWERED = f"!({POWERED})"
SWITCHED_OFF = f"$(custom:audio_power) == {AUDIO_OFF}"
STARTING = f"($(custom:audio_power) == {AUDIO_BOOTING} || $(custom:audio_power) == {AUDIO_AMPS})"
OFF_WORD = f"({STARTING} ? 'Starting' : 'Off')"  # what an audio panel says while the system isn't on
TV_SRC = {n: f"$(custom:tv{n}_src)" for n, *_ in TVS}    # what a TV shows, or Off
TV_ON = {n: f"{TV_SRC[n]} != 'Off'" for n, *_ in TVS}
TV_OFF = {n: f"{TV_SRC[n]} == 'Off'" for n, *_ in TVS}
ANY_TV = " || ".join(TV_ON.values())
TVS_ON_COUNT = " + ".join(f"({TV_ON[n]} ? 1 : 0)" for n, *_ in TVS)


def tracked(wing_var, custom):
    """The Wing's level when it reports one, otherwise the level Companion has been keeping in step."""
    return f"({wing_var} == '-oo' ? -90 : (isNumber({wing_var}) ? {wing_var} : $(custom:{custom})))"


# The Wing module reports a level only once the Wing has been quiet for 100 ms, so while a dial turns, the report is
# behind the clicks already sent, and if the Wing doesn't report the changes Companion makes, it stays behind. So from
# a dial's first click until the next Wing refresh after the dial has been still for turn_settle_ms, its clicks
# (turn_held) and its panel use Companion's copy. The refresh asks the Wing for its levels, waits for the answers,
# then sets wing_poll. After that the dial's next click and its panel go by the Wing again, so a change made on the
# Wing shows up. Companion records only the variables a panel's
# expression read when it was last worked out, and works it out again only when one of those changes. So a panel tests
# turn_ms against wing_poll, which it always reads, rather than the clock, which changes nothing
HELD = "$(custom:turn_held) == 1"


def turning(now, var):
    """The level a dial click works from: Companion's copy while the turn carries on, otherwise the Wing's, rounded."""
    return f"({HELD} ? $(custom:{var}) : round({now}))"


def copied(*dials):
    """True while a panel should show Companion's copy: one of these dials has clicked since the last Wing refresh."""
    return f"($(custom:turn_ms) > $(custom:wing_poll) && {last_dial(*dials)})"


def shown(now, var, *dials):
    """The level a panel shows: Companion's copy while its dial is turning, otherwise the Wing's."""
    return f"({copied(*dials)} ? $(custom:{var}) : {now})"


ZONE_NOW = {z: tracked(f"$(wing:mtx{mx}_level)", f"z{z}_level") for z, _, mx, *_ in ZONES}
ZONE_SHOWN = {z: shown(ZONE_NOW[z], f"z{z}_level", "zone") for z, *_ in ZONES}
MIC_NOW = tracked(f"$(wing:ch{MIC_CH}_level)", "mic_level")
MIC_MUTED = f"((isNumber($(wing:ch{MIC_CH}_mute)) ? $(wing:ch{MIC_CH}_mute) : $(custom:mic_muted)) == 1)"
MIC_LEVEL = said(turning(MIC_NOW, "mic_level"), "its level")
MIC_MUTED_TURN = said(f"({HELD} ? $(custom:mic_muted) == 1 : {MIC_MUTED})", "the mic is muted")
MIC_SHOWN = shown(MIC_NOW, "mic_level", "mic")
MIC_MUTED_SHOWN = said(f"({copied('mic')} ? $(custom:mic_muted) == 1 : {MIC_MUTED})", "the mic is muted")
WING_ONLINE = "isNumber($(wing:mtx1_level)) || $(wing:mtx1_level) == '-oo'"


def _first_source():
    chain = "'Off'"
    for z, *_ in reversed(ZONES):
        chain = f"$(custom:z{z}_src) != 'Off' ? $(custom:z{z}_src) : ({chain})"
    return chain


# What the Volume dial controls: the source of the first zone that is on, or nothing while the audio is off
CUR_SRC = f"({POWERED} ? ({_first_source()}) : 'Off')"
PICKED_SRC = pick_chain(ZONE_PICK, {z: f"$(custom:z{z}_src)" for z, *_ in ZONES}, "'Off'")
SRC_NOW = {name: tracked(f"$(wing:{sel.strip('/').replace('/', '')}_level)", var)
           for name, sel, var, _, _ in VOLUME_SOURCES}
SRC_SHOWN = {name: shown(SRC_NOW[name], var, "vol", "bt") for name, _, var, _, _ in VOLUME_SOURCES}


def plays_next(source):
    """True when a zone being switched on should play this source: what the other zones play, or the last source
    played when nothing is playing."""
    first = _first_source()
    return f"({first}) == '{source}' || (({first}) == 'Off' && $(custom:audio_last) == '{source}')"


def with_source(body):
    """An expression that first works out the playing source (c) and its fader level (v)."""
    chain = "0"
    for name, *_ in reversed(VOLUME_SOURCES):
        chain = f"c == '{name}' ? {SRC_SHOWN[name]} : ({chain})"
    return f"c = {CUR_SRC};\nv = {chain};\n{body}"


def source_pick(values, otherwise):
    """A chain picking a value by the playing source, which must already be in c."""
    chain = otherwise
    for name, value in reversed(list(values.items())):
        chain = f"c == '{name}' ? {value} : ({chain})"
    return chain


def level_var(sel):
    kind, n = sel.strip("/").split("/")
    return f"$(wing:{kind}{n}_level)"


def db_text(level):
    """A level as the Wing shows it: +3 dB, -20 dB, or -∞ dB at the bottom of the fader."""
    r = f"round({level})"
    return tmpl(X(f"{r} <= -90 ? '-∞' : ({r} > 0 ? '+' : '')"), X(f"{r} <= -90 ? '' : {r}"), " dB")


def db_pct(level, lo, hi):
    return f"max(0, min(100, ({level} - ({lo})) * 100 / {hi - lo}))"


def travel_to(level, sign, lo, hi):
    """`level` moved FADER_STEP percent of the fader's travel for each step in turn_n, rounded to a whole dB and kept
    inside lo to hi. A level under lo, such as -oo, comes up to lo first."""
    way = "+" if sign > 0 else "-"
    moved = f"max({lo}, min({hi}, round(d)))"
    return (f"l = {level};\nf = {fader_pos_x('l')} {way} {FADER_STEP / 100} * {TURN_N};\nd = {fader_db_x('f')};\n"
            + (f"l < {lo} ? {lo} : {moved}" if sign > 0 else moved))


def fader_step(var, now, sel, lo, hi, sign, travel=False):
    """Moves a fader by this turn's steps, inside lo to hi, from the level the click works from: 1 dB a step, or with
    `travel`, FADER_STEP percent of the fader's travel a step, the way the Wing's fader moves. Companion's copy takes
    the new level, then the Wing's fader is set to it."""
    level = turning(now, var)
    if sign > 0:
        cond = said(f"{level} < {hi}", f"its level is under {dbs(hi)} dB")
    else:
        cond = said(f"{level} > {lo}", f"its level is over {lo} dB")
    if travel:
        target = said(travel_to(level, sign, lo, hi),
                      f"its level moved {'up' if sign > 0 else 'down'} {FADER_STEP:g}% of the fader's travel for "
                      f"each step in `turn_n`, inside {lo} to {dbs(hi)} dB (see Dial speed)")
    elif sign > 0:
        target = said(f"min({hi}, {level} + {TURN_N})", f"its level plus `turn_n`, up to {hi} dB")
    else:
        target = said(f"max({lo}, {level} - {TURN_N})", f"its level minus `turn_n`, down to {lo} dB")
    return when(cond, [setexpr(var, target), wing_level_from(sel, var)])


def zone_step(z, mx, sign):
    """One dial report on a zone's volume."""
    return fader_step(f"z{z}_level", ZONE_NOW[z], f"/mtx/{mx}", VOL_MIN, VOL_MAX, sign)


def scene_expr(zones):
    return " && ".join(f"$(custom:z{i + 1}_src) == '{s}'" for i, s in enumerate(zones))


def channel_list(channels):
    """The channels in a range like 9-12, or a single channel like 7."""
    first, _, last = channels.partition("-")
    return list(range(int(first), int(last or first) + 1))


def dmx_slots():
    """What each channel from 1 to the last one patched gets: a group's or a fixed channel's name in the expression,
    or 0 for a channel nobody uses. The sACN module takes a start channel and one value per channel, so the gaps
    need a value too."""
    slots = {}
    for names, rows in (("g", LIGHT_GROUPS), ("s", STATIC_CHANNELS)):
        for i, row in enumerate(rows):
            for ch in channel_list(row[0]):
                assert ch not in slots, f"DMX channel {ch} is patched twice"
                slots[ch] = f"{names}{i}"
    return [slots.get(ch, "0") for ch in range(1, max(slots) + 1)]


def compute_expr():
    """Every channel's value, from channel 1 up, separated by spaces: the form the sACN module's Values box takes."""
    lines = [f"k = {IPAD} ? 0 : {ALL} / 100;"]
    lines += [f"g{i} = round({full} * k * $(custom:{variable}) / 100);"
              for i, (_, variable, full, _) in enumerate(LIGHT_GROUPS)]
    lines += [f"s{i} = {IPAD} ? 0 : {value};" for i, (_, value) in enumerate(STATIC_CHANNELS)]
    parts = []
    for i, slot in enumerate(dmx_slots()):
        parts += [" "] if i else []
        parts += [X(slot) if slot != "0" else "0"]
    return "\n".join(lines) + "\n" + tmpl(*parts)


# ---------------------------------------------------------------- pages
@dataclass
class Key:
    page: int
    row: int
    col: int
    label: str = ""
    icon: str | None = None
    cat: str = "nav"
    kind: str = "key"                # key, strip, dial, lib
    down: list = field(default_factory=list)
    up: list = field(default_factory=list)
    hold: tuple | None = None        # (ms, actions), run while held
    left: list | None = None
    right: list | None = None
    fb: list = field(default_factory=list)  # (expression, state): active, locked or saved
    labels: dict = field(default_factory=dict)  # label to show in a state, when it changes
    does: str = ""
    show: dict | None = None         # the display, for touch strip keys
    pick: str | None = None          # true while this key is the one picked for a dial: it shows a white ring
    bar: dict | None = None          # a level bar along the bottom of the key: pct and color expressions
    sub: str | None = None           # a live line above the label

    @property
    def loc(self):
        return f"{self.page}/{self.row}/{self.col}"


TV_LIB_FIRST = 25  # each TV has two rows in the Library, two TVs a page from page 25
TV_INDEX = {n: i for i, (n, *_) in enumerate(TVS)}  # each installed TV's place among them, in roster order
# The blocks for every TV, on the third row of the page after the TVs' rows, or of the last TV page when its second TV
# hasn't come yet, so the Library's pages have no gaps
ALL_TVS_PAGE = TV_LIB_FIRST + len(TVS) // 2


def tv_rows(n):
    """The page and first row of TV n's two Library rows, two installed TVs a page in roster order."""
    i = TV_INDEX[n]
    return TV_LIB_FIRST + i // 2, 2 * (i % 2)


def tv_library_title(page):
    tvs = [str(n) for n, *_ in TVS if tv_rows(n)[0] == page]
    parts = ([("TVs " if len(tvs) > 1 else "TV ") + " and ".join(tvs)] if tvs else []) + (
        ["All TVs"] if page == ALL_TVS_PAGE else [])
    return "Library: " + " and ".join(parts)


TV_PAGE = {n: 8 + TV_INDEX[n] for n, *_ in TVS}  # each installed TV's page, from page 8 in roster order, with no gaps
                                                 # (Grant, 2026-12-13). A TV not installed has no page
PAGES = {  # every station is a Stream Deck +, and they all share these pages
    1: ("Home", "deck"), 2: ("More", "deck"), 3: ("Playlists", "deck"), 4: ("Light Control", "deck"),
    5: ("Audio Source", "deck"), 6: ("Audio Zones", "deck"), 7: ("TVs", "deck"),
    **{TV_PAGE[n]: (f"{name} TV", "deck") for n, name, *_ in TVS},  # one for each installed TV
    20: ("Library: Zones", "library"), 21: ("Library: Music and Rooms", "library"),
    22: ("Library: Lights and Dials", "library"), 23: ("Library: Light Areas", "library"),
    24: ("Library: Zone Switches and Bluetooth", "library"),
    **{page: (tv_library_title(page), "library") for page in sorted({tv_rows(n)[0] for n, *_ in TVS} | {ALL_TVS_PAGE})},
}
BOUNDS = {"deck": (4, 4), "library": (4, 8)}
KEYS: dict[str, Key] = {}


def add(page, row, col, **kw):
    k = Key(page, row, col, **kw)
    assert k.loc not in KEYS, k.loc
    KEYS[k.loc] = k
    return k


def at(loc):
    return tuple(int(x) for x in loc.split("/"))


def zone_block(z, s):
    """Library location of a zone/source block. s 0-3 is a source, 4 is Off."""
    return f"20/{z - 1}/{s}" if z <= 4 else f"21/0/{s}"


DEFAULT_LEVELS, MUSIC_PLAY, MUSIC_START, MUSIC_STOP = "21/0/5", "21/0/6", "21/0/7", "21/1/0"
MUSIC_MRL = "$(custom:music_root)/$(custom:music_name)"  # the playlist's folder, for VLC
PLAYLIST_LOC = {n: f"21/1/{n}" for n, *_ in PLAYLISTS}
SCENE_LOC = {s[0]: f"21/2/{i}" for i, s in enumerate(SCENES)}
POWER_ON, POWER_OFF = "21/3/0", "21/3/1"
STOP_LOC = {source: f"21/3/{i + 2}" for i, (source, *_) in enumerate(SOURCES)}
POWER_READY, WING_RESEND = "21/3/6", "21/3/7"
LOOK_LOC = {n: f"22/0/{n - 1}" for n, *_ in LOOKS}
LIGHTS_OFF, LIGHTS_TOGGLE = "22/0/3", "22/0/4"
SAVE_LOC = {n: f"22/0/{n + 4}" for n, *_ in LOOKS}
COMPUTE, APPLY_FADE, APPLY_QUICK, IPAD_TOGGLE = "22/1/0", "22/1/1", "22/1/2", "22/1/3"
ALL_UP, ALL_DOWN, LIN_UP, LIN_DOWN = "22/1/4", "22/1/5", "22/1/6", "22/1/7"
LIN_RESET, VOL_UP, VOL_DOWN, MIC_UP, MIC_DOWN, MIC_MUTE, CLOSE_UP, VOL_RESET = (
    "22/2/0", "22/2/1", "22/2/2", "22/2/3", "22/2/4", "22/2/5", "22/2/6", "22/2/7")
CLOSE_HINT, CLOSE_NOW = "22/3/0", "22/3/1"
AREA_UP = {n: f"23/0/{n - 1}" for n, *_ in LIGHT_AREAS}
AREA_DOWN = {n: f"23/1/{n - 1}" for n, *_ in LIGHT_AREAS}
AREA_RESET = {n: f"23/2/{n - 1}" for n, *_ in LIGHT_AREAS}
PICKED_AREA_UP, PICKED_AREA_DOWN, PICKED_AREA_RESET = "23/3/0", "23/3/1", "23/3/2"
ZONE_ON = {z: f"24/0/{z - 1}" for z, *_ in ZONES}
ZONE_OFF = {z: f"24/1/{z - 1}" for z, *_ in ZONES}
ZONE_SWITCH, PICKED_ZONE_UP, PICKED_ZONE_DOWN, PICKED_ZONE_RESET = "24/2/0", "24/2/1", "24/2/2", "24/2/3"
BT_UP, BT_DOWN, BT_RESET = "24/3/0", "24/3/1", "24/3/2"
IPAD_KEY = "2/1/0"  # iPad Mode, on More
TVS_KEY = "2/1/1"   # the switch for every TV, on More


def tv_block(n, col):
    """Library location of a TV's block. Its first row holds Send, On and Off, columns 0 to 2. Its second holds a
    Show block for each thing it can show, numbered on from 3."""
    page, row = tv_rows(n)
    return f"{page}/{row}/{col}" if col < 3 else f"{page}/{row + 1}/{col - 3}"


TV_SEND = {n: tv_block(n, 0) for n, *_ in TVS}
TV_ON_LOC = {n: tv_block(n, 1) for n, *_ in TVS}
TV_OFF_LOC = {n: tv_block(n, 2) for n, *_ in TVS}
TV_SHOW = {n: {c: tv_block(n, 3 + i) for i, (c, *_rest) in enumerate(TV_CONTENT)} for n, *_ in TVS}
TV_SENT = {loc: n for n, loc in TV_SEND.items()}
ALL_TVS_ON, ALL_TVS_OFF, TVS_TOGGLE, TVS_RESEND = (f"{ALL_TVS_PAGE}/2/{c}" for c in range(4))


def lib(loc, label, down, does):
    return add(*at(loc), label=label, kind="lib", down=down, does=does)


LIGHT_LEVELS = ["linear"] + [slug(name) for _, name, *_ in LIGHT_AREAS]  # what a look saves


def look_level(n, group):
    return f"$(custom:look{n}_{group})"


def current_look(group):
    chain = look_level(LOOKS[-1][0], group)
    for n, *_ in reversed(LOOKS[:-1]):
        chain = f"{LOOK} == {n} ? {look_level(n, group)} : ({chain})"
    return chain


def build_library():
    # Page 20 and row 0 of page 21: one block per zone and source
    for z, name, mx, _, _ in ZONES:
        sel = f"/mtx/{mx}"
        for s, (source, _, _, _) in enumerate(SOURCES):
            acts = [wing_send(src, mx, src == SOURCES[s][1]) for _, src, _, _ in SOURCES]
            acts += [wing_mute(sel, False), setvar(f"z{z}_src", source), setvar("audio_last", source)]
            lib(zone_block(z, s), f"Z{z}\n{source}", acts, f"{name} plays {source}")
        lib(zone_block(z, 4), f"Z{z}\nOff", [wing_mute(sel, True), setvar(f"z{z}_src", "Off")], f"{name} off")
    normal = []
    for z, _, mx, db, _ in ZONES:
        normal += [wing_level(f"/mtx/{mx}", db), setvar(f"z{z}_level", db)]
    for name, sel, var, _, _ in VOLUME_SOURCES:
        # Main 1 belongs to whoever is mixing the band, and Bluetooth keeps the level its dial set
        if name not in ("Lobby Stage", "Bluetooth"):
            normal += [wing_level(sel, SRC_NORMAL), setvar(var, SRC_NORMAL)]
    lib(DEFAULT_LEVELS, "Default\nLevels", normal,
        f"Resets every zone fader to its normal level, and the auditorium and music faders to {SRC_NORMAL} dB. Bluetooth "
        "keeps the level its dial set, and Main 1 stays with the band's mixer")
    # Music
    lib(MUSIC_PLAY, "Music\nPlay", [music("clear"), wait(200), music("add_go", mrl=MUSIC_MRL),
                                    music("volume", volume="256")],
        "Empties VLC's playlist and plays the chosen playlist's folder, at VLC's full volume, so the Wing sets the "
        "level. VLC runs with shuffle and repeat on, from how it's started")
    lib(MUSIC_START, "Music\nStart", [when(NONE_PLAYLIST, [press(MUSIC_PLAY)])],
        "Starts music only if nothing is already playing it")
    lib(MUSIC_STOP, "Music\nStop", [when(NONE_PLAYLIST, [music("stop")])],
        "Stops the player once no zone is using it")
    for n, name, _ in PLAYLISTS:
        lib(PLAYLIST_LOC[n], f"P{n}\n{name}",
            [setvar("music_n", n), setvar("music_name", name), wait(50),
             when(ANY_PLAYLIST, [press(MUSIC_PLAY)], [press(SCENE_LOC["Music Inside"])])],
            f"Chooses {name}. Plays it now, or starts Music Inside if the room is silent")
    # Row 2 of page 21: the whole-room scenes. A scene that plays anything turns the amplifiers on first
    for name, _, _, zones in SCENES:
        uses_music = "Playlist" in zones
        acts = [press(POWER_ON)] if any(z != "Off" for z in zones) else []
        acts += [press(MUSIC_START), wait(50)] if uses_music else []
        for z, source in enumerate(zones, 1):
            s = [x[0] for x in SOURCES].index(source) if source != "Off" else 4
            acts.append(press(zone_block(z, s)))
        acts.append(press(DEFAULT_LEVELS))
        if not uses_music:
            acts += [wait(200), press(MUSIC_STOP)]
        lib(SCENE_LOC[name], f"Room\n{name}", acts, "Sets all five zones and their normal levels" +
            (", and turns the audio system on" if any(z != "Off" for z in zones)
             else ". It leaves the amplifiers as they are"))
    # Row 3 of page 21: the audio power, beside rack_power_down(), and turning one source off
    lib(POWER_ON, "Power\nOn", [when(SWITCHED_OFF, [setvar("audio_power", AUDIO_BOOTING),
                                                    setexpr("audio_on_ms", "unixNow()")] + wing_power_on())],
        f"If the audio system is off, turns on pod 1, the WING Rack and the wireless receivers, and marks the system "
        f"starting. About {WING_BOOT_S} seconds later the Audio starting trigger runs Power Ready. Does nothing if the "
        "system is on or starting")
    amps_up = [goose("POD3ON"), wait(SPEAKERS_AFTER_MS), *speakers(True), setvar("audio_power", AUDIO_ON),
               wait(WING_SEND_AFTER_MS), press(WING_RESEND)]
    lib(POWER_READY, "Power\nReady", [when(f"$(custom:audio_power) == {AUDIO_AMPS}", [
            goose("DEACTIVATE"), goose("POD2ON"), wait(AMPS_AFTER_MS),
            when(f"$(custom:audio_power) == {AUDIO_AMPS}", amps_up)])],
        "Once the Wing has booted: turns on pod 2, then pod 3, the amplifiers, then the powered speakers' plugs, "
        "marks the system on, and sends the Wing every zone. Stops if Turn Audio Off came first")
    lib(POWER_OFF, "Power\nOff", [press(SCENE_LOC["All Audio Off"]), wait(500), setvar("audio_power", AUDIO_OFF)]
        + power_down(),
        "Turns every zone off and stops the music, then the powered speakers' plugs, then the Juice Goose sequences "
        "its outlets off, the amplifiers first and the Wing last")
    resend = []
    for z, name, mx, _, _ in ZONES:
        resend += [when(f"$(custom:z{z}_src) == '{source}'", [press(zone_block(z, s))])
                   for s, source in enumerate([x[0] for x in SOURCES] + ["Off"])]
        resend.append(wing_level_from(f"/mtx/{mx}", f"z{z}_level"))
    resend += [wing_level_from(sel, var) for name, sel, var, _, _ in VOLUME_SOURCES if name != "Lobby Stage"]
    lib(WING_RESEND, "Wing\nResend", resend,
        "Sends the Wing every zone's source and level, and the auditorium, music and Bluetooth levels, as Companion "
        "has them, so the Wing plays what was picked while it booted. Main 1 stays with the band's mixer")
    for source, _, label, _ in SOURCES:
        acts = [when(f"$(custom:z{z}_src) == '{source}'", [press(zone_block(z, 4))]) for z, *_ in ZONES]
        if source == "Playlist":
            acts += [wait(200), press(MUSIC_STOP)]
        lib(STOP_LOC[source], f"Stop\n{label}", acts,
            f"Turns off every zone playing {source}, and leaves the other zones and the amplifiers alone")

    # Page 22: lights. Levels live in variables, and one block turns them into DMX
    for n, *_ in LOOKS:
        lib(LOOK_LOC[n], f"Look {n}", [when(DECK, [
            setvar("lt_look", n), setvar("lt_all", 100),
            *[setexpr(f"lt_{g}", look_level(n, g)) for g in LIGHT_LEVELS],
            wait(20), press(APPLY_FADE)])],
            f"Fades to Lights {n} at full, every area at its saved level, unless iPad Mode is on")
    lib(LIGHTS_OFF, "Lights\nOff", [when(DECK, [setvar("lt_all", 0), wait(20), press(APPLY_FADE)])],
        "Fades the lights out and keeps the look, so the All Lights dial can bring it back")
    lib(LIGHTS_TOGGLE, "Lights\nOn/Off", [when(DECK, [when(LIGHTS_ON, [press(LIGHTS_OFF)], [
        setvar("lt_all", 100), wait(20), press(APPLY_FADE)])])],
        "Turns the lights off, or back on to the last look")
    for n, *_ in LOOKS:
        lib(SAVE_LOC[n], f"Save {n}", [when(f"{DECK} && {LIGHTS_ON}", [
            *[setexpr(f"look{n}_{g}", f"round($(custom:lt_{g}) * {ALL} / 100)") for g in LIGHT_LEVELS],
            wait(20), *[keep(f"look{n}_{g}") for g in LIGHT_LEVELS],
            setvar("lt_look", n), setvar("lt_all", 100),
            *[setexpr(f"lt_{g}", look_level(n, g)) for g in LIGHT_LEVELS],
            setvar("lt_saved", n), wait(20), press(APPLY_QUICK),
            wait(SAVED_MS), setvar("lt_saved", 0)])],
            f"Saves the lights as they are now, the linear lights and every area, into Lights {n}")
    lib(COMPUTE, "Compute\nDMX", [setexpr("dmx_cmd", compute_expr())],
        "Works out every channel from the levels. The patch lives here")
    lib(APPLY_FADE, "Apply\nFade", [press(COMPUTE), wait(20), dmx_send(FADE_MS)],
        f"Sends the levels to the Lobby sACN DMX Gateway over {FADE_MS / 1000:g} seconds")
    lib(APPLY_QUICK, "Apply\nQuick", [press(COMPUTE), wait(20), dmx_send(QUICK_MS)],
        f"Sends the levels to the Lobby sACN DMX Gateway over {QUICK_MS / 1000:g} seconds, for the dials")
    lib(IPAD_TOGGLE, "iPad\nToggle", [when(DECK, [setvar("light_mode", "ipad"), wait(20), press(APPLY_FADE),
                                                 wait(FADE_MS + 500), when(IPAD, [dmx_output(False)])],
                                           take_back_lights())],
        "Hands the lights to the iPad: fades Companion's output out, then stops sending sACN, so the gateway takes "
        "the iPad's stream. Or takes them back: starts sending again, at a higher priority than the iPad, and fades "
        "the look in")
    for loc, label, var, sign in ((ALL_UP, "All\nUp", ALL, 1), (ALL_DOWN, "All\nDown", ALL, -1),
                                  (LIN_UP, "Linear\nUp", LIN, 1), (LIN_DOWN, "Linear\nDown", LIN, -1)):
        name = re.search(r"custom:(\w+)", var).group(1)
        value = (f"min(100, {var} + {LIGHT_STEP} * {TURN_N})" if sign > 0
                 else f"max(0, {var} - {LIGHT_STEP} * {TURN_N})")
        lib(loc, label, [when(DECK, [setexpr(name, value), wait(10), press(APPLY_QUICK)])],
            f"{'Raises' if sign > 0 else 'Lowers'} {'all lights' if var == ALL else 'the linear lights'} "
            f"by {LIGHT_STEP}% for each step in `turn_n`, stopping at {'100' if sign > 0 else '0'}%")
    lib(LIN_RESET, "Linear\nReset", [when(DECK, [setexpr("lt_linear", current_look("linear")), wait(20),
                                                  press(APPLY_FADE)])],
        "Puts the linear lights back to the current look's level")
    def source_step(sign):
        return [when(f"{CUR_SRC} == '{name}'", [fader_step(var, SRC_NOW[name], sel, SRC_MIN, SRC_MAX, sign,
                                                           travel=True)])
                for name, sel, var, _, _ in VOLUME_SOURCES]

    lib(VOL_UP, "Volume\nUp", source_step(1),
        f"Raises whatever is playing by {FADER_STEP:g}% of the fader's travel for each step in `turn_n`, as the Wing's "
        f"fader moves, up to {dbs(SRC_MAX)} dB, the top of the fader")
    lib(VOL_DOWN, "Volume\nDown", source_step(-1),
        f"Lowers whatever is playing by {FADER_STEP:g}% of the fader's travel for each step in `turn_n`, as the Wing's "
        f"fader moves, down to {SRC_MIN} dB")
    lib(VOL_RESET, "Volume\nReset", [when(f"{CUR_SRC} == '{name}'",
                                          [wing_level(sel, SRC_NORMAL), setvar(var, SRC_NORMAL)])
                                     for name, sel, var, _, _ in VOLUME_SOURCES],
        f"Puts whatever is playing back to its normal level, {SRC_NORMAL} dB")
    mic = f"/ch/{MIC_CH}"
    raised = said(travel_to(MIC_LEVEL, 1, MIC_MIN, MIC_MAX),
                  f"its level moved up {FADER_STEP:g}% of the fader's travel for each step in `turn_n`, from at least "
                  f"{MIC_MIN} dB up to +{MIC_MAX} dB (see Dial speed)")
    lowered = said(travel_to(MIC_LEVEL, -1, MIC_MIN, MIC_MAX),
                   f"its level moved down {FADER_STEP:g}% of the fader's travel for each step in `turn_n`, down to "
                   f"{MIC_MIN} dB (see Dial speed)")
    lib(MIC_UP, "Mic\nUp", [when(POWERED, [when(MIC_MUTED_TURN, [
        setvar("mic_level", MIC_MIN), wing_level(mic, MIC_MIN), wing_mute(mic, False), setvar("mic_muted", 0)], [
        when(said(f"{MIC_LEVEL} < {MIC_MAX}", f"the mic is under +{MIC_MAX} dB"),
             [setexpr("mic_level", raised), wing_level_from(mic, "mic_level")]),
        setvar("mic_muted", 0)])])],
        f"While the mic is muted, sets the mic channel to {MIC_MIN} dB, then unmutes it, so it comes back quietly. "
        f"Otherwise raises it by {FADER_STEP:g}% of the fader's travel for each step in `turn_n`, as the Wing's fader "
        f"moves, from at least {MIC_MIN} dB, stopping at +{MIC_MAX} dB. Only while the audio is on")
    lib(MIC_DOWN, "Mic\nDown", [when(POWERED, [when(said(f"!{MIC_MUTED_TURN}", "the mic isn't muted"), [
        when(said(f"{MIC_LEVEL} <= {MIC_MIN}", f"the mic is at {MIC_MIN} dB or lower"),
             [setexpr("mic_level", MIC_LEVEL), wing_mute(mic, True), setvar("mic_muted", 1)],
             [setexpr("mic_level", lowered), wing_level_from(mic, "mic_level"), setvar("mic_muted", 0)])])])],
        f"Lowers the mic channel by {FADER_STEP:g}% of the fader's travel for each step in `turn_n`, as the Wing's "
        f"fader moves, stopping at {MIC_MIN} dB. One more click down mutes it, and a muted mic stays muted. Only while "
        "the audio is on")
    lib(MIC_MUTE, "Mic\nMute", [when(POWERED, [when(MIC_MUTED_SHOWN, [wing_mute(mic, False), setvar("mic_muted", 0)],
                                                     [wing_mute(mic, True), setvar("mic_muted", 1)])])],
        "Mutes or unmutes the mic channel, leaving its level where it is. Only while the audio is on")
    lib(CLOSE_UP, "Close\nUp", [setvar("light_mode", "deck"), dmx_output(True), wait(DMX_START_MS),
                                press(LIGHTS_OFF), press(ALL_TVS_OFF), press(POWER_OFF)],
        "Leaves iPad Mode, then turns off the lights, every TV and the audio system. Holding Lights Off for "
        f"{CLOSE_HOLD_MS // 1000} seconds runs it, and so does the night schedule")
    lib(CLOSE_HINT, "Close\nHint", [setvar("close_hint", 1), setexpr("close_hint_ms", "unixNow()"), wait(HINT_MS),
                                    when(f"unixNow() - $(custom:close_hint_ms) >= {HINT_MS - 200}",
                                         [setvar("close_hint", 0)])],
        f"Shows how to close up for {HINT_MS // 1000} seconds: Lights Off reads Hold: All Off, and Home's touch strip "
        f"says to hold it for {CLOSE_HOLD_MS // 1000} seconds. Another tap starts the {HINT_MS // 1000} seconds again")
    lib(CLOSE_NOW, "Close Up\nNow", [setvar("close_hint", 0), setvar("closed_up", 1), press(CLOSE_UP),
                                     wait(SAVED_MS), setvar("closed_up", 0)],
        f"Runs Close Up from a hold on Lights Off, and shows a check on the key for {SAVED_MS // 1000} seconds")

    # Page 23: each light area, and the picked one, for Light Control's dial
    for n, name, _, _ in LIGHT_AREAS:
        g, var = slug(name), AREA[n]
        alone = [setvar(f"lt_{o}", 0) for o in LIGHT_LEVELS if o != g]
        lib(AREA_UP[n], f"{name}\nUp", [when(DECK, [
            setexpr(f"lt_{g}", f"min(100, ({LIGHTS_ON} ? {var} : 0) + {LIGHT_STEP} * {TURN_N})"),
            when(f"!({LIGHTS_ON})", alone + [setvar("lt_all", 100)]),
            wait(10), press(APPLY_QUICK)])],
            f"Raises {name} by {LIGHT_STEP}% for each step in `turn_n`, stopping at 100%. With the lights off, it "
            f"brings {name} up on its own and leaves every other light off")
        lib(AREA_DOWN[n], f"{name}\nDown", [when(f"{DECK} && {LIGHTS_ON}", [
            setexpr(f"lt_{g}", f"max(0, {var} - {LIGHT_STEP} * {TURN_N})"), wait(10), press(APPLY_QUICK)])],
            f"Lowers {name} by {LIGHT_STEP}% for each step in `turn_n`, stopping at 0%. Does nothing with the lights off")
        lib(AREA_RESET[n], f"{name}\nReset", [when(DECK, [setexpr(f"lt_{g}", current_look(g)), wait(20),
                                                           press(APPLY_FADE)])],
            f"Puts {name} back to the current look's level")
    for loc, label, blocks, does in ((PICKED_AREA_UP, "Area\nUp", AREA_UP, "Raises"),
                                     (PICKED_AREA_DOWN, "Area\nDown", AREA_DOWN, "Lowers"),
                                     (PICKED_AREA_RESET, "Area\nReset", AREA_RESET, "Resets")):
        lib(loc, label, [when(f"{AREA_PICK} == {n}", [press(blocks[n])]) for n, *_ in LIGHT_AREAS],
            f"{does} the area picked on Light Control")

    # Page 24: each zone on and off, the picked zone, and the Bluetooth level
    for z, name, mx, db, _ in ZONES:
        acts = [press(POWER_ON)]
        for i, (source, *_rest) in enumerate(SOURCES):
            start = [press(MUSIC_START), wait(50)] if source == "Playlist" else []
            acts.append(when(plays_next(source), start + [press(zone_block(z, i))]))
        lib(ZONE_ON[z], f"Z{z}\nOn", acts,
            f"Turns the audio system on if it's off. {name} plays what the other zones are playing, or the last "
            "source played if nothing is")
        lib(ZONE_OFF[z], f"Z{z}\nOff", [press(zone_block(z, 4)), wait(200), press(MUSIC_STOP)],
            f"Turns {name} off, and stops the player once no zone is using it")
    lib(ZONE_SWITCH, "Zone\nOn/Off", [when(f"{ZONE_PICK} == {z}", [when(
        f"$(custom:z{z}_src) != 'Off'", [press(ZONE_OFF[z])], [press(ZONE_ON[z])])]) for z, *_ in ZONES],
        "Turns the zone picked on Audio Zones off, or on")
    for loc, label, sign in ((PICKED_ZONE_UP, "Zone\nUp", 1), (PICKED_ZONE_DOWN, "Zone\nDown", -1)):
        lib(loc, label, [when(f"{ZONE_PICK} == {z} && {POWERED}", [zone_step(z, mx, sign)])
                         for z, _, mx, *_ in ZONES],
            f"{'Raises' if sign > 0 else 'Lowers'} the picked zone by 1 dB for each step in `turn_n`, inside "
            f"{VOL_MIN} to {VOL_MAX} dB. Only while the audio is on")
    lib(PICKED_ZONE_RESET, "Zone\nReset", [when(f"{ZONE_PICK} == {z} && {POWERED}", [
        wing_level(f"/mtx/{mx}", db), setvar(f"z{z}_level", db)]) for z, _, mx, db, _ in ZONES],
        "Puts the picked zone back to its normal level. Only while the audio is on")
    _, bt_sel, bt_var, _, _ = next(v for v in VOLUME_SOURCES if v[0] == "Bluetooth")
    for loc, label, sign in ((BT_UP, "Bluetooth\nUp", 1), (BT_DOWN, "Bluetooth\nDown", -1)):
        lib(loc, label, [when(POWERED, [fader_step(bt_var, SRC_NOW["Bluetooth"], bt_sel, SRC_MIN, SRC_MAX, sign,
                                                   travel=True)])],
            f"{'Raises' if sign > 0 else 'Lowers'} Bluetooth by {FADER_STEP:g}% of the fader's travel for each step in "
            f"`turn_n`, as the Wing's fader moves, inside {SRC_MIN} to {dbs(SRC_MAX)} dB, whether or not it is playing. "
            "Only while the audio is on")
    lib(BT_RESET, "Bluetooth\nReset", [when(POWERED, [wing_level(bt_sel, SRC_NORMAL), setvar(bt_var, SRC_NORMAL)])],
        f"Puts Bluetooth back to its normal level, {SRC_NORMAL} dB. Only while the audio is on")

    # Pages 25 to 28: two rows for each installed TV, then the blocks for every TV. A TV's state lives in tv<n>_src, and
    # only its Send block talks to the TV and the video system
    content_noun = {c: what for c, _, what in TV_CONTENT}
    for n, name, _, default in TVS:
        lib(TV_SEND[n], f"TV{n}\nSend", tv_send(n),
            f"Sends the {name} TV what `tv{n}_src` says. Off turns it off. Anything else turns it on: Stream, "
            f"Announcements and Custom set ATEM output {TV_AUX[n]} to that source and the TV to HDMI {TV_ATEM_HDMI}, "
            f"and Local HDMI sets the TV to HDMI {TV_LOCAL_HDMI}. {TV_WAKE_MS / 1000:g} s later it sends the "
            "picture again, for a TV that was waking up. USB only turns it on: there's no USB input to pick")
        lib(TV_ON_LOC[n], f"TV{n}\nOn", [press(TV_SHOW[n][default])],
            f"Turns the {name} TV on showing its default, {content_noun[default]}. To change the default, point "
            "this at another Show block on the same row")
        lib(TV_OFF_LOC[n], f"TV{n}\nOff", [setvar(f"tv{n}_src", "Off"), wait(20), press(TV_SEND[n])],
            f"Turns the {name} TV off")
        for content, _, what in TV_CONTENT:
            lib(TV_SHOW[n][content], f"TV{n}\n{content}",
                [setvar(f"tv{n}_src", content), wait(20), press(TV_SEND[n])],
                f"The {name} TV shows {what}, turning on if it's off")
    lib(ALL_TVS_ON, "All TVs\nOn", [when(TV_OFF[n], [press(TV_ON_LOC[n])]) for n, *_ in TVS],
        "Turns on every TV that's off, each showing its default. TVs already on keep what they show")
    lib(ALL_TVS_OFF, "All TVs\nOff", [press(TV_OFF_LOC[n]) for n, *_ in TVS],
        "Turns every TV off, including any Companion already thinks is off")
    lib(TVS_TOGGLE, "TVs\nOn/Off", [when(ANY_TV, [press(ALL_TVS_OFF)], [press(ALL_TVS_ON)])],
        "Turns every TV off if any is on, or every TV on if they're all off")
    lib(TVS_RESEND, "TVs\nResend", [press(TV_SEND[n]) for n, *_ in TVS],
        "Sends every TV its state again, so the TVs agree with Companion. The startup trigger runs it")


# ---------------------------------------------------------------- displays
def light_display():
    return {
        "title": "ALL LIGHTS", "art": "light",
        "value": f"{IPAD} ? 'iPad' : ({LIGHTS_ON} ? " + tmpl(X(ALL), "%") + " : 'Off')",
        "pct": f"{IPAD} ? 0 : {ALL}",
        "color": f"{IPAD} ? '{accent('ipad')}' : '{accent('light')}'",
        "value_color": f"{IPAD} ? '{accent('ipad')}' : ({LIGHTS_ON} ? '#ffffff' : '{DIM}')",
    }


def travel_pct(name):
    """How far along a source panel's bar to fill: where the Wing's fader sits. `name` holds the level."""
    return f"max(0, min(100, 100 * {fader_pos_x(name)}))"


NORMAL_TICK = 100 * fader_pos(SRC_NORMAL)  # where normal sits along a source panel's bar, as on the Wing's fader


LINEAR_DISPLAY = {
    "title": "LINEAR", "art": "linear",
    "value": f"{IPAD} ? 'iPad' : " + tmpl(X(LIN), "%"),
    "pct": f"{IPAD} ? 0 : {LIN}",
    "color": f"{IPAD} ? '{accent('ipad')}' : ({LIGHTS_ON} ? '{accent('linear')}' : '{DIM}')",
    "value_color": f"{IPAD} ? '{accent('ipad')}' : ({LIGHTS_ON} ? '#ffffff' : '{DIM}')",
}
VOLUME_DISPLAY = {
    "title": f"c = {CUR_SRC};\n" + source_pick({n: f"'{t}'" for n, _, _, t, _ in VOLUME_SOURCES}, "'VOLUME'"),
    "title_expr": True, "art": "audio", "doc": "What is playing and its fader level, as the Wing shows it",
    "value": with_source(f"c == 'Off' ? {OFF_WORD} : {db_text('v')}"),
    "pct": with_source(f"c == 'Off' ? 0 : {travel_pct('v')}"),
    "tick": NORMAL_TICK,
    "color": f"c = {CUR_SRC};\n" + source_pick({n: f"'{accent(cat)}'" for n, _, _, _, cat in VOLUME_SOURCES},
                                                f"'{DIM}'"),
    "value_color": f"c = {CUR_SRC};\nc == 'Off' ? '{DIM}' : '#ffffff'",
    "badge": f"!({WING_ONLINE})",
    "dim": UNPOWERED,
}
MIC_DISPLAY = {
    "title": "MICS", "art": "mic",
    "value": f"{UNPOWERED} ? {OFF_WORD} : ({MIC_MUTED_SHOWN} ? 'Muted' : " + db_text(MIC_SHOWN) + ")",
    "pct": f"v = {MIC_SHOWN};\n{UNPOWERED} || {MIC_MUTED_SHOWN} ? 0 : {travel_pct('v')}",
    "color": f"{UNPOWERED} ? '{DIM}' : ({MIC_MUTED_SHOWN} ? '{accent('off')}' : '{accent('mic')}')",
    "value_color": f"{UNPOWERED} ? '{DIM}' : ({MIC_MUTED_SHOWN} ? '{accent('off')}' : '#ffffff')",
    "badge": f"!({WING_ONLINE})",
    "dim": UNPOWERED,
}


AREA_LEVEL = pick_chain(AREA_PICK, AREA, "0")
AREA_DISPLAY = {
    "title": pick_chain(AREA_PICK, {n: f"'{name.upper()}'" for n, name, *_ in LIGHT_AREAS}, "'AREA'"),
    "title_expr": True, "art": "area", "doc": "The picked area and its level",
    "value": f"{IPAD} ? 'iPad' : " + tmpl(X(AREA_LEVEL), "%"),
    "pct": f"{IPAD} ? 0 : {AREA_LEVEL}",
    "color": f"{IPAD} ? '{accent('ipad')}' : ({LIGHTS_ON} ? '{accent('light')}' : '{DIM}')",
    "value_color": f"{IPAD} ? '{accent('ipad')}' : ({LIGHTS_ON} ? '#ffffff' : '{DIM}')",
}
BT_NOW = SRC_SHOWN["Bluetooth"]
BT_DISPLAY = {
    "title": "BLUETOOTH", "art": "bluetooth",
    "value": f"v = {BT_NOW};\n{UNPOWERED} ? {OFF_WORD} : {db_text('v')}",
    "pct": f"v = {BT_NOW};\n{UNPOWERED} ? 0 : {travel_pct('v')}",
    "tick": NORMAL_TICK,
    "color": f"{UNPOWERED} ? '{DIM}' : '{accent('audio')}'",
    "value_color": f"{UNPOWERED} ? '{DIM}' : '#ffffff'",
    "badge": f"!({WING_ONLINE})",
    "dim": UNPOWERED,
}
ZONE_LEVEL = pick_chain(ZONE_PICK, ZONE_SHOWN, "0")
ZONE_DISPLAY = {
    "title": tmpl(X(pick_chain(ZONE_PICK, {z: f"'{name.upper()}'" for z, name, *_ in ZONES}, "'ZONE'")), " · ",
                  X(PICKED_SRC)),
    "title_expr": True, "art": "zone", "doc": "The picked zone, its source and level",
    "value": f"{PICKED_SRC} == 'Off' ? 'Off' : " + db_text(ZONE_LEVEL),
    "pct": db_pct(ZONE_LEVEL, VOL_MIN, VOL_MAX),
    "color": f"{PICKED_SRC} == 'Off' ? '{DIM}' : '{accent('audio')}'",
    "value_color": f"{PICKED_SRC} == 'Off' ? '{DIM}' : '#ffffff'",
    "dim": UNPOWERED,
}


def instead(expression, condition, other):
    """An expression giving `other` while `condition` holds, and otherwise what `expression` gives. An expression can
    set names on its first lines, so the choice wraps only its last."""
    head, sep, last = expression.rpartition(";\n")
    return f"{head}{sep}{condition} ? {other} : ({last})"


def with_close_hint(show, title, value):
    """A Home panel that, while the close-up hint shows, gives its part of the message instead of its value."""
    s = dict(show)
    s["doc"] = (f"{show.get('doc') or show['title']}. For {HINT_MS // 1000} seconds after a tap on Lights Off, "
                f"'{title} {value}', its part of the close-up message")
    s["title"] = instead(show["title"] if show.get("title_expr") else f"'{show['title']}'", HINTING, f"'{title}'")
    s["title_expr"] = True
    s["value"] = instead(show["value"], HINTING, f"'{value}'")
    s["value_color"] = instead(show["value_color"], HINTING, "'#ffffff'")
    s["pct"] = instead(str(show["pct"]), HINTING, "0")
    if show.get("dim"):
        s["dim"] = f"!({HINTING}) && ({show['dim']})"
    if show.get("badge"):
        s["badge"] = f"!({HINTING}) && ({show['badge']})"
    return s


# ---------------------------------------------------------------- keys people use
def nav(page, row, col, target, label, icon, does=None, cat="nav"):
    return add(page, row, col, label=label, icon=icon, cat=cat, down=[setpage(target)],
               does=does or f"Opens {PAGES[target][0]}")


def scene_key(page, r, c, name, label=None, cat="audio"):
    s = next(x for x in SCENES if x[0] == name)
    return add(page, r, c, label=label or s[1], icon=s[2], cat=cat, does=f"Runs {name} on all five zones",
               down=[press(SCENE_LOC[name])], fb=[(scene_expr(s[3]), "active")])


SOURCE_NOUN = {"Auditorium": "the auditorium feed", "Playlist": "music", "Bluetooth": "Bluetooth",
               "Lobby Stage": "the lobby stage"}


def source_key(page, r, c, scene, source, label, icon, cat="audio"):
    """A toggle: plays its room scene, which replaces whatever else plays, or turns its source off when lit."""
    return add(page, r, c, label=label, icon=icon, cat=cat, fb=[(plays(source), "active")],
               down=[when(plays(source), [press(STOP_LOC[source])], [press(SCENE_LOC[scene])])],
               does=f"Lit while {SOURCE_NOUN[source]} plays. Press to play {scene}, turning the audio system on if it "
                    f"is off and replacing anything else playing. Press again to turn {SOURCE_NOUN[source]} off")


def audio_power_key(page, r, c):
    """The audio power key. Its color shows the state, green for on, grey while it starts and red for off, and its
    label says what a press does."""
    add(page, r, c, label="Turn Audio Off", icon="power", cat="off",
        fb=[(POWERED, "on"), (STARTING, "locked"), (SWITCHED_OFF, "active")],
        labels={"active": "Turn Audio On", "locked": "Audio Starting"},
        down=[when(POWERED, [press(POWER_OFF)], [press(POWER_ON)])],
        does="Green while the audio is on, saying Turn Audio Off: press to turn every zone off, then the amplifiers "
             "and the Wing. Red while it's off, saying Turn Audio On: press to turn the system on with nothing "
             f"playing. Grey for about {WING_BOOT_S} seconds while the Wing starts, saying Audio Starting, when a "
             "press does nothing. Auditorium and Music also turn it on")


def lights_off_key(page, r, c):
    """Lights Off, which also closes up. A tap fades the lights out and shows how to close up; a hold closes up."""
    add(page, r, c, label="Lights Off", icon="bulb_off", cat="off", up=[press(LIGHTS_OFF), press(CLOSE_HINT)],
        hold=(CLOSE_HOLD_MS, [press(CLOSE_NOW)]),
        does=f"Tap to fade the lights out. For {HINT_MS // 1000} seconds after, the key reads Hold: All Off and the "
             f"touch strip says to hold it. Hold {CLOSE_HOLD_MS // 1000} seconds to close up: the lights, every TV "
             "and the audio go off, iPad Mode ends, and the key shows a check. Turning All Lights brings the lights "
             "back",
        fb=[(f"!({LIGHTS_ON})", "active"), (IPAD, "locked"), (HINTING, "hint"), (CLOSED, "saved")],
        labels={"hint": "Hold: All Off", "saved": "All Off"})


def look_key(page, r, c, n):
    """A look. The one playing glows green, like the audio power key while the audio is on, so a glance at Home
    shows the lights and the audio are both on."""
    add(page, r, c, label=f"Lights {n}", icon=f"level{n}", cat="light",
        fb=[(f"{LOOK} == {n} && {LIGHTS_ON}", "on"), (IPAD, "locked"), (f"$(custom:lt_saved) == {n}", "saved")],
        labels={"saved": "Saved"}, down=[press(LOOK_LOC[n])],
        does=f"Tap for Lights {n}. Green while it plays. Saving isn't here (Grant, 2026-12-13: not on Home). The "
             "key says Saved for a moment when the look is saved from Companion's web page")


def strip(page, col, show, does):
    add(page, 2, col, kind="strip", show=show, cat=show["art"], does=does)


def dial(page, col, label, push, left, right, does, turn):
    """A dial. `turn` names it, so quick clicks in one direction speed up only that dial."""
    add(page, 3, col, kind="dial", label=label, down=push, left=turned(f"{turn}-") + left,
        right=turned(f"{turn}+") + right, does=does)


def blank(page, r, c):
    """A key with nothing on it yet. It still shows its piece of the page's picture."""
    add(page, r, c, kind="blank", does="Nothing yet")


def area_key(page, r, c, n, name, icon):
    level = AREA[n]
    add(page, r, c, label=name, icon=icon, cat="light", down=[setvar("lt_pick", n)],
        fb=[(f"{LIGHTS_ON} && {level} > 0", "active"), (IPAD, "locked")], pick=f"{AREA_PICK} == {n}",
        bar={"pct": f"{IPAD} ? 0 : {level}",
             "color": f"{IPAD} || !({LIGHTS_ON}) ? '{DIM}' : '{accent('light')}'"},
        does=f"Tap to pick {name} for the Area dial. Lit while {name} is on, with its level along the bottom")


def zone_key(page, r, c, zone):
    """A zone. Like the switch beside it, it is green while it plays and red while it's off, whatever piece of the
    picture it sits on."""
    z, name, *_ = zone
    src = f"$(custom:z{z}_src)"
    add(page, r, c, label=name, icon=zone[4], cat="off", down=[setvar("zone_pick", z)],
        fb=[(f"{src} != 'Off'", "on"), (f"{src} == 'Off'", "active")], pick=f"{ZONE_PICK} == {z}",
        bar={"pct": f"{UNPOWERED} ? 0 : " + db_pct(ZONE_SHOWN[z], VOL_MIN, VOL_MAX),
             "color": f"{src} == 'Off' ? '{DIM}' : '{accent('power')}'"},
        does=f"Tap to pick {name} for the Zone dial and the switch beside it. Green while it plays and red while "
             "it's off, with its level along the bottom")


def zone_switch_key(page, r, c):
    """Turns the picked zone on or off. Like the audio power key, its color shows the state and its label says
    what a press does."""
    add(page, r, c, label="Turn On", icon="power", cat="off", down=[press(ZONE_SWITCH)],
        fb=[(f"{PICKED_SRC} != 'Off'", "on"), (f"{PICKED_SRC} == 'Off'", "active")],
        labels={"on": "Turn Off", "active": "Turn On"},
        sub=pick_chain(ZONE_PICK, {z: f"'{name}'" for z, name, *_ in ZONES}, "''"),
        does="Shows the picked zone's name. Green while it plays, saying Turn Off: press to turn it off. Red while "
             "it's off, saying Turn On: press to play what the other zones play, turning the audio system on "
             "if it is off")


def deck_dials(page, third="volume"):
    strip(page, 0, light_display(), "Touch strip: the All Lights level, Off, or iPad")
    dial(page, 0, "All Lights", [press(LIGHTS_TOGGLE)], [press(ALL_DOWN)], [press(ALL_UP)],
         f"Turn to dim or brighten every light, {LIGHT_STEP}% a click, more when turned quickly. "
         "Push to turn the lights off or back on", "all")
    strip(page, 1, LINEAR_DISPLAY, "Touch strip: the linear lights level")
    dial(page, 1, "Linear", [press(LIN_RESET)], [press(LIN_DOWN)], [press(LIN_UP)],
         f"Turn to set just the linear lights, {LIGHT_STEP}% a click, more when turned quickly. "
         "Push to put them back to the look", "lin")
    if third == "volume":
        strip(page, 2, VOLUME_DISPLAY, "Touch strip: what is playing and its fader level, as the Wing shows it, with "
              "the bar where the Wing's fader sits and a tick at normal. Off while nothing plays")
        dial(page, 2, "Volume", [press(VOL_RESET)], [press(VOL_DOWN)], [press(VOL_UP)],
             "Turn for the volume of whatever is playing: the auditorium feed, music, Bluetooth or the lobby stage. "
             "It moves along the Wing fader's own scale, 1 dB a click near the top, 2 dB from -10 to -30 dB and 4 dB "
             f"below, more when turned quickly, from {SRC_MIN} to {dbs(SRC_MAX)} dB. Push to put it back to normal, "
             f"{SRC_NORMAL} dB. Does nothing while the audio is off or nothing plays", "vol")
    elif third == "area":
        strip(page, 2, AREA_DISPLAY, "Touch strip: the picked area and its level")
        dial(page, 2, "Area", [press(PICKED_AREA_RESET)], [press(PICKED_AREA_DOWN)], [press(PICKED_AREA_UP)],
             f"Turn to set the picked area, {LIGHT_STEP}% a click, more when turned quickly. With the lights off, "
             "turning up brings that area on by itself. Push to put it back to the look", "area")
    elif third == "bluetooth":
        strip(page, 2, BT_DISPLAY, "Touch strip: the Bluetooth fader level, as the Wing shows it, with the bar where "
              "the Wing's fader sits and a tick at normal. Off while the audio is off")
        dial(page, 2, "Bluetooth", [press(BT_RESET)], [press(BT_DOWN)], [press(BT_UP)],
             "Turn for the Bluetooth level, playing or not, along the Wing fader's own scale like Volume. It keeps "
             f"that level until it is turned again. Push to put it back to normal, {SRC_NORMAL} dB. Does nothing while "
             "the audio is off", "bt")
    else:
        strip(page, 2, ZONE_DISPLAY, "Touch strip: the picked zone, its source and level")
        dial(page, 2, "Zone", [press(PICKED_ZONE_RESET)], [press(PICKED_ZONE_DOWN)], [press(PICKED_ZONE_UP)],
             "Turn for the picked zone's volume, 1 dB a click, more when turned quickly. Push to put it back to "
             "its normal level. Does nothing while the audio is off", "zone")
    strip(page, 3, MIC_DISPLAY, "Touch strip: the mic level, Muted, or Off while the audio is off")
    dial(page, 3, "Mics", [press(MIC_MUTE)], [press(MIC_DOWN)], [press(MIC_UP)],
         f"Turn for mic volume, along the Wing fader's own scale like Volume, from {MIC_MIN} to +{MIC_MAX} dB: 1 dB a "
         "click near the top and more lower down, more when turned quickly. Turning down past "
         f"{MIC_MIN} dB mutes the mic, and turning up from muted brings it back at {MIC_MIN} dB. Push to mute, or "
         "to unmute at the level it had. Does nothing while the audio is off", "mic")


def ipad_key(page, r, c):
    add(page, r, c, label="iPad Mode", icon="tablet", cat="ipad", labels={"active": "iPad Mode On"},
        does=f"Hold {IPAD_HOLD_MS / 1000:g} second to hand the lights to the iPad, or to take them back",
        hold=(IPAD_HOLD_MS, [press(IPAD_TOGGLE)]), fb=[(IPAD, "active")])


def tvs_power_key(page, r, c):
    """Every TV at once. Like the audio power key, its color shows the state and its label says what a press does.
    While only some TVs are on, it says how many."""
    count = f"n = {TVS_ON_COUNT};\nn > 0 && n < {len(TVS)} ? " + tmpl(X("n"), f" of {len(TVS)} on") + " : ''"
    add(page, r, c, label="Turn TVs Off", icon="tv_power", cat="off", sub=count,
        fb=[(ANY_TV, "on"), (f"!({ANY_TV})", "active")], labels={"active": "Turn TVs On"},
        down=[press(TVS_TOGGLE)],
        does="Green while any TV is on, saying Turn TVs Off, and how many are on if not all: press to turn every TV "
             "off. Red while they're all off, saying Turn TVs On: press to turn every TV on, each showing its default")


def tv_key(page, r, c, tv):
    """A TV on the TVs page. Green while it's on, with what it shows above its name, and red while it's off."""
    n, name, icon, _ = tv
    add(page, r, c, label=name, icon=icon, cat="off", down=[setpage(TV_PAGE[n])], sub=TV_SRC[n],
        fb=[(TV_ON[n], "on"), (TV_OFF[n], "active")],
        does=f"Opens the {name} TV's page. Green while it's on, with what it shows above its name, and red while it's "
             "off")


def tv_switch_key(page, r, c, tv):
    """Turns one TV on or off, from its own page. It shows that TV's icon and name, so the page says which TV it is."""
    n, name, icon, default = tv
    add(page, r, c, label="Turn Off", icon=icon, cat="off", sub=f"'{name}'",
        fb=[(TV_ON[n], "on"), (TV_OFF[n], "active")], labels={"on": "Turn Off", "active": "Turn On"},
        down=[when(TV_ON[n], [press(TV_OFF_LOC[n])], [press(TV_ON_LOC[n])])],
        does=f"Names the TV. Green while it's on, saying Turn Off: press to turn it off. Red while it's off, saying "
             f"Turn On: press to turn it on showing {default}")


def tv_content_key(page, r, c, tv, content, icon, what):
    n, name, *_ = tv
    add(page, r, c, label=content, icon=icon, cat="tv", down=[press(TV_SHOW[n][content])],
        fb=[(f"{TV_SRC[n]} == '{content}'", "active")],
        does=f"Shows {what} on the {name} TV, turning it on if it's off. Lit while it shows")


def build_pages():
    # Page 1, home
    lights_off_key(1, 0, 0)
    for n, *_ in LOOKS:
        look_key(1, 0, n, n)
    audio_power_key(1, 1, 0)
    source_key(1, 1, 1, "Auditorium", "Auditorium", "Auditorium", "church")
    source_key(1, 1, 2, "Music Inside", "Playlist", "Music", "note", cat="music")
    nav(1, 1, 3, 2, "More", "more")
    deck_dials(1)
    for col, (title, value) in enumerate(CLOSE_HINT_STRIP):  # after a tap on Lights Off, the strip says to hold it
        KEYS[f"1/2/{col}"].show = with_close_hint(KEYS[f"1/2/{col}"].show, title, value)
    # Page 2, more: the jumping-off point. Its dials match Home's
    add(2, 0, 0, label="Light Control", icon="sliders", cat="light", down=[setpage(4)], fb=[(IPAD, "locked")],
        does="Opens Light Control, to set each area of lights. Shows a lock in iPad Mode")
    nav(2, 0, 1, 5, "Audio Source", "sources", "Opens Audio Source, to choose what plays", cat="audio")
    nav(2, 0, 2, 6, "Audio Zones", "plan", "Opens Audio Zones, to turn each zone on or off and set its volume",
        cat="audio")
    add(2, 0, 3, label="Playlists", icon="playlist", cat="music", down=[setpage(3)], does="Opens Playlists",
        fb=[(ANY_PLAYLIST, "active")])
    ipad_key(*at(IPAD_KEY))
    tvs_power_key(*at(TVS_KEY))
    nav(2, 1, 2, 7, "TVs", "tvs", "Opens TVs, to turn each TV on or off and choose what it shows", cat="tv")
    nav(2, 1, 3, 1, "Home", "home")
    deck_dials(2)
    # Page 3, playlists: seven of them, and Home in the corner
    for n, name, icon in PLAYLISTS:
        add(3, *divmod(n - 1, 4), label=name, icon=icon, cat="music", down=[press(PLAYLIST_LOC[n])],
            does=f"Chooses and plays {name}. In a silent room it starts music inside",
            fb=[(f"$(custom:music_n) == {n} && ({ANY_PLAYLIST})", "active")])
    nav(3, 1, 3, 1, "Home", "home")
    deck_dials(3)
    # Page 4, light control: tap an area to pick it, then turn the Area dial
    for n, name, icon, _ in LIGHT_AREAS:
        area_key(4, *divmod(n - 1, 4), n, name, icon)
    nav(4, 1, 3, 1, "Home", "home")
    deck_dials(4, "area")
    # Page 5, audio source: the sources, lit while they play
    source_key(5, 0, 0, "Auditorium", "Auditorium", "Auditorium", "church")
    source_key(5, 0, 1, "Music Inside", "Playlist", "Music", "note", cat="music")
    source_key(5, 0, 2, "Bluetooth", "Bluetooth", "Bluetooth", "bluetooth")
    source_key(5, 0, 3, "Lobby Stage", "Lobby Stage", "Lobby Stage", "stage")
    blank(5, 1, 0)
    blank(5, 1, 1)
    nav(5, 1, 2, 2, "Back", "back", "Opens More")
    nav(5, 1, 3, 1, "Home", "home")
    deck_dials(5, "bluetooth")
    # Page 6, audio zones: tap a zone to pick it, then switch it or turn the Zone dial
    for i, zone in enumerate(ZONES):
        zone_key(6, *divmod(i, 4), zone)
    zone_switch_key(6, 1, 1)
    nav(6, 1, 2, 2, "Back", "back", "Opens More")
    nav(6, 1, 3, 1, "Home", "home")
    deck_dials(6, "zone")
    # Page 7, TVs: tap a TV to open its page. Each installed TV has its own key, and the rest stay blank
    for tv in TVS:
        tv_key(*at(TV_KEY[tv[0]]), tv)
    nav(7, 1, 3, 1, "Home", "home")
    for r, c in ((r, c) for r in range(2) for c in range(4)):
        if f"7/{r}/{c}" not in KEYS:
            blank(7, r, c)
    deck_dials(7)
    # A page for each installed TV: its switch, then what it can show
    for tv in TVS:
        p = TV_PAGE[tv[0]]
        tv_switch_key(p, 0, 0, tv)
        for i, (content, icon, what) in enumerate(TV_CONTENT, 1):
            tv_content_key(p, *divmod(i, 4), tv, content, icon, what)
        nav(p, 1, 3, 7, "Back", "back", "Opens TVs, whose last key is Home")
        deck_dials(p)


TRIGGERS = {}


def trigger(tid, name, order, enabled, event, options, actions, condition=None, does=""):
    TRIGGERS[tid] = {
        "does": does,
        "control": {
            "type": "trigger", "options": {"name": name, "enabled": enabled, "sortOrder": order},
            "actions": actions, "condition": [check(condition)] if condition else [],
            "events": [{"id": nid(), "type": event, "enabled": True, "options": options}],
            "localVariables": [],
        },
    }


def build_triggers():
    # With the audio on or starting, the startup trigger starts it again from pod 1, so the Wing gets its full boot
    # time and then every zone. With it off, it sends the pods down, which turns the Wing off too
    trigger("startup_recovery", "Startup recovery", 0, True, "startup", {"delay": 5000},
            [when(IPAD, [dmx_output(False)], [dmx_output(True), wait(DMX_START_MS), press(APPLY_FADE)]),
             press(TVS_RESEND),
             when(SWITCHED_OFF, power_down(), [setvar("audio_power", AUDIO_OFF), press(POWER_ON)])],
            does="Five seconds after Companion starts, fades the lights back to where they were, sends every TV its "
                 "state, and sends the audio power state to the Juice Goose and the speaker plugs again so they agree: "
                 "with the audio on, it starts it again from pod 1, and with it off, it sequences the pods off. "
                 "In iPad Mode, it keeps Companion's sACN stream off, so the iPad keeps the lights")
    trigger("schedule_sunday", "Schedule: Sunday arrival", 1, False, "timeofday",
            {"time": "07:30:00", "days": [0]},
            [press(LOOK_LOC[3]), press(SCENE_LOC["Auditorium"])], DECK,
            does="Off at first. Sunday 7:30: Lights 3 and the auditorium feed, unless iPad Mode is on")
    trigger("schedule_weekday", "Schedule: Weekday open", 2, False, "timeofday",
            {"time": "08:00:00", "days": [1, 2, 3, 4, 5]},
            [press(LOOK_LOC[2]), press(SCENE_LOC["Music Inside"])], DECK,
            does="Off at first. Weekdays 8:00: Lights 2 and music inside, unless iPad Mode is on")
    trigger("schedule_night", "Schedule: Night shutdown", 3, False, "timeofday",
            {"time": "22:00:00", "days": [0, 1, 2, 3, 4, 5, 6]},
            [press(CLOSE_UP)],
            does="Off at first. Nightly 22:00: Close Up, which also leaves iPad Mode so doors can't stay locked")
    still = f"!{recent(*AUDIO_DIALS)}"
    trigger("wing_refresh", "Wing refresh", 4, True, "interval", {"seconds": WING_POLL_S},
            [when(still, [*[wing_query(path) for path in WING_QUERIES], wait(WING_POLL_WAIT_MS),
                          when(still, [setexpr("wing_poll", "unixNow()")])])],
            does=f"Every {WING_POLL_S} seconds, unless an audio dial clicked in the last `turn_settle_ms`: asks the Wing "
                 "for each level and mute the panels show, waits for the answers, then sets `wing_poll`. A panel whose "
                 "dial clicked before that goes back to showing the Wing, so changes made on the Wing show up even if "
                 "the Wing's own report of them was missed")
    booted = (f"$(custom:audio_power) == {AUDIO_BOOTING} && "
              f"unixNow() - $(custom:audio_on_ms) >= {WING_BOOT_S * 1000}")
    trigger("audio_start", "Audio starting", 5, True, "interval", {"seconds": 1},
            [when(booted, [setvar("audio_power", AUDIO_AMPS), press(POWER_READY)])],
            does=f"Every second: once the Wing has had {WING_BOOT_S} seconds since Turn Audio On turned on pod 1, marks "
                 "the amplifiers coming on and runs Power Ready. Turn Audio On pressed again while the Wing boots "
                 "doesn't restart the count, and Turn Audio Off stops it")
    trigger("key_pressed", "Key pressed", 6, True, "button_press", {}, [setexpr("last_press", "unixNow()")],
            does="On any key press or dial push, on any station, notes the time in `last_press`, for Return to Home. "
                 "A dial's turns note theirs in `turn_ms`")
    idle = f"unixNow() - max($(custom:last_press), $(custom:turn_ms)) >= {HOME_AFTER_S * 1000}"
    trigger("return_home", "Return to Home", 7, True, "interval", {"seconds": HOME_CHECK_S},
            [when(f"$(internal:{group_page_var(gid)}) != 1 && {idle}", [action("internal", "set_page", surfaceId=gid,
                                                                                page=1)])
             for gid in SURFACE_GROUPS],
            does=f"Every {HOME_CHECK_S} seconds: once no key or dial has been touched on any station for "
                 f"{HOME_AFTER_S} seconds, sends each station that's on another page back to Home")


LEVEL_NAMES ={"linear": "linear lights", **{slug(name): name for _, name, *_ in LIGHT_AREAS}}
VARIABLES = {  # name: (description, default)
    "light_mode": ("deck, or ipad while the iPad has the lights", "deck"),
    "lt_look": ("Number of the current look", "2"),
    "lt_all": ("All Lights level, 0 to 100. 0 is off", "0"),
    "lt_linear": ("Linear lights level, 0 to 100", "65"),
    **{f"lt_{slug(name)}": (f"{name} level, 0 to 100", "65") for _, name, *_ in LIGHT_AREAS},
    "lt_pick": (f"The light area Light Control's dial sets, 1 to {len(LIGHT_AREAS)}", "1"),
    **{f"look{n}_{g}": (f"Lights {n} {LEVEL_NAMES[g]} level, saved by its Save block, 22/0/{n + 4}",
                        str(lin if g == "linear" else level))
       for n, lin, level in LOOKS for g in LIGHT_LEVELS},
    "lt_saved": ("Look just saved, shown on its key for two seconds", "0"),
    "dmx_cmd": ("Every DMX channel's value from channel 1, last sent to the Lobby sACN DMX Gateway", ""),
    **{var: (f"{title.title()} fader in dB, kept in step with the Wing", str(SRC_NORMAL))
       for _, _, var, title, _ in VOLUME_SOURCES},
    **{f"z{z}_level": (f"{name} fader in dB, kept in step with the Wing", str(db)) for z, name, _, db, _ in ZONES},
    "mic_level": ("Mic channel fader in dB, kept in step with the Wing", str(MIC_START)),
    "mic_muted": ("1 while the mics are muted", "0"),
    "music_n": ("Number of the chosen playlist", "1"),
    "music_name": ("Name of the chosen playlist", "Morning"),
    "music_root": ("Where VLC finds the playlist folders on the Companion Mini PC, one folder a playlist named as on its key", MUSIC_ROOT),
    **{f"z{z}_src": (f"{name} source, or Off", "Off") for z, name, *_ in ZONES},
    "zone_pick": (f"The zone Audio Zones' dial and switch work on, 1 to {len(ZONES)}", "1"),
    "audio_last": ("The source last played, which a zone turned on from silence plays", "Playlist"),
    "audio_power": ("1 while the audio system is on, 0 while it is off, 2 while the Wing boots and 3 while the "
                    "amplifiers come on", "0"),
    "audio_on_ms": ("When Turn Audio On last turned on pod 1, from unixNow(), in ms", "0"),
    "last_press": ("When a key or dial was last pressed on any station, from unixNow(), in ms", "0"),
    "close_hint": (f"1 for {HINT_MS // 1000} seconds after a tap on Lights Off, while Home shows how to close up", "0"),
    "close_hint_ms": ("When Lights Off was last tapped, from unixNow(), in ms", "0"),
    "closed_up": (f"1 for {SAVED_MS // 1000} seconds after a hold on Lights Off closed everything up, shown on the key",
                  "0"),
    **{f"tv{n}_src": (f"What the {name} TV shows, or Off", "Off") for n, name, *_ in TVS},
    **{var: (f"ATEM source number the TVs get for {c}, such as 10010 for M/E 1 Program", number)
       for c, (var, number, _) in ATEM_SOURCES.items()},
    "turn_fast_ms": (f"Dial clicks closer together than this, in ms, move {TURN_FAST} steps each. 0 turns it off",
                     str(TURN_FAST_MS)),
    "turn_medium_ms": (f"Dial clicks closer together than this, in ms, move {TURN_MEDIUM} steps each. 0 turns it off",
                       str(TURN_MEDIUM_MS)),
    "turn_settle_ms": ("The Wing refresh waits until no audio dial has clicked for this many ms. Until it runs, a "
                       "turning dial and its panel use Companion's copy of the level, since the Wing's report lags a "
                       "turn", str(TURN_SETTLE_MS)),
    "wing_poll": ("When the Wing refresh last asked the Wing for its levels, in ms. A panel shows Companion's copy "
                  "while its dial has clicked since then", "0"),
    "turn_n": ("Steps for the dial click being handled, worked out from how fast it turned", "1"),
    "turn_held": ("1 when the dial click being handled carries on a turn of the same dial, one the Wing refresh "
                  "hasn't run since", "0"),
    "turn_ms": ("When a dial last clicked, in ms", "0"),
    "turn_key": ("Which dial last clicked, and which way", ""),
}
PERSIST_OFF = {"lt_saved", "close_hint", "close_hint_ms", "closed_up", "turn_n", "turn_held", "turn_ms", "turn_key", "wing_poll"}
WING_QUERIES = ([f"/ch/{MIC_CH}/fdr", f"/ch/{MIC_CH}/mute"] + [f"{sel}/fdr" for _, sel, *_ in VOLUME_SOURCES]
                + [f"/mtx/{mx}/fdr" for _, _, mx, *_ in ZONES])  # what the Wing refresh asks for: what the panels show
WING_VARIABLES = ({f"mtx{mx}_level" for _, _, mx, *_ in ZONES} | {f"ch{MIC_CH}_level", f"ch{MIC_CH}_mute"}
                  | {f"{sel.strip('/').replace('/', '')}_level" for _, sel, *_ in VOLUME_SOURCES})


# ---------------------------------------------------------------- artwork
_S = 'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"'
def stroke(width):
    return _S.replace('stroke-width="1.8"', f'stroke-width="{width}"')


_BULB = "M9.5 18h5M10.5 21h3M12 3a6 6 0 0 0-3.6 10.8c.7.6 1.1 1.3 1.1 2.2h5c0-.9.4-1.6 1.1-2.2A6 6 0 0 0 12 3z"
_SPEAKER = "M3.5 9.5v5H7l4.5 4v-13L7 9.5z"


def _rays(cx, cy, r1, r2, count=8):
    out = []
    for i in range(count):
        a = i * 2 * math.pi / count
        out.append(f"M{cx + r1 * math.sin(a):.2f} {cy - r1 * math.cos(a):.2f}"
                   f"L{cx + r2 * math.sin(a):.2f} {cy - r2 * math.cos(a):.2f}")
    return "".join(out)


def _level(n):
    """A bulb that fills and throws more, longer rays as the level rises."""
    glass = ("M12 7.4a5 5 0 0 0-3 9c.6.5.9 1.1.9 1.8h4.2c0-.7.3-1.3.9-1.8a5 5 0 0 0-3-9z")
    bulb = (f'<path d="{glass}" fill="currentColor" fill-opacity="{0.12 + 0.28 * n:.2f}"/>'
            '<path d="M9.9 20.6h4.2M10.7 23h2.6"/>')
    angles = {1: [-45, 0, 45], 2: [-70, -35, 0, 35, 70], 3: [-90, -60, -30, 0, 30, 60, 90]}[n]
    reach = {1: 1.6, 2: 2.3, 3: 3.0}[n]
    rays = ""
    for deg in angles:
        a = math.radians(deg)
        r1, r2 = 6.6, 6.6 + reach
        rays += (f"M{12 + r1 * math.sin(a):.2f} {12.4 - r1 * math.cos(a):.2f}"
                 f"L{12 + r2 * math.sin(a):.2f} {12.4 - r2 * math.cos(a):.2f}")
    return bulb + f'<path d="{rays}"/>'


def _sun_small(cx):
    return f'<circle cx="{cx}" cy="12" r="3"/><path d="{_rays(cx, 12, 5, 7)}"/>'


GLYPHS = {
    "level1": _level(1), "level2": _level(2), "level3": _level(3),
    "bulb": f'<path d="{_BULB}"/>',
    "bulb_off": f'<path d="{_BULB}" stroke-opacity=".75"/><path d="M4 3.5 20 19.5"/>',
    "linear": '<rect x="3" y="5" width="18" height="4" rx="2"/><path d="M6.5 12.5 5 17M12 12.5V18M17.5 12.5 19 17"/>',
    "dimmer": _sun_small(9) + '<path d="M16.5 12h5"/>',
    "brighter": _sun_small(9) + '<path d="M16.5 12h5M19 9.5v5"/>',
    "speaker": f'<path d="{_SPEAKER}M15 9a4 4 0 0 1 0 6M17.5 6.5a7.5 7.5 0 0 1 0 11"/>',
    "mute": f'<path d="{_SPEAKER}M15.5 9.5l5 5M20.5 9.5l-5 5"/>',
    "power": '<path d="M12 3v8.5M6.6 6.2a8 8 0 1 0 10.8 0"/>',
    "quieter": f'<path d="{_SPEAKER}M15.5 12h5"/>',
    "louder": f'<path d="{_SPEAKER}M15.5 12h5M18 9.5v5"/>',
    "note": '<path d="M9 18V6l11-2v12"/><circle cx="6" cy="18" r="3"/><circle cx="17" cy="16" r="3"/>',
    "playlist": '<path d="M3.5 6h11M3.5 11h11M3.5 16h6M19 7v9.5"/><circle cx="16.5" cy="17" r="2.5"/><path d="M19 7l2.5-1"/>',
    "church": '<path d="M12 2v5M10 4h4M12 7l7 5v9H5v-9zM10 21v-5a2 2 0 0 1 4 0v5"/>',
    "bluetooth": '<path d="M7 7l10 10-5 5V2l5 5L7 17"/>',
    "mic": '<rect x="9" y="3" width="6" height="12" rx="3"/><path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3M9 21h6"/>',
    "broadcast": '<path d="M12 12v.01M8.5 8.5a5 5 0 0 0 0 7M15.5 8.5a5 5 0 0 1 0 7M5.6 5.6a9 9 0 0 0 0 12.8M18.4 5.6a9 9 0 0 1 0 12.8"/>',
    "home": '<path d="M3 11.5 12 4l9 7.5M5.5 10v10h13V10M10 20v-6h4v6"/>',
    "more": '<circle cx="5.5" cy="12" r="1.7" fill="currentColor"/><circle cx="12" cy="12" r="1.7" fill="currentColor"/>'
            '<circle cx="18.5" cy="12" r="1.7" fill="currentColor"/>',
    "back": '<path d="M10 6l-6 6 6 6M4 12h16"/>',
    "prev": '<path d="M15 5l-7 7 7 7"/>',
    "next": '<path d="M9 5l7 7-7 7"/>',
    "sliders": '<path d="M6 4v6M6 14v6M12 4v2M12 10v10M18 4v10M18 18v2M3.5 12h5M9.5 8h5M15.5 16h5"/>',
    "tablet": '<rect x="5" y="2.5" width="14" height="19" rx="2.5"/><path d="M11 18.5h2"/>',
    "closeup": '<path d="M13 21V3H4v18M2 21h13M10 12v.01M16 12h6M19 9l3 3-3 3"/>',
    "sunrise": '<path d="M3 19h18M7 19a5 5 0 0 1 10 0M12 6v3M5 11.5l2 2M19 11.5l-2 2M12 3.5l-2 2M12 3.5l2 2"/>',
    "sunset": '<path d="M3 19h18M7 19a5 5 0 0 1 10 0M12 3v6M9 6.5 12 9.5 15 6.5M5 12.5l2 2M19 12.5l-2 2"/>',
    "calendar": '<rect x="3.5" y="5" width="17" height="15.5" rx="2.5"/><path d="M3.5 10h17M8 3v4M16 3v4M8 14h2M14 14h2"/>',
    "star": '<path d="M12 3l2.7 5.9 6.3.8-4.6 4.4 1.2 6.4L12 17l-5.6 3.5 1.2-6.4L3 9.7l6.3-.8z"/>',
    "tree": '<path d="M12 3l5.5 7H15l4 6H5l4-6H6.5zM12 16v5"/>',
    "soffit": '<path d="M2 12 12 4l10 8M5 14.5h14M9 14.5v2a3 3 0 0 0 6 0v-2"/>',
    "restroom": '<circle cx="7" cy="5" r="2"/><path d="M7 8.5v6.5M4.5 11h5M7 15l-2 6M7 15l2 6M12 3v18"/>'
                '<circle cx="17" cy="5" r="2"/><path d="M17 8.5 14 16h6zM15.5 16v5M18.5 16v5"/>',
    "door": '<path d="M6 21V3h12v18M3 21h18M14.5 12v.01"/>',
    "lock": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
    "cup": '<path d="M4.5 9.5h11.5v4a5.5 5.5 0 0 1-5.5 5.5h-.5a5.5 5.5 0 0 1-5.5-5.5z"/>'
           '<path d="M16 11h1.2a2.6 2.6 0 0 1 0 5.2H15.6M8.5 3.2c-.9 1.1.9 2.1 0 3.4M12 3.2c-.9 1.1.9 2.1 0 3.4'
           'M3.5 21.5h14"/>',
    "chandelier": '<path d="M12 2.5V7.5M4 9.5c0 3.5 3.5 5 8 5s8-1.5 8-5M8 9.5c0 2.2 1.8 3.2 4 3.2s4-1 4-3.2M12 7.5v10'
                  'M4 9.5V8M8 9.5V8M16 9.5V8M20 9.5V8M10.8 19.4 12 21.5l1.2-2.1z"/>'
                  '<path d="M4 4.6c-.9 1-.9 1.9 0 2.6.9-.7.9-1.6 0-2.6zM8 4.6c-.9 1-.9 1.9 0 2.6.9-.7.9-1.6 0-2.6zM16 4.6c-.9 1-.9 1.9 0 2.6.9-.7.9-1.6 0-2.6zM20 4.6c-.9 1-.9 1.9 0 2.6.9-.7.9-1.6 0-2.6z" fill="currentColor"/>',
    "hall": '<path d="M5 21V10a7 7 0 0 1 14 0v11M9.5 21v-6a2.5 2.5 0 0 1 5 0v6M2.5 21h19"/>',
    "sconce": '<rect x="3" y="6" width="3.2" height="12.5" rx="1.6"/><path d="M6.2 15.5c5 0 7.3-1.5 7.3-4.6'
              'M10 10.9h7M13.5 10.9V7.4"/>'
              '<path d="M13.5 3.2c-.9 1-.9 1.9 0 2.6.9-.7.9-1.6 0-2.6z" fill="currentColor"/>',
    "flame": '<path d="M12 2.8c.6 3.2 5.2 5.3 5.2 10.4a5.2 5.2 0 0 1-10.4 0c0-2.4 1.2-3.8 2.1-5 .3 1.9 1.3 2.7 2 2.9'
             '-.3-2.6-.2-5.2 1.1-8.3z"/><path d="M3.5 21.5h17"/>',
    "lamppost": '<path d="M12 21.5V10.5M9 21.5h6M8.5 10.5h7M9.5 10.5l-1.2-5.5h7.4l-1.2 5.5M12 5V3"/>'
                '<path d="M4.8 7.6h1.6M17.6 7.6h1.6M5.6 3.6l1.2 1M18.4 3.6l-1.2 1"/>',
    "lobby": '<path d="M5 11V8.5A2.5 2.5 0 0 1 7.5 6h9A2.5 2.5 0 0 1 19 8.5V11"/>'
             '<path d="M3 12.6a1.8 1.8 0 0 1 3.6 0V15h10.8v-2.4a1.8 1.8 0 0 1 3.6 0V18.5H3zM5 18.5v2M19 18.5v2"/>',
    "entry": '<path d="M1.5 9.5h21L18 4.5H6z" fill="currentColor"/>'  # the overhang, with the covered space shaded
             '<path d="M4.5 9.5h15V21h-15z" fill="currentColor" fill-opacity=".22" stroke="none"/>'
             '<path d="M8.5 21v-8.5h7V21M12 12.5V21M1.5 21h21"/>',
    "north": '<path d="M3.5 21V5.5h9.5V21M1.5 21h13.5M10.4 13v.01M19 20V4M16 7l3-3 3 3"/>',
    "stage": '<g transform="rotate(32 12 12) translate(12 12) scale(1.16) translate(-12 -12)"><path d="M9.4 10.6C7.4 10.6 7 12.8 8.2 14.2 6 15 5.6 17.4 6.6 19.2C7.6 21 10 21.6 12 21.6s4.4-.6 5.4-2.4c1-1.8.6-4.2-1.6-5C17 12.8 16.6 10.6 14.6 10.6c-1 0-2 .4-2.6.4s-1.6-.4-2.6-.4z"/>'
             '<path d="M12 11V3.2M10.6 19.2h2.8M10.8 2.2h2.4"/><circle cx="12" cy="16.4" r="1.6"/></g>',
    "sources": '<circle cx="5" cy="5.5" r="2"/><circle cx="5" cy="12" r="2"/><circle cx="5" cy="18.5" r="2"/>'
               '<path d="M7 5.5c4.5 0 4.5 6.5 9 6.5M7 18.5c4.5 0 4.5-6.5 9-6.5M7 12h9.5M16.5 8.5 20 12l-3.5 3.5"/>',
    "waves": '<path d="M2.5 8.5c2.4-1.8 4.8-1.8 7.2 0s4.8 1.8 7.2 0 3.3-1.3 4.6-1M2.5 13c2.4-1.8 4.8-1.8 7.2 0'
             's4.8 1.8 7.2 0 3.3-1.3 4.6-1M2.5 17.5c2.4-1.8 4.8-1.8 7.2 0s4.8 1.8 7.2 0 3.3-1.3 4.6-1"/>',
    "headphones": '<path d="M3.5 15.5V12a8.5 8.5 0 0 1 17 0v3.5"/><rect x="2.5" y="14" width="4.5" height="7" rx="2"/>'
                  '<rect x="17" y="14" width="4.5" height="7" rx="2"/>',
    "bolt": '<path d="M13.5 2.5 5 13.5h6.5l-1 8 8.5-11h-6.5z"/>',
    "plan": '<rect x="3" y="3.5" width="18" height="17" rx="2"/><path d="M12 3.5V10M3 12.5h5.5M12 14.5v6M15.5 12.5H21"/>',
    "check": '<circle cx="12" cy="12" r="9"/><path d="M7.5 12.5l3 3 6-6.5"/>',
    # Rooms that only appear on a TV's screen
    "chef": '<path d="M7 20.5h10M7 17h10M7 20.5v-6.3A4.2 4.2 0 0 1 6.6 6a5.6 5.6 0 0 1 10.8 0 4.2 4.2 0 0 1-.4 8.2'
            'v6.3"/>',
    # Two people across a table
    "meeting": '<circle cx="6.5" cy="6.2" r="2.6"/><circle cx="17.5" cy="6.2" r="2.6"/>'
               '<path d="M2.2 14a4.3 4.3 0 0 1 8.6 0M13.2 14a4.3 4.3 0 0 1 8.6 0M1.5 14.5h21M5 14.5v6M19 14.5v6"/>',
    # Stage curtains drawn back
    "curtains": '<path d="M3.5 3.5v17h3.6c-1-3.3-.6-5.8 1.6-8.1 1.8-1.9 2.2-5.3 1.8-8.9zM20.5 3.5v17h-3.6'
                'c1-3.3.6-5.8-1.6-8.1-1.8-1.9-2.2-5.3-1.8-8.9z" fill="currentColor" fill-opacity=".3"/>'
                '<path d="M2 3.5h20"/>',
    # What a TV shows
    "stream": '<path d="M10 8.6v6.8l5.6-3.4z" fill="currentColor"/><path d="M7.4 7.4a6.5 6.5 0 0 0 0 9.2'
              'M16.6 7.4a6.5 6.5 0 0 1 0 9.2M4.6 4.6a10.5 10.5 0 0 0 0 14.8M19.4 4.6a10.5 10.5 0 0 1 0 14.8"/>',
    "megaphone": '<path d="M3 10v4a1 1 0 0 0 1 1h2.8l9.7 4.6V4.4L6.8 9H4a1 1 0 0 0-1 1z"/>'
                 '<path d="M6.8 9v6M8 15.2l1.4 4.7a1 1 0 0 0 1 .7h1.2a.8.8 0 0 0 .8-1l-1.2-4.2'
                 'M19.5 9.3a3.6 3.6 0 0 1 0 5.4"/>',
    "sparkle": '<path d="M10 4.5Q10.9 12.1 18 13Q10.9 13.9 10 21.5Q9.1 13.9 2 13Q9.1 12.1 10 4.5z" '
               'fill="currentColor" fill-opacity=".22"/>'
               '<path d="M18.5 2.2Q18.8 5.2 21.8 5.5Q18.8 5.8 18.5 8.8Q18.2 5.8 15.2 5.5Q18.2 5.2 18.5 2.2z" '
               'fill="currentColor"/>',
    "usb": '<path d="M7.5 10h9v9.5a2.2 2.2 0 0 1-2.2 2.2H9.7a2.2 2.2 0 0 1-2.2-2.2zM9.3 10V3h5.4v7"/>'
           '<path d="M10.6 5.2h1v1.6h-1zM12.4 5.2h1v1.6h-1z" fill="currentColor" stroke-width=".8"/>'
           '<circle cx="12" cy="18" r="1.1"/>',
    "hdmi": '<path d="M7 3h10v3.6l-1.7 2.1H8.7L7 6.6z"/><path d="M9.3 5.2h5.4"/>'
            '<path d="M5.5 8.7h13v6.3a2.2 2.2 0 0 1-2.2 2.2H7.7A2.2 2.2 0 0 1 5.5 15zM12 17.2v4.3M9.5 11.5v2.5'
            'M12 11.5v2.5M14.5 11.5v2.5"/>',
    # A BNC plug, the round bayonet connector on an SDI cable: pin, sleeve, knurled ring, boot and cable
    "bnc": '<path d="M12 2.4v3.2"/><rect x="9" y="5.6" width="6" height="5.8" rx=".9"/>'
           '<path d="M7.2 11.4h9.6v3.8H7.2zM10.4 11.4v3.8M13.6 11.4v3.8"/>'
           '<path d="M9.4 15.2h5.2l-1 3.6h-3.2zM12 18.8v2.8"/>',
}
_TV = ('<rect x=".6" y="1.6" width="22.8" height="17" rx="2.4" fill="currentColor" fill-opacity=".14" stroke="none"/>'
       '<rect x=".6" y="1.6" width="22.8" height="17" rx="2.4" stroke-width="1.6"/>'
       '<path d="M8.5 22.3h7M12 18.6v3.7" stroke-width="1.6"/>')


def _on_screen(inner, scale=0.58):
    """A TV with a smaller glyph filling its screen, so each TV's key shows the room the TV is in."""
    tx, ty = 12 - 12 * scale, 10.1 - 12 * scale
    return (_TV + f'<g transform="translate({tx:.2f} {ty:.2f}) scale({scale})" stroke-width="{1.45 / scale:.2f}">'
            f'{inner}</g>')


GLYPHS.update({
    "tv_lobby": _on_screen(GLYPHS["lobby"]),
    # The lobby's sofa, with an arrow to its right
    "tv_lobby_right": _on_screen(f'<g transform="translate(-3.2 1.4) scale(.86)">{GLYPHS["lobby"]}</g>'
                                 '<path d="M17 12.6h6M20.2 9.6l3 3-3 3"/>', 0.6),
    "tv_cafe": _on_screen(GLYPHS["cup"]),
    "tv_kitchen": _on_screen(GLYPHS["chef"]),
    "tv_meeting": _on_screen(GLYPHS["meeting"]),
    # The stage curtains, with an arrow to the side the TV is on
    "tv_stage_right": _on_screen(f'<g transform="translate(-3.2 1.4) scale(.86)">{GLYPHS["curtains"]}</g>'
                                 '<path d="M17 12.6h6M20.2 9.6l3 3-3 3"/>', 0.6),
    "tv_stage_left": _on_screen(f'<g transform="translate(6.56 1.4) scale(.86)">{GLYPHS["curtains"]}</g>'
                                '<path d="M7 12.6H1M3.8 9.6l-3 3 3 3"/>', 0.6),
    "tv_mission": _on_screen(GLYPHS["church"]),
    "tv_mantle": _on_screen(GLYPHS["flame"]),
    "tv_power": _on_screen(GLYPHS["power"], 0.52),
    # Two screens, for the key that opens TVs
    "tvs": ('<path d="M6 6.8V6a1.5 1.5 0 0 1 1.5-1.5h12A1.5 1.5 0 0 1 21 6v7.5a1.5 1.5 0 0 1-1.5 1.5H17.5"/>'
            '<rect x="2.5" y="7.5" width="15" height="10.5" rx="1.6" fill="currentColor" fill-opacity=".14" '
            'stroke="none"/><rect x="2.5" y="7.5" width="15" height="10.5" rx="1.6"/>'
            '<path d="M7 21h6M10 18v3"/>'),
})

SVG = 'xmlns="http://www.w3.org/2000/svg"'


# ---------------------------------------------------------------- pictures
# Every page shows one picture across its eight keys, cut into a piece per key, and its touch strip is a lake
# below, reflecting the sky. Home is dawn, the sun cresting a ridge: over the lights row the sky brightens from
# Lights Off, under the moon, to Lights 3, nearest the sun. More, Playlists and the audio pages are dusk, with the
# sun setting on the other side, and Light Control is night under the northern lights, so each part of the deck is
# easy to tell apart. A key that is on glows in its own color over its piece of the picture, with a bright ring,
# so what is on still reads at a glance. A picked key shows a white ring.
KEY_PX = 144
KEY_GAP = 48  # the bezel between two keys, in key pixels, so the picture lines up across it: 144 x gap / key width
SCENE_W, SCENE_H = 4 * KEY_PX + 3 * KEY_GAP, 2 * KEY_PX + KEY_GAP
LOW = KEY_PX + KEY_GAP  # top of the audio row
STRIP_W, STRIP_H = 800, 100
SUN_X, SUN_Y, SUN_R = 3 * LOW + 104, LOW + 46, 30
MOON_X, MOON_Y = 24, 28
# Ridge lines as (fraction across, pixels below the top of the bottom row)
FAR_RIDGE = [(-.02, 40), (.06, 24), (.15, 9), (.25, 22), (.36, 5), (.47, 20), (.58, 30), (.7, 24), (.82, 32),
             (SUN_X / SCENE_W, 30), (1.02, 38)]
MID_RIDGE = [(-.02, 72), (.08, 60), (.2, 78), (.32, 62), (.44, 76), (.56, 58), (.68, 72), (.8, 64), (.92, 80),
             (1.02, 70)]
NEAR_RIDGE = [(-.02, 114), (.1, 102), (.24, 120), (.38, 106), (.52, 122), (.66, 104), (.8, 118), (.94, 108),
              (1.02, 114)]


@dataclass(frozen=True)
class Picture:
    sky: tuple            # (offset, color) across the sky, left to right before any mirroring
    far: tuple            # each ridge's top and bottom color
    mid: tuple
    near: tuple
    rim: str              # the light catching the ridge tops
    sun: bool = True      # a sun behind the ridge on the right, with its glow and rays. Without it, the moon lights it
    mirror: bool = False  # flips the picture, so the sun sets on the left
    aurora: bool = False  # the northern lights over the keys


PICTURES = {
    "dawn": Picture(sky=((0, "#0a1442"), (.2, "#172b80"), (.42, "#4234a6"), (.6, "#93399c"), (.76, "#dc4f72"),
                         (.89, "#ff8650"), (1, "#ffb65a")),
                    far=("#6d3f92", "#32286c"), mid=("#2c3c8e", "#1a2460"), near=("#132052", "#0a1030"),
                    rim="#ffe0a0"),
    "dusk": Picture(sky=((0, "#081c36"), (.22, "#123a66"), (.45, "#3d4592"), (.64, "#9a4a96"), (.8, "#ea6a78"),
                         (.92, "#ff9c68"), (1, "#ffc477")),
                    far=("#40508e", "#232c60"), mid=("#1d4a74", "#132f4c"), near=("#0d2436", "#07141f"),
                    rim="#ffd6a0", mirror=True),
    "night": Picture(sky=((0, "#16306a"), (.45, "#0b1a46"), (1, "#050b24")),
                     far=("#1f2d62", "#121b40"), mid=("#122050", "#0a1332"), near=("#081028", "#040818"),
                     rim="#b4ccff", sun=False, aurora=True),
    # The blue hour, the last of the light a teal glow on the horizon, for the TV pages
    "twilight": Picture(sky=((0, "#0b1336"), (.3, "#172b5e"), (.58, "#1f4a7c"), (.8, "#2a7690"), (1, "#4fb0a8")),
                        far=("#255070", "#15304c"), mid=("#173c5a", "#0c243a"), near=("#0a1c2e", "#050e1a"),
                        rim="#a6f2e2", sun=False),
}
PAGE_PICTURE = {1: "dawn", 2: "dusk", 3: "dusk", 4: "night", 5: "dusk", 6: "dusk", 7: "twilight",
                **{p: "twilight" for p in TV_PAGE.values()}}


def _smooth(ridge):
    """A smooth ridge line through its points, as SVG path data."""
    points = [(round(f * SCENE_W, 1), LOW + dy) for f, dy in ridge]
    d = f"M{points[0][0]} {points[0][1]}"
    for (x1, y1), (x2, y2) in zip(points[1:], points[2:]):
        d += f"Q{x1} {y1} {(x1 + x2) / 2:g} {(y1 + y2) / 2:g}"
    return d + f"L{points[-1][0]} {points[-1][1]}"


def _stops(stops, darken=0.0):
    return "".join(f'<stop offset="{o}" stop-color="{mix(c, "#000000", darken)}"/>' for o, c in stops)


def _stars(pic):
    """Stars, thinning out toward the sun, the same every build."""
    out, seed = [], 11
    reach = SCENE_W * (0.6 if pic.sun else 1.02)

    def rnd():
        nonlocal seed
        seed = (seed * 1103515245 + 12345) % 2 ** 31
        return seed / 2 ** 31
    for _ in range(80 if pic.sun else 110):
        x, y = rnd() * reach, rnd() * (LOW - 20)
        fade = max(0.0, 1 - x / reach) ** 1.3 if pic.sun else 0.75
        if fade > 0.05:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{0.7 + rnd() * 1.1:.2f}" fill="#fff" '
                       f'fill-opacity="{fade * (0.45 + rnd() * 0.55):.2f}"/>')
    twinkles = [(118, 24, 5), (22, 120, 4), (LOW + 26, 30, 4.5), (LOW + 120, 112, 3.5)]
    if not pic.sun:
        twinkles += [(2 * LOW + 40, 22, 4.5), (2 * LOW + 118, 96, 3.5), (3 * LOW + 30, 64, 4), (3 * LOW + 124, 18, 5)]
    for x, y, r in twinkles:
        out.append(f'<path d="M{x} {y - r}Q{x} {y} {x + r} {y}Q{x} {y} {x} {y + r}Q{x} {y} {x - r} {y}Q{x} {y} '
                   f'{x} {y - r}z" fill="#fff" fill-opacity=".9"/>')
    return "".join(out)


def _rays():
    """Soft beams fanning up and left from the sun, behind the ridge."""
    out = []
    for deg, width in ((-82, 2.2), (-68, 1.4), (-55, 2.8), (-41, 1.6), (-29, 2.4), (-17, 1.3), (-7, 2)):
        pts = []
        for a in (deg - width, deg + width):
            rad = math.radians(a - 90)
            pts.append(f"{SUN_X + 1200 * math.cos(rad):.0f} {SUN_Y + 1200 * math.sin(rad):.0f}")
        out.append(f"M{SUN_X} {SUN_Y}L{pts[0]}L{pts[1]}Z")
    return f'<path d="{"".join(out)}" fill="url(#rays)"/>'


def _aurora():
    bands = (f"M-20 96C{SCENE_W * .18:.0f} 40 {SCENE_W * .34:.0f} 128 {SCENE_W * .52:.0f} 70"
             f"S{SCENE_W * .86:.0f} 30 {SCENE_W + 20} 84",
             f"M-20 132C{SCENE_W * .2:.0f} 96 {SCENE_W * .4:.0f} 164 {SCENE_W * .6:.0f} 112"
             f"S{SCENE_W * .9:.0f} 92 {SCENE_W + 20} 128")
    return (f'<g filter="url(#aurblur)"><path d="{bands[0]}" fill="none" stroke="url(#aur)" stroke-width="34" '
            f'stroke-opacity=".5"/><path d="{bands[1]}" fill="none" stroke="url(#aur)" stroke-width="18" '
            f'stroke-opacity=".32"/></g>')


def scene_defs(pic):
    light = f'gradientUnits="userSpaceOnUse" cx="{SUN_X}" cy="{SUN_Y}"'

    def v(gid, y1, top, bottom):
        return (f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="0" y1="{y1}" x2="0" y2="{SCENE_H}">'
                f'<stop offset="0" stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/></linearGradient>')
    rim = ('<stop offset=".2" stop-color="{0}" stop-opacity="0"/><stop offset=".9" stop-color="{0}" '
           'stop-opacity="1"/>' if pic.sun else
           '<stop offset="0" stop-color="{0}" stop-opacity=".75"/><stop offset=".7" stop-color="{0}" '
           'stop-opacity=".1"/>').format(pic.rim)
    out = (
        f'<linearGradient id="sky" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{SCENE_W}" y2="0">'
        f'{_stops(pic.sky)}</linearGradient>'
        f'<linearGradient id="night" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="{LOW}">'
        '<stop offset="0" stop-color="#050720" stop-opacity=".5"/>'
        '<stop offset="1" stop-color="#050720" stop-opacity="0"/></linearGradient>'
        + v("far", LOW, *pic.far) + v("mid", LOW + 55, *pic.mid) + v("near", LOW + 100, *pic.near) +
        f'<linearGradient id="rim" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{SCENE_W}" y2="0">{rim}'
        '</linearGradient>'
        f'<mask id="moon"><circle cx="{MOON_X}" cy="{MOON_Y}" r="12" fill="#fff"/>'
        f'<circle cx="{MOON_X + 6}" cy="{MOON_Y - 5}" r="10.5" fill="#000"/></mask>'
        '<filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6"/></filter>'
        f'<radialGradient id="moonglow" gradientUnits="userSpaceOnUse" cx="{MOON_X}" cy="{MOON_Y}" r="260">'
        '<stop offset="0" stop-color="#c9dcff" stop-opacity=".35"/><stop offset="1" stop-color="#c9dcff" '
        'stop-opacity="0"/></radialGradient>'
    )
    if pic.sun:
        out += (
            f'<radialGradient id="sunglow" {light} r="{SCENE_W * 0.62:.0f}">'
            '<stop offset="0" stop-color="#fff2c0"/><stop offset=".08" stop-color="#ffd27a" stop-opacity=".9"/>'
            '<stop offset=".25" stop-color="#ff9a52" stop-opacity=".5"/><stop offset=".55" stop-color="#e2507a" '
            'stop-opacity=".16"/><stop offset="1" stop-color="#e2507a" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="rays" {light} r="{SCENE_W}"><stop offset="0" stop-color="#fff4d6" '
            'stop-opacity=".3"/><stop offset=".7" stop-color="#fff4d6" stop-opacity=".06"/><stop offset="1" '
            'stop-color="#fff4d6" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="haze" {light} r="{SCENE_W * 0.45:.0f}">'
            '<stop offset="0" stop-color="#ffb070" stop-opacity=".6"/><stop offset=".5" stop-color="#e0607a" '
            'stop-opacity=".18"/><stop offset="1" stop-color="#e0607a" stop-opacity="0"/></radialGradient>')
    if pic.aurora:
        out += (f'<linearGradient id="aur" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{SCENE_W}" y2="0">'
                '<stop offset="0" stop-color="#36e0b0"/><stop offset=".45" stop-color="#3fd6c2"/>'
                '<stop offset=".75" stop-color="#7a7bff"/><stop offset="1" stop-color="#b56bff"/></linearGradient>'
                '<filter id="aurblur" x="-20%" y="-80%" width="140%" height="260%">'
                '<feGaussianBlur stdDeviation="9"/></filter>')
    return out


def scene_body(pic):
    def ridge(pts, fill):
        return f'<path d="{_smooth(pts)}V{SCENE_H + 10}H-10Z" fill="{fill}"/>'
    full = f'x="-10" y="-10" width="{SCENE_W + 20}" height="{SCENE_H + 20}"'
    moon_r = 12 if pic.sun else 13
    body = f'<rect {full} fill="url(#sky)"/><rect {full} fill="url(#night)"/>'
    if not pic.sun:
        body += f'<rect {full} fill="url(#moonglow)"/>'
    if pic.aurora:
        body += _aurora()
    body += (_stars(pic) +
             f'<circle cx="{MOON_X}" cy="{MOON_Y}" r="20" fill="#f6eccb" fill-opacity=".16" filter="url(#soft)"/>'
             f'<circle cx="{MOON_X}" cy="{MOON_Y}" r="{moon_r}" fill="#f8efcf" mask="url(#moon)"/>')
    if pic.sun:
        body += (f'<rect {full} fill="url(#sunglow)"/>' + _rays() +
                 f'<circle cx="{SUN_X}" cy="{SUN_Y}" r="{SUN_R + 12}" fill="#ffe2a0" fill-opacity=".5" '
                 'filter="url(#soft)"/>'
                 f'<circle cx="{SUN_X}" cy="{SUN_Y}" r="{SUN_R}" fill="#fff6dc"/>')
    body += (ridge(FAR_RIDGE, "url(#far)") +
             f'<path d="{_smooth(FAR_RIDGE)}" fill="none" stroke="url(#rim)" stroke-width="3"/>' +
             (f'<rect {full} fill="url(#haze)"/>' if pic.sun else "") +
             ridge(MID_RIDGE, "url(#mid)") +
             f'<path d="{_smooth(MID_RIDGE)}" fill="none" stroke="url(#rim)" stroke-width="1.5" stroke-opacity=".5"/>'
             + ridge(NEAR_RIDGE, "url(#near)"))
    if pic.mirror:
        body = f'<g transform="translate({SCENE_W},0) scale(-1,1)">{body}</g>'
    return body


def scene_tile_svg(picture, row, col, icon, cat, state):
    """A key: its piece of the page's picture and a large icon. Lit, it glows in its color with a bright ring."""
    pic = PICTURES[picture]
    x0, y0 = col * (KEY_PX + KEY_GAP), row * (KEY_PX + KEY_GAP)
    lit = state in ("active", "saved", "on", "hint")
    color = accent({"on": "power", "saved": "save"}.get(state, cat))
    if state == "saved":
        icon = "check"
    elif state == "hint":  # Lights Off saying to hold it: the power symbol, for everything off
        icon = "power"
    glyph = "#ffffff" if lit else ("#7d8590" if state == "locked" else mix(color, "#ffffff", 0.5))
    shade = {"locked": 0.62, "rest": 0.14}.get(state, 0)
    gray = ' filter="url(#gray)"' if state == "locked" else ""
    parts = [
        f'<svg {SVG} width="{KEY_PX}" height="{KEY_PX}" viewBox="0 0 {KEY_PX} {KEY_PX}"><defs>{scene_defs(pic)}',
        f'<linearGradient id="wash" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{color}" '
        f'stop-opacity=".42"/><stop offset=".5" stop-color="{color}" stop-opacity=".7"/><stop offset="1" '
        f'stop-color="{mix(color, "#000000", 0.45)}" stop-opacity=".92"/></linearGradient>',
        '<linearGradient id="scrim" x1="0" y1="0" x2="0" y2="1"><stop offset=".45" stop-color="#000" '
        'stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".62"/></linearGradient>',
        '<radialGradient id="glow" cx=".5" cy=".3" r=".5"><stop offset="0" stop-color="#fff" stop-opacity=".45"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>',
        '<filter id="gray"><feColorMatrix type="saturate" values=".12"/></filter>',
        '<filter id="lift" x="-40%" y="-40%" width="180%" height="180%">'
        + ('<feDropShadow dx="0" dy="0" stdDeviation="5" flood-color="#fff" flood-opacity=".6"/>' if lit else "")
        + '<feDropShadow dx="0" dy="2.5" stdDeviation="2.5" flood-color="#000" flood-opacity=".75"/></filter>',
        '<filter id="ringglow" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="4"/>'
        '</filter></defs>',
        f'<g transform="translate({-x0},{-y0})"{gray}>' + scene_body(pic) + '</g>',
    ]
    if shade:
        parts.append(f'<rect width="{KEY_PX}" height="{KEY_PX}" fill="#03040c" fill-opacity="{shade}"/>')
    if lit:
        parts += [f'<rect width="{KEY_PX}" height="{KEY_PX}" fill="url(#wash)"/>',
                  '<ellipse cx="72" cy="42" rx="62" ry="44" fill="url(#glow)"/>']
    if icon:
        parts.append(f'<rect width="{KEY_PX}" height="{KEY_PX}" fill="url(#scrim)"/>')
    if lit:
        ring = mix(color, "#ffffff", 0.45)
        parts += [f'<rect x="4" y="4" width="136" height="136" rx="17" fill="none" stroke="{color}" '
                  f'stroke-width="8" filter="url(#ringglow)"/>',
                  f'<rect x="4" y="4" width="136" height="136" rx="17" fill="none" stroke="{ring}" stroke-width="4.5"/>']
    else:
        parts.append('<rect x="1" y="1" width="142" height="142" rx="18" fill="none" stroke="#fff" '
                     'stroke-opacity=".14" stroke-width="2"/>')
    if icon:
        parts.append(f'<g filter="url(#lift)"><g transform="translate(36,5) scale(3)" color="{glyph}" '
                     f'{stroke(1.9)}>{GLYPHS[icon]}</g></g>')
    if state == "locked":
        parts.append(f'<g transform="translate(106,5) scale(1.35)" color="#8a939e" {stroke(2.2)}>'
                     f'{GLYPHS["lock"]}</g>')
    parts.append("</svg>")
    return "".join(parts)


# A picked key's white ring, drawn over its artwork while the dial is pointed at it
PICK_RING = (f'<svg {SVG} width="{KEY_PX}" height="{KEY_PX}" viewBox="0 0 {KEY_PX} {KEY_PX}">'
             '<rect x="5" y="5" width="134" height="134" rx="17" fill="none" stroke="#000" stroke-opacity=".5" '
             'stroke-width="11"/>'
             '<rect x="5" y="5" width="134" height="134" rx="17" fill="none" stroke="#fff" stroke-width="6"/>'
             '<path d="M58 5h28l-14 11z" fill="#fff"/></svg>')


def scene_strip_svg(picture, col, cat, icon):
    """A touch strip panel: its piece of the lake, reflecting the page's sky, with the panel's icon."""
    pic = PICTURES[picture]
    color = accent(cat)
    x0 = col * (STRIP_W // 4)
    light_x = (SUN_X if pic.sun else MOON_X) / SCENE_W * STRIP_W
    glow = ('<stop offset="0" stop-color="#ffa860" stop-opacity=".45"/><stop offset=".5" stop-color="#d0507a" '
            'stop-opacity=".12"/><stop offset="1" stop-color="#d0507a" stop-opacity="0"/>' if pic.sun else
            '<stop offset="0" stop-color="#c9dcff" stop-opacity=".22"/><stop offset="1" stop-color="#c9dcff" '
            'stop-opacity="0"/>')
    lake = (f'<rect width="{STRIP_W}" height="{STRIP_H}" fill="url(#sky)"/>'
            f'<rect width="{STRIP_W}" height="{STRIP_H}" fill="url(#r)"/>')
    if pic.mirror:
        lake = f'<g transform="translate({STRIP_W},0) scale(-1,1)">{lake}</g>'
    return (f'<svg {SVG} width="200" height="100" viewBox="0 0 200 100"><defs>'
            f'<linearGradient id="sky" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{STRIP_W}" y2="0">'
            f'{_stops(pic.sky, 0.62)}</linearGradient>'
            '<linearGradient id="deep" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#03040c" '
            'stop-opacity=".1"/><stop offset="1" stop-color="#03040c" stop-opacity=".7"/></linearGradient>'
            f'<radialGradient id="r" gradientUnits="userSpaceOnUse" cx="{light_x:.0f}" cy="0" r="220" '
            f'gradientTransform="matrix(1 0 0 .5 0 0)">{glow}</radialGradient>'
            f'<linearGradient id="g" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{color}" '
            f'stop-opacity=".22"/><stop offset=".7" stop-color="{color}" stop-opacity="0"/></linearGradient></defs>'
            f'<g transform="translate({-x0},0)">{lake}'
            f'<rect width="{STRIP_W}" height="{STRIP_H}" fill="url(#deep)"/></g>'
            '<rect width="200" height="100" fill="url(#g)"/>'
            '<path d="M199.5 8v84" stroke="#fff" stroke-opacity=".1"/>'
            f'<g transform="translate(9,10) scale(1.3)" color="{color}" {_S}>{GLYPHS[icon]}</g></svg>')


STRIP_ART = {  # what a touch strip panel shows: its color, and its icon
    "light": ("light", "bulb"), "linear": ("linear", "linear"), "audio": ("audio", "speaker"), "mic": ("mic", "mic"),
    "area": ("light", "sliders"), "bluetooth": ("audio", "bluetooth"), "zone": ("audio", "plan"),
}


def tile_name(k, state):
    return f"{PAGE_PICTURE[k.page]}-r{k.row}c{k.col}-{k.icon or 'blank'}-{state}"


def strip_name(k):
    return f"{PAGE_PICTURE[k.page]}-strip{k.col}-{k.cat}"


def art_key(k):
    """The artwork names a key needs, with their SVG source and size."""
    out = {}
    if k.kind in ("key", "blank"):
        for s in ["rest"] + [st for _, st in k.fb]:
            out[tile_name(k, s)] = (scene_tile_svg(PAGE_PICTURE[k.page], k.row, k.col, k.icon, k.cat, s),
                                    KEY_PX, KEY_PX)
    elif k.kind == "strip":
        cat, icon = STRIP_ART[k.cat]
        out[strip_name(k)] = (scene_strip_svg(PAGE_PICTURE[k.page], k.col, cat, icon), 200, 100)
    if k.pick:
        out["pick-ring"] = (PICK_RING, KEY_PX, KEY_PX)
    return out


def browser():
    for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              "/usr/bin/google-chrome", "/usr/bin/chromium"):
        if os.path.exists(p):
            return p
    sys.exit("Chrome or Edge is needed to draw the artwork.")


def chrome(profile, *args):
    return subprocess.run([browser(), "--headless=new", "--disable-gpu", "--no-first-run",
                           "--hide-scrollbars", f"--user-data-dir={profile}", *args],
                          capture_output=True, text=True, timeout=180)


def render_art(profile, tmp):
    sources = {}
    for k in KEYS.values():
        sources.update(art_key(k))
    for f in list(ICONS.glob("*.png")) + list(ICONS.glob("*.svg")):
        f.unlink()
    ICONS.mkdir(exist_ok=True)
    for name, (svg, _, _) in sources.items():
        (ICONS / f"{name}.svg").write_text(svg + "\n", encoding="utf-8")
    page = tmp / "render.html"
    page.write_text("""<!doctype html><pre id="out"></pre><script>
const items=%s;
const load=s=>new Promise(r=>{const i=new Image();i.onload=()=>r(i);
  i.src='data:image/svg+xml;base64,'+btoa(unescape(encodeURIComponent(s)))});
const png=c=>c.toDataURL('image/png').split(',')[1];
const thumb=(src,w,h)=>{const c=document.createElement('canvas');c.width=64;c.height=Math.round(64*h/w);
  const x=c.getContext('2d');x.imageSmoothingQuality='high';x.drawImage(src,0,0,c.width,c.height);return png(c)};
(async()=>{const out={};
for(const [n,[s,w,h]] of Object.entries(items)){const c=document.createElement('canvas');c.width=w;c.height=h;
  c.getContext('2d').drawImage(await load(s),0,0,w,h);out[n]=png(c);out[n+'@preview']=thumb(c,w,h)}
document.getElementById('out').textContent=JSON.stringify(out)})();
</script>""" % json.dumps(sources), encoding="utf-8")
    result = chrome(profile, "--virtual-time-budget=20000", "--dump-dom", page.as_uri())
    match = re.search(r'<pre id="out">(.*?)</pre>', result.stdout, re.S)
    if not match or not match.group(1):
        sys.exit("Artwork rendering failed:\n" + result.stderr[-600:])
    images = json.loads(match.group(1))
    for name, data in images.items():
        if name.endswith("@preview"):
            PREVIEWS[name[:-8]] = "data:image/png;base64," + data
        else:
            (ICONS / f"{name}.png").write_bytes(base64.b64decode(data))
    return {name: "data:image/png;base64," + data for name, data in images.items() if not name.endswith("@preview")}


# ---------------------------------------------------------------- layered buttons
def el_base(eid, name, etype, x, y, w, h, enabled=True, rotation=True):
    e = {"id": eid, "name": name, "usage": "auto", "type": etype, "pinnedProperties": [],
         "enabled": enabled if is_wrapped(enabled) else val(enabled), "opacity": val(100),
         "x": val(x), "y": val(y), "width": w if is_wrapped(w) else val(w), "height": val(h)}
    if rotation:
        e["rotation"] = val(0)
    return e


def P(v):
    return v if is_wrapped(v) else val(v)


def el_canvas(decoration):
    return {"id": "canvas", "name": "Canvas", "usage": "auto", "type": "canvas",
            "decoration": val(decoration), "showStatusIcons": val("none")}


def el_box(eid, name, x, y, w, h, color, radius=0, enabled=True, opacity=100):
    e = el_base(eid, name, "box", x, y, w, h, enabled)
    e["opacity"] = val(opacity)
    e["pinnedProperties"] = ["color"]
    e.update(color=P(color), cornerRadius=val(radius), borderWidth=val(0), borderColor=val(0),
             borderPosition=val("inside"))
    return e


def el_image(eid, name, x, y, w, h, data, fill="fill", enabled=True):
    e = el_base(eid, name, "image", x, y, w, h, enabled)
    e["pinnedProperties"] = ["base64Image", "halign", "valign"]
    e.update(base64Image=P(data), halign=val("center"), valign=val("center"), fillMode=val(fill))
    return e


def el_text(eid, name, x, y, w, h, text, size, color, halign="center", valign="center", bold=False,
            outline=0xFF000000, enabled=True):
    e = el_base(eid, name, "text", x, y, w, h, enabled)
    e["pinnedProperties"] = ["text", "fontsize", "fontsizeAllowShrink", "color", "halign", "valign"]
    e.update(text=P(text), fontsize=val(size), fontsizeAllowShrink=val(True), font=val("companion-sans"),
             weight=val("bold" if bold else "normal"), styles=val([]), color=P(color),
             outlineColor=val(outline), halign=val(halign), valign=val(valign))
    return e


LIBRARY: dict[str, str] = {}  # image library name: PNG data URL, stored once and shared by every button
PREVIEWS: dict[str, str] = {}  # artwork name: 64-pixel thumbnail, for Companion's image library list
LIBRARY_SOURCE: dict[str, str] = {}  # image library name: artwork name


def img(images, name):
    """A reference to an image in Companion's image library, which the import file carries once."""
    lib_name = name.replace("-", "_")
    LIBRARY[lib_name] = images[name]
    LIBRARY_SOURCE[lib_name] = name
    return f"$(image:{lib_name})"


def around(program, template):
    """Wrap the last statement of a possibly multi-statement expression, eg the bar width around a level."""
    head, sep, last = program.rpartition("\n")
    return head + sep + template.replace("{}", f"({last})")


def label_size(text):
    return 44 if "\n" in text else 56


def style_feedback(expression, overrides):
    f = check(expression)
    f["isInverted"] = val(False)
    f["styleOverrides"] = [{"overrideId": nid("o"), "elementId": e, "elementProperty": p, "override": P(v)}
                           for e, p, v in overrides]
    return f


def layers_for(k, images):
    """The button's elements and its style feedbacks."""
    if k.kind in ("lib", "dial"):
        bg = "#13171c" if k.kind == "lib" else "#0b0d10"
        text = k.label if k.kind == "lib" else f"◀ {k.label} ▶"
        return [el_canvas("border"), el_box("bg", "Background", 0, 0, 100, 100, bg),
                el_text("label", "Label", 4, 4, 92, 92, text, 30, 0xC9D1DB, bold=k.kind == "dial")], []
    if k.kind == "strip":
        s = k.show
        title = expr(s["title"]) if s.get("title_expr") else s["title"]
        pct = s["pct"]
        title_color = accent(STRIP_ART[k.cat][0])
        if s.get("dim"):  # a panel that greys out while its dial does nothing
            title_color = expr(f"{s['dim']} ? '{DIM}' : '{title_color}'")
        panel = el_image("art", "Panel", 0, 0, 100, 100, img(images, strip_name(k)))
        if s.get("dim"):
            panel["opacity"] = expr(f"{s['dim']} ? 35 : 100")
        layers = [
            el_canvas("none"),
            panel,
            el_text("title", "Title", 25, 6, 72 if not s.get("badge") else 46, 26, title, 82,
                    title_color, halign="left", bold=True),
            el_text("value", "Value", 25, 31, 72, 40, expr(s["value"]), 100, expr(s["value_color"]),
                    halign="left", bold=True),
            el_box("track", "Track", 6, 79, 88, 9, TRACK, radius=100),
            el_box("fill", "Level", 6, 79, expr(around(pct, "88 * {} / 100")), 9, expr(s["color"]), radius=100,
                   enabled=expr(around(pct, "{} > 0"))),
        ]
        if s.get("tick") is not None:
            layers.append(el_box("tick", "Normal", 6 + 88 * s["tick"] / 100 - 0.6, 75, 1.2, 17, "#ffffff", opacity=60))
        if s.get("badge"):
            layers.append(el_text("badge", "No Wing", 70, 6, 27, 26, "NO WING", 70, BADGE, halign="right", bold=True,
                                  enabled=expr(s["badge"])))
        return layers, []
    # A normal key: its piece of the picture with a live label, and for keys a dial picks, a ring and a level bar
    layers = [
        el_canvas("border"),
        el_box("bg", "Background", 0, 0, 100, 100, PALETTE[k.cat][1]),
        el_image("art", "Artwork", 0, 0, 100, 100, img(images, tile_name(k, "rest"))),
    ]
    if k.kind == "blank":
        return layers, []
    if k.pick:
        layers.append(el_image("pick", "Picked", 0, 0, 100, 100, img(images, "pick-ring"), enabled=expr(k.pick)))
    if k.bar:
        pct = k.bar["pct"]
        layers += [el_box("track", "Track", 15, 88, 70, 5, TRACK, radius=100),
                   el_box("fill", "Level", 15, 88, expr(around(pct, "70 * {} / 100")), 5, expr(k.bar["color"]),
                          radius=100, enabled=expr(around(pct, "{} > 0")))]
    if k.sub:
        layers.append(el_text("sub", "Picked", 3, 51, 94, 17, expr(k.sub), 82, TEXT_REST, bold=True,
                              outline=LABEL_OUTLINE))
    box = (3, 58, 94, 29) if k.bar else (3, 67, 94, 30) if k.sub else (3, 63, 94, 34)
    layers.append(el_text("label", "Label", *box, k.label, label_size(k.label), TEXT_REST, bold=True,
                          outline=LABEL_OUTLINE))
    feedbacks = []
    for expression, state in k.fb:
        overrides = [("art", "base64Image", img(images, tile_name(k, state))),
                     ("label", "color", TEXT_DIM if state == "locked" else TEXT_ACTIVE)]
        if state in k.labels:
            overrides.append(("label", "text", k.labels[state]))
        feedbacks.append(style_feedback(expression, overrides))
    return layers, feedbacks


def control(k, images):
    layers, feedbacks = layers_for(k, images)
    sets = {"down": k.down, "up": k.up}
    options = {"runWhileHeld": []}
    if k.hold:
        sets[str(k.hold[0])] = k.hold[1]
        options["runWhileHeld"] = [k.hold[0]]
    rotary = k.left is not None
    if rotary:
        sets["rotate_left"], sets["rotate_right"] = k.left, k.right
    return {"type": "button-layered",
            "options": {"stepProgression": "auto", "rotaryActions": rotary, "canModifyStyleInApis": False,
                        "notes": k.does},
            "style": {"layers": layers}, "feedbacks": feedbacks,
            "steps": {"0": {"action_sets": sets, "options": options}}, "localVariables": []}


DECK_PAGES = [p for p, (_, kind) in PAGES.items() if kind == "deck"]
# The stations. Grant, 2026-12-13: one Stream Deck + station for now, at the entry door, and more later if needed.
# Its deck sits on an Elgato Network Dock on the Page's first Lobby StreamDeck drop, Lobby Pro 24 #1 port 10, with no
# adapter in the closet. A dock needs 802.3af PoE, though the Page lists the port as plain RJ45. The Page's second
# drop, port 11, 192.168.40.13, is kept free for a later station. There's no deck at the rack (Grant, 2026-12-13: not
# now, start with the entry door station). The old plan had three doors and a rack deck
DOOR_STATIONS = [  # id, name, its Network Dock's address, its Lobby Pro 24 #1 port
    # The entry door is the outside door (planning doc, 2026-12-13). TODO: confirm with the Page its drop is port 10's
    ("entry", "Entry Door", "192.168.40.12", 10),
]
SURFACE_GROUPS = {  # group id: (name, startup page, pages it may use). One group per deck, so each keeps its own page.
    # Every station starts with every page. Narrow a door's pages in Companion to lock it out of them
    **{f"group:{key}": (name, 1, DECK_PAGES) for key, name, *_ in DOOR_STATIONS},
}
# The Network Docks Companion connects to, and the group each one's deck joins. In Companion 5.1.3, resetting
# surfaces also deletes its remote surface connections, so a full reset import used to drop every dock. The file
# carries them now: the dock comes back by itself, and its deck lands in its group when it connects. The bench
# dock (the user's, 2026-11-28, on the bench network) holds the Stream Deck + whose serial is below. With no rack deck,
# it joins the entry door's group, so it works as that station on the bench and keeps the group at the door. Each door's
# is here from the Page, but its deck's serial isn't known until it's up: add it then, from the Surfaces page
# (Companion calls it streamdeck:<serial>), and the deck lands in its door's group by itself
NETWORK_DOCKS = [  # id, name, address, serial of the Stream Deck on it (None until known), its group
    ("bench", "Stream Deck Network Dock 03BE32", "192.168.0.138", "A5Z5A6341IF9BC", f"group:{DOOR_STATIONS[0][0]}"),
    *[(key, f"{name} Network Dock", ip, None, f"group:{key}") for key, name, ip, _ in DOOR_STATIONS],
]
DOCK_PORT = 5343  # the port a Network Dock listens on for Companion


def surface_groups():
    return {gid: {"name": name, "use_last_page": False, "startup_page": start, "last_page": start,
                  "never_lock": False, "restrict_pages": True, "allowed_pages": pages}
            for gid, (name, start, pages) in SURFACE_GROUPS.items()}


def dock_decks():
    """Each dock's deck by serial, in its group. Companion keeps this until the deck connects, then applies it and
    fills in the rest."""
    return {f"streamdeck:{serial}": {"enabled": True, "groupId": group,
                                     "config": {"brightness": 100, "rotation": 0, "xOffset": 0, "yOffset": 0}}
            for _, _, _, serial, group in NETWORK_DOCKS if serial}


def dock_connections():
    """Companion's connection out to each Network Dock, through the Elgato integration the file also carries."""
    return {f"dock-{key}": {"id": f"dock-{key}", "type": "plugin", "enabled": True, "displayName": name,
                            "moduleId": "elgato-stream-deck", "instanceId": "elgato",
                            "config": {"address": ip, "port": DOCK_PORT}, "sortOrder": i, "collectionId": None}
            for i, (key, name, ip, _, _) in enumerate(NETWORK_DOCKS)}


LIBRARY_TIME = 1794787200000  # 2026-11-15, fixed so rebuilds only change what really changed


def image_library():
    out = []
    for i, (name, data) in enumerate(sorted(LIBRARY.items())):
        preview_image = PREVIEWS[LIBRARY_SOURCE[name]]
        size = len(base64.b64decode(data.split(",", 1)[1]))
        out.append({"info": {"name": name, "description": "Built by build.py", "originalSize": size,
                             "previewSize": len(base64.b64decode(preview_image.split(",", 1)[1])),
                             "createdAt": LIBRARY_TIME, "modifiedAt": LIBRARY_TIME,
                             "checksum": hashlib.sha1(data.encode()).hexdigest(), "mimeType": "image/png",
                             "sortOrder": i},
                    "originalImage": data, "previewImage": preview_image})
    return out


def export():
    pages = {}
    for number, (name, _) in PAGES.items():
        controls = {}
        for key in KEYS.values():
            if key.page == number:
                controls.setdefault(str(key.row), {})[str(key.col)] = CONTROLS[key.loc]
        pages[str(number)] = {"name": name, "controls": controls,
                              "gridSize": {"minColumn": 0, "maxColumn": 7, "minRow": 0, "maxRow": 3}}
    return {
        "version": 12, "type": "full", "companionBuild": "suncrest-build-script",
        "pages": pages,
        "triggers": {k: v["control"] for k, v in TRIGGERS.items()}, "triggerCollections": [],
        "custom_variables": {name: {"description": d, "defaultValue": v, "persistCurrentValue": name not in PERSIST_OFF,
                                    "sortOrder": i} for i, (name, (d, v)) in enumerate(VARIABLES.items())},
        "customVariablesCollections": [], "connectionCollections": [],
        "imageLibrary": image_library(), "imageLibraryCollections": [],
        # Surfaces: the groups, the decks on Network Docks (matched by serial when they connect) and the docks
        # themselves, and the Elgato integration, so a full reset still leaves USB and docked Stream Decks working
        "surfaces": dock_decks(), "surfaceGroups": surface_groups(), "surfacesRemote": dock_connections(),
        "surfaceInstances": {"elgato": {"label": "elgato", "moduleId": "elgato-stream-deck", "enabled": True,
                                        "isFirstInit": False, "lastUpgradeIndex": -1, "updatePolicy": "stable",
                                        "sortOrder": 0}},
        "surfaceInstanceCollections": [],
        "instances": {
            "wing": {"label": "wing", "moduleId": "behringer-wing", "enabled": True, "isFirstInit": False,
                     "lastUpgradeIndex": WING_UPGRADE, "sortOrder": 0, "updatePolicy": "stable",
                     "config": {"host": WING_IP, "model": "rack", "fadeUpdateRate": 50,
                                "statusPollUpdateRate": 3000, "variableUpdateRate": 100,
                                "prefetchVariablesOnStartup": True, "show-advanced-options": False,
                                "requestTimeout": 200, "panicOnLostRequest": False,
                                "startupVariableRequestChunkSize": 500, "startupVariableRequestChunkWait": 100,
                                "subscriptionInterval": 9000, "enableOscForwarding": False,
                                "oscForwardingHost": "", "oscForwardingPort": 2223}},
            # generic-sacn 3.0.3 (module API 1.12): transmit, unicast to the gateway rather than the universe's
            # multicast group. It repeats every channel every timer_slow ms, and steps fades every timer_fast ms
            "dmx": {"label": "dmx", "moduleId": "generic-sacn", "enabled": True, "isFirstInit": False,
                    "lastUpgradeIndex": SACN_UPGRADE, "sortOrder": 1, "updatePolicy": "stable",
                    "config": {"mode": "send", "universe": SACN_UNIVERSE, "customIP": True, "host": GATEWAY_IP,
                               "localAddress": "0.0.0.0", "name": SACN_NAME, "uuid": SACN_UUID,
                               "priority": SACN_PRIORITY, "timer_slow": 800, "timer_fast": 40,
                               "variables": f"1-{len(dmx_slots())}", "enableSender": False,
                               "enableReceiver": False}},
            # videolan-vlc 2.7.1: VLC's web interface on the Mini PC itself. The password stays empty here and is
            # typed in after an import. Shuffle and repeat come from how VLC is started, not from the module
            "music": {"label": "music", "moduleId": "videolan-vlc", "enabled": True, "isFirstInit": False,
                      "lastUpgradeIndex": VLC_UPGRADE, "sortOrder": 2, "updatePolicy": "stable",
                      "config": {"host": MUSIC_HOST, "port": MUSIC_PORT, "password": "", "hires": False,
                                 "pre_clear": 0, "use_bullet": False}},
            # generic-tcp-udp 2.3.0 has no upgrade scripts. Its port default is a number, so this is too
            "power": {"label": "power", "moduleId": "generic-tcp-udp", "enabled": True, "isFirstInit": False,
                      "lastUpgradeIndex": -1, "sortOrder": 3, "updatePolicy": "stable",
                      "config": {"host": POWER_IP, "port": POWER_PORT, "prot": "udp", "broadcast": False,
                                 "saveresponse": False, "convertresponse": "none"}},
            # tplink-kasasmartplug 2.2.4 has three upgrade scripts. Scanning is off, so each plug is found by address
            **{conn: {"label": conn, "moduleId": "tplink-kasasmartplug", "enabled": not placeholder(ip),
                      "isFirstInit": False,
                      "lastUpgradeIndex": 2, "sortOrder": 4 + i, "updatePolicy": "stable",
                      "config": {"host": ip, "scan": False, "polling": True}}
               for i, (conn, ip) in enumerate(SPEAKER_PLUGS)},
            # bmd-atem 4.5.0 (module API 2.1, Node 26, both in Companion 5.1.3). With the model set, its output
            # lists show all 24 before it connects
            "atem": {"label": "atem", "moduleId": "bmd-atem", "enabled": True, "isFirstInit": False,
                     "lastUpgradeIndex": ATEM_UPGRADE, "sortOrder": 4 + len(SPEAKER_PLUGS), "updatePolicy": "stable",
                     "config": {"bonjourHost": None, "host": ATEM_IP, "modelID": ATEM_MODEL, "presets": 0,
                                "fadeFps": 10, "enableCameraControl": False, "pollTimecode": False}},
            # generic-tcp-udp 2.3.0 again, holding a TCP connection to each TV's Simple IP control port. It
            # reconnects by itself if the TV drops it. The TV's last reply shows as $(tvN:tcp_response). It stays off
            # until the TV has its reservation in TV_IPS
            **{conn: {"label": conn, "moduleId": "generic-tcp-udp", "enabled": not placeholder(tv_ip(n)),
                      "isFirstInit": False,
                      "lastUpgradeIndex": -1, "sortOrder": 5 + len(SPEAKER_PLUGS) + i, "updatePolicy": "stable",
                      "config": {"host": tv_ip(n), "port": TV_PORT, "prot": "tcp", "broadcast": False,
                                 "saveresponse": True, "convertresponse": "string"}}
               for i, (conn, n) in enumerate(TV_CONNS.items())},
        },
    }


# ---------------------------------------------------------------- expression evaluator
class ExprError(Exception):
    pass


_TOKEN = re.compile(r"""
    (?P<ws>[ \t\r]+)|(?P<nl>\n)|(?P<comment>//[^\n]*)|
    (?P<num>\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+)|
    (?P<var>\$\([a-z_]+:[A-Za-z0-9_]+\))|
    (?P<str>'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*")|
    (?P<id>[A-Za-z_]\w*)|
    (?P<op>===|!==|==|!=|<=|>=|&&|\|\||\?\?|\*\*|[-+*/%<>!?:(),;=\[\]])""", re.X)


def _template_end(src, i):
    """Index of the closing backtick of a template that opens at src[i]."""
    j = i + 1
    while j < len(src):
        ch = src[j]
        if ch == "\\":
            j += 2
            continue
        if ch == "`":
            return j
        if src.startswith("${", j):
            depth, j = 1, j + 2
            while depth and j < len(src):
                if src[j] == "`":
                    j = _template_end(src, j) + 1
                    continue
                if src[j] in "'\"":
                    q, j = src[j], j + 1
                    while src[j] != q:
                        j += 2 if src[j] == "\\" else 1
                depth += {"{": 1, "}": -1}.get(src[j], 0)
                j += 1
            continue
        j += 1
    raise ExprError("unclosed template")


def _template_parts(body):
    parts, j, text = [], 0, ""
    while j < len(body):
        if body.startswith("${", j):
            depth, k = 1, j + 2
            while depth:
                if body[k] == "`":
                    k = _template_end(body, k) + 1
                    continue
                depth += {"{": 1, "}": -1}.get(body[k], 0)
                k += 1
            parts += [text, ("expr", body[j + 2:k - 1])]
            text, j = "", k
        else:
            text += body[j]
            j += 1
    return parts + [text]


def tokenize(src):
    out, i = [], 0
    while i < len(src):
        if src[i] == "`":
            end = _template_end(src, i)
            out.append(("tpl", _template_parts(src[i + 1:end])))
            i = end + 1
            continue
        m = _TOKEN.match(src, i)
        if not m:
            raise ExprError(f"bad character {src[i]!r} in {src!r}")
        kind = m.lastgroup
        if kind not in ("ws", "comment"):
            out.append((kind, m.group()))
        i = m.end()
    return out


BIN = {"||": 3, "??": 3, "&&": 4, "==": 7, "!=": 7, "===": 7, "!==": 7, "<": 8, ">": 8, "<=": 8, ">=": 8,
       "+": 10, "-": 10, "*": 11, "/": 11, "%": 11, "**": 12}


class Parser:
    def __init__(self, tokens):
        self.t, self.i = tokens, 0

    def peek(self, offset=0):
        j = self.i + offset
        return self.t[j] if j < len(self.t) else (None, None)

    def take(self, value=None):
        tok = self.peek()
        if value is not None and tok[1] != value:
            raise ExprError(f"expected {value}, got {tok[1]}")
        self.i += 1
        return tok

    def program(self):
        statements = []
        while self.peek()[0] is not None:
            if self.peek()[0] == "nl" or self.peek()[1] == ";":
                self.i += 1
                continue
            if self.peek()[0] == "id" and self.peek(1)[1] == "=":
                name = self.take()[1]
                self.take("=")
                statements.append(("assign", name, self.expression()))
            else:
                statements.append(("expr", self.expression()))
            if self.peek()[0] not in (None, "nl") and self.peek()[1] != ";":
                raise ExprError(f"unexpected {self.peek()[1]}")
        if not statements:
            raise ExprError("empty expression")
        return statements

    def expression(self):
        cond = self.binary(0)
        if self.peek()[1] == "?":
            self.take("?")
            a = self.expression()
            self.take(":")
            return ("?", cond, a, self.expression())
        return cond

    def binary(self, level):
        left = self.unary()
        while True:
            op = self.peek()[1] if self.peek()[0] == "op" else None
            if op not in BIN or BIN[op] <= level:
                return left
            self.take()
            right = self.binary(BIN[op] - (1 if op == "**" else 0))
            left = ("bin", op, left, right)

    def unary(self):
        if self.peek()[0] == "op" and self.peek()[1] in ("!", "-", "+"):
            return ("un", self.take()[1], self.unary())
        return self.postfix()

    def postfix(self):
        node = self.primary()
        while self.peek()[1] in ("(", "["):
            if self.take()[1] == "(":
                args = []
                while self.peek()[1] != ")":
                    args.append(self.expression())
                    if self.peek()[1] == ",":
                        self.take()
                self.take(")")
                node = ("call", node, args)
            else:
                index = self.expression()
                self.take("]")
                node = ("index", node, index)
        return node

    def primary(self):
        kind, v = self.take()
        if kind == "num":
            return ("lit", float(v))
        if kind == "str":
            return ("lit", re.sub(r"\\(.)", r"\1", v[1:-1]))
        if kind == "tpl":
            return ("tpl", [p if isinstance(p, str) else Parser(tokenize(p[1])).expression() for p in v])
        if kind == "var":
            conn, name = v[2:-1].split(":")
            return ("var", conn, name)
        if kind == "id":
            return {"true": ("lit", True), "false": ("lit", False), "null": ("lit", None),
                    "undefined": ("lit", None), "PI": ("lit", math.pi)}.get(v, ("name", v))
        if v == "(":
            node = self.expression()
            self.take(")")
            return node
        if v == "[":
            items = []
            while self.peek()[1] != "]":
                items.append(self.expression())
                if self.peek()[1] == ",":
                    self.take()
            self.take("]")
            return ("list", items)
        raise ExprError(f"unexpected {v!r}")


def to_num(v):
    if isinstance(v, bool):
        return 1.0 if v else 0.0
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        s = v.strip()
        if s == "":
            return 0.0
        try:
            return float(s)
        except ValueError:
            return math.nan
    return math.nan


def truthy(v):
    if v is None or v is False or v == "":
        return False
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return v != 0 and not math.isnan(v)
    return True


def js_str(v):
    if v is None:
        return "undefined"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        if math.isnan(v):
            return "NaN"
        return str(int(v)) if v == int(v) else repr(v)
    return str(v)


def loose_eq(a, b):
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, str) and isinstance(b, str):
        return a == b
    return to_num(a) == to_num(b)


FUNCS = {
    "round": lambda x: math.floor(to_num(x) + 0.5),
    "floor": lambda x: math.floor(to_num(x)), "ceil": lambda x: math.ceil(to_num(x)),
    "abs": lambda x: abs(to_num(x)),
    "min": lambda *a: min(to_num(x) for x in a), "max": lambda *a: max(to_num(x) for x in a),
    "isNumber": lambda x: not math.isnan(to_num(x)) and not (isinstance(x, str) and x.strip() == ""),
    "toFixed": lambda x, dp: f"{to_num(x):.{int(to_num(dp))}f}",
    "unixNow": None,  # the clock: the simulator supplies it through its variable lookup
}


def evaluate(node, get, temps):
    kind = node[0]
    if kind == "lit":
        return node[1]
    if kind == "var":
        return get(node[1], node[2])
    if kind == "name":
        if node[1] not in temps:
            raise ExprError(f"unknown name {node[1]}")
        return temps[node[1]]
    if kind == "tpl":
        return "".join(p if isinstance(p, str) else js_str(evaluate(p, get, temps)) for p in node[1])
    if kind == "list":
        return [evaluate(x, get, temps) for x in node[1]]
    if kind == "index":
        seq, i = evaluate(node[1], get, temps), evaluate(node[2], get, temps)
        try:
            return seq[int(to_num(i))]
        except (IndexError, TypeError, ValueError):
            return None
    if kind == "?":
        return evaluate(node[2] if truthy(evaluate(node[1], get, temps)) else node[3], get, temps)
    if kind == "un":
        v = evaluate(node[2], get, temps)
        return {"!": lambda: not truthy(v), "-": lambda: -to_num(v), "+": lambda: to_num(v)}[node[1]]()
    if kind == "call":
        if node[1][0] != "name" or node[1][1] not in FUNCS:
            raise ExprError(f"unknown function {node[1]}")
        if node[1][1] == "unixNow":
            return to_num(get("clock", "now"))
        return FUNCS[node[1][1]](*[evaluate(a, get, temps) for a in node[2]])
    if kind == "bin":
        op = node[1]
        a = evaluate(node[2], get, temps)
        if op == "&&":
            return evaluate(node[3], get, temps) if truthy(a) else a
        if op == "||":
            return a if truthy(a) else evaluate(node[3], get, temps)
        if op == "??":
            return a if a is not None else evaluate(node[3], get, temps)
        b = evaluate(node[3], get, temps)
        if op in ("==", "!="):
            return loose_eq(a, b) == (op == "==")
        if op in ("===", "!=="):
            return (type(a) is type(b) and a == b) == (op == "===")
        x, y = to_num(a), to_num(b)
        if op in ("<", ">", "<=", ">="):
            return {"<": x < y, ">": x > y, "<=": x <= y, ">=": x >= y}[op]
        if op == "/":
            return x / y if y else (math.nan if x == 0 or math.isnan(x) else math.copysign(math.inf, x))
        if op == "%":
            return math.fmod(x, y) if y else math.nan
        return {"+": lambda: x + y, "-": lambda: x - y, "*": lambda: x * y, "**": lambda: x ** y}[op]()
    raise ExprError(f"cannot evaluate {kind}")


def run_expression(src, get):
    temps, result = {}, None
    for statement in Parser(tokenize(src)).program():
        if statement[0] == "assign":
            temps[statement[1]] = evaluate(statement[2], get, temps)
        else:
            result = evaluate(statement[1], get, temps)
    return result


# ---------------------------------------------------------------- checks
ALLOWED = {  # (connection, definition): option names, taken from the module and Companion source
    ("internal", "button_pressrelease"): {"location", "force", "duration"},
    ("internal", "custom_variable_set_value"): {"name", "create", "value"},
    ("internal", "custom_variable_sync_to_default"): {"name"},
    ("internal", "set_page"): {"surfaceId", "page"},
    ("internal", "instance_control"): {"instance_id", "enable"},
    ("internal", "wait"): {"time"},
    ("internal", "logic_if"): set(),
    ("internal", "check_expression"): {"expression"},
    ("wing", "set-send-mute"): {"src", "dest", "mainDest", "mute"},
    ("wing", "set-mute"): {"sel", "mute"},
    ("wing", "set-fader"): {"sel", "level", "level_use_variables", "level_variables", *FADE},
    ("wing", "send-command"): {"cmd"},
    ("dmx", "fadeValues"): {"duration", "start", "values"},
    ("music", "clear"): set(),
    ("music", "add_go"): {"mrl"},
    ("music", "volume"): {"volume"},
    ("music", "stop"): set(),
    ("power", "send"): {"id_send", "id_end"},
    **{(conn, d): set() for conn, _ in SPEAKER_PLUGS for d in ("on", "off")},  # single-plug mode, no options
    **{(conn, "send"): {"id_send", "id_end"} for conn in TV_CONNS},
    ("atem", "aux"): {"aux", "input"},
}
ELEMENT_PROPS = {  # from Companion 5.1.3 StyleLayersModel
    "canvas": {"decoration", "showStatusIcons"},
    "box": {"enabled", "opacity", "x", "y", "width", "height", "rotation", "color", "cornerRadius",
            "borderWidth", "borderColor", "borderPosition"},
    "image": {"enabled", "opacity", "x", "y", "width", "height", "rotation", "base64Image", "halign",
              "valign", "fillMode"},
    "text": {"enabled", "opacity", "x", "y", "width", "height", "rotation", "text", "fontsize",
             "fontsizeAllowShrink", "font", "weight", "styles", "color", "outlineColor", "halign", "valign"},
    "circle": {"enabled", "opacity", "x", "y", "width", "height", "color", "startAngle", "endAngle",
               "drawSlice", "borderOnlyArc", "borderWidth", "borderColor", "borderPosition"},
}
META = {"id", "name", "usage", "type", "pinnedProperties"}


def walk(entities):
    for e in entities:
        yield e
        for group in e.get("children", {}).values():
            yield from walk(group)


def all_entity_lists():
    for k in KEYS.values():
        for extra in (k.down, k.up, [check(x) for x, _ in k.fb], k.left, k.right, k.hold[1] if k.hold else None):
            if extra:
                yield k.loc, extra
    for tid, t in TRIGGERS.items():
        yield tid, t["control"]["actions"]
        yield tid, t["control"]["condition"]


# Connections whose modules have Companion work out expressions in their options: Companion's own, and bmd-atem 4.5,
# built on the 2.x module API. The rest may be on 1.x, the Wing's stable releases among them, where an expression
# arrives as its text
EXPRESSIONS_OK = {"internal", "atem"}


def check_refs(where, text, errors):
    for conn, name in re.findall(r"\$\(([a-z]+):(\w+)\)", str(text)):
        if conn == "custom" and name not in VARIABLES:
            errors.append(f"{where}: unknown variable {name}")
        elif conn == "wing" and name not in WING_VARIABLES:
            errors.append(f"{where}: unexpected Wing variable {name}")
        elif conn == "image" and name not in LIBRARY:
            errors.append(f"{where}: missing library image {name}")
        elif conn == "this" and name != "delta":
            errors.append(f"{where}: unexpected variable this:{name}")
        elif conn == "internal" and name not in {group_page_var(g) for g in SURFACE_GROUPS}:
            errors.append(f"{where}: unexpected variable internal:{name}")
        elif conn not in ("custom", "wing", "image", "this", "internal"):
            errors.append(f"{where}: unexpected variable {conn}:{name}")


def check_expression_text(where, src, errors):
    try:
        Parser(tokenize(src)).program()
    except (ExprError, IndexError) as e:
        errors.append(f"{where}: expression does not parse: {e}: {src!r}")
    check_refs(where, src, errors)


def validate(controls):
    errors, ids = [], set()
    for k in KEYS.values():
        rows, cols = BOUNDS[PAGES[k.page][1]]
        if k.row >= rows or k.col >= cols:
            errors.append(f"{k.loc} is outside its surface")
        if PAGES[k.page][1] == "deck" and k.row == 2 and k.kind != "strip":
            errors.append(f"{k.loc}: only touch strip displays belong on row 2")
        if k.left is not None and k.row != 3:
            errors.append(f"{k.loc}: dials live on row 3")
        if k.up and not k.hold:
            errors.append(f"{k.loc}: release actions are only for keys that also hold")
    for where, entities in all_entity_lists():
        for e in walk(entities):
            spec = (e["connectionId"], e["definitionId"])
            if spec not in ALLOWED:
                errors.append(f"{where}: unknown {spec}")
                continue
            if set(e["options"]) - ALLOWED[spec]:
                errors.append(f"{where}: bad options on {spec}")
            if e["connectionId"] not in EXPRESSIONS_OK and any(
                    is_wrapped(v) and v["isExpression"] for v in e["options"].values()):
                errors.append(f"{where}: {spec} gets an expression, which its module can't take. Use a variable")
            if e["id"] in ids and e["definitionId"] != "check_expression":
                errors.append(f"{where}: repeated id {e['id']}")
            ids.add(e["id"])
            for name, option in e["options"].items():
                if not is_wrapped(option):
                    errors.append(f"{where}: unwrapped option {name} on {spec}")
                    continue
                if option["isExpression"]:
                    check_expression_text(where, option["value"], errors)
                else:
                    check_refs(where, option["value"], errors)
            o = {k: v["value"] for k, v in e["options"].items()}
            if e["definitionId"] == "button_pressrelease" and o["location"] not in KEYS:
                errors.append(f"{where}: press target {o['location']} is missing")
            if e["definitionId"] == "set_page" and o["page"] not in PAGES:
                errors.append(f"{where}: page {o['page']} is missing")
            if e["definitionId"].startswith("custom_variable_") and o["name"] not in VARIABLES:
                errors.append(f"{where}: sets unknown variable {o['name']}")
    for loc, c in controls.items():
        layers = c["style"]["layers"]
        if layers[0]["type"] != "canvas":
            errors.append(f"{loc}: the canvas must be the first layer")
        element_ids = set()
        for el in layers:
            props = set(el) - META
            if props != ELEMENT_PROPS[el["type"]]:
                errors.append(f"{loc}: {el['type']} element {el['id']} has {sorted(props ^ ELEMENT_PROPS[el['type']])}")
            element_ids.add(el["id"])
            for name in props:
                if not is_wrapped(el[name]):
                    errors.append(f"{loc}: {el['id']}.{name} is not wrapped")
                elif el[name]["isExpression"]:
                    check_expression_text(f"{loc} {el['id']}.{name}", el[name]["value"], errors)
                else:
                    check_refs(f"{loc} {el['id']}.{name}", el[name]["value"], errors)
        for f in c["feedbacks"]:
            check_expression_text(f"{loc} feedback", f["options"]["expression"]["value"], errors)
            for o in f["styleOverrides"]:
                if o["elementId"] not in element_ids:
                    errors.append(f"{loc}: override for missing element {o['elementId']}")
                else:
                    el = next(x for x in layers if x["id"] == o["elementId"])
                    if o["elementProperty"] not in ELEMENT_PROPS[el["type"]]:
                        errors.append(f"{loc}: override of unknown property {o['elementProperty']}")
    return errors


class Sim:
    """Walks the actions the way Companion would, and records what reaches the hardware."""

    def __init__(self, connected=True, auto_boot=True):
        """connected=False is a desk test with no Wing: its actions go nowhere and its variables are empty.
        auto_boot lets the Wing's boot time pass after each press or turn that starts the audio, for the tests that
        work with the system once it's on. auto_boot=False keeps it starting until boot()."""
        self.vars = {n: v for n, (_, v) in VARIABLES.items()}
        self.connected, self.auto_boot = connected, auto_boot
        self.wing = {f"mtx{mx}_level": float(db) for _, _, mx, db, *_ in ZONES} if connected else {}
        if connected:
            self.wing.update({f"ch{MIC_CH}_level": float(MIC_START), f"ch{MIC_CH}_mute": 0})
            self.wing.update({f"{sel.strip('/').replace('/', '')}_level": float(SRC_NORMAL)
                              for _, sel, *_ in VOLUME_SOURCES})
        self.sends, self.mutes, self.log, self.page = {}, {}, [], 1
        self.goose = []  # every console command sent to the Juice Goose, in order
        self.wing_state, self.wing_boot_at = "up", 0  # up, booting or off: the WING Rack on pod 1
        self.dmx_on = True  # whether the dmx connection is turned on, so Companion sends sACN
        self.dmx = [0] * 512
        self.fades = []  # how long each DMX send fades, in ms
        self.kept = {}
        self.clock, self.this = 1_000_000, {}
        self.lag, self.unreported = False, {}  # lag: the Wing takes values, but the module doesn't report them yet
        self.wing_log = []                     # every level and mute sent to the Wing, in order

    def desk_set(self, name, value):
        (self.unreported if self.lag else self.wing)[name] = value

    def report(self):
        """The module catches up, as it does once the Wing has been quiet for 100 ms."""
        self.wing.update(self.unreported)
        self.unreported.clear()

    def reads(self, loc, field_name):
        """The variables a panel's expression reads, which are the ones Companion redraws it for."""
        seen = set()
        run_expression(KEYS[loc].show[field_name], lambda conn, name: seen.add((conn, name)) or self.get(conn, name))
        return seen

    def poll(self, gap=0):
        """The Wing refresh fires, `gap` ms from now."""
        self.clock += gap
        self.run(TRIGGERS["wing_refresh"]["control"]["actions"])

    def boot(self):
        """The Wing's boot time passes, and the Audio starting trigger fires."""
        self.clock += WING_BOOT_S * 1000
        self.run(TRIGGERS["audio_start"]["control"]["actions"])

    def wing_up(self):
        """Whether the Wing takes commands: pod 1 on, and its boot time passed since pod 1 came on."""
        if self.wing_state == "booting" and self.clock - self.wing_boot_at >= WING_BOOT_S * 1000:
            self.wing_state = "up"
        return self.connected and self.wing_state == "up"

    def desk(self, name):
        """What the Wing holds, reported yet or not."""
        return self.unreported.get(name, self.wing.get(name))

    def get(self, conn, name):
        if conn == "image":
            return LIBRARY.get(name)
        if conn == "clock":
            return self.clock
        if conn == "this":
            return self.this.get(name)
        if conn == "internal":
            return self.page  # one station: every group's page is the page in use
        return self.vars.get(name) if conn == "custom" else self.wing.get(name)

    def eval(self, src):
        return run_expression(src, self.get)

    def text(self, s):
        return re.sub(r"\$\(([a-z]+):(\w+)\)", lambda m: js_str(self.get(m.group(1), m.group(2))), str(s))

    def option(self, option):
        return self.eval(option["value"]) if option["isExpression"] else option["value"]

    def level_name(self, sel):
        kind, n = sel.strip("/").split("/")
        return f"{kind}{n}_level"

    def run(self, actions):
        for a in actions:
            o = {k: self.option(v) for k, v in a["options"].items()} if a["definitionId"] != "logic_if" else {}
            d = a["definitionId"]
            if d == "button_pressrelease":
                if o["location"] in TV_SENT:  # a TV's Send block: record what it would send, until it sends it
                    n = TV_SENT[o["location"]]
                    self.log.append(("tv", n, self.vars[f"tv{n}_src"]))
                key = KEYS[o["location"]]
                self.run(key.down)
                self.run(key.up)
            elif d == "logic_if":
                chosen = all(truthy(self.eval(c["options"]["expression"]["value"])) for c in a["children"]["condition"])
                self.run(a["children"]["actions" if chosen else "else_actions"])
            elif d == "custom_variable_set_value":
                v = a["options"]["value"]
                self.vars[o["name"]] = o["value"] if v["isExpression"] else self.text(v["value"])
            elif d == "set_page":
                self.page = o["page"]
            elif d == "instance_control":
                assert o["instance_id"] == "dmx", o
                self.dmx_on = o["enable"] == "true"
            elif a["connectionId"] == "dmx" and not self.dmx_on:
                pass  # Companion doesn't run actions for a connection that is turned off
            elif d == "send" and a["connectionId"] == "power":
                cmd = self.text(o["id_send"])
                self.goose.append(cmd)
                if cmd.startswith("SEQDOWN"):
                    self.log.append(("power", "off"))
                    self.wing_state = "off"
                elif cmd == "POD1ON":
                    self.log.append(("power", "wing"))
                    if self.wing_state == "off":
                        self.wing_state, self.wing_boot_at = "booting", self.clock
                elif cmd == "POD3ON":
                    self.log.append(("power", "on"))
            elif a["connectionId"] in dict(SPEAKER_PLUGS):
                self.log.append((a["connectionId"], d))
            elif a["connectionId"] in TV_CONNS:
                self.log.append((a["connectionId"], tv_said(o)))
            elif a["connectionId"] == "atem":
                self.log.append(("atem", o["aux"], str(o["input"])))
            elif a["connectionId"] == "music":
                self.log.append(("music", d, *[self.text(o[k]) for k in sorted(o)]))
            elif a["connectionId"] == "wing" and not self.wing_up():
                pass
            elif d == "send-command":
                kind, n, what = o["cmd"].strip("/").split("/")
                name = f"{kind}{n}_{'level' if what == 'fdr' else what}"
                self.wing_log.append(("query", o["cmd"], None))
                if name in self.unreported:
                    self.wing[name] = self.unreported.pop(name)
            elif d == "set-send-mute":
                self.sends[(o["src"], o["dest"])] = o["mute"] == "0"
            elif d == "set-mute":
                sel = o["sel"]
                muted = not self.mutes.get(sel, False) if o["mute"] == "-1" else o["mute"] == "1"
                self.mutes[sel] = muted
                kind, n = sel.strip("/").split("/")
                self.wing_log.append(("mute", f"{kind}{n}_mute", int(muted)))
                self.desk_set(f"{kind}{n}_mute", int(muted))
            elif d == "set-fader":
                level = self.text(o["level_variables"]) if o.get("level_use_variables") else o["level"]
                self.wing_log.append(("level", self.level_name(o["sel"]), float(level)))
                self.desk_set(self.level_name(o["sel"]), float(level))
            elif d == "fadeValues":
                values = self.text(o["values"])
                self.log.append(("dmx", values))
                self.fades.append(int(o["duration"]))
                for i, value in enumerate(values.split(" ")):
                    self.dmx[int(o["start"]) - 1 + i] = int(value)
            elif d == "custom_variable_sync_to_default":
                self.kept[o["name"]] = self.vars[o["name"]]
            elif d == "wait":
                pass
            else:
                raise AssertionError(f"Sim does not know {d}")

    def turn(self, loc, side, clicks=1, gap=1000):
        """Turns a dial: `clicks` in one report from the deck, `gap` ms after the last report."""
        self.clock += gap
        self.this = {"delta": clicks if side == "right" else -clicks}
        self.run(getattr(KEYS[loc], side))
        self.this = {}
        self.settle()

    def press(self, loc, held=False):
        key = KEYS[loc]
        if key.kind != "lib":  # a key on a station: Companion's button_press event runs the Key pressed trigger
            self.run(TRIGGERS["key_pressed"]["control"]["actions"])
        self.run(key.down)
        self.run(key.hold[1] if held else key.up)
        self.settle()

    def settle(self):
        if self.auto_boot and self.vars.get("audio_power") == AUDIO_BOOTING:
            self.boot()

    def hears(self, z):
        """The one source a zone hears, from the Wing state rather than the variables."""
        mx = f"/mtx/{ZONES[z - 1][2]}"
        if self.mutes.get(mx, True):
            return "Off"
        on = [name for name, src, _, _ in SOURCES if self.sends.get((src, mx))]
        assert len(on) == 1, (z, on)
        return on[0]

    def channel(self, group):
        """The DMX value on the first channel of a light group."""
        return self.dmx[int(LIGHT_GROUPS[group][0].split("-")[0]) - 1]

    def show(self, loc, field_name):
        return self.eval(KEYS[loc].show[field_name])


def dmx_of(percent_all, percent_group):
    return math.floor(255 * percent_all / 100 * percent_group / 100 + 0.5)


def tests():
    checks = []

    def ok(name, condition):
        checks.append((name, bool(condition)))

    N = float(SRC_NORMAL)  # a source fader at normal
    UP_LOG = [("power", "wing"), ("power", "on")] + [(conn, "on") for conn, _ in SPEAKER_PLUGS]  # what reaches the
    # power gear, in order: pod 1 for the Wing, then after its boot time pod 3 for the amplifiers, then the speakers
    DOWN_LOG = [(conn, "off") for conn, _ in SPEAKER_PLUGS] + [("power", "off")]
    STOP_MUSIC = ("music", "stop")

    def plays(n):
        """What reaches VLC when playlist n plays: its folder under music_root."""
        return ("music", "add_go", f"{MUSIC_ROOT}/{PLAYLISTS[n - 1][1]}")
    to_top = math.ceil((1 - fader_pos(SRC_NORMAL)) * 100 / FADER_STEP) + 3  # slow clicks enough to reach the top

    def lit(st, loc):
        return any(truthy(st.eval(x)) for x, state in KEYS[loc].fb if state == "active")

    def label_of(st, loc):
        """The label and art state a key shows now. Like Companion, a later feedback wins over an earlier one."""
        k, shown = KEYS[loc], (KEYS[loc].label, "rest")
        for x, state in k.fb:
            if truthy(st.eval(x)):
                shown = (k.labels.get(state, shown[0]), state)
        return shown

    def picked(st, loc):
        return truthy(st.eval(KEYS[loc].pick))

    def areas(st):
        return [st.channel(n) for n, *_ in LIGHT_AREAS]

    def hears(st):
        return [st.hears(z) for z, *_ in ZONES]

    # Every room scene reaches the Wing exactly as the table says, from any starting scene
    for first in SCENES:
        for name, _, _, zones in SCENES:
            s = Sim()
            s.press(SCENE_LOC[first[0]])
            s.press(SCENE_LOC[name])
            ok(f"{first[0]} then {name}", hears(s) == zones)
    # Every zone block plays its source and leaves the other zones alone
    for z, name, *_ in ZONES:
        for s_index, (source, *_rest) in enumerate(SOURCES):
            s = Sim()
            s.press(SCENE_LOC["Auditorium"])
            before = hears(s)
            s.press(zone_block(z, s_index))
            before[z - 1] = source
            ok(f"{name} on {source}", hears(s) == before)
    # Lights: looks, off and the dials
    for n, lin, level in LOOKS:
        s = Sim()
        s.press(f"1/0/{n}")
        ok(f"Lights {n} plays, every area at its level", s.channel(0) == dmx_of(100, lin)
           and areas(s) == [dmx_of(100, level)] * len(LIGHT_AREAS) and s.vars["lt_look"] == str(n))
    s = Sim()
    s.press("1/0/2")
    s.press("1/0/0")
    ok("Lights Off goes dark and keeps the look", s.channel(0) == 0 and not any(areas(s)) and s.vars["lt_look"] == "2")
    s.turn("1/3/0", "right")
    ok("All Lights brings the look back from off", s.channel(0) == dmx_of(LIGHT_STEP, 65))
    s.run(KEYS["1/3/0"].down)
    ok("pushing All Lights turns off", s.channel(0) == 0)
    s.run(KEYS["1/3/0"].down)
    ok("pushing again turns on at full", s.channel(0) == dmx_of(100, 65) and s.vars["lt_all"] == "100")
    for _ in range(30):
        s.turn("1/3/0", "right")
    ok("All Lights stops at 100%", s.vars["lt_all"] == 100)
    for _ in range(30):
        s.turn("1/3/0", "left")
    ok("All Lights stops at 0%", s.vars["lt_all"] == 0 and not any(areas(s)))
    s = Sim()
    s.press("1/0/3")
    s.turn("1/3/1", "left")
    s.turn("1/3/1", "left")
    ok("Linear moves only the linear lights", s.channel(0) == dmx_of(100, 90)
       and areas(s) == [dmx_of(100, 100)] * len(LIGHT_AREAS))
    s.run(KEYS["1/3/1"].down)
    ok("pushing Linear restores the look", s.channel(0) == dmx_of(100, 100))
    s.turn("1/3/0", "left")
    ok("All Lights scales every group", s.channel(0) == dmx_of(95, 100) and s.channel(1) == dmx_of(95, 100))
    # Dials speed up when turned quickly, one dial and one direction at a time
    s = Sim()
    s.press("1/0/2")
    s.turn("1/3/0", "left", gap=400)
    s.turn("1/3/0", "left", gap=400)
    ok("slow clicks move one step each", s.vars["lt_all"] == 90)
    s.turn("1/3/0", "left", gap=80)
    ok("medium clicks move two steps each", s.vars["lt_all"] == 80)
    s.turn("1/3/0", "left", gap=20)
    ok("fast clicks move four steps each", s.vars["lt_all"] == 60)
    s.turn("1/3/0", "right", gap=20)
    ok("turning back the other way starts slow", s.vars["lt_all"] == 65)
    s.turn("1/3/1", "left", gap=20)
    ok("another dial starts slow", s.vars["lt_linear"] == 60)
    s.turn("1/3/0", "left", clicks=3, gap=400)
    ok("a report of several clicks moves that many steps", s.vars["lt_all"] == 50)
    s.turn("1/3/0", "left", clicks=3, gap=10)
    ok(f"one report moves at most {TURN_MAX} steps", s.vars["lt_all"] == 50 - LIGHT_STEP * TURN_MAX)
    s = Sim()
    s.press(SCENE_LOC["Music Inside"])
    s.wing["bus15_level"] = float(SRC_MAX - 5)
    for _ in range(3):
        s.turn("1/3/2", "right", gap=20)
    ok(f"a fast Volume turn stops exactly at {SRC_MAX} dB", s.wing["bus15_level"] == float(SRC_MAX)
       and s.vars["music_level"] == SRC_MAX)
    s.turn("6/3/2", "left", gap=20)
    s.turn("6/3/2", "left", gap=20)
    ok("the Zone dial speeds up too", s.wing["mtx1_level"] == -6.0 - 1 - TURN_FAST and s.vars["z1_level"] == -11)
    s.turn("1/3/3", "left", gap=20)
    s.turn("1/3/3", "left", gap=20)
    ok("the Mics dial speeds up too, along the fader's travel", s.wing[f"ch{MIC_CH}_level"] == -20)
    s = Sim(connected=False)
    s.press(SCENE_LOC["Music Inside"])
    s.turn("1/3/2", "left", gap=20)
    s.turn("1/3/2", "left", gap=20)
    ok("speed works with no Wing, along the fader's travel", s.vars["music_level"] == -30)
    # A Wing whose reports lag behind the clicks, the way the module waits for it to go quiet. A quick turn still moves
    # one way, each click from where the last left the fader, and the panel follows the clicks
    s = Sim()
    s.press(SCENE_LOC["Music Inside"])
    s.lag = True
    first = len(s.wing_log)
    for gap in (1000, 20, 20, 200, 20, 90, 20):
        s.turn("1/3/2", "right", gap=gap)
    sent = [value for _, name, value in s.wing_log[first:] if name == "bus15_level"]
    ok("with the Wing's reports lagging, a quick Volume turn only goes up, each click from the last",
       sent == [-18, -10, -6, -5, -1, 1, 5])
    ok("the Volume panel follows the clicks, not the lagging report", s.show("1/2/2", "value") == "+5 dB")
    s.report()
    s.lag = False
    s.wing["bus15_level"] = -30.0  # moved on the Wing after the dial went still
    s.poll(TURN_SETTLE_MS)
    ok("once the dial is still, its panel follows the Wing again", s.show("1/2/2", "value") == "-30 dB")
    s.turn("1/3/2", "right", gap=TURN_SETTLE_MS)
    ok("and its next turn starts from the Wing's level", s.wing["bus15_level"] == -28)
    # The Wing refresh. Companion redraws a panel only when a variable its expression read last time changes, so the
    # checks look at what each panel reads, as well as what it shows
    volume = s
    s = Sim()
    s.press(SCENE_LOC["Music Inside"])
    s.wing["bus15_level"] = -12.0
    ok("before any turn, the Volume panel follows a change made on the Wing", s.show("1/2/2", "value") == "-12 dB"
       and ("wing", "bus15_level") in s.reads("1/2/2", "value"))
    s.turn("1/3/2", "right")
    s.wing["bus15_level"] = -30.0
    ok("while its dial turns, the panel shows Companion's copy, and is redrawn when the refresh comes",
       s.show("1/2/2", "value") == "-10 dB" and ("custom", "wing_poll") in s.reads("1/2/2", "value"))
    first = len(s.wing_log)
    s.poll(100)
    ok("the refresh waits while an audio dial has just clicked", len(s.wing_log) == first
       and s.show("1/2/2", "value") == "-10 dB")
    s.poll(TURN_SETTLE_MS)
    asked = [path for kind, path, _ in s.wing_log[first:] if kind == "query"]
    ok("once the dial is still, the refresh asks the Wing for every level and mute the panels show",
       asked == WING_QUERIES and len(asked) == 2 + len(VOLUME_SOURCES) + len(ZONES))
    ok("then the panel goes back to the Wing", s.show("1/2/2", "value") == "-30 dB"
       and ("wing", "bus15_level") in s.reads("1/2/2", "value"))
    s.wing["bus15_level"] = -6.0
    s.wing[f"ch{MIC_CH}_mute"] = 1
    ok("and follows changes made on the Wing, the mic's mute too", s.show("1/2/2", "value") == "-6 dB"
       and s.show("1/2/3", "value") == "Muted")
    s = Sim()
    s.press(SCENE_LOC["Music Inside"])
    s.lag = True  # a Wing whose reports never arrive on their own
    s.turn("1/3/2", "right")
    s.poll(TURN_SETTLE_MS)
    ok("with a Wing that never reports on its own, the refresh's questions bring its level in",
       s.wing["bus15_level"] == -18.0 and s.show("1/2/2", "value") == "-18 dB")
    zone_level = f"mtx{ZONES[0][2]}_level"  # the zone Audio Zones' dial starts on
    s.unreported[zone_level] = -15.0  # changed on the Wing, and not reported
    ok("a zone changed on the Wing and not reported yet", s.show("6/2/2", "value") != "-15 dB")
    s.poll(WING_POLL_S * 1000)
    ok("shows up at the next refresh", s.show("6/2/2", "value") == "-15 dB" and s.wing[zone_level] == -15.0)
    s.turn("1/3/2", "right", gap=WING_POLL_S * 1000)
    s.turn("1/3/2", "right", gap=1500)  # slower than turn_settle_ms, but no refresh between
    s.poll(TURN_SETTLE_MS)
    s.turn("1/3/2", "right", gap=WING_POLL_S * 1000)
    ok("with that Wing, slow clicks go one way, each from the last, with or without a refresh between",
       [value for kind, name, value in s.wing_log if name == "bus15_level"][-3:] == [-16.0, -14.0, -12.0])
    s = volume
    # The Volume panel reads like the Wing's fader: its level, and the bar where the fader sits
    for level, text, pct in ((10.0, "+10 dB", 100), (0.0, "0 dB", 75), (-10.0, "-10 dB", 50), (N, "-20 dB", 37.5),
                             (-30.0, "-30 dB", 25), (-60.0, "-60 dB", 6.25), ("-oo", "-∞ dB", 0)):
        s.wing["bus15_level"] = level
        s.poll(TURN_SETTLE_MS)
        ok(f"the Volume panel reads {text} with the bar {pct:g}% along, as the Wing's fader sits",
           s.show("1/2/2", "value") == text and abs(s.show("1/2/2", "pct") - pct) < 0.01)
    ok("the Normal tick sits at -20 dB on the fader's scale", NORMAL_TICK == 37.5)
    for start, way, steps in ((5.0, "right", [6, 7, 8, 9, 10]), (-8.0, "left", [-9, -10, -12, -14]),
                              (-28.0, "left", [-30, -34, -38]), (-54.0, "left", [-58, -60]),
                              ("-oo", "right", [-60, -56])):
        s.wing["bus15_level"] = start
        s.poll(TURN_SETTLE_MS)
        first = len(s.wing_log)
        for _ in steps:
            s.turn("1/3/2", way, gap=TURN_SETTLE_MS)
        moved = [value for _, name, value in s.wing_log[first:] if name == "bus15_level"]
        ok(f"from {start} dB, slow clicks {way} follow the fader's scale: {moved}", moved == steps)
    s = Sim()
    s.press("1/1/0")
    s.wing[f"ch{MIC_CH}_level"] = float(MIC_MIN + 3)
    s.lag = True
    for gap in (1000, 20, 20):
        s.turn("1/3/3", "left", gap=gap)
    ok(f"with the Wing's reports lagging, a quick turn down stops at {MIC_MIN} dB, then mutes",
       s.desk(f"ch{MIC_CH}_mute") == 1 and s.desk(f"ch{MIC_CH}_level") == MIC_MIN
       and s.show("1/2/3", "value") == "Muted")
    s.turn("1/3/3", "right", gap=20)
    ok(f"turning straight back up unmutes at {MIC_MIN} dB", s.desk(f"ch{MIC_CH}_mute") == 0
       and s.desk(f"ch{MIC_CH}_level") == MIC_MIN and s.show("1/2/3", "value") == f"{MIC_MIN} dB")
    s = Sim()
    s.vars.update(turn_fast_ms="0", turn_medium_ms="0")
    s.press("1/0/2")
    for _ in range(3):
        s.turn("1/3/0", "left", gap=20)
    ok("setting both speeds to 0 turns the speed-up off", s.vars["lt_all"] == 85)
    # Saving a look
    s = Sim()
    s.press("1/0/2")
    for _ in range(4):
        s.turn("1/3/0", "left")
    for _ in range(3):
        s.turn("1/3/1", "right")
    before = (s.channel(0), s.channel(1))
    s.press(SAVE_LOC[1])
    ok("Save 1 saves the lights as they are", s.vars["look1_linear"] == round(80 * 80 / 100)
       and all(s.vars[f"look1_{slug(name)}"] == round(65 * 80 / 100) for _, name, *_ in LIGHT_AREAS)
       and s.vars["lt_look"] == "1")
    ok("saving doesn't change the lights", abs(s.channel(0) - before[0]) <= 1 and abs(s.channel(1) - before[1]) <= 1)
    ok("saving shows Saved, then clears", s.vars["lt_saved"] == "0")
    ok("saving writes the look to its startup value, so exports keep it",
       s.kept == {f"look1_{g}": s.vars[f"look1_{g}"] for g in LIGHT_LEVELS})
    s.press("1/0/3")
    s.press("1/0/1")
    ok("Lights 1 plays what was saved", abs(s.channel(0) - before[0]) <= 1 and abs(s.channel(1) - before[1]) <= 1)
    s = Sim()
    s.press("1/0/0")
    s.press(SAVE_LOC[2])
    ok("saving while off does nothing", s.vars["look2_linear"] == "65")
    presses = {e["options"]["location"]["value"] for loc, entities in all_entity_lists()
               if loc in KEYS and KEYS[loc].kind != "lib" for e in walk(entities)
               if e.get("definitionId") == "button_pressrelease"}
    ok("no key on a station saves a look, not even through a hold (Grant, 2026-12-13: saving isn't on Home)",
       not presses & set(SAVE_LOC.values()) and all(KEYS[f"1/0/{n}"].hold is None for n, *_ in LOOKS))
    s = Sim()
    s.press("1/0/2")
    s.press("1/0/1")
    ok("a tap on a look key plays the look and saves nothing", s.vars["lt_look"] == "1" and s.kept == {}
       and s.vars["look1_linear"] == "35")
    # Return to Home (Grant, 2026-12-13)
    s = Sim()
    home = TRIGGERS["return_home"]["control"]["actions"]
    s.press("1/1/3")
    s.clock += HOME_AFTER_S * 1000 - 1000
    s.run(home)
    ok("a station left on another page stays there until it's been untouched long enough", s.page == 2)
    s.turn("2/3/2", "right")
    s.clock += HOME_AFTER_S * 1000 - 1000
    s.run(home)
    ok("turning a dial counts as a touch", s.page == 2)
    s.clock += 1000
    s.run(home)
    ok(f"after {HOME_AFTER_S} s untouched, it goes back to Home", s.page == 1)
    s.press("1/1/3")
    s.press("2/0/1")
    s.clock += HOME_AFTER_S * 1000 - 1000
    s.press("5/1/0")
    s.clock += 1000
    s.run(home)
    ok("a key pressed meanwhile, even a blank one, starts the count again", s.page == 5)
    ok("Return to Home sends every station's group, and only from another page",
       all(any(c["children"]["actions"][0]["options"]["surfaceId"]["value"] == gid for c in home)
           for gid in SURFACE_GROUPS) and all("!= 1" in c["children"]["condition"][0]["options"]["expression"]["value"]
                                               for c in home))
    # Stations and pages
    groups = surface_groups()
    ok("every station starts on Home with every page", all(
        g["startup_page"] == 1 and g["allowed_pages"] == DECK_PAGES for g in groups.values())
       and len(groups) == len(DOOR_STATIONS) and "group:rack" not in groups)
    ok("pages are numbered from 1 with no gaps", DECK_PAGES == list(range(1, len(DECK_PAGES) + 1))
       and max(DECK_PAGES) < min(p for p, (_, kind) in PAGES.items() if kind == "library"))
    ok("each installed TV's page follows TVs, in roster order", [TV_PAGE[n] for n, *_ in TVS] == list(
        range(8, 8 + len(TVS))))
    ok("every page fills its 8 keys, 4 strip panels and 4 dials, so its picture stays whole",
       all(f"{p}/{r}/{c}" in KEYS for p in DECK_PAGES for r in range(4) for c in range(4)))
    ok("every page has a picture", all(p in PAGE_PICTURE for p in DECK_PAGES))
    ok("every playlist has a key", [KEYS[f"3/{r}/{c}"].label for r in range(2) for c in range(4)][:len(PLAYLISTS)]
       == [name for _, name, _ in PLAYLISTS])
    s = Sim()
    s.press("3/1/2")
    ok("the seventh playlist plays its own folder", plays(7) in s.log and lit(s, "3/1/2"))
    for loc, page in (("1/1/3", 2), ("2/0/0", 4), ("2/0/1", 5), ("2/0/2", 6), ("2/0/3", 3), ("2/1/3", 1), ("3/1/3", 1),
                      ("5/1/2", 2), ("6/1/2", 2), ("4/1/3", 1)):
        s = Sim()
        s.press(loc)
        ok(f"{loc} {name_of(loc)} opens {PAGES[page][0]}", s.page == page)
    ok("More's dials match Home's", [KEYS[f"2/3/{c}"].label for c in range(4)] == [KEYS[f"1/3/{c}"].label
                                                                                  for c in range(4)])
    # iPad Mode
    s = Sim()
    s.press("1/0/3")
    s.press(IPAD_KEY, held=True)
    ok("iPad Mode fades Companion's output out, then stops its sACN stream so the iPad's takes over",
       s.vars["light_mode"] == "ipad" and s.channel(0) == 0 and not any(areas(s)) and not s.dmx_on)
    for loc in ("1/0/1", "1/0/0", "1/0/2"):
        s.press(loc)
    s.turn("1/3/0", "right")
    s.turn("1/3/1", "right")
    s.press(SAVE_LOC[1])
    ok("lights are locked in iPad Mode, saving too", s.channel(0) == 0 and s.vars["lt_look"] == "3" and s.vars["look1_linear"] == "35")
    ok("the strip shows iPad", s.show("2/2/0", "value") == "iPad")
    s.press(IPAD_KEY, held=True)
    ok("leaving iPad Mode starts the stream again and restores the look", s.vars["light_mode"] == "deck"
       and s.dmx_on and s.channel(0) == 255)
    ok(f"Companion's stream outranks the iPad's, at sACN priority {SACN_PRIORITY}", 100 < SACN_PRIORITY <= 200)
    s = Sim()
    s.press("1/0/0")
    s.press(IPAD_KEY, held=True)
    s.press(IPAD_KEY, held=True)
    ok("leaving after Lights Off stays dark", s.channel(0) == 0)
    # Light Control: tap an area to pick it, then turn the Area dial
    s = Sim()
    s.press("1/0/2")
    s.press("4/0/1")
    ok("tapping an area picks it", picked(s, "4/0/1") and not picked(s, "4/0/0")
       and s.show("4/2/2", "title") == "CHANDELIERS")
    s.turn("4/3/2", "right")
    s.turn("4/3/2", "right")
    ok("the Area dial moves only the picked area", s.channel(2) == dmx_of(100, 75) and s.channel(1) == dmx_of(100, 65)
       and s.channel(0) == dmx_of(100, 65) and s.show("4/2/2", "value") == "75%")
    s.run(KEYS["4/3/2"].down)
    ok("pushing the Area dial puts the area back to the look", s.channel(2) == dmx_of(100, 65))
    for _ in range(20):
        s.turn("4/3/2", "left")
    ok("an area turned down to 0 goes dark, unlit, with an empty bar", s.channel(2) == 0 and not lit(s, "4/0/1")
       and lit(s, "4/0/0") and s.eval(KEYS["4/0/1"].bar["pct"]) == 0)
    s.turn("1/3/0", "left")
    ok("All Lights still scales every area", s.channel(1) == dmx_of(95, 65))
    s = Sim()
    s.press("1/0/2")
    s.press("1/0/0")
    s.press("4/1/1")
    s.turn("4/3/2", "left")
    ok("turning an area down with the lights off does nothing", s.vars["lt_fireplace"] == "65" and not any(areas(s)))
    s.turn("4/3/2", "right")
    ok("turning an area up with the lights off brings it on by itself", s.vars["lt_all"] == "100"
       and s.channel(6) == dmx_of(100, LIGHT_STEP) and s.channel(0) == 0
       and areas(s).count(0) == len(LIGHT_AREAS) - 1 and lit(s, "4/1/1") and not lit(s, "4/0/0"))
    s = Sim()
    s.press("1/0/2")
    s.press("4/0/0")
    for _ in range(3):
        s.turn("4/3/2", "right")
    s.press(SAVE_LOC[3])
    s.press("1/0/1")
    s.press("1/0/3")
    ok("a saved look keeps each area's own level", s.channel(1) == dmx_of(100, 80) and s.channel(2) == dmx_of(100, 65))
    s = Sim()
    s.press("1/0/2")
    s.press(IPAD_KEY, held=True)
    s.turn("4/3/2", "right")
    ok("in iPad Mode the areas lock and the Area dial does nothing", s.vars["lt_cafe"] == "65"
       and label_of(s, "4/0/0")[1] == "locked" and s.show("4/2/2", "value") == "iPad"
       and label_of(s, "2/0/0")[1] == "locked")
    # Music starts once, stops when unused, and survives zone changes
    start = plays(1)
    s = Sim()
    s.press(SCENE_LOC["Music Inside"])
    ok("music starts once", s.log.count(start) == 1)
    s.log.clear()
    s.press(SCENE_LOC["Music Everywhere"])
    ok("no restart when already playing", start not in s.log)
    s.log.clear()
    s.press(SCENE_LOC["Auditorium"])
    ok("music stops when unused", STOP_MUSIC in s.log)
    s = Sim()
    s.press("1/1/2")
    ok("Music from silence plays inside", s.vars["z1_src"] == "Playlist" and s.vars["z2_src"] == "Off"
       and s.log.count(start) == 1)
    s.press(SCENE_LOC["Music Everywhere"])
    s.press("1/1/2")
    ok("Music lit by Everywhere turns the music off everywhere", all(
        s.vars[f"z{z}_src"] == "Off" for z, *_ in ZONES) and STOP_MUSIC in s.log)
    s = Sim()
    s.press("3/0/1")
    ok("playlist key in a silent room starts Inside", s.vars["z1_src"] == "Playlist"
       and plays(2) in s.log and s.vars["z2_src"] == "Off")
    s.log.clear()
    s.press("3/0/2")
    ok("playlist key while playing swaps it", plays(3) in s.log and s.vars["music_n"] == "3")
    # Audio Zones: tap a zone to pick it, then switch it or turn the Zone dial
    s = Sim()
    ok("Lobby starts picked, and its switch is red and says Turn On", picked(s, "6/0/0") and not picked(s, "6/0/1")
       and label_of(s, "6/1/1") == ("Turn On", "active") and s.eval(KEYS["6/1/1"].sub) == "Lobby")
    s.press("6/0/1")
    s.press("6/1/1")
    ok("switching a zone on from silence turns the system on and plays the last source",
       s.vars["audio_power"] == "1" and hears(s) == ["Off", "Playlist", "Off", "Off", "Off"]
       and s.log.count(start) == 1 and label_of(s, "6/0/1")[1] == "on" and label_of(s, "6/0/0")[1] == "active")
    ok("the switch turns green, says Turn Off, and names the picked zone",
       label_of(s, "6/1/1") == ("Turn Off", "on") and s.eval(KEYS["6/1/1"].sub) == "Main Entry")
    s.press("1/1/1")
    s.press("6/1/1")
    ok("a zone switched on plays what the other zones are playing",
       hears(s) == ["Auditorium", "Auditorium", "Off", "Auditorium", "Auditorium"])
    s.press("6/1/1")
    ok("switching it again turns just that zone off", hears(s) == SCENES[0][3] and s.vars["audio_power"] == "1")
    s = Sim()
    s.press("5/0/2")
    s.press("5/0/2")
    s.press("6/0/2")
    s.press("6/1/1")
    ok("with nothing playing, a zone plays the source played last", s.hears(3) == "Bluetooth"
       and hears(s).count("Off") == 4)
    s = Sim()
    s.press(SCENE_LOC["Music Inside"])
    s.log.clear()
    for loc in ("6/0/0", "6/0/3"):
        s.press(loc)
        s.press("6/1/1")
    ok("music keeps going while another zone uses it", STOP_MUSIC not in s.log
       and s.hears(5) == "Playlist")
    s.press("6/1/0")
    s.press("6/1/1")
    ok("switching off the last music zone stops the player and leaves the system on",
       STOP_MUSIC in s.log and hears(s) == ["Off"] * 5 and s.vars["audio_power"] == "1")
    s = Sim()
    s.press(SCENE_LOC["Music Inside"])
    s.press("6/0/3")
    s.turn("6/3/2", "right")
    s.turn("6/3/2", "right")
    ok("the Zone dial moves only the picked zone", s.wing["mtx4_level"] == -10.0 and s.wing["mtx1_level"] == -6.0
       and s.vars["z4_level"] == -10.0)
    ok("the zone strip shows the picked zone, its source and level",
       s.show("6/2/2", "title") == "BATHROOMS · Playlist" and s.show("6/2/2", "value") == "-10 dB")
    s.run(KEYS["6/3/2"].down)
    ok("pushing the Zone dial puts it back to normal", s.wing["mtx4_level"] == -12.0)
    # Audio Source: the sources, lit while they play, and Bluetooth's own dial
    for loc, source in (("5/0/0", "Auditorium"), ("5/0/1", "Playlist"), ("5/0/2", "Bluetooth"),
                        ("5/0/3", "Lobby Stage")):
        s = Sim()
        s.press(loc)
        on = (s.vars["audio_power"] == "1" and s.hears(1) == source and lit(s, loc)
              and sum(lit(s, f"5/0/{c}") for c in range(4)) == 1)
        s.press(loc)
        ok(f"Audio Source {source} lights while it plays, and toggles", on and s.hears(1) == "Off"
           and not lit(s, loc))
    s = Sim()
    s.turn("5/3/2", "right")
    ok("the Bluetooth dial does nothing while the audio is off", s.wing["bus16_level"] == N
       and s.show("5/2/2", "value") == "Off")
    s.press("1/1/0")
    s.turn("5/3/2", "right")
    s.turn("5/3/2", "right")
    ok("the Bluetooth dial sets its level even when it isn't playing", s.wing["bus16_level"] == N + 4
       and s.vars["bt_level"] == N + 4 and s.show("5/2/2", "value") == "-16 dB")
    s.press("5/0/2")
    ok("Bluetooth plays at the level its dial set", s.hears(1) == "Bluetooth" and s.wing["bus16_level"] == N + 4)
    s.press(SCENE_LOC["Auditorium"])
    ok("room buttons keep the Bluetooth level", s.wing["bus16_level"] == N + 4 and s.wing["bus15_level"] == N)
    s.run(KEYS["5/3/2"].down)
    ok("pushing the Bluetooth dial puts it back to normal", s.wing["bus16_level"] == N
       and s.show("5/2/2", "value") == "-20 dB" and s.show("5/2/2", "pct") == 37.5)
    for _ in range(to_top):
        s.turn("5/3/2", "right")
    ok(f"the Bluetooth dial stops at +{SRC_MAX} dB, the top of the fader", s.wing["bus16_level"] == float(SRC_MAX))
    # Volume follows whatever is playing, with the Wing connected
    s = Sim()
    s.turn("1/3/2", "right")
    ok("Volume does nothing with every zone off", s.wing["bus15_level"] == N and s.show("1/2/2", "value") == "Off"
       and s.show("1/2/2", "title") == "VOLUME")
    s.press(SCENE_LOC["Music Inside"])
    s.turn("1/3/2", "right")
    ok("Volume moves the music while music plays", s.wing["bus15_level"] == N + 2 and s.wing["bus14_level"] == N
       and s.wing["mtx1_level"] == -6.0 and s.show("1/2/2", "value") == "-18 dB" and s.show("1/2/2", "title") == "MUSIC")
    s.press(SCENE_LOC["Auditorium"])
    ok("a room button puts the music back to normal", s.wing["bus15_level"] == N
       and s.show("1/2/2", "title") == "AUDITORIUM" and s.show("1/2/2", "value") == "-20 dB")
    s.turn("1/3/2", "left")
    s.turn("1/3/2", "left")
    ok("Volume moves the auditorium feed while it plays", s.wing["bus14_level"] == N - 4
       and s.wing["bus15_level"] == N and s.show("1/2/2", "value") == "-24 dB")
    s.run(KEYS["1/3/2"].down)
    ok("pushing Volume puts it back to normal", s.wing["bus14_level"] == N and s.show("1/2/2", "value") == "-20 dB")
    for _ in range(to_top):
        s.turn("1/3/2", "right")
    ok(f"Volume stops at +{SRC_MAX} dB, the top of the fader", s.wing["bus14_level"] == float(SRC_MAX))
    s.wing["bus14_level"] = -60.0
    s.poll(TURN_SETTLE_MS)
    s.turn("1/3/2", "left")
    ok("Volume stops at -60 dB", s.wing["bus14_level"] == -60.0)
    s.press(SCENE_LOC["Lobby Stage"])
    s.wing["main1_level"] = -3.0
    s.poll(TURN_SETTLE_MS)
    s.turn("1/3/2", "right")
    ok("with the Lobby Stage playing, Volume moves Main 1", s.wing["main1_level"] == -2.0
       and s.show("1/2/2", "title") == "LOBBY STAGE")
    s.press(SCENE_LOC["Lobby Stage"])
    ok("room buttons leave Main 1 to the band's mixer", s.wing["main1_level"] == -2.0)
    s = Sim()
    s.press(POWER_ON)
    s.press(zone_block(1, 1))
    s.press(zone_block(2, 0))
    s.turn("1/3/2", "right")
    ok("with mixed zones, Volume follows the first zone that is on", s.wing["bus15_level"] == N + 2
       and s.wing["bus14_level"] == N)
    # Zone and mic dials, with the audio system on and nothing playing
    s = Sim()
    s.press("1/1/0")
    s.turn("6/3/2", "right")
    s.turn("6/3/2", "right")
    ok("the Zone dial moves only its zone", s.wing["mtx1_level"] == -4.0 and s.wing["mtx2_level"] == -10.0
       and s.vars["z1_level"] == -4.0)
    s.run(KEYS["6/3/2"].down)
    ok("pushing the Zone dial restores it", s.wing["mtx1_level"] == -6.0)
    s.wing["mtx1_level"] = "-oo"
    s.poll(TURN_SETTLE_MS)
    s.turn("6/3/2", "right")
    ok("the Zone dial lifts a zone from -oo", s.wing["mtx1_level"] == -89.0)
    s = Sim()
    s.press("1/1/0")
    mic_level, mic_mute = f"ch{MIC_CH}_level", f"ch{MIC_CH}_mute"
    s.wing[mic_level] = float(MIC_MAX - 1)
    s.turn("1/3/3", "right")
    s.turn("1/3/3", "right")
    ok(f"Mics go up to +{MIC_MAX} dB, the top of the Wing's fader, and stop", s.wing[mic_level] == float(MIC_MAX)
       and s.show("1/2/3", "value") == f"+{MIC_MAX} dB" and s.show("1/2/3", "pct") == 100)
    s.run(KEYS["1/3/3"].down)
    ok("pushing Mics mutes them, with an empty bar", s.show("1/2/3", "value") == "Muted" and s.wing[mic_mute] == 1
       and s.show("1/2/3", "pct") == 0)
    s.run(KEYS["1/3/3"].down)
    ok("pushing again unmutes at the level they had", s.show("1/2/3", "value") == f"+{MIC_MAX} dB"
       and s.wing[mic_mute] == 0 and s.wing[mic_level] == float(MIC_MAX))
    s.wing[mic_level] = -20.0
    ok("just after a turn, the Mics panel shows Companion's copy", s.show("1/2/3", "value") == f"+{MIC_MAX} dB")
    s.poll(TURN_SETTLE_MS)
    ok("once the dial is still, the Mics panel follows the Wing", s.show("1/2/3", "value") == "-20 dB")
    ok("no badge while the Wing reports", s.eval(KEYS["1/2/2"].show["badge"]) is False)
    s.wing[mic_level] = float(MIC_MIN + 1)
    s.turn("1/3/3", "left")
    ok(f"Mics turn down to {MIC_MIN} dB", s.wing[mic_level] == MIC_MIN and s.wing[mic_mute] == 0)
    s.turn("1/3/3", "left")
    ok(f"one more click down mutes them and leaves the fader at {MIC_MIN} dB", s.wing[mic_mute] == 1
       and s.wing[mic_level] == MIC_MIN and s.show("1/2/3", "value") == "Muted")
    sent = len(s.wing_log)
    s.turn("1/3/3", "left", gap=20)
    s.turn("1/3/3", "left", gap=TURN_SETTLE_MS)
    ok("turning down while muted does nothing", s.wing[mic_mute] == 1 and len(s.wing_log) == sent)
    s.run(KEYS["1/3/3"].down)
    ok(f"pushing unmutes them at {MIC_MIN} dB", s.wing[mic_mute] == 0 and s.show("1/2/3", "value") == f"{MIC_MIN} dB")
    s = Sim()
    s.press("1/1/0")
    s.run(KEYS["1/3/3"].down)
    s.turn("1/3/3", "right")
    ok(f"turning Mics up while muted unmutes them at {MIC_MIN} dB, not where they were",
       s.wing[mic_mute] == 0 and s.wing[mic_level] == MIC_MIN and s.show("1/2/3", "value") == f"{MIC_MIN} dB")
    ok("the level is set before the mic unmutes", s.wing_log[-2:] == [("level", mic_level, MIC_MIN), ("mute", mic_mute, 0)])
    s.turn("1/3/3", "right")
    ok("the next click raises them from there, a big step at the quiet end", s.wing[mic_level] == -68)
    for start, way, steps in ((-10.0, "left", [-12, -14]), (-30.0, "left", [-34]), (-60.0, "left", [-72, -80]),
                              (5.0, "right", [6, 7])):
        s.wing[mic_level] = start
        s.poll(TURN_SETTLE_MS)
        first = len(s.wing_log)
        for _ in steps:
            s.turn("1/3/3", way, gap=TURN_SETTLE_MS)
        moved = [value for kind, name, value in s.wing_log[first:] if name == mic_level and kind == "level"]
        ok(f"from {start} dB, slow Mics clicks {way} follow the fader's scale: {moved}", moved == steps)
    s.wing[mic_level] = -40.0
    s.poll(TURN_SETTLE_MS)
    ok("the Mics bar sits where the Wing's fader does", s.show("1/2/3", "pct") == 18.75)
    s.wing[mic_level] = "-oo"
    s.poll(TURN_SETTLE_MS)
    s.turn("1/3/3", "right", gap=TURN_SETTLE_MS)
    ok(f"a mic pulled down to -oo on the Wing comes back up at {MIC_MIN} dB", s.wing[mic_level] == MIC_MIN)
    s.wing[mic_level] = float(MIC_MIN - 5)
    s.poll(TURN_SETTLE_MS)
    s.turn("1/3/3", "left", gap=TURN_SETTLE_MS)
    ok(f"turning down a mic already under {MIC_MIN} dB mutes it", s.wing[mic_mute] == 1
       and s.wing[mic_level] == MIC_MIN - 5)
    s = Sim()
    s.press(SCENE_LOC["Music Inside"])
    ok("the zone strip shows source and level", s.show("6/2/2", "title") == "LOBBY · Playlist"
       and s.show("6/2/2", "value") == "-6 dB" and s.show("6/2/2", "pct") == 90)
    s.press("1/0/2")
    s.turn("1/3/0", "left")
    ok("lights strip shows the level", s.show("1/2/0", "value") == "95%")
    # The same dials on a desk with no Wing: Companion keeps the levels, and the panels say so
    s = Sim(connected=False)
    ok("no Wing shows the badge", s.eval(KEYS["1/2/2"].show["badge"]) is True)
    s.press(SCENE_LOC["Music Inside"])
    s.turn("1/3/2", "right")
    s.turn("1/3/2", "right")
    ok("Volume moves with no Wing", s.show("1/2/2", "value") == "-16 dB" and s.vars["music_level"] == N + 4)
    s.run(KEYS["1/3/2"].down)
    ok("pushing Volume resets with no Wing", s.show("1/2/2", "value") == "-20 dB")
    s.turn("1/3/3", "left")
    ok("Mics move with no Wing", s.show("1/2/3", "value") == "-12 dB")
    s.run(KEYS["1/3/3"].down)
    ok("Mics mute with no Wing", s.show("1/2/3", "value") == "Muted")
    s.turn("6/3/2", "left")
    ok("the Zone dial moves with no Wing", s.show("6/2/2", "value") == "-7 dB")
    s.turn("5/3/2", "right")
    ok("the Bluetooth dial moves with no Wing", s.show("5/2/2", "value") == "-18 dB")
    # Close Up, which only the night schedule runs now, and triggers
    s = Sim()
    s.press("1/0/3")
    s.press(SCENE_LOC["Lobby Stage"])
    s.press(IPAD_KEY, held=True)
    s.press(CLOSE_UP)
    ok("Close Up turns everything off and leaves iPad Mode", s.vars["light_mode"] == "deck" and s.channel(0) == 0
       and hears(s) == ["Off"] * 5 and s.dmx_on)
    ok("Close Up turns the audio system off", s.vars["audio_power"] == "0" and s.log[-1] == ("power", "off"))
    # Lights Off: a tap shows how to close up, a hold closes up (Grant, 2026-12-13, option A)
    s = Sim()
    s.press("1/0/3")
    s.press(SCENE_LOC["Lobby Stage"])
    s.press(TVS_KEY)
    s.clock = 1_000_000
    s.press("1/0/0")
    ok("a tap on Lights Off turns only the lights off", s.channel(0) == 0 and s.vars["audio_power"] == "1"
       and all(s.vars[f"tv{n}_src"] != "Off" for n, *_ in TVS))
    ok("then the key says to hold it for All Off", label_of(s, "1/0/0") == ("Hold: All Off", "hint"))
    ok("and Home's touch strip spells it out, left to right",
       [(s.show(f"1/2/{c}", "title"), s.show(f"1/2/{c}", "value")) for c in range(4)] == CLOSE_HINT_STRIP
       and all(s.show(f"1/2/{c}", "pct") == 0 for c in range(4))
       and not any(truthy(s.eval(KEYS[f"1/2/{c}"].show[f])) for c in range(4) for f in ("dim", "badge")
                   if f in KEYS[f"1/2/{c}"].show))
    tail = KEYS[CLOSE_HINT].down[-1:]  # what runs once the hint's time is up
    s.clock += HINT_MS // 2
    s.press("1/0/0")
    s.clock += HINT_MS // 2
    s.run(tail)
    ok("a second tap starts the hint's time again", s.vars["close_hint"] == "1")
    s.clock += HINT_MS // 2
    s.run(tail)
    ok(f"the hint goes after {HINT_MS // 1000} seconds, and the panels show their levels again",
       s.vars["close_hint"] == "0" and label_of(s, "1/0/0") == ("Lights Off", "active")
       and s.show("1/2/0", "title") == "ALL LIGHTS" and s.show("1/2/0", "value") == "Off")
    s.press("1/0/0")
    s.press("1/0/0", held=True)
    ok(f"holding Lights Off for {CLOSE_HOLD_MS // 1000} seconds closes up: lights, every TV and the audio off",
       s.channel(0) == 0 and s.vars["audio_power"] == "0" and hears(s) == ["Off"] * 5
       and all(s.vars[f"tv{n}_src"] == "Off" for n, *_ in TVS) and s.vars["close_hint"] == "0")
    presses = lambda acts: [a["options"]["location"]["value"] for a in acts if a["definitionId"] == "button_pressrelease"]
    ok("the hold runs the same Close Up as the night schedule", KEYS["1/0/0"].hold[0] == CLOSE_HOLD_MS
       and presses(KEYS["1/0/0"].hold[1]) == [CLOSE_NOW] and CLOSE_UP in presses(KEYS[CLOSE_NOW].down))
    s = Sim()
    s.press(IPAD_KEY, held=True)
    s.press("1/0/0")
    ok("in iPad Mode a tap still shows the hint, over the lock", label_of(s, "1/0/0") == ("Hold: All Off", "hint")
       and s.vars["light_mode"] == "ipad")
    s.press("1/0/0", held=True)
    ok("and a hold closes up, taking the lights back from the iPad", s.vars["light_mode"] == "deck" and s.dmx_on)
    ok("the hint shows only on Home's panels", all("close_hint" not in json.dumps(KEYS[f"{p}/2/{c}"].show)
                                                  for p in DECK_PAGES if p != 1 for c in range(4)))
    s = Sim()
    s.vars.update(lt_all="70", lt_linear="50")
    s.run(TRIGGERS["startup_recovery"]["control"]["actions"])
    ok("startup restores the lights", s.channel(0) == dmx_of(70, 50))
    ok("startup sends the power off while the audio is off", s.log[-len(DOWN_LOG):] == DOWN_LOG)
    s.vars["audio_power"] = "1"
    s.run(TRIGGERS["startup_recovery"]["control"]["actions"])
    ok("startup with the audio on starts it again from pod 1", s.vars["audio_power"] == AUDIO_BOOTING
       and s.log[-1] == ("power", "wing"))
    s.boot()
    ok("startup sends the power on while the audio is on", s.log[-len(UP_LOG):] == UP_LOG
       and s.vars["audio_power"] == "1")
    s.vars["light_mode"] = "ipad"
    s.run(TRIGGERS["startup_recovery"]["control"]["actions"])
    ok("startup in iPad Mode keeps Companion's stream off", not s.dmx_on)
    s.run(TRIGGERS["schedule_night"]["control"]["actions"])
    ok("night clears iPad Mode, takes the lights back and turns off", s.vars["light_mode"] == "deck"
       and s.vars["lt_all"] == "0" and s.dmx_on and s.channel(0) == 0)
    s = Sim()
    s.run(TRIGGERS["schedule_sunday"]["control"]["actions"])
    s.boot()
    ok("Sunday schedule: Lights 3 and the auditorium", s.channel(0) == 255 and s.hears(1) == "Auditorium"
       and s.vars["audio_power"] == "1")
    s.run(TRIGGERS["schedule_night"]["control"]["actions"])
    ok("night schedule turns the audio system off", s.vars["audio_power"] == "0" and s.log[-1] == ("power", "off"))
    # Audio power, and the source keys that toggle
    s = Sim()
    ok("the system starts off, with the power key red and saying Turn Audio On", s.vars["audio_power"] == "0"
       and lit(s, "1/1/0") and label_of(s, "1/1/0") == ("Turn Audio On", "active"))
    s.turn("1/3/3", "right")
    s.run(KEYS["1/3/3"].down)
    s.turn("6/3/2", "right")
    s.run(KEYS["6/3/2"].down)
    ok("while off, the Mics and Zone dials do nothing", s.wing[f"ch{MIC_CH}_level"] == MIC_START
       and s.wing[f"ch{MIC_CH}_mute"] == 0 and s.wing["mtx1_level"] == -6.0 and not s.log)
    ok("while off, the Volume and Mics panels say Off and grey out", s.show("1/2/2", "value") == "Off"
       and s.show("1/2/3", "value") == "Off" and s.show("1/2/3", "pct") == 0 and s.eval(KEYS["1/2/3"].show["dim"])
       and s.eval(KEYS["1/2/2"].show["dim"]))
    s.press("1/1/0")
    ok("the power key, pressed while off, turns the system on with nothing playing", s.vars["audio_power"] == "1"
       and label_of(s, "1/1/0") == ("Turn Audio Off", "on")
       and s.log == UP_LOG and not lit(s, "1/1/0")
       and [s.vars[f"z{z}_src"] for z, *_ in ZONES] == ["Off"] * 5)
    ok("pod 1 comes on for the Wing, then the amplifiers, then the powered speakers' plugs",
       s.log[:2] == [("power", "wing"), ("power", "on")] and all(entry[1] == "on" for entry in s.log[2:]))
    ok("each step goes to the Juice Goose after DEACTIVATE, so its front switch can't override it",
       s.goose == ["DEACTIVATE", "POD1ON", "DEACTIVATE", "POD2ON", "POD3ON"])
    ok("once on, the Mics panel shows its level", s.show("1/2/3", "value") == f"{MIC_START} dB"
       and not s.eval(KEYS["1/2/3"].show["dim"]))
    # The Wing powers down with the audio (Grant, 2026-12-13), so Turn Audio On waits for it to boot
    s = Sim(auto_boot=False)
    s.wing_state = "off"
    s.press("1/1/1")
    ok("Auditorium from off turns on pod 1 alone, and the deck shows the audio starting",
       s.vars["audio_power"] == AUDIO_BOOTING and s.goose == ["DEACTIVATE", "POD1ON"]
       and label_of(s, "1/1/0") == ("Audio Starting", "locked") and s.show("1/2/2", "value") == "Starting"
       and s.show("1/2/3", "value") == "Starting" and lit(s, "1/1/1"))
    ok("while the Wing boots, nothing reaches it and the amplifiers stay off", s.hears(1) == "Off"
       and s.vars["z1_src"] == "Auditorium" and ("power", "on") not in s.log)
    s.press("1/1/0")
    s.clock += WING_BOOT_S * 1000 - 1000
    s.run(TRIGGERS["audio_start"]["control"]["actions"])
    ok("the power key does nothing while it starts, and it waits the Wing's full boot time",
       s.goose == ["DEACTIVATE", "POD1ON"] and s.vars["audio_power"] == AUDIO_BOOTING)
    s.clock += 1000
    s.run(TRIGGERS["audio_start"]["control"]["actions"])
    ok(f"after {WING_BOOT_S} s the amplifiers come on, then the speakers, and the Wing gets the zone picked",
       s.vars["audio_power"] == "1" and [e for e in s.log if e[0] != "music"] == UP_LOG and s.hears(1) == "Auditorium"
       and label_of(s, "1/1/0") == ("Turn Audio Off", "on"))
    ok("the Wing gets each zone's level again too",
       all(s.desk(f"mtx{mx}_level") == float(db) for _, _, mx, db, _ in ZONES))
    s.press("1/1/0")
    ok("Turn Audio Off sequences the pods down, which turns the Wing off last", s.vars["audio_power"] == "0"
       and s.goose[-2:] == ["DEACTIVATE", f"SEQDOWN{SEQ_SECONDS}"] and s.wing_state == "off")
    s.press("1/1/2")
    s.clock += 5000
    s.press(POWER_OFF)
    s.press("1/1/1")
    s.clock += WING_BOOT_S * 1000 - 2000
    s.run(TRIGGERS["audio_start"]["control"]["actions"])
    ok("Turn Audio Off while it starts stops it, and turning on again counts the Wing's boot time from then",
       s.vars["audio_power"] == AUDIO_BOOTING and s.goose.count("POD3ON") == 1)
    s.boot()
    ok("then it comes on with the source picked last", s.vars["audio_power"] == "1" and s.goose.count("POD3ON") == 2
       and s.hears(1) == "Auditorium")
    s = Sim()
    s.press("1/1/1")
    ok("Auditorium from off turns the system on, and the power key turns green", s.vars["audio_power"] == "1"
       and label_of(s, "1/1/0") == ("Turn Audio Off", "on")
       and s.log.count(("power", "on")) == 1 and s.hears(1) == "Auditorium" and lit(s, "1/1/1"))
    s.log.clear()
    s.press("1/1/1")
    ok("Auditorium pressed again turns it off and leaves the system on", s.vars["audio_power"] == "1"
       and hears(s) == ["Off"] * 5 and not lit(s, "1/1/1") and not lit(s, "1/1/0")
       and ("power", "off") not in s.log)
    s.press("1/1/1")
    s.press("1/1/2")
    ok("Music while Auditorium plays swaps them", lit(s, "1/1/2") and not lit(s, "1/1/1")
       and hears(s) == SCENES[1][3])
    s.press("1/1/1")
    ok("Auditorium while Music plays swaps them back, and stops the player", lit(s, "1/1/1") and not lit(s, "1/1/2")
       and STOP_MUSIC in s.log)
    s.log.clear()
    s.press("1/1/0")
    ok("Turn Audio Off turns every zone off, then the speakers, then the rack outlets", s.vars["audio_power"] == "0"
       and label_of(s, "1/1/0") == ("Turn Audio On", "active")
       and hears(s) == ["Off"] * 5 and s.log[-len(DOWN_LOG):] == DOWN_LOG
       and not lit(s, "1/1/1"))
    s = Sim()
    s.press("1/1/1")
    s.press(MUSIC_START)
    s.press(zone_block(2, 1))
    s.log.clear()
    s.press("1/1/1")
    ok("Auditorium off leaves another zone's music playing", s.hears(2) == "Playlist" and s.hears(1) == "Off"
       and STOP_MUSIC not in s.log)
    s = Sim()
    s.press("1/1/2")
    ok("Music from off turns the system on, and the power key turns green", s.vars["audio_power"] == "1"
       and label_of(s, "1/1/0") == ("Turn Audio Off", "on") and s.hears(1) == "Playlist")
    s = Sim()
    s.press("3/0/3")
    ok("a playlist key turns the system on", s.vars["audio_power"] == "1" and s.hears(1) == "Playlist")
    # TVs
    defaults = [d for *_, d in TVS]
    default_of = {n: d for n, *_, d in TVS}
    tv_keys = dict(TV_KEY)
    sony_tv = TVS[0][0]  # a TV for the checks below

    def tv_states(st):
        return [st.vars[f"tv{n}_src"] for n, *_ in TVS]

    def tv_sends(st):
        return [e for e in st.log if e[0] == "tv"]

    def content_key(n, content):
        i = [c for c, *_ in TV_CONTENT].index(content) + 1
        return f"{TV_PAGE[n]}/{i // 4}/{i % 4}"

    s = Sim()
    ok("the TVs start off, with the TVs key red and saying Turn TVs On", tv_states(s) == ["Off"] * len(TVS)
       and label_of(s, TVS_KEY) == ("Turn TVs On", "active") and s.eval(KEYS[TVS_KEY].sub) == ""
       and all(label_of(s, loc)[1] == "active" and s.eval(KEYS[loc].sub) == "Off" for loc in tv_keys.values()))
    s.press(TVS_KEY)
    ok("Turn TVs On turns every TV on, each showing its default", tv_states(s) == defaults
       and tv_sends(s) == [("tv", n, d) for n, *_, d in TVS])
    ok("then the TVs key is green and says Turn TVs Off, with no count while all are on",
       label_of(s, TVS_KEY) == ("Turn TVs Off", "on") and s.eval(KEYS[TVS_KEY].sub) == "")
    ok("each TV's key is green and shows what it shows", all(
        label_of(s, tv_keys[n])[1] == "on" and s.eval(KEYS[tv_keys[n]].sub) == d for n, *_, d in TVS))
    s.log.clear()
    t1 = sony_tv
    s.press(content_key(t1, "Stream"))
    ok("a content key switches its TV and lights, and only that TV is sent anything", s.vars[f"tv{t1}_src"] == "Stream"
       and lit(s, content_key(t1, "Stream")) and not lit(s, content_key(t1, "Announcements"))
       and tv_sends(s) == [("tv", t1, "Stream")] and s.eval(KEYS[tv_keys[t1]].sub) == "Stream")
    s.press(f"{TV_PAGE[t1]}/0/0")
    ok("a TV's switch turns it off, turning red and saying Turn On", s.vars[f"tv{t1}_src"] == "Off"
       and label_of(s, f"{TV_PAGE[t1]}/0/0") == ("Turn On", "active") and label_of(s, tv_keys[t1])[1] == "active"
       and not any(lit(s, content_key(t1, c)) for c, *_ in TV_CONTENT) and tv_sends(s)[-1] == ("tv", t1, "Off"))
    ok("with some TVs on, the TVs key stays green and says how many",
       label_of(s, TVS_KEY) == ("Turn TVs Off", "on") and s.eval(KEYS[TVS_KEY].sub) == f"{len(TVS) - 1} of {len(TVS)} on")
    s.press(f"{TV_PAGE[t1]}/0/0")
    ok("a TV turned back on shows its default, not what it showed last", s.vars[f"tv{t1}_src"] == default_of[t1]
       and label_of(s, f"{TV_PAGE[t1]}/0/0") == ("Turn Off", "on"))
    s.press(f"{TV_PAGE[6]}/0/0")
    s.press(content_key(6, "Local HDMI"))
    ok("a content key turns its TV on if it's off", s.vars["tv6_src"] == "Local HDMI")
    s.log.clear()
    s.press(TVS_KEY)
    ok("Turn TVs Off turns every TV off", tv_states(s) == ["Off"] * len(TVS)
       and tv_sends(s) == [("tv", n, "Off") for n, *_ in TVS] and label_of(s, TVS_KEY) == ("Turn TVs On", "active"))
    s = Sim()
    s.press(content_key(5, "Local HDMI"))
    s.press(ALL_TVS_ON)
    ok("All TVs On leaves a TV that's already on showing what it shows",
       tv_states(s) == [("Local HDMI" if n == 5 else d) for n, *_, d in TVS])
    s = Sim()
    s.press("2/1/2")
    ok("TVs on More opens the TVs page", s.page == 7)
    s.press(tv_keys[5])
    ok("a TV's key opens its page", s.page == TV_PAGE[5])
    s.press(f"{TV_PAGE[5]}/1/3")
    ok("Back on a TV's page returns to TVs", s.page == 7)
    ok("every TV page names its TV, then offers each thing it can show, then Back", all(
        s.eval(KEYS[f"{TV_PAGE[n]}/0/0"].sub) == name
        and [KEYS[content_key(n, c)].label for c, *_ in TV_CONTENT] == [c for c, *_ in TV_CONTENT]
        and KEYS[f"{TV_PAGE[n]}/1/3"].label == "Back"
        for n, name, *_ in TVS))
    ok("every TV's default is something it can show", set(defaults) <= {c for c, *_ in TV_CONTENT})
    s = Sim()
    s.press(TVS_KEY)
    s.press(content_key(1, "Custom"))
    s.log.clear()
    s.run(TRIGGERS["startup_recovery"]["control"]["actions"])
    ok("startup sends every TV its state again", tv_sends(s) == [("tv", n, s.vars[f"tv{n}_src"]) for n, *_ in TVS]
       and s.vars["tv1_src"] == "Custom")
    s.log.clear()
    s.press(CLOSE_UP)
    ok("Close Up turns every TV off", tv_states(s) == ["Off"] * len(TVS)
       and all(("tv%d" % n, "power_off") in s.log for n, *_ in TVS))

    # What reaches the TVs and the ATEM
    def hw(st, n):
        return [e for e in st.log if e[0] == f"tv{n}" or (e[0] == "atem" and e[1] == TV_AUX[n])]

    def picture(st, n, content):
        var = ATEM_SOURCES[content][0]
        return [("atem", TV_AUX[n], st.vars[var]), (f"tv{n}", f"hdmi{TV_ATEM_HDMI}")]

    s = Sim()
    t1 = sony_tv
    on1 = (f"tv{t1}", "power_on")
    s.press(content_key(t1, "Stream"))
    ok("Stream turns the TV on, gives its ATEM output the Stream source and sets the TV to the ATEM's input, "
       "then sends the picture again", hw(s, t1) == [on1] + picture(s, t1, "Stream") * 2
       and s.vars["atem_stream"] == ATEM_SOURCES["Stream"][1])
    for content in ("Announcements", "Custom", "SDI"):
        s.vars[ATEM_SOURCES[content][0]] = "7"
        s.log.clear()
        s.press(content_key(t1, content))
        ok(f"{content} sends the source in its variable", hw(s, t1) == [on1] + picture(s, t1, content) * 2
           and hw(s, t1)[1] == ("atem", TV_AUX[t1], "7"))
    s.log.clear()
    s.press(content_key(t1, "Local HDMI"))
    ok("Local HDMI sets the TV to its own input and leaves the ATEM alone",
       hw(s, t1) == [on1] + [(f"tv{t1}", f"hdmi{TV_LOCAL_HDMI}")] * 2)
    s.log.clear()
    s.press(content_key(t1, "USB"))
    ok("USB only turns the TV on for now", hw(s, t1) == [on1])
    s.log.clear()
    s.press(f"{TV_PAGE[t1]}/0/0")
    ok("a TV's switch turns it off and sends nothing else", hw(s, t1) == [(f"tv{t1}", "power_off")])
    s = Sim()
    s.press(content_key(5, "Stream"))
    ok("a TV's keys reach only that TV and its own ATEM output", all(
        e[0] == "tv5" or e == ("atem", TV_AUX[5], s.vars["atem_stream"])
        for e in s.log if e[0] in TV_CONNS or e[0] == "atem"))
    ok("every TV here, installed or not, has its own ATEM output, and none is a backstage TV's, 24 or 17",
       set(TV_AUX) == {n for n, *_ in TV_ROSTER} and len(set(TV_AUX.values())) == len(TV_ROSTER)
       and all(1 <= o <= 24 for o in TV_AUX.values()) and not {24, 17} & set(TV_AUX.values()))
    ok("the backstage TVs aren't here: the auditorium manages them", not any(
        "Stage" in name for _, name, *_ in TV_ROSTER) and not {7, 8} & {n for n, *_ in TV_ROSTER})
    file_text = json.dumps(export())
    hidden = [n for n, *_, installed, _ in TV_ROSTER if not installed]
    ok(f"only the {len(TVS)} installed TVs show, and the {len(hidden)} still to come have no key, page, block, variable "
       "or connection", len(TV_ROSTER) == 8 and len(TVS) == 4 and len(hidden) == 4
       and sorted(k.label for k in KEYS.values() if k.page == 7 and k.row < 2 and k.kind != "blank")
       == sorted([name for _, name, *_ in TVS] + ["Home"])
       and not any(re.search(rf"\btv{n}(\b|_)", file_text) or n in TV_PAGE for n in hidden)
       and all(f"tv{n}_src" in Sim().vars for n, *_ in TVS))
    ok("nothing in the file uses 192.168.50, now VLAN 50 Door_Access", "192.168.50." not in file_text)
    dmx = export()["instances"]["dmx"]
    ok(f"the lights go out as sACN universe {SACN_UNIVERSE}, sent only to the Lobby sACN DMX Gateway",
       dmx["moduleId"] == "generic-sacn" and dmx["config"]["mode"] == "send"
       and dmx["config"]["universe"] == SACN_UNIVERSE == 20 and dmx["config"]["customIP"] is True
       and dmx["config"]["host"] == GATEWAY_IP == "192.168.40.20")
    sends = [a for loc in (APPLY_FADE, APPLY_QUICK) for a in walk(KEYS[loc].down) if a["connectionId"] == "dmx"]
    ok(f"looks fade over {FADE_MS / 1000:g} s and the dials over {QUICK_MS / 1000:g} s, as with Art-Net",
       [a["options"]["duration"]["value"] for a in sends] == [str(FADE_MS), str(QUICK_MS)] == ["2000", "150"])
    module_values = re.compile(r"^(?:(?:^| )(?:[1-9]?[0-9]|1[0-9]{2}|2[0-4][0-9]|25[0-5])){1,512}$")  # its Values regex
    looks = []
    for st, act in ((Sim(), None), (Sim(), "1/0/3"), (Sim(), "1/0/1"), (Sim(), IPAD_KEY)):
        if act:
            st.press(act, held=act == IPAD_KEY)
        st.press(COMPUTE)
        looks.append(st.vars["dmx_cmd"])
    ok("Compute DMX lists one whole value from 0 to 255 for every channel from 1, as the sACN module's Values box "
       "takes them", all(module_values.match(v) and len(v.split(" ")) == len(dmx_slots()) for v in looks)
       and looks[1].split(" ")[0] == "255" and set(looks[3].split(" ")) == {"0"})
    hosts = {conn: c["config"].get("host", c["config"].get("prefix", "")) for conn, c in export()["instances"].items()}
    ok("every connection whose address is a placeholder is off, and every other one is on", all(
        export()["instances"][conn]["enabled"] == (not placeholder(h)) for conn, h in hosts.items()))
    ok("the Wing, the Juice Goose, Companion's DMX target and the stations' docks are on VLAN 40, the Lobby", all(
        ip.startswith("192.168.40.") for ip in (WING_IP, POWER_IP, GATEWAY_IP))
       and all(ip.startswith("192.168.40.") for _, _, ip, _ in DOOR_STATIONS))
    ok("every Network Dock's deck joins a surface group that exists, and the docks use the integration the file has",
       all(group in SURFACE_GROUPS for *_, group in NETWORK_DOCKS)
       and len({key for key, *_ in NETWORK_DOCKS}) == len(NETWORK_DOCKS)
       and all(d["instanceId"] in export()["surfaceInstances"] for d in dock_connections().values()))
    sent = [tv_input(1, p) for p in (TV_ATEM_HDMI, TV_LOCAL_HDMI)] + [sony(1, c) for c in TV_POWER.values()]
    ok("every TV message is Sony's Simple IP form: 24 bytes, *S, C for control, ending in a line feed",
       all(len(m["options"]["id_send"]["value"] + m["options"]["id_end"]["value"]) == 24
           and m["options"]["id_send"]["value"].startswith("*SC") for m in sent)
       and sent[0]["options"]["id_send"]["value"] == "*SCINPT0000000100000001")
    tv_conns = [c for conn, c in export()["instances"].items() if conn in TV_CONNS]
    ok("every TV is on Simple IP control, through the generic TCP/UDP module on TCP port 20060",
       len(tv_conns) == len(TVS) == len(TV_CONNS)
       and all(c["moduleId"] == "generic-tcp-udp" and c["config"]["port"] == TV_PORT and c["config"]["prot"] == "tcp"
               for c in tv_conns)
       and all(a["definitionId"] == "send" for n, *_ in TVS for a in walk(KEYS[TV_SEND[n]].down)
               if a["connectionId"] == f"tv{n}"))
    s = Sim()
    ok("Stream starts as M/E 1 Program, Announcements as input 20, Custom as input 19 and SDI as Black",
       {c: s.vars[v] for c, (v, *_) in ATEM_SOURCES.items()}
       == {"Stream": "10010", "Announcements": "20", "Custom": "19", "SDI": "0"})
    ok("each TV's blocks sit on its own two Library rows, clear of every other block",
       len({tv_block(n, col) for n, *_ in TVS for col in range(3 + len(TV_CONTENT))} | {
           ALL_TVS_ON, ALL_TVS_OFF, TVS_TOGGLE, TVS_RESEND}) == len(TVS) * (3 + len(TV_CONTENT)) + 4)
    s.press(TVS_KEY)
    ok("Turn TVs On turns each TV on once and sends it its default", all(
        hw(s, n) == [(f"tv{n}", "power_on")] + picture(s, n, d) * 2
        for n, *_, d in TVS))
    # Every display evaluates in every state without an error
    states = [Sim(), Sim(), Sim(), Sim(connected=False), Sim()]
    states[1].press(TVS_KEY)
    states[1].press(f"{TV_PAGE[6]}/0/0")
    states[1].press("1/0/2")
    states[1].press(SCENE_LOC["Music Everywhere"])
    states[1].press("4/1/2")
    states[1].press("6/1/0")
    states[2].press("1/1/0")
    states[2].press(IPAD_KEY, held=True)
    states[2].wing.update({"mtx1_level": "-oo", f"ch{MIC_CH}_mute": 1})
    states[4].press("1/1/1")
    bad = []
    for st in states:
        for loc, c in CONTROLS.items():
            for el in c["style"]["layers"]:
                for name, v in el.items():
                    if is_wrapped(v) and v["isExpression"]:
                        try:
                            st.eval(v["value"])
                        except Exception as e:  # noqa: BLE001
                            bad.append(f"{loc} {el['id']}.{name}: {e}")
    ok("every display evaluates" + (": " + "; ".join(bad[:3]) if bad else ""), not bad)
    failed = [n for n, passed in checks if not passed]
    return len(checks), failed


# ---------------------------------------------------------------- reference doc
def plain(label):
    """A key label as one line of readable text, for the reference doc."""
    return label.replace("-\n", "").replace("\n", " ")


def name_of(loc):
    k = KEYS[loc]
    return plain(k.label) if k.label else (k.show or {}).get("title", "")


CONDITIONS = {DECK: "the deck has the lights, not the iPad", NONE_PLAYLIST: "no zone is on Playlist",
              LIGHTS_ON: "the lights are on", f"{DECK} && {LIGHTS_ON}": "the deck has the lights and they are on",
              POWERED: "the audio system is on", f"!({LIGHTS_ON})": "the lights are off",
              **{f"{CUR_SRC} == '{name}'": f"the Volume dial is on {name}" for name, *_ in VOLUME_SOURCES},
              **{f"{AREA_PICK} == {n}": f"{name} is picked" for n, name, *_ in LIGHT_AREAS},
              **{f"{ZONE_PICK} == {z}": f"{name} is picked" for z, name, *_ in ZONES},
              **{f"{ZONE_PICK} == {z} && {POWERED}": f"{name} is picked and the audio system is on"
                 for z, name, *_ in ZONES},
              **{f"$(custom:z{z}_src) != 'Off'": f"{name} is playing" for z, name, *_ in ZONES},
              **{plays_next(source): f"the other zones play {source}, or nothing plays and {source} played last"
                 for source, *_ in SOURCES},
              **{plays(source): f"any zone is on {source}" for source, *_ in SOURCES},
              **{f"$(custom:z{z}_src) == '{source}'": f"{name} is on {source}"
                 for z, name, *_ in ZONES for source, *_ in SOURCES},
              **{TV_ON[n]: f"the {name} TV is on" for n, name, *_ in TVS},
              **{TV_OFF[n]: f"the {name} TV is off" for n, name, *_ in TVS},
              **{from_atem(n): f"the {name} TV shows " + ", ".join(list(ATEM_SOURCES)[:-1])
                 + f" or {list(ATEM_SOURCES)[-1]}" for n, name, *_ in TVS},
              **{f"$(custom:tv{n}_src) == 'Local HDMI'": f"the {name} TV shows Local HDMI" for n, name, *_ in TVS},
              ANY_TV: "any TV is on"}


def describe(actions, indent=0):
    out, pad = [], "  " * indent
    for a in actions:
        o = {k: v["value"] for k, v in a["options"].items()}
        d = a["definitionId"]
        if d == "button_pressrelease":
            out.append(f"{pad}Run `{o['location']}` {name_of(o['location'])}")
        elif d == "wait":
            out.append(f"{pad}Wait {int(o['time']) / 1000:g} s")
        elif d == "custom_variable_sync_to_default":
            out.append(f"{pad}Keep `{o['name']}` as its startup value")
        elif d == "custom_variable_set_value":
            v = a["options"]["value"]
            if o["name"] == "turn_n":
                out.append(f"{pad}Set `turn_n` from how fast the dial turned (see Dial speed)")
            elif o["name"] == "turn_held":
                out.append(f"{pad}Set `turn_held` to 1 if this dial clicked last and the Wing refresh hasn't run "
                           "since (see Dial speed)")
            elif v["isExpression"] and v["value"] in SAID:
                out.append(f"{pad}Set `{o['name']}` to {SAID[v['value']]}")
            elif v["isExpression"] and "\n" in v["value"]:
                out.append(f"{pad}Set `{o['name']}` from the levels (see Lighting math)")
            else:
                out.append(f"{pad}Set `{o['name']}` to `{v['value']}`")
        elif d == "set_page":
            out.append(f"{pad}This surface goes to page {o['page']}" if o["surfaceId"] == "self" else
                       f"{pad}{SURFACE_GROUPS[o['surfaceId']][0]} goes to page {o['page']}")
        elif d == "instance_control":
            out.append(f"{pad}Turn the `{o['instance_id']}` connection "
                       + ("on: Companion sends sACN again" if o["enable"] == "true" else "off: Companion stops sending sACN"))
        elif d == "logic_if":
            cond = a["children"]["condition"][0]["options"]["expression"]["value"]
            out.append(f"{pad}If {CONDITIONS.get(cond) or SAID.get(cond) or f'`{cond}`'}:")
            out += describe(a["children"]["actions"], indent + 1)
            if a["children"]["else_actions"]:
                out.append(f"{pad}Otherwise:")
                out += describe(a["children"]["else_actions"], indent + 1)
        elif d == "fadeValues":
            out.append(f"{pad}sACN universe {SACN_UNIVERSE} to the gateway: every channel from {o['start']} as in "
                       f"`$(custom:dmx_cmd)`, fading {int(o['duration']) / 1000:g} s")
        elif d == "send" and a["connectionId"] == "power":
            cmd = o["id_send"]
            what = {"DEACTIVATE": "its front switch can't override Companion",
                    "POD1ON": "pod 1 on, the WING Rack and the wireless receivers",
                    "POD2ON": "pod 2 on", "POD3ON": "pod 3 on, the amplifiers"}.get(
                        cmd, f"pods 3 to 1 go off {SEQ_SECONDS} s apart")
            out.append(f"{pad}Juice Goose `{cmd}`: {what}")
        elif a["connectionId"] in dict(SPEAKER_PLUGS):
            out.append(f"{pad}Speaker plug `{a['connectionId']}` turns {d}")
        elif a["connectionId"] in TV_CONNS:
            said = tv_said(o)
            out.append(f"{pad}TV `{a['connectionId']}` " + (f"switches to HDMI {said[4:]}" if said.startswith("hdmi")
                                                             else f"turns {said[6:]}"))
        elif a["connectionId"] == "atem":
            n = {aux: tn for tn, aux in TV_AUX.items()}[o["aux"]]
            names = [f"`{v}`" for v, *_ in ATEM_SOURCES.values()]
            out.append(f"{pad}ATEM output {o['aux']} takes the source in " + ", ".join(names[:-1])
                       + f" or {names[-1]}, for what `tv{n}_src` says")
        elif a["connectionId"] == "music":
            out.append(f"{pad}VLC " + {"clear": "empties its playlist", "stop": "stops",
                                       "add_go": f"plays the folder `{o.get('mrl')}`",
                                       "volume": f"volume {o.get('volume')} of 256"}[d])
        elif d == "set-send-mute":
            mx = o["dest"].split("/")[-1]
            out.append(f"{pad}Wing `{o['src']}/send/MX{mx}/on` = {1 if o['mute'] == '0' else 0}")
        elif d == "set-mute":
            out.append(f"{pad}Wing `{o['sel']}/mute` " + ("toggles" if o["mute"] == "-1" else f"= {o['mute']}"))
        elif d == "set-fader":
            level = f"`{o['level_variables']}`" if o.get("level_use_variables") else o["level"]
            out.append(f"{pad}Wing `{o['sel']}/fdr` = {level} dB")
    return out


def behind(key):
    lines = []
    if key.left is not None:
        lines = ["Push:"] + describe(key.down, 1) + ["Turn left:"] + describe(key.left, 1) + \
                ["Turn right:"] + describe(key.right, 1)
    else:
        if key.up:
            lines += ["Tap:"] + describe(key.up, 1)
        if key.hold:
            lines.append(f"Hold {key.hold[0] / 1000:g} s:")
            lines += describe(key.hold[1], 1)
        lines += describe(key.down)
    return "<br>".join(line.replace("  ", "&nbsp;&nbsp;") for line in lines) or "Nothing"


def shows(key):
    if key.kind == "strip":
        return f"{key.show.get('doc') or key.show['title']} (live)"
    if key.kind == "dial":
        return f"Dial: {key.label}"
    if key.kind == "blank":
        return "Blank, showing its piece of the picture"
    return plain(key.label)


def page_table(number):
    rows = ["| Key | Shows | Does | What runs behind it |", "| --- | --- | --- | --- |"]
    keys = sorted((k for k in KEYS.values() if k.page == number), key=lambda k: (k.row, k.col))
    for k in keys:
        rows.append(f"| `{k.loc}` | {shows(k)} | {k.does} | {behind(k)} |")
    return "\n".join(rows)


def library_table(number):
    rows = ["| Key | Block | Does | Sends |", "| --- | --- | --- | --- |"]
    for k in sorted((k for k in KEYS.values() if k.page == number), key=lambda k: (k.row, k.col)):
        rows.append(f"| `{k.loc}` | {plain(k.label)} | {k.does} | {behind(k)} |")
    return "\n".join(rows)


def page_list_conns():
    """The TV connections in words, such as `tv1`, `tv2`, `tv5` and `tv6`."""
    names = [f"`{c}`" for c in TV_CONNS]
    return ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else "".join(names)


def page_list(pages):
    """Page numbers in words: 8, 9 and 12 to 15. A run of three or more reads as from one to another."""
    pages, runs = sorted(pages), []
    for p in pages:
        if runs and p == runs[-1][-1] + 1:
            runs[-1].append(p)
        else:
            runs.append([p])
    words = [f"{r[0]} to {r[-1]}" if len(r) > 2 else ", ".join(map(str, r)) for r in runs]
    return ", ".join(words[:-1]) + " and " + words[-1] if len(words) > 1 else words[0]


def write_doc(count, checks):
    t = []
    a = t.append
    a("# Stream Deck pages\n")
    a("This is every Stream Deck page, key by key, with what runs behind each one. It is generated from "
      "[build.py](../config/stream-deck/build.py), together with the importable file and the artwork, so all of them match.\n")
    a("Import [lobby.companionconfig](../config/stream-deck/lobby.companionconfig) into Companion instead of "
      "building these by hand. [Companion setup](07-companion-setup.md) has the steps.\n")
    a(f"**Status:** The file has {count} buttons and has not yet been imported into a real Companion. Its format, "
      "every action and every button element were checked against the Companion 5.1.3 and module source, every "
      f"expression in it was parsed and run, and its logic passed {checks} simulated checks. "
      "[Bench test 13](09-testing.md) is the real proof.\n")
    a("## How a press reaches the hardware\n")
    a("Real keys don't talk to hardware directly. Each one runs a block on a Library page, so a change happens in one place.\n")
    a("| Target | Connection | Message | Example |\n| --- | --- | --- | --- |\n"
      f"| Wing Rack | `wing`, {WING_IP} | Wing OSC through the Behringer module | `/bus/14/send/MX1/on` = 1 |\n"
      f"| Lobby sACN DMX Gateway | `dmx`, {GATEWAY_IP}, sACN universe {SACN_UNIVERSE}, unicast | Every channel's "
      "value from channel 1, through the sACN module's Set/Fade Values (multiple) | `166 166 166 166` and so on |\n"
      f"| Music | `music`, VLC on the Companion Mini PC, {MUSIC_HOST}:{MUSIC_PORT} | VLC's web interface through "
      f"the VideoLAN VLC module | Play the folder `{MUSIC_ROOT}/{PLAYLISTS[0][1]}` |\n"
      f"| Rack power | `power`, {POWER_IP}, UDP {POWER_PORT} | Console commands to a Juice Goose iP-1520 through "
      f"the generic TCP/UDP module, each ended with a carriage return | `DEACTIVATE`, then `POD1ON` |\n"
      f"| Powered speakers | {', '.join(f'`{c}`, {addr(ip)}' for c, ip in SPEAKER_PLUGS)} | On and off through "
      "the TP-Link Kasa Smart Plug module, one connection a plug | Power On |\n"
      f"| TVs | {page_list_conns()}, "
      + (f"{addr(TV_IP)}, VLAN 10 reservations" if not TV_IPS else ", ".join(f"`tv{n}` {tv_ip(n)}" for n, *_ in TVS))
      + f", TCP {TV_PORT} | Sony's Simple IP "
      "control through the generic TCP/UDP module: 24-byte messages, each ended with a line feed | "
      f"`{TV_POWER['power_on']}`, then `*SCINPT00000001{TV_ATEM_HDMI:08d}` for HDMI {TV_ATEM_HDMI} |\n"
      + f"| ATEM | `atem`, {ATEM_IP} on VLAN 30, 4 M/E Constellation HD | An output's source through "
      f"the Blackmagic ATEM module | Output {TV_AUX[1]} takes `$(custom:atem_stream)` |\n")
    a("An address with an x in it isn't on the [Suncrest Production Racks & Network Reference]"
      "(https://suncrest-production-racks-and-network-otlb.pages.grok.bot/) yet. Its connection is in the file but "
      "turned off, until build.py has the real address. That page is the source of truth for every address.\n")
    a("Key addresses read page/row/column from 0, the same form Companion uses. Rows and columns start at the top left.\n")
    a("On the Stream Deck +, rows 0 and 1 are the keys, row 2 is the touch strip, and row 3 is the dials.\n")
    a("## How it looks\n")
    a("Amber is lighting, warm white is the linear lights, blue is audio, violet is music, teal is the mics, purple "
      "is the iPad, green is on and red is off. A lit key glows in its color with a bright ring and a white icon: it "
      "is the active choice. On Home, the Lights key playing is green and Lights Off is red while the lights are "
      "off, so with the audio power key below, a glance shows whether the lights and the audio are on. A white ring "
      "marks the key a dial is pointed at, on Light Control and Audio Zones, and those "
      "keys show their level along the bottom. In iPad Mode, lighting keys go grey and show a lock. A green key with "
      "a check mark has just saved a look. While the audio system is off, the audio power key is red and says Turn "
      "Audio On, and the audio panels on the touch strip go grey. While it is on, that key is green and says Turn "
      "Audio Off. On Audio Zones, each zone key is green while it plays and red while it's off, and the switch "
      "works like the power key for the picked zone. The TV keys work the same way: green while a TV is on and red "
      "while it's off, with magenta marking what a TV shows.\n")
    a("Each page shows one picture across its eight keys, cut into a piece per key, and its touch strip is a lake "
      "reflecting the sky. Home is dawn, the sun cresting a ridge: over the lights row the sky brightens from Lights "
      "Off, under the moon, to Lights 3, nearest the sun. More, Playlists, Audio Source and Audio Zones are dusk, "
      "with the sun setting on the other side, Light Control is night under the northern lights, and the TV pages "
      "are the blue hour, a teal glow left on the horizon, so each part "
      "of the deck is easy to tell apart. Blank keys still show their piece. The picture allows for the bezel "
      f"between keys ({KEY_GAP} pixels, against a {KEY_PX}-pixel key), so it lines up across them. If it looks off "
      "on a real deck, measure a key and the gap between two keys and set `KEY_GAP` in build.py to 144 times the "
      "gap divided by the key.\n")
    a("The touch strip shows a live panel above each dial: what the dial does, its value, and a level bar that moves "
      "as you turn it.\n")
    a("Labels are live text, so you can rename a key in Companion without touching its artwork. The artwork is in "
      "[config/stream-deck/icons](../config/stream-deck/icons): 144-pixel keys, drawn larger than the Stream Deck +'s "
      "120-pixel keys so they stay sharp, and 200 by 100 touch strip panels, the size of each strip segment.\n")
    a(f"Inside Companion the same {len(LIBRARY)} images live in the image library, stored once, and keys refer to "
      "them by name, such as `$(image:dawn_r0c2_level2_active)`. Replacing an image there changes every key that "
      "uses it.\n")
    a("## Pages\n")
    a("Every station is a Stream Deck + with 8 keys, a touch strip and 4 dials, and they all share these pages. "
      "Each station has its own surface group, which sets the pages it may use. There's one station for now, at the "
      "entry door, and no deck at the rack. Every group starts on Home with every page, so to lock a door out of "
      "something, untick its page in that door's group.\n")
    a("The first two dials and the last one do the same thing on every page, so hands learn them. The third dial "
      "follows the page: Volume on Home, More, Playlists and the TV pages, the picked area on Light Control, "
      "Bluetooth on Audio Source, and the picked zone on Audio Zones.\n")
    a("![Stream Deck pages](images/stream-deck-pages.png)\n")
    notes = {
        2: "More is the jumping-off point to the pages below it. Its dials match Home's. Turn TVs On and Off "
           "switches every TV at once, and TVs opens the page for each TV.",
        7: f"A key for each of the {len(TVS)} TVs installed: green while it's on, with what it shows above its name, "
           "and red while it's off. Tap one to open its page. The spare key is blank. The "
           f"{len(TV_ROSTER) - len(TVS)} TVs still to come have no key until they're installed, and then need a "
           "second TVs page or a new layout.",
        3: f"{len(PLAYLISTS)} playlists and Home. Each playlist key plays the folder of the same name on the "
           "Companion Mini PC, shuffled and repeating, and is lit while it plays. In a silent room it starts music inside, the way Music on Home does. For music "
           "outside too, switch the entries on in Audio Zones. The Music Everywhere block stays in the Library for "
           "schedules, with no key.",
        4: "Tap an area to pick it, then turn the Area dial. Each key is lit while its area is on, with its level "
           "along the bottom. The levels belong to the looks: Lights 1, 2 and 3 set every area, and holding one of "
           "them saves every area as it is. With the lights off, turning an area up brings it on by itself, which "
           "suits a single light at night.",
        5: "Each source is lit while it plays anywhere, and they toggle like the ones on Home. The Bluetooth dial sets "
           "Bluetooth's level whether or not it is playing, and room buttons leave that level alone.",
        6: "Each zone is green while it plays and red while it's off. Tap a zone to pick it. The switch beside "
           "Vestibule then turns that zone on or off, and the Zone dial sets its volume. A zone switched on plays what the other zones are playing, or the source played last if "
           "nothing is, and turns the audio system on if it's off.",
    }
    first_tv = TV_PAGE[TVS[0][0]]
    for n in DECK_PAGES:
        if n in TV_PAGE.values() and n != first_tv:
            continue  # the TV pages are alike, so the first one stands for them all
        if n == first_tv:
            a(f"### Pages {page_list(TV_PAGE.values())}: each TV\n")
            a("Each TV has a page like this one, shown for the first TV. The first key names the TV and switches it, "
              "green and saying Turn Off while it's on, red and saying Turn On while it's off. The next five choose "
              "what it shows, turning it on if it's off, and the one it shows is lit. Back returns to TVs. A TV's "
              "page is 7 plus its number, so it stays put when the TVs still to come are installed.\n")
            a("| Page | TV | Variable | Shows when it comes on |\n| --- | --- | --- | --- |")
            for tn, name, _, default in TVS:
                a(f"| {TV_PAGE[tn]} | {name} | `tv{tn}_src` | {default} |")
            a("")
            a(page_table(n) + "\n")
            continue
        a(f"### Page {n}: {PAGES[n][0]}\n")
        if n in notes:
            a(notes[n] + "\n")
        if n == 6:
            a("| Zone | Speakers | Matrix | Variables | Normal fader |\n| --- | --- | --- | --- | --- |")
            where = {"Lobby": "The lobby's main pair", "Main Entry": "The courtyard pair",
                     "North Entry": "70V, under the soffit", "Bathrooms": "Bathroom speakers",
                     "Vestibule": "Vestibule speakers"}
            for z, name, mx, db, _ in ZONES:
                a(f"| {name} | {where[name]} | MX{mx} | `z{z}_src`, `z{z}_level` | {db} dB |")
            a("")
        a(page_table(n) + "\n")
    a("## Audio power\n")
    a("A Juice Goose iP-1520 powers the rack's switchable gear, and Kasa smart plugs power the powered speakers. Pod 1 "
      "holds the WING Rack and the wireless receivers, and pod 3 the amplifiers. The Wing powers down with the audio, "
      f"so it isn't worn when nobody uses it, and it needs about {WING_BOOT_S} seconds after pod 1 comes on before it "
      "takes commands. So Turn Audio On is in two steps:\n")
    a(f"1. `{POWER_ON}` Power On turns on pod 1 alone and sets `audio_power` to {AUDIO_BOOTING}, starting. The power key "
      "goes grey and says Audio Starting, and the audio panels say Starting. A source or zone picked now is kept, "
      "though the Wing can't hear it yet.\n"
      f"2. The Audio starting trigger checks every second. Once the Wing has had {WING_BOOT_S} seconds, it sets "
      f"`audio_power` to {AUDIO_AMPS} and runs `{POWER_READY}` Power Ready: pod 2, then pod 3, the amplifiers, "
      f"{AMPS_AFTER_MS / 1000:g} s later, then the speaker plugs. It sets `audio_power` to {AUDIO_ON}, and "
      f"{WING_SEND_AFTER_MS / 1000:g} s later `{WING_RESEND}` Wing Resend sends the Wing every zone's source and "
      "level as the deck has them, so whatever was picked while it booted plays.\n")
    a("Turning off, the speaker plugs go first, then a second later the Juice Goose sequences the pods off, 3 to 1: the "
      "amplifiers first and the Wing last. The amplifiers are never on while the Wing boots, so nothing pops. "
      f"`{POWER_OFF}` Power Off also stops a start that's under way, since each step of Power Ready checks "
      "`audio_power` first.\n")
    a(f"`audio_power` holds the state: {AUDIO_ON} while the system is on, {AUDIO_OFF} while it is off, and "
      f"{AUDIO_BOOTING} or {AUDIO_AMPS} while it starts. Power On, Power Ready, Power Off and the startup trigger "
      "change it, and only they talk to the Juice Goose and the plugs.\n")
    a("| Key | While the audio is off | While it starts | While it's on |\n| --- | --- | --- | --- |\n"
      "| Audio power key | Red, saying Turn Audio On. Press to turn the system on, with nothing playing | Grey, "
      "saying Audio Starting. A press does nothing | Green, saying Turn Audio Off. Press to turn every zone off, stop "
      "the music, then turn the amplifiers and the Wing off |\n"
      "| Auditorium, Music, Bluetooth, Lobby Stage | Press to turn the system on and play that source | Lit at once, "
      "and play once the Wing is up | Lit while its source plays anywhere. Press a lit key to turn its source off, "
      "leaving the system on. Press another to swap to it |\n"
      "| A playlist, the zone switch | Press to turn the system on and play | Kept, and played once the Wing is up "
      "| Plays, as before |\n"
      "| Volume, Mics, Bluetooth and Zone dials | Do nothing. Their panels say Off and go grey | Do nothing. Their "
      "panels say Starting | Work as usual |\n"
      "| The night schedule | Stays off | Turns it off | Turns the lights and the audio system off |\n")
    a("Only Auditorium, Music, Bluetooth and Lobby Stage toggle. A playlist key chooses what plays, so pressing it "
      "again keeps playing. On Audio Zones, the switch turns the picked zone off, and the system stays on.\n")
    a("Five seconds after Companion starts, the startup trigger sends the Juice Goose and the plugs the state in "
      "`audio_power`, so they always agree: with the audio on, it starts it again from pod 1, and with it off, it "
      "sequences the pods off. To use a different power switch, change only the power blocks and that trigger. To "
      "add a powered speaker, add its plug to `SPEAKER_PLUGS` in build.py. If the Wing needs longer to boot, change "
      "`WING_BOOT_S`.\n")
    a("## TVs\n")
    a(f"The Page has {len(TV_ROSTER)} TVs. {len(TVS)} go in first, and only they are in the file. Each keeps its "
      "state in one variable, " + ", ".join(f"`tv{n}_src`" for n, *_ in TVS[:-1]) + f" and `tv{TVS[-1][0]}_src`: "
      "what it shows, or Off. It can show " + ", ".join(f"{what} ({c})" for c, _, what in TV_CONTENT[:-1])
      + f" or {TV_CONTENT[-1][2]} ({TV_CONTENT[-1][0]}). A TV that comes on shows its default, from this "
      "table, rather than what it showed last, so it's always predictable. Choosing what a TV shows turns it on.\n")
    a("| TV | Default | Connection | ATEM output | Its rows in the Library |\n"
      "| --- | --- | --- | --- | --- |")
    for tn, name, _, default in TVS:
        pg, row = tv_rows(tn)
        conn = f"`tv{tn}`, {addr(tv_ip(tn))}"
        a(f"| {name} | {default} | {conn} | {TV_AUX[tn]} | `{pg}/{row}` and `{pg}/{row + 1}` |")
    a("")
    a("Still to come, pre-wired but not installed, so they're defined in build.py and left out of the file until "
      "`installed` is True: " + ", ".join(f"{name} (`tv{n}`, output {TV_AUX[n]})"
                                         for n, name, *_, installed, _ in TV_ROSTER if not installed) + ".\n")
    a("Each TV has its own ATEM output (Grant, 2026-12-13). Outputs 24 and 17 feed the two backstage TVs, which are "
      "turned on and managed from the auditorium, and the auditorium's own feeds, such as the attic projector, use "
      "others.\n")
    a("Every block that changes a TV sets its variable, then runs that TV's Send block, the first on its first row. "
      "The second row has a Show block for each thing it can show. Only "
      "the Send blocks talk to the TVs and the ATEM. Off turns the TV off. Anything else turns it on, and then:\n")
    a("| It shows | The ATEM | The TV |\n| --- | --- | --- |")
    for c, (var, number, what) in ATEM_SOURCES.items():
        a(f"| {c} | The TV's output takes the source in `{var}`, {number} to start with: {what} | HDMI {TV_ATEM_HDMI} |")
    a(f"| Local HDMI | Nothing | HDMI {TV_LOCAL_HDMI}, the wall plate beside it |")
    a("| USB | Nothing | Nothing. Simple IP control has no USB input, so someone picks the USB player with the TV's "
      "remote |\n")
    a(f"{TV_WAKE_MS / 1000:g} s later, each Send block sends the picture again, because a TV that was off may ignore an "
      "input change while it wakes. The source numbers are custom variables, so a technician can change them in "
      "Companion without touching a block. An ATEM numbers its inputs from 1, and 10010 is M/E 1 Program, 10020 M/E 2 "
      "Program, and so on. [TVs](15-tvs.md) has the settings each TV needs, and the TV sheet, "
      "[config/network/tvs.csv](../config/network/tvs.csv), lists each TV's address, model and cabling.\n")
    a("Turn TVs On, on More, turns on every TV that's off with its default. Turn TVs Off turns them all off. The "
      "night schedule turns every TV off with the lights and the audio, and the startup trigger sends every TV its "
      "state again.\n")
    a("## Dial speed\n")
    a(f"Every dial speeds up when it's turned quickly. A slow click moves one step: {LIGHT_STEP}% for the lights, "
      f"1 dB for audio. Clicks closer together than `turn_medium_ms` move {TURN_MEDIUM} steps each, and closer than "
      f"`turn_fast_ms` move {TURN_FAST}. They start at {TURN_MEDIUM_MS} and {TURN_FAST_MS} ms. Turning the other way, "
      "or turning a different dial, starts slow again. When the deck reports several clicks at once, each counts, "
      f"and one report moves at most {TURN_MAX} steps. Levels still stop at their limits.\n")
    a("Each turn first sets `turn_n` with this expression, shown for All Lights turning right. "
      "`$(this:delta)` is the number of clicks the deck reported, and `unixNow()` is the time in milliseconds:\n")
    a("```\n" + turn_speed("all+") + "\n```\n")
    a("Then the dial's block moves by `turn_n` steps. To change the feel, set `turn_medium_ms` and `turn_fast_ms` "
      "on the Variables page. Set both to 0 for one step a click.\n")
    a(f"A step on the Volume, Bluetooth and Mics dials is {FADER_STEP:g}% of the fader's travel, so they move the way the "
      "Wing's fader does, and their panels fill the bar to where the fader sits. The Wing's fader law, which the Wing "
      "module uses for fades, puts +10 to -10 dB on the top half of the travel, -10 to -30 dB on the next quarter, "
      "-30 to -60 dB on the next 3/16 and -60 to -90 dB on the last 1/16. So a step is 1 dB near the top, 2 dB from "
      "-10 to -30 dB and 4 dB from -30 to -60 dB. Each step works out where the level sits on the travel, moves it, "
      "turns it back into dB and rounds it to a whole dB. A level below the dial's bottom, such as -oo, comes up to "
      "the bottom first. The Zone dial moves 1 dB a step.\n")
    a("An audio dial moves a level Companion keeps in step with the Wing, such as `mic_level`. The Wing module "
      "reports a level only once the Wing has been quiet for 100 ms, so while a dial turns, the Wing's report is "
      "behind the clicks already sent. Working from it made the fader jump back. So from a dial's first click until "
      f"the Wing refresh, every {WING_POLL_S} seconds, runs after the dial has been still for `turn_settle_ms`, the "
      "dial's clicks and its panel use Companion's copy: each click sets `turn_held` to 1 when the same dial clicked "
      "last and the refresh hasn't run since. The refresh asks the Wing for every level and mute the panels show, "
      f"waits {WING_POLL_WAIT_MS} ms for the answers, then sets `wing_poll`. From then on the dial's next click works "
      "from the Wing's level, rounded, and the panel shows the Wing's level and follows any change made on the Wing. "
      f"`turn_settle_ms` starts at {TURN_SETTLE_MS} ms. Companion works out a panel's "
      "expression again only when a variable it read last time changes, never just because time passed, which is "
      "why a panel tests `turn_ms` against `wing_poll` and not against the clock.\n")
    a("## Lighting math\n")
    a("Companion keeps the lights as levels, and one block turns them into DMX. `lt_all` is the All Lights dial. "
      "`lt_linear` is the linear lights, and each area on Light Control has its own level: "
      + ", ".join(f"`lt_{slug(name)}`" for _, name, *_ in LIGHT_AREAS) + ". A Lights key sets `lt_all` to 100 and "
      "copies that look's saved levels in. Lights Off sets `lt_all` to 0 and keeps the rest, which is why turning "
      "All Lights brings the same look back.\n")
    a("Every channel's value is its full value, times `lt_all`, times its group's level. In iPad Mode every value is 0, "
      "and once the fade is over Companion stops sending, so the gateway follows the iPad. The sACN module takes a start channel and one value "
      "for each channel, separated by spaces, so the expression works out each group once, then lists every channel "
      f"from 1 to {len(dmx_slots())}, with 0 for any channel nobody uses. It goes out as sACN universe "
      f"{SACN_UNIVERSE}. This is the expression in `22/1/0` Compute DMX:\n")
    a("```\n" + compute_expr() + "\n```\n")
    a("| Channels | Level | Full value | What they are |\n| --- | --- | --- | --- |")
    for channels, variable, full, what in LIGHT_GROUPS:
        a(f"| {channels} | `{variable}` | {full} | {what} |")
    a("\n**These channels are placeholders.** Only 1 to 8, the UFMP8's zones, match real hardware, and even those "
      "wait for the patch sheet to say which zones are linear lights. The area channels were set before the dimmers "
      "were chosen. To change the patch, edit `22/1/0` in Companion, or `LIGHT_AREAS`, `LIGHT_GROUPS` and "
      "`STATIC_CHANNELS` in build.py before the first import. A fixture with a color mix that never changes can put "
      "those channels in `STATIC_CHANNELS`.\n")
    a("## Library\n")
    a("No surface shows these pages. Keep them where they are, because every real key points to them by address.\n")
    for page, (name, kind) in PAGES.items():  # headings come from the page names, so they always match Companion
        if kind != "library":
            continue
        a(f"### Page {page}: {name.removeprefix('Library: ')}\n")
        if page == TV_LIB_FIRST:
            a("Two rows for each TV, two TVs to a page: Send, On and Off, then a Show block for each thing it can "
              "show.\n")
        a(library_table(page) + "\n")
    a("## Triggers\n")
    a("| Trigger | Starts | Does |\n| --- | --- | --- |")
    for t_ in TRIGGERS.values():
        c = t_["control"]
        a(f"| {c['options']['name']} | {'On' if c['options']['enabled'] else 'Off'} | {t_['does']} |")
    a("\nThe three schedule triggers import turned off. Set their times and turn them on after launch. The startup "
      "and Wing refresh triggers start on.\n")
    a("## Custom variables\n")
    a("All of these keep their value through a restart, except " +
      ", ".join(f"`{n}`" for n in VARIABLES if n in PERSIST_OFF) + ".\n")
    a("| Variable | Holds | Starts as |\n| --- | --- | --- |")
    for name, (d, v) in VARIABLES.items():
        a(f"| `{name}` | {d} | {v or '(empty)'} |")
    a("\n## Change it later\n")
    a(f"- **Change how fast the dials speed up.** On the Variables page, set `turn_fast_ms` and `turn_medium_ms`. "
      f"Clicks closer together than those many milliseconds move {TURN_FAST} or {TURN_MEDIUM} steps instead of 1. "
      f"Raise them to speed up sooner, or set both to 0 for one step a click.\n")
    a(f"- **Change a look.** No station key saves (Grant, 2026-12-13: saving isn't on Home). Until the lighting "
      "screens bring a Save screen, set the lights at the station with the light dials and Light Control, then in "
      f"Companion's web page open Library page 22, pick Save 1, 2 or 3 ({', '.join(f'`{SAVE_LOC[n]}`' for n, *_ in LOOKS)}) "
      "and press Test. That look's key on Home turns green and says Saved. Every station and schedule uses the new "
      "look at once.\n"
      "- **Rename a playlist.** Change the label on page 3, the name in its Library block, and its folder's name.\n"
      "- **Change the songs.** Add or remove files in the playlist's SharePoint folder. The Mini PC syncs it, and "
      "the next play picks them up.\n"
      "- **Move the music.** Set `music_root` on the Variables page to where the playlist folders are.\n"
      "- **Change a room scene.** Edit its block on row 2 of page 21. Every station and schedule key follows.\n"
      "- **Change a normal level.** Edit `21/0/5`.\n"
      "- **Change the patch.** Edit `22/1/0`, as described in Lighting math.\n"
      "- **Rename an area or a zone.** Change the key's label. Its strip title lives in the third dial's panel on "
      "that page.\n"
      "- **Add a station.** Add the surface in Companion, give it its own surface group starting on page 1, and untick "
      "the pages it shouldn't use. Nothing in the pages changes.\n"
      f"- **Use a different power switch.** Edit `{POWER_ON}` Power On, `{POWER_READY}` Power Ready, `{POWER_OFF}` "
      "Power Off and the startup trigger. Every key that powers the system goes through those blocks.\n"
      f"- **Change what a TV shows when it comes on.** Edit its On block, the second on its first row on pages "
      f"{page_list(sorted({tv_rows(n)[0] for n, *_ in TVS}))}, to run another Show block on its second row.\n"
      "- **Change where Stream, Announcements, Custom or SDI come from.** Set `atem_stream`, `atem_announcements`, "
      "`atem_custom` or `atem_sdi` to another ATEM source number on Companion's Variables page. Every TV follows.\n"
      "- **Feed a TV from another ATEM output.** Edit the two ATEM actions in its Send block, the first on its first "
      f"row on pages {page_list(sorted({tv_rows(n)[0] for n, *_ in TVS}))}.\n"
      "- **Move a TV to another address.** Change the host of its `tv` connection, and the TV sheet.\n"
      "- **Use other TVs.** Replace the `tv` connections, and the TV actions in each Send block. Every key, the "
      "schedule and the startup trigger already go through the Send blocks.\n")
    a("After any change, export the configuration from Companion and commit it next to this file. From then on, that export is the "
      "live copy and `build.py` is only a record of the first version.\n")
    DOC.write_text("\n".join(t), encoding="utf-8", newline="\n")


# ---------------------------------------------------------------- layout images
def resolve(sim, v):
    if not is_wrapped(v):
        return v
    return sim.eval(v["value"]) if v["isExpression"] else (sim.text(v["value"]) if isinstance(v["value"], str) else v["value"])


def css_color(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return f"#{int(v) & 0xFFFFFF:06x}"
    return str(v)


def arc_path(cx, cy, r, start, end):
    def point(deg):
        a = math.radians(deg)
        return cx + r * math.sin(a), cy - r * math.cos(a)
    (x1, y1), (x2, y2) = point(start), point(end)
    large = 1 if (end - start) % 360 > 180 else 0
    return f"M{x1:.2f} {y1:.2f}A{r:.2f} {r:.2f} 0 {large} 1 {x2:.2f} {y2:.2f}"


def preview(ctrl, sim, w, h):
    """HTML that draws a button the way Companion's layered renderer will, for the layout images."""
    layers = {el["id"]: dict(el) for el in ctrl["style"]["layers"]}
    for f in ctrl["feedbacks"]:
        if truthy(sim.eval(f["options"]["expression"]["value"])):
            for o in f["styleOverrides"]:
                layers[o["elementId"]][o["elementProperty"]] = o["override"]
    out = []
    for el in layers.values():
        if el["type"] == "canvas":
            continue
        g = {name: resolve(sim, v) for name, v in el.items() if is_wrapped(v)}
        if not truthy(g["enabled"]):
            continue
        x, y, ww, hh = g["x"] * w / 100, g["y"] * h / 100, to_num(g["width"]) * w / 100, g["height"] * h / 100
        box = (f"position:absolute;left:{x:.1f}px;top:{y:.1f}px;width:{ww:.1f}px;height:{hh:.1f}px;"
               f"opacity:{to_num(g['opacity']) / 100:g}")
        if el["type"] == "box":
            radius = g["cornerRadius"] / 100 * min(ww, hh) / 2
            out.append(f'<div style="{box};background:{css_color(g["color"])};border-radius:{radius:.1f}px"></div>')
        elif el["type"] == "image":
            out.append(f'<img style="{box}" src="{g["base64Image"]}">')
        elif el["type"] == "text":
            inner = hh * 0.97
            size = g["fontsize"] * inner / 100 / 1.2
            align = {"left": "flex-start", "center": "center", "right": "flex-end"}
            out.append(f'<div class="fit" style="{box};display:flex;align-items:{align[g["valign"]]};'
                       f'justify-content:{align[g["halign"]]};text-align:{g["halign"]};color:{css_color(g["color"])};'
                       f'font-weight:{700 if g["weight"] == "bold" else 500};font-size:{size:.1f}px;line-height:1.2">'
                       f'<span>{html.escape(js_str(g["text"])).replace(chr(10), "<br>")}</span></div>')
        elif el["type"] == "circle":
            stroke = g["borderWidth"] / 100 * max(w, h)
            r = min(ww, hh) / 2 - stroke / 2
            cx, cy = x + ww / 2, y + hh / 2
            path = arc_path(cx, cy, r, g["startAngle"], to_num(g["endAngle"]))
            out.append(f'<svg style="position:absolute;left:0;top:0" width="{w}" height="{h}"><path d="{path}" '
                       f'fill="none" stroke="{css_color(g["borderColor"])}" stroke-width="{stroke:.1f}" '
                       f'stroke-linecap="round"/></svg>')
    return f'<div class="btn" style="width:{w}px;height:{h}px">{"".join(out)}</div>'


def sample_state(ipad=False):
    s = Sim()
    s.press("1/0/2")
    for _ in range(4):
        s.turn("1/3/0", "left")
    s.press("4/1/1")  # the Fireplace turned off
    for _ in range(14):
        s.turn("4/3/2", "left")
    s.press("4/0/1")  # Chandeliers picked and turned up
    s.turn("4/3/2", "right")
    s.turn("4/3/2", "right")
    s.press(SCENE_LOC["Music Inside"])
    s.wing[f"ch{MIC_CH}_level"] = -8.0
    s.press(TVS_KEY)  # every TV on, then the Meeting Room off and Lobby Main switched to the stream
    s.press(f"{TV_PAGE[6]}/0/0")
    s.press(f"{TV_PAGE[1]}/0/1")
    if ipad:
        s.press(IPAD_KEY, held=True)
    return s


def layout(cards, path, width, title, note):
    rows, cols, size = 2, 4, 104
    gap = round(size * KEY_GAP / KEY_PX)  # the deck's real spacing, so the Home picture lines up across keys
    html_cards = []
    for n, caption, sim in cards:
        grid = "".join(
            preview(CONTROLS[f"{n}/{r}/{c}"], sim, size, size) if f"{n}/{r}/{c}" in CONTROLS
            else f'<div class="btn empty" style="width:{size}px;height:{size}px"></div>'
            for r in range(rows) for c in range(cols))
        cell_w = (cols * size + (cols - 1) * gap) / 4
        strip = "".join(preview(CONTROLS[f"{n}/2/{c}"], sim, int(cell_w), int(cell_w / 2)) for c in range(4))
        dials = "".join(f'<div class="dialcell"><div class="dial"></div><div class="dlabel">'
                        f'{html.escape(KEYS[f"{n}/3/{c}"].label)}</div></div>' for c in range(4))
        extra = f'<div class="strip">{strip}</div><div class="dials">{dials}</div>'
        html_cards.append(f'<div class="card"><h2>{html.escape(caption)}</h2><div class="deck">'
                          f'<div class="grid" style="grid-template-columns:repeat({cols},{size}px);gap:{gap}px">{grid}</div>'
                          f'{extra}</div></div>')
    page = f"""<!doctype html><meta charset="utf-8"><style>
body{{margin:0;padding:28px;width:{width}px;background:#f3f1ec;font-family:'Segoe UI',Arial,sans-serif;color:#1c2024}}
h1{{font-size:26px;margin:0 0 4px}} p{{margin:0 0 22px;color:#555;max-width:{width - 40}px}}
.wrap{{display:flex;flex-wrap:wrap;gap:28px}} h2{{font-size:15px;margin:0 0 8px;font-weight:600}}
.deck{{background:#17191c;border-radius:18px;padding:16px;display:inline-block;box-shadow:0 6px 18px rgba(0,0,0,.18)}}
.grid{{display:grid;gap:10px}} .btn{{position:relative;overflow:hidden;border-radius:10px;background:#000}}
.btn.empty{{background:#0d0e10}} .fit span{{white-space:nowrap;display:inline-block}}
.strip{{display:flex;margin-top:12px;border-radius:6px;overflow:hidden}} .strip .btn{{border-radius:0}}
.dials{{display:grid;grid-template-columns:repeat(4,1fr);margin-top:12px;justify-items:center}}
.dialcell{{display:flex;flex-direction:column;align-items:center;gap:6px}}
.dial{{width:50px;height:50px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#5a5d63,#232528);
border:2px solid #3a3d42;box-shadow:inset 0 -3px 6px rgba(0,0,0,.4)}}
.dlabel{{color:#aab3bf;font-size:12px;font-weight:600}}</style>
<h1>{html.escape(title)}</h1><p>{html.escape(note)}</p><div class="wrap">{''.join(html_cards)}</div>
<script>for(const d of document.querySelectorAll('.fit')){{const s=d.firstElementChild;let f=parseFloat(d.style.fontSize);
while((s.offsetWidth>d.clientWidth*0.96||s.offsetHeight>d.clientHeight*1.02)&&f>5){{f-=0.5;d.style.fontSize=f+'px'}}}}</script>"""
    target = path.with_suffix(".html")
    target.write_text(page, encoding="utf-8")
    return target


CONTROLS: dict[str, dict] = {}


def main():
    sys.stdout.reconfigure(errors="replace")  # a check's name may hold a character the console can't show, such as ∞
    build_library()
    build_pages()
    build_triggers()
    with tempfile.TemporaryDirectory() as tmp_name:
        tmp = Path(tmp_name)
        profile = str(tmp / "profile")
        images = render_art(profile, tmp)
        for k in KEYS.values():
            CONTROLS[k.loc] = control(k, images)
        errors = validate(CONTROLS)
        count, failed = tests()
        print(f"buttons: {len(KEYS)}  structure errors: {len(errors)}  logic checks: {count}  failed: {len(failed)}")
        for line in errors[:40] + failed:
            print("  FAIL", line)
        if errors or failed:
            sys.exit(1)
        data = export()
        out = HERE / "lobby.companionconfig"
        out.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        print(f"config: {out.stat().st_size // 1024} KB, artwork: {len(images)}")
        IMAGES.mkdir(exist_ok=True)
        write_doc(len(KEYS), count)
        live, ipad, off = sample_state(), sample_state(ipad=True), sample_state()
        off.press("1/1/0")
        hint = sample_state()
        hint.press("1/0/0")  # a tap on Lights Off: the lights go off and Home says how to close up
        first = TV_PAGE[TVS[0][0]]
        shown = [n for n in DECK_PAGES if n not in TV_PAGE.values()]
        for cards, name, width, height, title, note in (
                ([(n, f"Page {n}: {PAGES[n][0]}", live) for n in shown]
                 + [(first, f"Pages {page_list(TV_PAGE.values())}: each TV, here the {PAGES[first][0]}", live),
                    (1, "Home in iPad Mode", ipad), (1, "Home with the audio off", off),
                    (4, "Light Control in iPad Mode", ipad), (1, "Home after a tap on Lights Off", hint)],
                 "stream-deck-pages", 1720, 2100, "Stream Deck + pages, shared by every station",
                 "The touch strip shows each dial's value live. Shown with Lights 2 at 80%, music playing inside, "
                 "the mics at -8 dB, the Fireplace turned off, Chandeliers picked and turned up, Lobby picked "
                 "on Audio Zones, and every TV on but the Meeting Room, with the Lobby Main TV switched to the stream. The last "
                 "four cards show the lights locked in iPad Mode, the audio system off, with the power key red "
                 "and saying Turn Audio On and the audio dials greyed out, and Home just after a tap on Lights Off, "
                 f"saying to hold it for {CLOSE_HOLD_MS // 1000} seconds to close up."),):
            page = layout(cards, tmp / name, width, title, note)
            target = IMAGES / f"{name}.png"
            chrome(profile, f"--screenshot={target}", f"--window-size={width + 56},{height}",
                   "--virtual-time-budget=5000", page.as_uri())
            print(name, target.exists(), target.stat().st_size // 1024, "KB")
        real = sum(1 for k in KEYS.values() if PAGES[k.page][1] != "library")
        print(f"surface buttons: {real}, library blocks: {len(KEYS) - real}")


if __name__ == "__main__":
    main()
