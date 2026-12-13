# Screen flow proposals

These are proposals. Only what Grant has approved is built: the Stream Deck file behaves as [Stream Deck pages](14-stream-deck-pages.md) describes. Each item shows the page as it is now and as it would be, what it costs, and the question to answer.

The grids show the 8 keys of a Stream Deck +, top row first. A key address reads page/row/column from 0.

**Grant's rule for all of them (2026-12-13):** the deck has to be easy to use and to discover. Whatever the process, it has to be obvious what to do, and people generally shouldn't have to leave Home.

| # | Item | Where it stands |
| --- | --- | --- |
| 1 | Back and Home | Waiting for an answer |
| 2 | Shutting everything down | Grant: a hold is fine only if the deck shows it. Two ways below |
| 3 | Saving a look | Grant: off Home, with a confirmation. Where it goes is below |
| 4 | A locked-out More key | Doesn't apply: one station, with every page |
| 5 | Audio Source's blank keys | Explained again below |
| 6 | Return to Home | Built, after 60 seconds untouched |
| 7 | Ten TVs | Later, once the church has lived in the space |

## 1. Back and Home work differently from page to page

**Now.** Audio Source (5) and Audio Zones (6) have Back, to More, and Home. Playlists (3), Light Control (4) and TVs (7) have Home only, so getting back to More takes two presses, Home then More. A TV's page (8 and on) has Back, to TVs, and no Home, so Home takes two presses, Back then Home.

Playlists and Light Control use all 8 keys, 7 items and Home, so a Back key there means moving or dropping an item. TVs has room now that it shows only the 6 installed TVs.

**Proposal for TVs.** Move Stage Right up into the spare key and put Back where it was, so TVs matches Audio Source and Audio Zones.

```
Now                                              Proposed
| Lobby Main | Lobby Side | Stage Left  | -    |   | Lobby Main | Lobby Side | Stage Left | Stage Right |
| Kitchen    | Meeting Rm | Stage Right | Home |   | Kitchen    | Meeting Rm | Back       | Home        |
```

Cost: Stage Right moves from `7/1/2` to `7/0/3`. It uses the spare key, which item 7 also needs later.

**Proposal for each TV's page.** Two choices:

- **A.** Leave Back as the only way out. Home is two presses, but every TV page reads the same.
- **B.** Replace USB with Home. USB only turns the TV on and leaves the rest to the remote, so it's the least useful key on the page.

```
Now                                             B
| Turn Off | Stream | Announcements | Custom |   | Turn Off | Stream     | Announcements | Custom |
| SDI      | USB    | Local HDMI    | Back   |   | SDI      | Local HDMI | Back          | Home   |
```

**Playlists and Light Control.** Leave them with Home only, since both are a press from More and Home is where people usually go next. The other way is to drop a playlist or a light area to make room for Back.

**Recommended:** move Stage Right and add Back on TVs, A for the TV pages, and leave Playlists and Light Control as they are. Grant's rule, that people shouldn't generally have to leave the main screen, and the return to Home (item 6) make this less pressing.

**Question, still open:** Move Stage Right and add Back on TVs? A or B for the TV pages? Leave Playlists and Light Control as they are?

## 2. Shutting everything down takes four presses over two screens

**Now.** Lights Off and Turn Audio Off on Home, then More, then Turn TVs Off. A Close Up block exists in the Library, `22/2/6`: it leaves iPad Mode and turns off the lights, every TV and the audio. No key runs it. Only the night schedule does, at 22:00, and that schedule is off at first.

**Grant (2026-12-13):** if it's a hold, the deck has to say so, perhaps with a message after a press saying to hold to shut the system down. Open to ideas.

**Options.** Both keep Lights Off where it is, so nothing moves on Home.

- **A. A tap shows how, a hold does it.** A tap on Lights Off fades the lights out, as now. For the next 10 seconds the key reads **Hold: All Off**, and the touch strip, across all four panels, reads **Hold Lights Off for 3 seconds to turn off everything: lights, audio and TVs**. Holding the key for 3 seconds runs Close Up, and the key shows a check. The message appears exactly when someone is closing up, so nobody has to be shown it, and a hold is hard to do by accident.
- **B. A second tap, no hold.** After Lights Off, while the audio or a TV is still on, the key changes to **All Off** for 10 seconds. A tap on it turns off the audio and the TVs. There's nothing to learn, because the key says what it does. The cost: a quick double tap during an event would turn the audio off, so the key changes only after the lights finish fading, 2 seconds.

