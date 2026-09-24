# rich (Textualize/rich)

Rich task descriptions are very short: the median is 139 characters, often just a title like "fix fonts" or "empty live". Infer the concrete behavior from the code: find the class named in the title, read how it renders, and look at its existing tests.

In the 48 public rich tasks, the most-changed files were `rich/console.py` (7), `rich/cells.py` (6), `rich/segment.py` (5), `rich/markdown.py` (5), `rich/syntax.py` (4), `rich/default_styles.py`, `rich/table.py`, `rich/traceback.py` and `rich/text.py` (3 each).

## Layout
- `rich/console.py`: `Console`, the rendering pipeline, `print`, `log`, `export_*`, width and color-system detection.
- `rich/text.py`: `Text`, spans, wrapping, `divide`, `split`, `expand_tabs`.
- `rich/segment.py`: `Segment` utilities (`split_and_crop_lines`, `adjust_line_length`, `divide`).
- `rich/cells.py`: cell width of characters (wide and zero-width characters, emoji).
- `rich/markdown.py`: Markdown rendering; element classes such as `Heading`, `CodeBlock`, `ListItem`, `TableElement`.
- `rich/default_styles.py`: the named styles (`markdown.h1`, `repr.number`, ...). Styling tasks often change entries here.
- `rich/traceback.py`: tracebacks, including exception notes and chained exceptions.
- `rich/live.py`, `rich/progress.py`, `rich/table.py`, `rich/panel.py`, `rich/syntax.py`, `rich/pretty.py`, `rich/repr.py`: individual features.
- `rich/_wrap.py`, `rich/_loop.py`, `rich/_ratio.py`: internal helpers used by layout code.

## Tips
- Tests render to a string with `Console(file=io.StringIO(), width=..., color_system=None or "truecolor", legacy_windows=False)` and compare the exact output, including trailing spaces and ANSI escapes. Reproduce the same way.
- `CHANGELOG.md` is updated alongside real fixes but is never tested. Skip it.
- Widths are in terminal cells, not characters. Watch for off-by-one errors.
