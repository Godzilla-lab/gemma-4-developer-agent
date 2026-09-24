# rich (Textualize/rich)

## Layout
- `rich/console.py`: `Console`, rendering pipeline, `print`, `log`, `export_*`, width and color system detection.
- `rich/text.py`: `Text`, spans, wrapping, `divide`, `split`, `expand_tabs`. Many layout bugs are here.
- `rich/segment.py`: `Segment` utilities (`split_and_crop_lines`, `adjust_line_length`, `divide`).
- `rich/cells.py`: cell width of characters (wide and zero-width characters, emoji).
- `rich/markup.py`: `[bold]...[/]` markup parsing and escaping.
- `rich/style.py`, `rich/color.py`: styles and colors.
- `rich/table.py`, `rich/panel.py`, `rich/padding.py`, `rich/syntax.py`, `rich/progress.py`, `rich/traceback.py`, `rich/pretty.py`, `rich/markdown.py`: individual renderables.
- `rich/_wrap.py`, `rich/_loop.py`, `rich/_ratio.py`: internal helpers used by layout code.

## Tips
- Tests render to a string with `Console(file=io.StringIO(), width=..., color_system=None or "truecolor", legacy_windows=False)` and compare the exact output, including trailing spaces and ANSI escapes. Reproduce the same way.
- `CHANGELOG.md` is usually updated by maintainers alongside a fix, but it is not tested. Do not spend time on it.
- Be careful with off-by-one width math: widths are in terminal cells, not characters.
