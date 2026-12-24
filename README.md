# kaftan-embroidery-mcp

<!-- mcp-name: io.github.abdoulaahmad/kaftan-embroidery-mcp -->

<p align="center">
  <img src="https://raw.githubusercontent.com/abdoulaahmad/kaftan-embroidery-mcp/main/docs/images/placket.png" alt="A placket strip of diamonds and stars inside a ladder border, drawn from its machine file" width="100%">
</p>

<p align="center">
  <b>Ask an AI assistant for kaftan embroidery in plain words and get a checked machine file back.</b>
</p>

<p align="center">
  <a href="https://pypi.org/project/kaftan-embroidery-mcp/"><img src="https://img.shields.io/pypi/v/kaftan-embroidery-mcp?label=PyPI" alt="PyPI version"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-3.10%2B-blue" alt="Python 3.10 or newer"></a>
  <a href="#licence-and-thanks"><img src="https://img.shields.io/badge/licence-MIT-green" alt="Licence: MIT"></a>
  <a href="https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.abdoulaahmad/kaftan-embroidery-mcp"><img src="https://img.shields.io/badge/MCP%20Registry-listed-7A5AF8" alt="Listed in the MCP Registry"></a>
  <a href="https://github.com/abdoulaahmad/kaftan-embroidery-mcp"><img src="https://img.shields.io/github/stars/abdoulaahmad/kaftan-embroidery-mcp?style=flat&label=GitHub%20stars" alt="GitHub stars"></a>
  <a href="#limits-and-status"><img src="https://img.shields.io/badge/status-early%2C%20not%20yet%20sewn-orange" alt="Status: early, not yet sewn"></a>
</p>

<p align="center">
  <a href="#quick-start"><img src="https://img.shields.io/badge/Quick_start-2563EB?style=for-the-badge" alt="Quick start"></a>
  <a href="#your-first-design"><img src="https://img.shields.io/badge/First_design-7A5AF8?style=for-the-badge" alt="Your first design"></a>
  <a href="#drawing-a-motif"><img src="https://img.shields.io/badge/Draw_a_motif-B8892D?style=for-the-badge" alt="Drawing a motif"></a>
  <a href="#tool-reference"><img src="https://img.shields.io/badge/Tools-0F766E?style=for-the-badge" alt="Tool reference"></a>
  <a href="#troubleshooting"><img src="https://img.shields.io/badge/Troubleshooting-B3262B?style=for-the-badge" alt="Troubleshooting"></a>
</p>

This is an MCP server: it gives an AI assistant seven tools that turn ornament drawn
on a grid, one square per cross-stitch, into a DST (Tajima) file, read that file back
to check it, and draw a preview from the file itself.

> **Status: early, and not yet sewn.** Every file is checked on screen, square by
> square against its design, but no file from this code has been through a machine
> yet. Sew any new file on scrap fabric with backing before the real garment.

## See it sew

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/abdoulaahmad/kaftan-embroidery-mcp/main/docs/images/stitching.gif" alt="Animation of the tulip medallion motif being sewn stitch by stitch, gold thread first and then lavender" width="320"><br>
      <sub>The built-in <code>tulip_medallion</code> sewn stitch by stitch, in the order the machine sews it: 560 stitches, gold first, then lavender.</sub>
    </td>
    <td align="center" width="50%">
      <a href="#your-first-design"><img src="https://raw.githubusercontent.com/abdoulaahmad/kaftan-embroidery-mcp/main/docs/images/pocket_ab.png" alt="A pocket with a double border, a star in each corner and the initials AB in the middle" width="290"></a><br>
      <sub>A 124 × 152 mm pocket from one request: 6,031 stitches. <a href="#your-first-design">Follow it step by step.</a></sub>
    </td>
  </tr>
</table>

Every picture on this page is drawn from a machine file that these tools made.

## Contents

