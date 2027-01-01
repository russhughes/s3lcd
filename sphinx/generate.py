"""Prepare Sphinx sources from the driver and its Markdown guide."""

import posixpath
import re
import runpy
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/russhughes/s3lcd"


def slug(title):
    """Return the Markdown fragment for a README heading."""
    return re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-")


def guides(readme, source, output):
    """Split the README into pages and resolve links across the new boundaries.

    Args:
        readme: Markdown text from the repository root.
        source: Driver source with triple-slash documentation.
        output: Directory for generated Sphinx sources.
    """
    pages = {}
    anchors = {}
    for section in re.split(r"^## ", readme, flags=re.M)[1:]:
        title, body = section.split("\n", 1)
        if title == "Contents":
            continue
        if title == "Overview":
            # Keep the documentation build instructions in the repository README only.
            body = re.sub(r"^\[[^\]\n]+\]\(sphinx/README\.md\)\.?$", "", body, flags=re.M)
        page = slug(title)
        pages[page] = "# " + title + "\n" + re.sub(r"^#(?=##+ )", "", body, flags=re.M)
        anchors[page] = page + ".md"
        for heading in re.findall(r"^#{3,} (.+)$", body, re.M):
            anchors[slug(heading)] = page + ".md#" + slug(heading)

    def link(match):
        """Resolve a guide link or bundle a downloadable board file."""
        image, label, target = match.groups()
        if image:
            # Screenshots are relative to sphinx/examples.md. Sphinx reads
            # the generated page one directory deeper in NOTES/sphinx-src.
            return f"![{label}](../{target})"
        if page == "firmware":
            # The firmware guide uses paths relative to firmware/README.md.
            if target.startswith("../README.md#"):
                target = target.removeprefix("../README.md")
            elif not target.startswith("#"):
                target = (target[3:] if target.startswith("../") else "firmware/" + target)
        if target in ("firmware/README.md", "firmware/"):
            return f"[{label}](firmware.md)"
        if target.startswith("#"):
            return f"[{label}]({anchors[target[1:]]})"
        if target.endswith((".py", ".bin", ".png")):
            label = label.strip("`")
            return f"{{download}}`{label} <../../{target}>`"
        kind = "tree" if target.endswith("/") else "blob"
        return f"[{label}]({REPO}/{kind}/main/{target})"

    pages["examples"] = examples_page(pages["examples"])
    pages["firmware"] = (ROOT / "firmware/README.md").read_text(encoding="utf-8")
    for page, text in pages.items():
        text = re.sub(r"(!?)\[([^\]\n]+)\]\((?!https?://)([^)\n]+)\)", link, text)
        if page == "driver-api":
            text = driver_api(text, source)
        if page == "overview":
            text = text.split("\n", 1)[1]
            (output / "overview.inc").write_text(text, encoding="utf-8")
        else:
            (output / f"{page}.md").write_text(text, encoding="utf-8")


def examples_page(intro):
    """Add source links and launch commands from the example installer.

    Args:
        intro: README instructions for installing and running examples.

    Returns:
        The examples guide with one section per program.
    """
    installer = runpy.run_path(str(ROOT / "utils/examples.py"))
    catalog = (ROOT / "sphinx/examples.md").read_text(encoding="utf-8")
    # Share the manual installation table with the Roids guide. Its links
    # are relative to examples/roids, while the catalog uses repository paths.
    roids = (ROOT / "examples/roids/README.md").read_text(encoding="utf-8")
    files = roids.split("## Files on the board\n", 1)[1].split("\n### ", 1)[0]
    files = re.sub(r"\]\((?!https?://)([^)]+)\)",
                   lambda m: "](" + posixpath.normpath("examples/roids/" + m[1]) + ")", files)
    catalog = catalog.replace("<!-- roids-files -->", files.strip())
    standalone = {"font_decode", "scroll_dma"}
    programs = installer["PROGRAMS"].copy()
    sections = []
    for section in re.split(r"(?=^#{2,3} )", catalog, flags=re.M):
        sections.append(section)
        if not section.startswith("### "):
            continue
        name = section.splitlines()[0][4:]
        if name in standalone:
            continue
        path = programs.pop(name)
        board = {"rotary": "t-embed", "calibrate_touch": "esp32-s3-touch-lcd-1.54"}.get(
            name, "t-display-s3")
        command = f'python3 utils/examples.py --board {board} --port "$PORT" --run {name}'
        links = [f"[{Path(path).name}](examples/{path})"]
        if name in installer["XBOX_PROGRAMS"]:
            xbox = installer["XBOX_PROGRAMS"][name]
            links.append(f"[{Path(xbox).name}](examples/{xbox})")
            command += "\n" + command + " --gamepad xbox"
        sections.append("```sh\n" + command + "\n```\n\n")
        missing = [link for link in links if link not in section]
        if missing:
            sections.append("Download " + " or ".join(missing) + ".\n\n")
    if programs:
        raise ValueError(f"Missing example descriptions for {', '.join(programs)}")
    contents = "\n```{contents} Browse examples\n:local:\n:depth: 1\n```\n"
    return intro.replace("# Examples\n", "# Examples\n" + contents) + "\n" + "".join(sections)


