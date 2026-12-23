# Compendia

An unofficial encyclopedia reader for the first PlayStation. One disc holds the text of all
286,945 articles of Simple English Wikipedia (dump of 1 December 2026) plus about 98,000 alternative titles.
It is not made or endorsed by the Wikimedia Foundation or Sony.

![Main menu](docs/screenshot-home.png)
![An article](docs/screenshot-article.png)

**[Download the disc image](https://github.com/dieteradant/compendia/releases/latest)** (220 MB zip), unpack it and
open `compendia.cue` in a PS1 emulator, with `compendia.bin` in the same folder. Tested in PCSX-Redux with its
built-in OpenBIOS. It has not been tried on a real console, which would need a modchip or similar.

## Controls

| Button | In an article | In search |
|---|---|---|
| Up / Down | scroll | move |
| L1 / R1 | previous / next page | previous / next page of results |
| L2 / R2 | previous / next section | |
| Left / Right | choose a link | move; right from the last column enters the results |
| Cross | open the link | type a letter / open a result |
| Circle | back | back |
| Triangle | search | space |
| Square | | delete |
| Select | random article | random article |
| Start | menu | menu |

## Rebuild

macOS only for now, because the font tool uses Core Text. Needs Homebrew `llvm` and `lld`, Python 3 and Xcode command line tools (for `cc` and `swiftc`).

    make                                # program and font; the converter needs the font
    python3 tests/test_wikitext.py      # markup converter checks
    python3 tools/extract.py simplewiki-latest-pages-articles.xml.bz2 build/shards
    mkdir -p build/data && python3 tools/convert.py build/shards build/data
    make check          # only instructions the R3000 has, no timing hazards
    make disc
    python3 tools/checkdisc.py disc/compendia.bin
    PCSX=/path/to/PCSX-Redux tests/run.sh "{640,nil,'home'}" /tmp/shots

The dump comes from https://dumps.wikimedia.org/simplewiki/latest/ (about 360 MB). After changing
`tools/glyphs.py`, run both `make` and `convert.py` again, so the font and the articles agree.

## How it works

- `src/ps1.c`: hardware layer (GPU, CD-ROM, controller), written directly against the registers, no SDK.
- `src/main.c`: text layout, search and screens.
- `WIKI.TXT`: articles in a compact markup, each on a 64-byte boundary, so a link is just a 3-byte disc position.
- `WIKI.IDX`: all titles, sorted, in 2 KB blocks. `WIKI.KEY`: the first title of each block, kept in RAM,
  so a search needs only one or two disc reads.

## Licences

- Source code: MIT, see `LICENSE`.
- Article text: Wikipedia contributors, CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/).
  Changed for this disc: pictures, data boxes and references removed, tables turned into lists, equations written on one
  line. The screenshot above shows part of the article https://simple.wikipedia.org/wiki/Physics under the same licence. Every
  article ends with its web address and revision number. If you share the disc image, these terms apply to it.
- Open Sans: Steve Matteson, Apache License 2.0, see `fonts/LICENSE.txt`.
- STIX Two Math (mathematical symbols): The STIX Fonts Project Authors, SIL Open Font License 1.1, see
  `fonts/STIX-LICENSE.txt`.
- The disc contains no Sony code or licence data.
