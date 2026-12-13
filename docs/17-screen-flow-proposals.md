# Screen flow proposals

These are proposals only. None of them is built: the Stream Deck file behaves as [Stream Deck pages](14-stream-deck-pages.md) describes. Each one shows the page as it is now and as it would be, what it costs, and the question to answer. Grant approves or turns down each by number, and only the approved ones go into build.py.

The grids show the 8 keys of a Stream Deck +, top row first. A key address reads page/row/column from 0.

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

**Question:** Move Stage Right and add Back on TVs? A or B for the TV pages? Leave Playlists and Light Control as they are?

## 2. Shutting everything down takes four presses over two screens

**Now.** Lights Off and Turn Audio Off on Home, then More, then Turn TVs Off. A Close Up block exists in the Library, `22/2/6`: it leaves iPad Mode and turns off the lights, every TV and the audio. No key runs it. Only the night schedule does, at 22:00, and that schedule is off at first. The open items list "one button for everything" as later, not yet.

**Options.**

- **A. Hold Lights Off for 3 seconds to close up.** A tap still turns the lights off. A hold runs Close Up and the key says All Off. No key moves, it works from Home on every station, including a door locked out of More, and it matches holding a Lights key to save. The cost is that a hold is invisible until someone is shown it.
- **B. A Close Up key on More, in place of Turn TVs On/Off, which moves to the TVs page's spare key.** Shutdown becomes More, then Close Up. The cost: turning every TV on in the morning moves a page deeper, and the spare key on TVs is gone (see items 1 and 7).
- **C. Leave it.** Turn on the night schedule so anything left on goes off at 22:00.

```
A: Home, unchanged keys                        B: More
| Lights Off  | Lights 1 | Lights 2 | Lights 3 | | Light Control | Audio Source | Audio Zones | Playlists |
|  tap: lights off, hold 3 s: everything off   | | iPad Mode     | Close Up     | TVs         | Home      |
```

**Recommended:** A, with the night schedule on as a backstop.

**Question:** A, B or C? Should a door station be able to close up everything?

## 3. Saving a look has no protection

**Now.** Holding Lights 1, 2 or 3 on Home for 3 seconds saves the lights as they are into that look, for every station and every schedule, at once. There's no confirmation. It can't be locked out at a door, because it's on Home, which every station keeps.

**Options.**

- **A. A confirmation.** After the hold, the key flashes Save? and a second tap within 5 seconds saves. Doing nothing, or pressing anything else, cancels. No layout change.
- **B. Save only from Light Control.** Holding an area key there, or a new Save key, saves. A door can then be locked out of saving by taking Light Control out of its pages. Light Control is full, 7 areas and Home, so it needs the hold, or a key given up.
- **C. A PIN.** Companion's PIN lock covers a whole deck, not one action, so a PIN only for saving means a keypad page built from keys. It's the most work, and the most for volunteers to learn.
- **D. Leave it,** and rely on the 3 second hold.

**Recommended:** A. Add B too if any door is locked out of Light Control.

**Question:** A, B, C or D?

## 4. A station locked out of More still shows the More key

**Now.** Taking More out of a door's allowed pages leaves the More key on its Home. Pressing it does nothing: Companion sends the deck to its first allowed page, which is Home again.

Every station shares the same pages, and Companion draws a key the same on every deck that shows it. So the shared More key can't look disabled on one door and normal on the rack.

**Options.**

- **A. Leave it.** It works, it just does nothing at a locked door.
- **B. A Home page for locked doors.** build.py makes a second Home with More replaced by a blank key, or by Close Up if item 2's B is chosen, and a locked door's surface group starts on it. build.py writes both pages from one definition, so they stay alike.

```
Home now                                       B: Home for a locked door
| Lights Off   | Lights 1   | Lights 2 | Lights 3 | | Lights Off   | Lights 1   | Lights 2 | Lights 3 |
| Turn Audio Off | Auditorium | Music  | More     | | Turn Audio Off | Auditorium | Music  | (blank)  |
```

**Recommended:** B, if any door is going to be locked out of More. Otherwise A.

**Question:** Will any door be locked out of More? If so, A or B?

## 5. Audio Source has two blank keys

**Now.** `5/1/0` and `5/1/1` are blank. [Open items](12-open-items.md) asks what goes there, if anything.

**Options,** any two of:

- **Playlists**, which opens page 3, so choosing a playlist doesn't mean going back through More
- **All Audio Off**, the scene already in the Library, `21/2/5`: every zone off, the amplifiers left on
- **Music Everywhere**, the scene already in the Library: the playlist in every zone, outside too
- Leave them blank

```
Now                                                Proposed, for example
| Auditorium | Music | Bluetooth | Lobby Stage |   | Auditorium | Music     | Bluetooth | Lobby Stage |
| -          | -     | Back      | Home        |   | Playlists  | Audio Off | Back      | Home        |
```

**Question:** Which, if any?

## 6. Nothing takes a station back to Home

**Now.** A station stays on whatever page the last person left it on, until someone presses Home. Swiping the touch strip to turn pages is off ([Companion setup](07-companion-setup.md), step 5), so a stray swipe can't move it, but nothing brings it back either.

**Proposal.** After a set time with no press, 2 minutes for example, each station returns to Home. The rack deck could stay where it is, since technicians use it. How to build it in Companion 5.1.3 is still to check: a trigger that watches for the last key press and sends the decks Home is the likely way, so it may work for all stations together rather than one at a time.

**Question:** Do you want a return to Home? After how long, and on the rack deck too?

## 7. Ten TVs don't fit on one TVs page

**Now.** TVs holds the 6 installed TVs, a spare key and Home. The Page has 4 more TVs to come, Cafe TV #1 and #2, the Mission Wall and the Fireplace Mantle, and 10 TVs can't fit on 8 keys. Their TV pages are already set aside: 10, 11, 16 and 17.

**Proposal.** When they go in, split TVs in two: the lobby's TVs on the first page, and the rest on a second, Other TVs, reached from the first.

```
TVs, page 7                                          Other TVs, a new page such as 18
| Lobby Main | Lobby Side | Cafe 1        | Cafe 2   | | Kitchen | Meeting Room | Stage Right | Stage Left |
| Mission Wall | Fireplace Mantle | Other TVs | Home | | -       | -            | Back        | Home       |
```

Cost: the Kitchen, Meeting Room and backstage keys move to the new page, and Back on TVs (item 1) gives way to Other TVs. Turn TVs On/Off on More still switches all ten.

**Question:** Split this way, or group the TVs another way? Nothing changes until the future TVs are installed.
