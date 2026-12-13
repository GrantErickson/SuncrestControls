# Screen flow proposals

These are proposals. Only what Grant has approved is built: the Stream Deck file behaves as [Stream Deck pages](14-stream-deck-pages.md) describes. Each item shows the page as it is now and as it would be, what it costs, and the question to answer.

The grids show the 8 keys of a Stream Deck +, top row first. A key address reads page/row/column from 0.

**Grant's rule for all of them (2026-12-13):** the deck has to be easy to use and to discover. Whatever the process, it has to be obvious what to do, and people generally shouldn't have to leave Home. Blank keys are fine: not every key needs filling.

| # | Item | Where it stands |
| --- | --- | --- |
| 1 | Back and Home | Waits (Grant, 2026-12-13). Nothing changes for now |
| 2 | Shutting everything down | Built: option A (Grant, 2026-12-13) |
| 3 | Saving a look | Off Home now (Grant, 2026-12-13). The Save screen comes with the lighting details |
| 4 | A locked-out More key | Doesn't apply: one station, with every page |
| 5 | Audio Source's blank keys | Stay blank (Grant, 2026-12-13) |
| 6 | Return to Home | Built, after 60 seconds untouched |
| 7 | More TVs than fit | Later, once the church has lived in the space |

## 1. Back and Home work differently from page to page

**Now.** Audio Source (5) and Audio Zones (6) have Back, to More, and Home. Playlists (3), Light Control (4) and TVs (7) have Home only, so getting back to More takes two presses, Home then More. A TV's page (8 to 11) has Back, to TVs, and no Home, so Home takes two presses, Back then Home.

Playlists and Light Control use all 8 keys, 7 items and Home, so a Back key there means moving or dropping an item. TVs now shows only the 4 lobby TVs, since the backstage TVs went to the auditorium, so it has three blank keys.

**Proposal for TVs.** Put Back in the blank key beside Home, so TVs matches Audio Source and Audio Zones. No key moves.

```
Now                                             Proposed
| Lobby Main | Lobby Side | -  | -    |         | Lobby Main | Lobby Side | -    | -    |
| Kitchen    | Meeting Rm | -  | Home |         | Kitchen    | Meeting Rm | Back | Home |
```

**Proposal for each TV's page.** Two choices:

- **A.** Leave Back as the only way out. Home is two presses, but every TV page reads the same.
- **B.** Replace USB with Home. USB only turns the TV on and leaves the rest to the remote, so it's the least useful key on the page.

```
Now                                             B
| Turn Off | Stream | Announcements | Custom |   | Turn Off | Stream     | Announcements | Custom |
| SDI      | USB    | Local HDMI    | Back   |   | SDI      | Local HDMI | Back          | Home   |
```

**Playlists and Light Control.** Leave them with Home only, since both are a press from More and Home is where people usually go next. Light Control waits for the lighting details anyway (item 3).

**Recommended:** Back on TVs, A for the TV pages, and leave Playlists as it is. Grant's rule, that people shouldn't generally have to leave Home, and the return to Home (item 6) make this less pressing.

**Grant (2026-12-13):** fine to wait. TVs keeps its blank keys, and the TV pages keep Back as their only way out, for now.

## 2. Shutting everything down

**Built: option A (Grant, 2026-12-13).** A tap on **Lights Off** fades the lights out, as before. For the next 10 seconds the key reads **Hold: All Off**, with the power symbol, and the touch strip spells it out across its four panels. Holding Lights Off for 3 seconds runs Close Up: the lights, every TV and the audio go off, iPad Mode ends, and the key shows a check and says **All Off**. Another tap starts the 10 seconds again. The hint shows only on Home, and works in iPad Mode too. [Bench test 18](09-testing.md) checks it, and the last card in [Stream Deck pages](14-stream-deck-pages.md#pages) shows it.

```
Home, after a tap on Lights Off
| Hold: All Off  | Lights 1   | Lights 2 | Lights 3 |
| Turn Audio Off | Auditorium | Music    | More     |
strip: HOLD Lights Off | FOR 3 seconds | TURNS OFF Lights, audio | AND the TVs
```

The night schedule, which runs the same Close Up at 22:00, stays off: no backstop for now (Grant, 2026-12-13).

## 3. Saving a look

**Built: saving is off Home (Grant, 2026-12-13).** Lights 1, 2 and 3 only play their looks, and holding them saves nothing. Until the Save screen exists, a technician saves from Companion's web page: Library page 22, Save 1, 2 or 3 (`22/0/5` to `22/0/7`), and the button editor's **Test** button. The look's key on Home still says Saved for a moment.

**Grant (2026-12-13).** The lighting screens wait until the lighting details are worked out: which loads go on which dimmer channels, and so the light areas. His direction for then:

- Keys and dials adjust the lights. Anyone can make changes, and they aren't saved.
- A separate screen holds the save buttons, Lights 1 to 3, and saving there asks for a confirmation.
- Saving should probably sit behind a PIN or something like it.
- Saving comes off Home, so the Home keys just play the looks. Done.

**Notes for then.** Companion's own PIN lock covers a whole station, not one page or action, so a PIN only for saving means a keypad page built from keys, four digits and a Clear, with the code in a custom variable. A lighter choice is a hidden way in, such as holding a key on Light Control for 5 seconds, which keeps casual hands out but isn't a lock. Light Control is full, 7 areas and Home, so the way to the Save screen takes the place of an area, which the lighting design will settle.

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

**Grant (2026-12-13):** leave them blank. Blank keys are fine generally, and not every key needs filling.

## 6. Return to Home

**Built (Grant, 2026-12-13).** Once nobody has touched a key or dial for 60 seconds, each station on another page goes back to Home, the rack deck too. The 60 seconds is `HOME_AFTER_S` in build.py. The timer counts touches on every station together, which is fine with one door station. [Bench test 17](09-testing.md) checks it.

## 7. More TVs than fit on one TVs page

**Later (Grant, 2026-12-13),** once the church has lived in the space. TVs holds the 4 lobby TVs, three blank keys and Home. The 4 future TVs, Cafe TV #1 and #2, the Mission Wall and the Fireplace Mantle, make 8, which don't fit beside Home on 8 keys. The idea for then: the most-used TVs on the first page, and the rest on a second TVs page reached from it.