def directive(kind, signature, description="", *, overload=False):
    """Format a MyST Python signature and its expandable parameter notes.

    Args:
        kind: Python domain object type.
        signature: Driver signature with braces around optional arguments.
        description: Source comment following the signature.
        overload: Skip a second index entry for another calling convention.

    Returns:
        Markdown for the signature and any documented parameters.
    """
    signature = signature.translate(str.maketrans("{}", "[]"))
    lines = [f"```{{py:{kind}}} {signature}"]
    if overload:
        lines.append(":no-index:")
    lines.append("```")
    if "-- " in description:
        lines.extend(["", "<details>", "<summary>Parameters</summary>", ""])
        for line in description.splitlines():
            if line.endswith("parameters:"):
                lines.extend(["", f"**{line[:-1].capitalize()}**", ""])
            elif line.startswith("-- "):
                lines.append("- " + line[3:])
        lines.extend(["", "</details>"])
    return "\n".join(lines)


def signatures(source):
    """Collect indexed signatures by name, keeping both bitmap overloads.

    Args:
        source: C source with public triple-slash comments.

    Returns:
        A mapping of API names to MyST directives.
    """
    comments = "\n".join(line[3:].strip() for line in source.splitlines()
                         if line.startswith("///")).strip()
    entries = {}
    for block in re.split(r"\n(?=(?:\.\w+|s3lcd\.\w+|ESPLCD)\()", comments):
        signature, description = block.split(")", 1)
        signature = " ".join(signature.split()) + ")"
        if signature.startswith("."):
            kind = "method"
            signature = "ESPLCD" + signature
        elif signature.startswith("s3lcd."):
            kind = "function"
            signature = signature.removeprefix("s3lcd.")
        else:
            kind = "class"
        name = signature.split("(")[0].removeprefix("ESPLCD.")
        if name == "bitmap":
            # Distinguish tuple and module inputs in the two calling conventions.
            argument = "module" if "index" in signature else "(buffer, width, height)"
            signature = signature.replace("(bitmap,", f"({argument},")
        entry = directive(kind, signature, description, overload=name in entries)
        entries.setdefault(name, []).append(entry)

    # The module alias takes an explicit display before the method arguments.
    entries["map_bitarray_to_rgb565"].append(directive(
        "function", "map_bitarray_to_rgb565(display, bitarray, buffer, width[, color, bg_color])"
    ))
    return {name: "\n\n".join(forms) for name, forms in entries.items()}


def driver_api(text, source):
    """Combine the README examples and source signatures in one indexed guide.

    Args:
        text: Markdown for the Driver API page with resolved links.
        source: Driver source containing the documented signatures.

    Returns:
        Markdown with Python domain entries alongside their usage notes.
    """
    entries = signatures(source)
    text = text.replace("# Driver API\n", "# Driver API\n\n```{py:module} s3lcd\n```\n")
    text = text.replace("Braces enclose", "Square brackets enclose").replace(
        "the braces when calling", "the brackets when calling"
    )
    text = re.sub(r"^`s3lcd\.(\w+_BUS\(.*\))`$",
                  lambda match: directive("class", match[1]), text, flags=re.M)
    text = re.sub(r"^`s3lcd\.ESPLCD\(.*\)`$", lambda _: entries.pop("ESPLCD"),
                  text, flags=re.M)
    text = text.replace("## ESPLCD constructor\n",
                        "## Display configuration\n\n### ESPLCD constructor\n")
    text = re.sub(r"^## (Custom initialization|Custom rotations)$", r"### \1",
                  text, flags=re.M)

    # Replace method tables row by row, retaining their hardware-specific notes.
    text = re.sub(r"^\| Method \| .*\n\| --- \| --- \|\n", "", text, flags=re.M)
    text = re.sub(r"^\| `(\w+)\(.*?\)` \| (.*) \|$",
                  lambda match: entries.pop(match[1]) + "\n\n" + match[2] + "\n",
                  text, flags=re.M)

    # Headings with method names identify their own entries. Map topic headings
    # explicitly so new source methods cannot silently disappear from the index.
    topics = {
        "Polygons": ["polygon_center", "polygon", "fill_polygon"],
        "Fixed-width bitmap text": ["text"],
        "Proportional and monospaced bitmap text": ["write", "write_len"],
        "Hershey vector text": ["draw", "draw_len"],
        "Raw RGB565 pixels": ["blit_buffer"],
        "Bitmap tuples and modules": ["bitmap"],
        "JPEG drawing and decoding": ["jpg", "jpg_decode"],
        "PNG drawing and screenshots": ["png", "png_write"],
        "Software scrolling": ["scroll"],
        "DMA staging buffers": ["dma_buffers"],
        "Asynchronous SPI and I80": ["pipeline"],
        "DMA scrolling": ["scroll_dma"],
        "Show and scroll": ["show_scroll_dma"],
    }

    def add_entries(match):
        """Place signatures before the corresponding explanation and examples."""
        title = match[2]
        names = topics.get(title) or re.findall(r"(\w+)\(", title)
        if not names:
            return match[0]
        heading = re.sub(r"\(.*?\)`", "()`", title)
        return "\n\n".join([match[1] + heading, *(entries.pop(name) for name in names)])

    # Shorten prose references before adding the complete source signatures.
    text = re.sub(r"`(\w+)\([^`\n]*\{,[^`\n]*\)`", r"`\1()`", text)
    text = re.sub(r"^(#{3,4} )(.+)$", add_entries, text, flags=re.M)
    if entries:
        raise ValueError(f"Missing Driver API sections for {', '.join(entries)}")
    return text


if __name__ == "__main__":
    destination = Path(sys.argv[1])
    markdown = (ROOT / "README.md").read_text(encoding="utf-8")
    driver = (ROOT / "src/s3lcd.c").read_text(encoding="utf-8")
    guides(markdown, driver, destination)
    shutil.copyfile(ROOT / "sphinx/index.md", destination / "index.md")