| I want to… | Go to |
| --- | --- |
| Install it and connect it to my AI app | [Quick start](#quick-start) |
| See a whole job from request to machine file | [Your first design](#your-first-design) |
| Start from a picture I already have | [Start from a picture](#start-from-a-picture) |
| Understand how the assistant draws ornament | [Drawing a motif](#drawing-a-motif), [Built-in motifs](#built-in-motifs) |
| Lay out a placket, a cuff or a pocket | [Garment pieces and borders](#garment-pieces-and-borders) |
| Add customer initials | [Monograms](#monograms) |
| Know what the stitches are and what is checked | [How the stitches are made](#how-the-stitches-are-made), [What the check looks at](#what-the-check-looks-at) |
| Fit a hoop, change fabric, use another machine | [Hoops and long pieces](#hoops-and-long-pieces), [Fabric settings](#fabric-settings), [Machine formats](#machine-formats) |
| Look up a tool and its settings | [Tool reference](#tool-reference) |
| Find my files | [Where files are kept](#where-files-are-kept) |
| Use it without an AI app | [Use it from Python](#use-it-from-python) |
| Fix something that is not working | [Troubleshooting](#troubleshooting) |

## What it does

```text
  You, in plain words       "A pocket with stars in the corners and the initials AB"
          │
          ▼
  The AI assistant          draws motifs as letter grids and chooses sizes
          │
          ▼
  kaftan-embroidery-mcp     compose ──► digitize ──► check ──► preview ──► export
          │
          ▼
  Files on your computer    pocket_ab.dst    pocket_ab.png    pocket_ab.pes
```

| Step | Tool | What happens |
| --- | --- | --- |
| 1. Draw | `generate_ornament`, `create_monogram` | A motif is written as rows of letters, or initials are set from a real font. One filled square is one cross-stitch |
| 2. Arrange | `compose_kaftan` | Motifs are placed on a placket, cuff or pocket at the size you ask for |
| 3. Stitch | `digitize` | Every cross gets its stitches and the DST file is written |
| 4. Check | `check_design` | The DST is read back and compared with the design, square by square |
| 5. Look | `preview` | A picture is drawn from the stitches in the file, not from the design |
| 6. Convert | `export` | Only if your machine needs PES, JEF or another format |

You can describe what you want in words or
[give the assistant a clean picture](#start-from-a-picture) to redraw.

Everything runs on your own computer. The server does not go online and needs no
account or key.

<p align="right"><a href="#kaftan-embroidery-mcp">↑ Back to top</a></p>

## Quick start

### 1. Pick how to run it

The simplest way is [uv](https://docs.astral.sh/uv/), which fetches the package the
first time it runs, so there is nothing to install first. The start command is:

```text
uvx kaftan-embroidery-mcp
```

<details>
<summary><b>Prefer pip?</b></summary>

You need Python 3.10 or newer.

```text
pip install kaftan-embroidery-mcp
```

The start command is then `kaftan-embroidery-mcp`, with no arguments. Wherever the
settings below say `"command": "uvx"` with `"args": ["kaftan-embroidery-mcp"]`, use
`"command": "kaftan-embroidery-mcp"` and leave `args` out.

</details>

### 2. Connect your AI app

The server speaks standard MCP over stdio, so it works with any app that can start a
local MCP server.

**One click.** These buttons add the server to the app for you. They use the `uvx`
start command, so install [uv](https://docs.astral.sh/uv/) first.

[![Install in VS Code](https://img.shields.io/badge/VS_Code-Install_server-0098FF?style=for-the-badge)](https://insiders.vscode.dev/redirect/mcp/install?name=kaftan-embroidery&config=%7B%22type%22%3A%22stdio%22%2C%22command%22%3A%22uvx%22%2C%22args%22%3A%5B%22kaftan-embroidery-mcp%22%5D%7D)
[![Install in VS Code Insiders](https://img.shields.io/badge/VS_Code_Insiders-Install_server-24BFA5?style=for-the-badge)](https://insiders.vscode.dev/redirect/mcp/install?name=kaftan-embroidery&config=%7B%22type%22%3A%22stdio%22%2C%22command%22%3A%22uvx%22%2C%22args%22%3A%5B%22kaftan-embroidery-mcp%22%5D%7D&quality=insiders)
[![Install in Cursor](https://cursor.com/deeplink/mcp-install-dark.svg)](https://cursor.com/install-mcp?name=kaftan-embroidery&config=eyJjb21tYW5kIjoidXZ4IiwiYXJncyI6WyJrYWZ0YW4tZW1icm9pZGVyeS1tY3AiXX0%3D)

**Or by hand.** Open the app you use:

<details>
<summary><b>Claude Code</b></summary>

```text
claude mcp add kaftan-embroidery -- uvx kaftan-embroidery-mcp
```

To choose the folder where designs are kept:

```text
claude mcp add kaftan-embroidery -e KAFTAN_WORKSPACE=C:\path\to\your\designs -- uvx kaftan-embroidery-mcp
```

Type `/mcp` inside Claude Code to see that the server is connected.

</details>

<details>
<summary><b>Claude Desktop</b></summary>

Open **Settings → Developer → Edit Config** and add the server to
`claude_desktop_config.json`, then restart the app:

```json
{
  "mcpServers": {
    "kaftan-embroidery": {
      "command": "uvx",
      "args": ["kaftan-embroidery-mcp"]
    }
  }
}
```

</details>

<details>
<summary><b>Cursor</b></summary>

Put this in `.cursor/mcp.json` in a project, or in `~/.cursor/mcp.json` for every
project:

```json
{
  "mcpServers": {
    "kaftan-embroidery": {
      "command": "uvx",
      "args": ["kaftan-embroidery-mcp"]
    }
  }
}
```

</details>

<details>
<summary><b>VS Code</b></summary>

Put this in `.vscode/mcp.json`:

```json
{
  "servers": {
    "kaftan-embroidery": {
      "type": "stdio",
      "command": "uvx",
      "args": ["kaftan-embroidery-mcp"]
    }
  }
}
```

</details>

<details>
<summary><b>Any other MCP app</b></summary>

Give the app these three facts, in whatever form its settings use:

| Setting | Value |
| --- | --- |
| Transport | stdio |
| Command | `uvx` |
| Arguments | `kaftan-embroidery-mcp` |

</details>

The server was built and tested with Claude Code. The other layouts follow each app's
own MCP settings format; if an app has changed its format, its MCP help page has the
current one.

<details>
<summary><b>Optional: choose where designs are kept</b></summary>

Add an `env` entry to the server's settings:

```json
{
  "mcpServers": {
    "kaftan-embroidery": {
      "command": "uvx",
      "args": ["kaftan-embroidery-mcp"],
      "env": { "KAFTAN_WORKSPACE": "C:\\path\\to\\your\\designs" }
    }
  }
}
```

Without it, the server uses a folder called `kaftan-embroidery` in your home folder.
See [Where files are kept](#where-files-are-kept).

</details>

### 3. Ask for something

Copy any of these into your AI app:

```text
Design a small eight-petal flower in gold with a lavender centre and show me.
```

```text
Set the initials AB in Georgia Bold, 30 mm tall, and put them on a 124 by 152 mm
pocket with a star in each corner and a double border. Then make the machine file
and show me the preview.
```

```text
Make a 400 mm placket strip from the diamond and the star with a ladder border.
My hoop is 200 by 300 mm. Does it fit? If not, split it.
```

```text
Export the pocket for a Brother machine.
```

Already have a picture of the ornament? Attach it and see
[Start from a picture](#start-from-a-picture).

<p align="right"><a href="#kaftan-embroidery-mcp">↑ Back to top</a></p>

## Your first design

This is the second request above, followed step by step. The numbers are what the
server returned when this page was written, on a computer with Georgia Bold installed.

| # | The assistant calls | What comes back |
| --- | --- | --- |
| 1 | `create_monogram` with initials `AB` | The letters as a grid 34 × 15 squares (68 × 30 mm), 219 crosses, saved as `monogram_ab` |
| 2 | `compose_kaftan` with piece `pocket`, motif `star`, border `double` | A pocket 62 × 76 squares (124 × 152 mm): the initials in the middle, a star in each corner, 1,399 crosses |
| 3 | `digitize` | `pocket_ab.dst`: 6,031 stitches, 9 trims, gold first and then lavender, roughly 11 minutes of sewing |
| 4 | `check_design` with a 200 × 300 mm hoop | Every cross present, none extra, none in the wrong thread; shortest stitch 0.71 mm; it fits the hoop |
| 5 | `preview` | A picture drawn from the stitches in the file, saved as `pocket_ab.png` |
| 6 | `export` with format `pes` | `pocket_ab.pes` for Brother and Baby Lock, with the same 6,031 stitches |

<details>
<summary><b>See the check report from step 4</b></summary>

```json
{
  "ok": true,
  "size_mm": [124.0, 152.0],
  "cross_mm": 2.0,
  "grid": [62, 76],
  "crosses": 1399,
  "stitches": 6031,
  "trims": 9,
  "colour_changes": 1,
  "threads": 2,
  "stitch_mm": { "shortest": 0.71, "longest": 2.83, "leg": 2.83 },
  "rough_minutes": 11.4,
  "rough_minutes_basis": "600 stitches a minute, 8 s per trim or thread change; a guess until timed on the machine",
  "problems": [],
  "warnings": [],
  "against_design": { "crosses_expected": 1399, "missing": 0, "extra": 0, "wrong_colour": 0 },
  "hoop": { "hoop_mm": [200, 300], "margin_mm": 10.0, "fits": true, "needs_quarter_turn": false },
  "compared_with_design": "pocket_ab",
  "thread_order": ["gold", "lavender"]
}
```

</details>

Before the file goes to the machine:

1. Look at the preview. It shows what the machine has been told to sew.
2. Read `problems` in the check. It must be empty.
3. Set the threads on the machine in the order the tools report. DST stores no colours.
4. Sew it once on scrap fabric with backing.

<p align="right"><a href="#kaftan-embroidery-mcp">↑ Back to top</a></p>

## Start from a picture

You can give the assistant a clean picture of an ornament instead of describing it.
Attach the picture in your AI app and ask for the embroidery file:

```text
Here is a picture of the ornament for a pocket. Redraw it for cross-stitch in gold
and black, about 120 mm wide, and make the machine file. The white is the fabric.
Show me the preview so I can compare it with my picture.
```

The server never sees the picture. The assistant looks at it, redraws it on the grid,
one square per cross, and then uses the same tools as for any other design. The result
is a redraw in cross-stitch, not a traced copy.

| A clean picture | Harder to redraw |
| --- | --- |
| Flat colours, two to four of them | Shading, gradients, a photo of real embroidery |
| Sharp and seen straight on | Blurred, taken at an angle, or partly cut off |
| A plain background | A patterned or textured background |
| Lines at least one cross thick at the finished size | Hair-thin lines and tiny details |
| A symmetric or repeating design | A design that is different everywhere |

Tell the assistant three things with the picture:

1. The finished size in millimetres, or the size of one cross.
2. Which colours are thread, and which colour is the fabric and is not sewn.
3. For a strip, how long it should be. The assistant draws one repeat and the tools
   stack it to the length.

<details>
<summary><b>What to expect</b></summary>

- **Detail follows the cross size.** A 50 mm strip at a 2 mm cross is only 25 squares
  wide. Anything finer than one square is simplified or left out. A smaller cross, down
  to 1 mm, keeps more detail and sews more stitches.
- **Solid areas become many stitches.** A filled shape is sewn as a field of crosses, so
  a picture with large filled areas makes a heavy file. Sew it on scrap fabric with firm
  backing first.
- **Symmetry is made exact.** The assistant draws half of a symmetric design, or one
  repeat of a strip, and the tools mirror and repeat it. Small unevenness in the picture
  disappears.
- **Compare and correct.** Put the preview next to your picture and say what to change:
  "make the frame two crosses thick", "leave out the small dots".
- **Large pictures need an assistant that can run code.** It can then measure the
  picture instead of judging it by eye. In a chat-only app, give one small motif at a
  time.

</details>

This has been tried in Claude Code with a two-colour strip and pocket. How well it works
in other apps depends on how well the assistant reads pictures. Use only pictures you
have the right to use.

<p align="right"><a href="#kaftan-embroidery-mcp">↑ Back to top</a></p>

## Drawing a motif

A motif is a small grid of letters. A capital letter is a thread, a dot is an empty
square, and one filled square becomes one cross-stitch. The assistant writes the grid;
`generate_ornament` checks it, mirrors it and saves it.

```text
  the assistant writes          the server saves
  the top-left quarter          the whole motif

        ..G                         ..G..
        .GL            ──►          .GLG.
        GLL                         GLLLG
                                    .GLG.
                                    ..G..
```

The last row and the last column of a quarter are the middle of the motif, so they are
not repeated: 3 × 3 becomes 5 × 5, and the usual 9 × 9 becomes 17 × 17. Mirroring in
code is what makes the symmetry exact.

<p align="center">
  <img src="https://raw.githubusercontent.com/abdoulaahmad/kaftan-embroidery-mcp/main/docs/images/small_diamond.png" alt="The 5 by 5 diamond as stitches: a gold outline around a lavender middle" width="150"><br>
  <sub>The same 5 × 5 motif as the machine sews it: 13 crosses, 10 × 10 mm.</sub>
</p>

**Symmetry**

| `symmetry` | What the assistant writes | Result |
| --- | --- | --- |
| `quarter` (default) | The top-left quarter, `size` × `size` squares | Mirrored left to right and top to bottom |
| `half` | The left half, `size` squares wide, any height | Mirrored left to right |
| `full` | The whole motif, with `size` left empty | Used as written |

**Threads**

`G` is gold and `L` is lavender unless the assistant passes `colours`. Threads sew in
the order they are listed.

| Name | Colour | Name | Colour | Name | Colour |
| --- | --- | --- | --- | --- | --- |
| `gold` | `#B8892D` | `black` | `#1C1C1C` | `red` | `#B3262B` |
| `lavender` | `#9A7FCB` | `navy` | `#1F2A52` | `maroon` | `#6B1F2A` |
| `white` | `#F4F4EE` | `blue` | `#2F5FA8` | `pink` | `#D98AA8` |
| `cream` | `#E8DBBB` | `teal` | `#1F7A7A` | `purple` | `#5B3A8C` |
| `silver` | `#A9ACB0` | `green` | `#2F6B3A` | `brown` | `#6B4A2B` |

Any other colour can be given as a hex value, for example
`"colours": {"R": "red", "N": "#2F6B3A"}`.

**What the checker refuses**

- a grid of the wrong size, or rows of different lengths
- a letter that is not in `colours`
- a square that floats on its own; every square must touch another, at least at a corner

Nothing is saved while there is a problem. Each problem comes back with its row and
column so the assistant can correct the grid and try again.

<details>
<summary><b>See real replies to two bad grids</b></summary>

Rows `["G..", "...", "..G"]` as a quarter:

```json
{
  "ok": false,
  "saved": false,
  "problems": [
    "The square at row 1, column 1 of the finished motif floats on its own. Join it to a neighbour, even at a corner, or remove it.",
    "The square at row 1, column 5 of the finished motif floats on its own. Join it to a neighbour, even at a corner, or remove it.",
    "The square at row 3, column 3 of the finished motif floats on its own. Join it to a neighbour, even at a corner, or remove it.",
    "The square at row 5, column 1 of the finished motif floats on its own. Join it to a neighbour, even at a corner, or remove it.",
    "The square at row 5, column 5 of the finished motif floats on its own. Join it to a neighbour, even at a corner, or remove it."
  ],
  "next": "Correct the rows and call generate_ornament again."
}
```

Rows `["..G", ".GX", "GL"]`:

```json
{
  "ok": false,
  "saved": false,
  "problems": ["Row 3 has 2 squares; row 1 has 3."],
  "next": "Correct the rows and call generate_ornament again."
}
```

</details>

**A tip for good motifs:** keep each thread in as few separate groups as you can. The
thread is tied off and trimmed between groups, and every trim costs time on the
machine. The reply reports `trims` so the assistant can see the cost of a drawing.

<p align="right"><a href="#kaftan-embroidery-mcp">↑ Back to top</a></p>

## Built-in motifs

Six motifs come with the package, each 17 × 17 squares (34 mm at a 2 mm cross). Click
a picture to see it full size, or open a name below it to see the grid.

<table>
  <tr>
    <td align="center"><a href="https://raw.githubusercontent.com/abdoulaahmad/kaftan-embroidery-mcp/main/docs/images/motif_star.png"><img src="https://raw.githubusercontent.com/abdoulaahmad/kaftan-embroidery-mcp/main/docs/images/motif_star.png" alt="The star motif" width="170"></a><br><code>star</code></td>
    <td align="center"><a href="https://raw.githubusercontent.com/abdoulaahmad/kaftan-embroidery-mcp/main/docs/images/motif_tulip_medallion.png"><img src="https://raw.githubusercontent.com/abdoulaahmad/kaftan-embroidery-mcp/main/docs/images/motif_tulip_medallion.png" alt="The tulip medallion motif" width="170"></a><br><code>tulip_medallion</code></td>
    <td align="center"><a href="https://raw.githubusercontent.com/abdoulaahmad/kaftan-embroidery-mcp/main/docs/images/motif_diamond.png"><img src="https://raw.githubusercontent.com/abdoulaahmad/kaftan-embroidery-mcp/main/docs/images/motif_diamond.png" alt="The diamond motif" width="170"></a><br><code>diamond</code></td>
  </tr>
  <tr>
    <td align="center"><a href="https://raw.githubusercontent.com/abdoulaahmad/kaftan-embroidery-mcp/main/docs/images/motif_petal_flower.png"><img src="https://raw.githubusercontent.com/abdoulaahmad/kaftan-embroidery-mcp/main/docs/images/motif_petal_flower.png" alt="The petal flower motif" width="170"></a><br><code>petal_flower</code></td>
    <td align="center"><a href="https://raw.githubusercontent.com/abdoulaahmad/kaftan-embroidery-mcp/main/docs/images/motif_cross.png"><img src="https://raw.githubusercontent.com/abdoulaahmad/kaftan-embroidery-mcp/main/docs/images/motif_cross.png" alt="The cross motif" width="170"></a><br><code>cross</code></td>
    <td align="center"><a href="https://raw.githubusercontent.com/abdoulaahmad/kaftan-embroidery-mcp/main/docs/images/motif_leaf_star.png"><img src="https://raw.githubusercontent.com/abdoulaahmad/kaftan-embroidery-mcp/main/docs/images/motif_leaf_star.png" alt="The leaf star motif" width="170"></a><br><code>leaf_star</code></td>
  </tr>
</table>

<details>
<summary><code>star</code>: 161 crosses (144 gold, 17 lavender)</summary>

```text
....G.......G....
....GG.....GG....
....GGG...GGG....
....GGGG.GGGG....
GGGGLGGGGGGGLGGGG
.GGGGLGGGGGLGGGG.
..GGGGLGGGLGGGG..
...GGGGLGLGGGG...
....GGGGLGGGG....
...GGGGLGLGGGG...
..GGGGLGGGLGGGG..
.GGGGLGGGGGLGGGG.
GGGGLGGGGGGGLGGGG
....GGGG.GGGG....
....GGG...GGG....
....GG.....GG....
....G.......G....
```

</details>

<details>
<summary><code>tulip_medallion</code>: 109 crosses (45 gold, 64 lavender)</summary>

```text
......L.L.L......
......LLLLL......
......LLLLL......
.....G.LLL.G.....
....G...G...G....
...G.G..G..G.G...
LLL...GGGGG...LLL
.LLL..G.G.G..LLL.
LLLLGGGGGGGGGLLLL
.LLL..G.G.G..LLL.
LLL...GGGGG...LLL
...G.G..G..G.G...
....G...G...G....
.....G.LLL.G.....
......LLLLL......
......LLLLL......
......L.L.L......
```

</details>

<details>
<summary><code>diamond</code>: 93 crosses (65 gold, 28 lavender)</summary>

```text
........G........
.......GGG.......
......GG.GG......
.....GG...GG.....
....GG..L..GG....
...GG..LLL..GG...
..GG..LL.LL..GG..
.GG..LL.G.LL..GG.
GG..LL.GGG.LL..GG
.GG..LL.G.LL..GG.
..GG..LL.LL..GG..
...GG..LLL..GG...
....GG..L..GG....
.....GG...GG.....
......GG.GG......
.......GGG.......
........G........
```

</details>

<details>
<summary><code>petal_flower</code>: 157 crosses (73 gold, 84 lavender)</summary>

```text
.................
...GGG.....GGG...
..GLLLG...GLLLG..
.GLLLLLG.GLLLLLG.
.GLLLLLG.GLLLLLG.
.GLLLLLG.GLLLLLG.
..GLLLG...GLLLG..
...GGG.GGG.GGG...
.......GGG.......
...GGG.GGG.GGG...
..GLLLG...GLLLG..
.GLLLLLG.GLLLLLG.
.GLLLLLG.GLLLLLG.
.GLLLLLG.GLLLLLG.
..GLLLG...GLLLG..
...GGG.....GGG...
.................
```

</details>

<details>
<summary><code>cross</code>: 137 crosses (104 gold, 33 lavender)</summary>

```text
.....GGGGGGG.....
......GGGGG......
...L...GGG...L...
..LLL..GGG..LLL..
...L...GGG...L...
G......GGG......G
GG.....GLG.....GG
GGGGGGGLLLGGGGGGG
GGGGGGLLLLLGGGGGG
GGGGGGGLLLGGGGGGG
GG.....GLG.....GG
G......GGG......G
...L...GGG...L...
..LLL..GGG..LLL..
...L...GGG...L...
......GGGGG......
.....GGGGGGG.....
```

</details>

<details>
<summary><code>leaf_star</code>: 117 crosses (92 gold, 25 lavender)</summary>

```text
........G........
.G......G......G.
..GG...GLG...GG..
..G.G..GLG..G.G..
...G.G.GLG.G.G...
....GG.GLG.GG....
......GGLGG......
..GGGGGGLGGGGGG..
GGLLLLLLLLLLLLLGG
..GGGGGGLGGGGGG..
......GGLGG......
....GG.GLG.GG....
...G.G.GLG.G.G...
..G.G..GLG..G.G..
..GG...GLG...GG..
.G......G......G.
........G........
```

</details>

<p align="right"><a href="#kaftan-embroidery-mcp">↑ Back to top</a></p>

## Garment pieces and borders

`compose_kaftan` builds three kinds of piece.

| `piece` | What it is | Sizes | How motifs are placed |
| --- | --- | --- | --- |
| `placket` | The long strip down the front | `length_mm` is needed. `width_mm` defaults to the widest motif plus the border | Stacked from top to bottom, repeating in the order given until the length is full |
| `cuff` | A band | `length_mm` is the distance around, `width_mm` the depth of the band | In a row from left to right |
| `pocket` | A framed rectangle | `width_mm` and `length_mm` are both needed | With a monogram: the monogram in the middle and the first motif in the four corners. Without one: the first motif in the middle and a second, if given, in the corners |

| `border` | What it draws |
| --- | --- |
| `none` | No border |
| `line` (default) | One row of crosses |
| `double` | Two rows with one empty row between them |
| `ladder` | Two rows joined by a rung at every second square |

`gap` is the least number of empty squares between motifs (default 2). `cross_mm` is
the size of one cross: 2.0 by default, and 1.34 gives a finer look at the same number
of stitches in a smaller piece. The pocket above is 124 × 152 mm at 2.0 mm and
83 × 102 mm at 1.34 mm, with 6,031 stitches either way.

Three real pieces, as the server reported them:

| Request | Result |
| --- | --- |
| Placket, `diamond` and `star`, 400 mm long, `ladder` border | 50 × 400 mm, 10 motifs, 2,270 crosses, 9,791 stitches, 25 trims |
| Cuff, `petal_flower` and `cross`, 240 mm around and 46 mm deep, `line` border | 240 × 46 mm, 6 motifs, 1,122 crosses, 33 trims |
| Pocket, `star` in the corners, initials AB, 124 × 152 mm, `double` border | 124 × 152 mm, 1,399 crosses, 6,031 stitches, 9 trims |

<details>
<summary><b>See the three pieces</b></summary>

<p align="center">
  <img src="https://raw.githubusercontent.com/abdoulaahmad/kaftan-embroidery-mcp/main/docs/images/placket.png" alt="The placket: diamonds and stars in a row inside a ladder border" width="100%"><br>
  <sub>The placket, turned on its side: 50 × 400 mm with a <code>ladder</code> border.</sub>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/abdoulaahmad/kaftan-embroidery-mcp/main/docs/images/cuff.png" alt="The cuff: petal flowers and crosses in a row inside a line border" width="100%"><br>
  <sub>The cuff: 240 × 46 mm with a <code>line</code> border.</sub>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/abdoulaahmad/kaftan-embroidery-mcp/main/docs/images/pocket_ab.png" alt="The pocket: a double border, a star in each corner and the initials AB" width="330"><br>
  <sub>The pocket: 124 × 152 mm with a <code>double</code> border.</sub>
</p>

</details>

When something does not fit, the reply says what to change. Asking for the same cuff
only 40 mm deep returns:

```text
A piece 17 crosses tall does not fit the 16 crosses left inside the border. Widen the
piece to at least 42 mm, use a smaller cross, or choose a narrower border.
```

<p align="right"><a href="#kaftan-embroidery-mcp">↑ Back to top</a></p>

## Monograms

`create_monogram` sets up to six characters from a real font file on the computer. The
letter shapes come from the font, not from a drawing, so they are never distorted.
Each letter is laid over the grid, and a square becomes a cross when the letter covers
at least half of it.

<p align="center">
  <img src="https://raw.githubusercontent.com/abdoulaahmad/kaftan-embroidery-mcp/main/docs/images/monogram_ab.png" alt="The initials AB in Georgia Bold as gold cross-stitch" width="360"><br>
  <sub>"AB" in Georgia Bold, 30 mm tall: 219 crosses.</sub>
</p>

<details>
<summary><b>See "AB" in Georgia Bold, 30 mm tall, as a grid</b></summary>

34 × 15 squares, 219 crosses:

```text
........GG..........GGGGGGGGGGGG..
.......GGGG...........GGGG...GGGG.
.......GGGG...........GGGG...GGGGG
......GGGGGG..........GGGG....GGGG
......G.GGGG..........GGGG...GGGG.
......G.GGGG..........GGGG...GGGG.
.....G...GGGG.........GGGG.GGGG...
.....G...GGGG.........GGGGGGGGGG..
....GG....GGGG........GGGG...GGGG.
....GGGGGGGGGG........GGGG....GGGG
....G.....GGGG........GGGG....GGGG
...G.......GGGG.......GGGG....GGGG
...G.......GGGG.......GGGG....GGGG
..GG.......GGGGG......GGGG...GGGG.
GGGGGG....GGGGGGGG..GGGGGGGGGGGG..
```

</details>

| Setting | What it changes |
| --- | --- |
| `font` | A font name such as `Georgia Bold`, `Times New Roman Bold` or `Arial Black`, or the full path to a `.ttf`, `.otf` or `.ttc` file. Bold faces survive best as crosses |
| `height_mm` | The height of a capital letter. It must come to at least 7 crosses, so at least 14 mm at a 2 mm cross |
| `cross_mm` | The size of one cross. Use the same value as the piece the initials will go on |
| `colour` | The thread letter, `G` or `L` |
| `spacing` | Empty squares between letters (default 1) |
| `coverage` | How much of a square a letter must cover to become a cross (default 0.5). Lower it to about 0.35 if thin strokes vanish; raise it to about 0.65 if letters look heavy |

**Two ways to place initials**

- **On a new pocket:** give `monogram` together with `piece: "pocket"`. The initials go
  in the middle.
- **On a design that already exists:** give `base` and `monogram`. With
  `monogram_position: "auto"` the initials are centred in the largest empty space of
  the design, such as the open part of a pocket frame. `centre`, `top` and `bottom`
  use the whole design, and `monogram_offset` nudges the result by columns and rows.

Initials never overwrite existing embroidery. If they would touch it, nothing is saved
and the reply says so:

```text
The monogram is 34 x 15 crosses, but the largest empty space is 20 x 36. Make the
letters at most 16 mm tall or choose where it goes with monogram_position and offset.
```

Monograms are cross-stitch, like everything else here. Smooth satin lettering would
need a different kind of digitizing.

<p align="right"><a href="#kaftan-embroidery-mcp">↑ Back to top</a></p>

## How the stitches are made

One square is one cross: two diagonal legs. At a 2 mm cross each leg is 2.83 mm long.

- **One tour per group.** For each group of touching squares of one thread, the needle
  makes one closed tour along the legs.
- **Every leg at least twice.** Each leg is sewn going out and again coming back.
- **Hidden travel.** To get from the legs that slope one way to the legs that slope the
  other, the needle crosses through the middle of a cross, half a leg in and half a
  leg out. Those half stitches are covered by the full stitches over them.
- **Nothing across bare fabric.** Between groups the thread is tied off with short
  locking stitches, trimmed, and tied in again.
- **One thread at a time.** Threads sew in the order the design lists them: gold, then
  lavender, by default.

<p align="right"><a href="#kaftan-embroidery-mcp">↑ Back to top</a></p>

## What the check looks at

`digitize` runs this check on every file it writes, and `check_design` runs it on any
cross-stitch DST, including files made elsewhere.

| Check | A problem when |
| --- | --- |
| Stitch length | The longest stitch is more than 1.15 times a leg, or more than the 12.1 mm a DST file can hold |
| Short stitches | Any stitch is shorter than 0.3 mm, which can cut the fabric or break thread |
| Both legs of every cross | The grid is rebuilt from the stitches alone, and a leg has fewer stitches than the setting asks for |
| Match with the design | A cross is missing, extra, or in the wrong thread. Up to eight are listed with row and column |
| Hoop, when `hoop_mm` is given | The piece does not fit inside the hoop with the margin, upright or turned a quarter |

Stitches that do not move the needle at all are reported as a warning. The report also
gives the size, the stitch count, trims, thread changes and a rough sewing time.

`ok` is `false` whenever `problems` is not empty.

<p align="right"><a href="#kaftan-embroidery-mcp">↑ Back to top</a></p>

## Hoops and long pieces

Give `check_design` the sewing field of your hoop as `hoop_mm: [width, height]`. It
keeps a 10 mm margin on every side unless you change `hoop_margin_mm`, and it tries
the piece upright and turned a quarter.

The 400 mm placket from above does not fit a 200 × 300 mm hoop:

```text
The design is 50 x 400 mm and does not fit a 200 x 300 mm hoop with a 10 mm margin.
Split along its length it would need 2 pieces.
```

`digitize` with `split_mm: 280` then writes one file per piece, cutting at gaps
between motifs where it can:

| File | Size | Stitches | Trims | Top edge sits at |
| --- | --- | --- | --- | --- |
| `front_strip_part1.dst` | 50 × 280 mm | 6,696 | 18 | 0 mm |
| `front_strip_part2.dst` | 50 × 120 mm | 3,121 | 7 | 280 mm from the top |

Each piece is centred in its own file. `starts_mm_from_top` says where its top edge
sits on the whole design, for re-hooping.

<p align="right"><a href="#kaftan-embroidery-mcp">↑ Back to top</a></p>

## Fabric settings

`digitize` takes a `fabric` name and reads the settings from `fabrics.json` in the
workspace folder. The file is written the first time it is needed, with these numbers
and an `advice` note for each fabric:

```json
{
  "default": { "passes": 2, "tie_mm": 0.7, "tie_repeats": 2 },
  "light":   { "passes": 2, "tie_mm": 0.6, "tie_repeats": 2 },
  "heavy":   { "passes": 4, "tie_mm": 0.8, "tie_repeats": 2 }
}
```

| Setting | Meaning |
| --- | --- |
| `passes` | Stitches on every leg. An even number: 2 is normal, 4 is heavier |
| `tie_mm` | Length of the short locking stitches that tie the thread in and off |
| `tie_repeats` | How many times the locking stitch goes back and forth |
| `advice` | A note shown with the result |

`heavy` nearly doubles the work: the pocket above goes from 6,031 to 11,627 stitches.

**None of these settings has been sewn.** They are starting points. After a test sew,
edit the numbers or add fabrics of your own, and every later file uses them.

<p align="right"><a href="#kaftan-embroidery-mcp">↑ Back to top</a></p>

## Machine formats

`digitize` always writes DST, which most commercial machines accept. `export` writes
the same stitches in another format, reads the new file back and compares the stitch
count with the source.

| `format` | Machines |
| --- | --- |
| `dst` | Tajima |
| `pes` | Brother, Baby Lock |
| `pec` | Brother (older) |
| `jef` | Janome |
| `exp` | Melco, Bernina |
| `vp3` | Husqvarna Viking, Pfaff |
| `xxx` | Singer |
| `u01` | Barudan |

DST stores no thread colours, so set the threads on the machine in the order the tools
report.

<p align="right"><a href="#kaftan-embroidery-mcp">↑ Back to top</a></p>

## Tool reference

Open a tool to see its settings and an example. Required settings are in bold. When a
call fails, the reply is `{"ok": false, "problem": "…"}` with a sentence that says what
to change.

<details>
<summary><code>generate_ornament</code>: save a motif the assistant has drawn</summary>

| Setting | Default | Meaning |
| --- | --- | --- |
| **`name`** | | What to save the motif as |
| **`rows`** | | The grid, one string per row |
| `symmetry` | `quarter` | `quarter`, `half` or `full` |
| `size` | `9` | Squares per side of a quarter, or the width of a half. Empty for `full` |
| `colours` | gold and lavender | Letter to thread, in sewing order |
| `style` | | A note to keep with the motif |

```json
{
  "name": "small_diamond",
  "rows": ["..G", ".GL", "GLL"],
  "symmetry": "quarter",
  "size": 3
}
```

Returns the finished grid, the cross count per thread, the number of trims and a
picture, or a list of problems.

</details>

<details>
<summary><code>create_monogram</code>: set initials from a font</summary>

| Setting | Default | Meaning |
| --- | --- | --- |
| **`initials`** | | Up to 6 characters |
| `font` | `Georgia Bold` | A font name or the path to a font file |
| `height_mm` | `30` | Height of a capital letter |
| `cross_mm` | `2` | Size of one cross |
| `colour` | `G` | Thread letter |
| `spacing` | `1` | Empty squares between letters |
| `coverage` | `0.5` | Share of a square a letter must cover |
| `name` | `monogram_` plus the initials | What to save it as |

```json
{
  "initials": "AB",
  "font": "Georgia Bold",
  "height_mm": 30,
  "cross_mm": 2
}
```

Returns the letters as a grid, their size in squares and millimetres, and a picture.

</details>

<details>
<summary><code>compose_kaftan</code>: build a placket, cuff or pocket, or add initials to a design</summary>

| Setting | Default | Meaning |
| --- | --- | --- |
| **`name`** | | What to save the design as |
| `piece` | | `placket`, `cuff` or `pocket`, for a new piece |
| `motifs` | | Names of saved or built-in motifs |
| `width_mm`, `length_mm` | | Size of the piece |
| `cross_mm` | `2` | Size of one cross |
| `gap` | `2` | Least number of empty squares between motifs |
| `border` | `line` | `none`, `line`, `double` or `ladder` |
| `border_colour` | `G` | Thread letter for the border |
| `monogram` | | Name of a monogram to place |
| `monogram_position` | `auto` | `auto`, `centre`, `top` or `bottom` |
| `monogram_offset` | | `[columns, rows]` to nudge the monogram |
| `base` | | An existing design to add the monogram to, in place of `piece` |

```json
{
  "name": "pocket_ab",
  "piece": "pocket",
  "motifs": ["star"],
  "width_mm": 124,
  "length_mm": 152,
  "border": "double",
  "monogram": "monogram_ab"
}
```

Returns the size, the cross count, the number of trims and a picture of the design.

</details>

<details>
<summary><code>digitize</code>: turn a design into stitches and write the DST</summary>

| Setting | Default | Meaning |
| --- | --- | --- |
| **`design`** | | Name of a saved design or motif |
| `cross_mm` | The size the design was composed for | Changing it resizes the whole piece |
| `fabric` | `default` | A name from `fabrics.json` |
| `passes` | From the fabric | Stitches on every leg, an even number |
| `split_mm` | | The longest piece the hoop can sew; the design is cut into several files |
| `name` | The design name | File name to use in `out/` |

```json
{
  "design": "pocket_ab",
  "fabric": "default"
}
```

Returns each file written with its size, stitches, trims and any problems, and the
thread order to set on the machine.

</details>

<details>
<summary><code>check_design</code>: read a machine file back and judge it</summary>

| Setting | Default | Meaning |
| --- | --- | --- |
| **`file`** | | A name in `out/`, with or without `.dst`, or a full path to any cross-stitch DST |
| `design` | The design on record | Compare against this design |
| `cross_mm` | Measured from the stitches | The cross size, if you know it |
| `hoop_mm` | | `[width, height]` of the hoop's sewing field |
| `hoop_margin_mm` | `10` | Clearance kept on every side |

```json
{
  "file": "pocket_ab",
  "hoop_mm": [200, 300]
}
```

Returns the report shown under [Your first design](#your-first-design).

</details>

<details>
<summary><code>preview</code>: draw a picture from the stitches in a file</summary>

| Setting | Default | Meaning |
| --- | --- | --- |
| **`file`** | | A name in `out/` or a full path |
| `px_per_mm` | Chosen to suit the piece | Detail of the picture |
| `region_mm` | The whole piece | `[left, top, width, height]` in millimetres, for a close look |

```json
{
  "file": "pocket_ab",
  "region_mm": [0, 0, 60, 60]
}
```

Returns the picture and saves it as a PNG in `out/`.

</details>

<details>
<summary><code>export</code>: write the file in another machine format</summary>

| Setting | Default | Meaning |
| --- | --- | --- |
| **`file`** | | A name in `out/` or a full path to a DST |
| `format` | `dst` | One of the formats under [Machine formats](#machine-formats) |

```json
{
  "file": "pocket_ab",
  "format": "pes"
}
```

Returns the new file, the machines it is for, and its stitch count beside the source's.

</details>

<p align="right"><a href="#kaftan-embroidery-mcp">↑ Back to top</a></p>

## Where files are kept

Everything is saved in one workspace folder. It is the folder named by
`KAFTAN_WORKSPACE`, or a folder called `kaftan-embroidery` in your home folder.

```text
kaftan-embroidery/
├── motifs/            saved ornaments and monograms, one JSON file each
├── designs/           garment pieces as grids, one JSON file each
├── out/               machine files (.dst and exports), previews (.png)
│                      and a small record beside each machine file
├── fonts/             optional: extra .ttf or .otf files for monograms
└── fabrics.json       stitch settings per fabric, written on first use
```

Every reply that writes a file gives its full path. To move your work to another
computer, copy the `motifs` and `designs` folders.

<p align="right"><a href="#kaftan-embroidery-mcp">↑ Back to top</a></p>

## Use it from Python

The tools are plain Python functions in `kaftan.pipeline`, so the server is optional:

```python
from kaftan import pipeline
from kaftan.workspace import Workspace

ws = Workspace("my-designs")  # any folder; it is created as needed

pipeline.generate_ornament(ws, "small_diamond", ["..G", ".GL", "GLL"], size=3)
pipeline.compose_kaftan(ws, "band", piece="cuff", motifs=["small_diamond", "diamond"],
                        width_mm=46, length_mm=240)
made = pipeline.digitize_design(ws, "band")
report = pipeline.check_design(ws, "band", hoop_mm=(260, 160))
facts, png = pipeline.make_preview(ws, "band")

print(made["files"][0]["stitches"], report["ok"], facts["saved"])
```

<p align="right"><a href="#kaftan-embroidery-mcp">↑ Back to top</a></p>

## Troubleshooting

<details>
<summary><b>The server does not appear in my AI app</b></summary>

- Restart the app after changing its settings.
- Check the settings file for a missing comma or bracket.
- Run the start command in a terminal. It should start and wait without printing
  anything, because it speaks to the app over stdin and stdout. Press Ctrl+C to stop
  it. If it prints an error, that error is the cause.

</details>

<details>
<summary><b>"uvx" is not recognised</b></summary>

uv is not installed. Install it from [docs.astral.sh/uv](https://docs.astral.sh/uv/),
or use pip as shown under [Quick start](#quick-start).

</details>

<details>
<summary><b>"kaftan-embroidery-mcp" is not recognised after pip install</b></summary>

Python's scripts folder is not on your PATH. Start the server through Python itself:

```json
{
  "mcpServers": {
    "kaftan-embroidery": {
      "command": "python",
      "args": ["-m", "kaftan.server"]
    }
  }
}
```

</details>

<details>
<summary><b>The font for my initials was not found</b></summary>

The default is Georgia Bold, which comes with Windows and macOS. When a font is
missing, the reply lists close matches, or some of the fonts it did find. Asking for
`Times Bold` on a Windows computer returns:

```text
No font named 'Times Bold' was found. Did you mean: Times New Roman, Times New Roman
Bold, Times New Roman Bold Italic, Times New Roman Italic? You can also give the path
to a .ttf or .otf file.
```

Name one of those, give the full path to a font file, or put font files in the `fonts`
folder of the workspace.

</details>

<details>
<summary><b>My initials come out broken or too heavy</b></summary>

Thin strokes are lost when a letter is only a few crosses tall. Make the letters
taller, choose a bolder font, or lower `coverage` to about 0.35. If the letters look
heavy, raise it to about 0.65.

</details>

<details>
<summary><b>I cannot find the file that was made</b></summary>

Machine files and previews are in the `out` folder of the workspace. See
[Where files are kept](#where-files-are-kept). Every reply also gives the full path.

</details>

<details>
<summary><b>My app does not show the preview picture</b></summary>

Some apps do not display pictures returned by tools. The preview is always saved as a
PNG in the `out` folder, next to the machine file, so you can open it yourself.

</details>

<details>
<summary><b>The colours on the machine are wrong</b></summary>

DST files store no thread colours. Set the threads on the machine in the order given
by `thread_order` in the reply: gold first, then lavender, unless the design says
otherwise.

</details>

<details>
<summary><b>The piece is too big for my hoop</b></summary>

Ask the assistant to check it against your hoop and split it. See
[Hoops and long pieces](#hoops-and-long-pieces). A piece that is too wide cannot be
fixed by splitting along its length: use a smaller cross or a larger hoop.

</details>

<details>
<summary><b>How do I update or remove it?</b></summary>

With uv, `uvx kaftan-embroidery-mcp@latest` runs the newest version. With pip:

```text
pip install -U kaftan-embroidery-mcp
pip uninstall kaftan-embroidery-mcp
```

Removing the package leaves your workspace folder and its designs in place.

</details>

<p align="right"><a href="#kaftan-embroidery-mcp">↑ Back to top</a></p>

## Limits and status

- **Not yet sewn.** The checks are done on screen. The first sewing of any design
  should be on scrap fabric with backing.
- **Fabric settings are starting points**, not tested values.
- **Sewing times are rough.** `rough_minutes` assumes 600 stitches a minute and 8
  seconds per trim or thread change. Time one file on your machine.
- **Cross-stitch only.** There is no satin or fill stitching.
- **Three garment pieces:** placket, cuff and pocket.
- **Fonts come from the computer the server runs on**, so the same request can give
  different letters on another computer.
- **Tested on Windows with Python 3.12 only.** Nothing in the code is tied to Windows,
  but other systems have not been tried.

<p align="right"><a href="#kaftan-embroidery-mcp">↑ Back to top</a></p>

## Working on the code

From a copy of the source:

```text
pip install -e ".[dev]"
pytest
```

The pipeline is in `src/kaftan/`: `grid`, `motifs`, `compose`, `monogram`, `digitize`,
`dstio`, `check`, `preview`, `workspace`, `pipeline` and `server`.

The pictures on this page are made by `python docs/make_images.py`, which digitizes
each piece and draws it from its machine file. Run it again after changing how
stitches are made or drawn.

Questions, problems and ideas are welcome in the
[issue tracker](https://github.com/abdoulaahmad/kaftan-embroidery-mcp/issues).

<p align="right"><a href="#kaftan-embroidery-mcp">↑ Back to top</a></p>

## Licence and thanks

MIT licence; see `LICENSE`.

Built on [pystitch](https://github.com/inkstitch/pystitch), which reads and writes
embroidery files, [Pillow](https://github.com/python-pillow/Pillow) for previews and
font shapes, and the [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk).

- Source: [github.com/abdoulaahmad/kaftan-embroidery-mcp](https://github.com/abdoulaahmad/kaftan-embroidery-mcp)
- PyPI: [kaftan-embroidery-mcp](https://pypi.org/project/kaftan-embroidery-mcp/)
- MCP Registry name: `io.github.abdoulaahmad/kaftan-embroidery-mcp`

<p align="right"><a href="#kaftan-embroidery-mcp">↑ Back to top</a></p>