```
A: after a tap on Lights Off
| Hold: All Off | Lights 1   | Lights 2 | Lights 3 |
| Turn Audio Off | Auditorium | Music   | More     |
strip: Hold Lights Off for 3 seconds to turn off everything: lights, audio and TVs

B: after a tap on Lights Off, while audio or a TV is on
| All Off       | Lights 1   | Lights 2 | Lights 3 |
| Turn Audio Off | Auditorium | Music   | More     |
```

Either way, turn on the night schedule as a backstop, so anything left on goes off at 22:00.

**Recommended:** A, since it's Grant's idea and the safer of the two.

**Question:** A or B? Or another idea?

## 3. Saving a look

**Now.** Holding Lights 1, 2 or 3 on Home for 3 seconds saves the lights as they are into that look, at once, with no confirmation.

**Grant (2026-12-13):** a confirmation is fine, and saving shouldn't be on Home. The Home keys should just work.

**Proposal.** Lights 1 to 3 on Home become tap only. Saving moves to Light Control, where people set the areas, as a **Save Look** key. It opens a small Save page with Lights 1, Lights 2 and Lights 3. Tapping one turns it into **Tap again to save** for 5 seconds. A second tap saves, and the key shows a check. Doing nothing, or pressing anything else, cancels.

```
Light Control, proposed                               Save page, new
| Cafe   | Chandeliers | Entry Hall | Sconces |      | Lights 1 | Lights 2 | Lights 3 | -    |
| Soffit | Save Look   | Outside    | Home    |      | -        | -        | Back     | Home |
```

**Cost.** Light Control is full, 7 areas and Home, so one area gives way. Soffit or Fireplace is the natural one: neither is on the Page's list of candidate loads, and the lobby lighting isn't worked out yet, so the areas will change anyway. The grid shows Fireplace giving way. The Save page is a new page after the TV pages, which renumbers nothing before it.

**Question:** Save Look on Light Control in place of Fireplace, Soffit or another area?

## 4. A station locked out of More still shows the More key

**Doesn't apply now.** There's one station, at the entry door, and it has every page. If a door is ever locked out of More, the fix is a second Home page for it with More replaced by a blank key, since Companion draws a key the same on every station.

## 5. Audio Source has two blank keys

**Now.** Audio Source, page 5, picks what plays: Auditorium, Music, Bluetooth and Lobby Stage on the top row. The bottom row has Back and Home on the right, and the two keys on its left, `5/1/0` and `5/1/1`, do nothing. They're empty because nothing needed them.

**Options,** any two of, or neither:

- **Playlists**, which opens the Playlists page, so choosing a playlist doesn't mean going back through More
- **All Audio Off**, which turns every zone off but leaves the amplifiers on, so the next source starts at once
- **Music Everywhere**, which plays the playlist in every zone, outside too
- Leave them blank

```
Now                                                Proposed, for example
| Auditorium | Music | Bluetooth | Lobby Stage |   | Auditorium | Music     | Bluetooth | Lobby Stage |
| -          | -     | Back      | Home        |   | Playlists  | Audio Off | Back      | Home        |
```

**Question:** Fill them, and with which? Leaving them blank is fine too.

## 6. Return to Home

**Built (Grant, 2026-12-13).** Once nobody has touched a key or dial for 60 seconds, each station on another page goes back to Home, the rack deck too. The 60 seconds is `HOME_AFTER_S` in build.py. The timer counts touches on every station together, which is fine with one door station. [Bench test 17](09-testing.md) checks it.

## 7. Ten TVs don't fit on one TVs page

**Later (Grant, 2026-12-13),** once the church has lived in the space. TVs holds the 6 installed TVs, a spare key and Home, and the 4 future TVs, Cafe TV #1 and #2, the Mission Wall and the Fireplace Mantle, don't fit. The idea for then: split TVs in two, the lobby's TVs on the first page and the rest on an Other TVs page reached from it.
