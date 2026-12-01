"""Build the separate V4 review collection from original marks and background plates."""
from __future__ import annotations

import base64
import hashlib
import html
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
V4 = ROOT / "v4"
SOURCE = ROOT / "source-brand-kits" / "unpacked"
sys.path.insert(0, str(ROOT / "tools"))
from v2_social_templates import SPECS  # noqa: E402

BRANDS = {
    "vitruveo": ("Vitruveo", "#FF00FF", "#00FFFF"),
    "verticalfoundation": ("Vertical Foundation", "#C2D3C7", "#7C8280"),
    "pretrend": ("PreTrend", "#7ABE4D", "#0057D6"),
    "aiwars": ("AI Wars", "#0B5CFF", "#060B14"),
    "vtruscope": ("VTRU Scope", "#FF00FF", "#00FFFF"),
}
FONT = ROOT / "v2" / "resources" / "fonts" / "DejaVuSans-Bold.ttf"
BACKGROUND = V4 / "resources" / "banner-backgrounds"
SHEETS = V4 / "resources" / "discord-sheets"
MANIFEST: list[dict] = []
CONCEPTS = {
    "vitruveo": ("node", "validated", "block", "linked", "build", "sync", "launch", "secure", "vote", "signal"),
    "verticalfoundation": ("foundation", "connect", "grant", "milestone", "governance", "community", "roadmap", "approval", "announce", "impact"),
    "pretrend": ("crash", "bear", "flat", "bull", "moon", "analysis", "resolve", "volatility", "momentum", "target"),
    "aiwars": ("battle", "victory", "strategy", "energy", "reward", "defend", "defeat", "gg", "ready", "respawn"),
    "vtruscope": ("chart", "search", "signal", "report", "status", "filter", "compare", "insight", "alert", "verified"),
}
ARCHIVED = {
    "vitruveo": ("block_building", "block_stack", "build_tools", "chain_link", "launch_rocket", "network_hub", "network_node", "online_status", "secure_lock", "signal_tower", "sync_cube", "validated_shield", "validated_shield_alt", "vote_box"),
    "verticalfoundation": ("announcement", "approval", "community", "community_circle", "connect", "foundation", "governance", "grant", "impact", "megaphone", "milestone", "progress_peak", "roadmap", "verified_badge"),
    "pretrend": ("analysis", "bear", "bear_drop", "bull", "bull_run", "crash", "flat_range", "momentum", "moon", "resolve", "resolved_target", "target", "trend_chart", "volatility"),
    "aiwars": ("battle", "battle_ready", "defeat", "defeat_wreck", "defend", "energy", "gg", "gg_fistbump", "ready", "respawn", "reward", "strategy", "trophy", "victory"),
    "vtruscope": ("alert", "alert_triangle", "compare", "filter", "growth", "insight", "insight_bulb", "live_data", "report", "search", "signal", "speed", "verified", "verified_badge"),
}
STICKERS = {
    "vitruveo": {"online": "node", "validated": "validated", "building": "build", "network": "linked"},
    "verticalfoundation": {"approved": "approval", "announcement": "announce", "progress": "milestone", "community": "community"},
    "pretrend": {"bullish": "bull", "bearish": "bear", "trending": "momentum", "resolved": "resolve"},
    "aiwars": {"victory": "victory", "defeat": "defeat", "battle-ready": "battle", "gg": "gg"},
    "vtruscope": {"data-live": "chart", "verified": "verified", "alert": "alert", "insight": "insight"},
}
ANIMATED = {
    "vitruveo": ("node", "validated", "sync", "launch", "signal"),
    "verticalfoundation": ("foundation", "community", "milestone", "approval", "impact"),
    "pretrend": ("bear", "bull", "crash", "flat", "moon"),
    "aiwars": ("battle", "energy", "respawn", "strategy", "victory"),
    "vtruscope": ("chart", "signal", "insight", "alert", "verified"),
}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source(brand: str, variant: str, extension: str) -> Path:
    return SOURCE / brand / f"{brand}-{variant}.{extension}"


def relative(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def record(path: Path, category: str, brands: list[str], design: str, graphic: Path | None = None, variant: str = "logo") -> None:
    if category.startswith("discord-"):
        variant = "logomark"
    extension = "svg" if path.suffix == ".svg" else "png"
    MANIFEST.append({
        "path": relative(path), "category": category, "design": design,
        "brands": brands, "sha256": digest(path),
        "source_marks": [
            {"path": relative(source(b, variant, extension)), "sha256": digest(source(b, variant, extension))}
            for b in brands
        ],
        "status": "unreviewed",
        "generated_graphic": None if graphic is None else {"path": relative(graphic), "sha256": digest(graphic)},
    })


def put_logo(canvas: Image.Image, brand: str, box: tuple[int, int, int, int], variant: str = "logo") -> None:
    with Image.open(source(brand, variant, "png")) as opened:
        mark = ImageOps.contain(opened.convert("RGBA"), (box[2] - box[0], box[3] - box[1]), Image.Resampling.LANCZOS)
    x = box[0] + (box[2] - box[0] - mark.width) // 2
    y = box[1] + (box[3] - box[1] - mark.height) // 2
    canvas.alpha_composite(mark, (x, y))


def font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT), max(1, size))


def embed_logo(brand: str, box: tuple[int, int, int, int], variant: str = "logo") -> str:
    payload = base64.b64encode(source(brand, variant, "svg").read_bytes()).decode("ascii")
    x, y, x2, y2 = box
    return f'<image x="{x}" y="{y}" width="{x2-x}" height="{y2-y}" preserveAspectRatio="xMidYMid meet" href="data:image/svg+xml;base64,{payload}"/>'


def box_for_brand(brand: str) -> str:
    return "#1c2525" if brand == "verticalfoundation" else "#ffffff"


def svg_file(path: Path, width: int, height: int, body: str, title: str) -> None:
    path.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
        f"<title>{html.escape(title)}</title>{body}</svg>", encoding="utf-8"
    )


def logo_card(canvas: Image.Image, brand: str, box: tuple[int, int, int, int]) -> str:
    x1, y1, x2, y2 = box
    bg = box_for_brand(brand)
    radius = max(3, int(min(x2 - x1, y2 - y1) * .10))
    ImageDraw.Draw(canvas).rounded_rectangle(box, radius=radius, fill=bg)
    inset_x, inset_y = int((x2 - x1) * .06), int((y2 - y1) * .1)
    mark_box = (x1 + inset_x, y1 + inset_y, x2 - inset_x, y2 - inset_y)
    put_logo(canvas, brand, mark_box)
    return f'<rect x="{x1}" y="{y1}" width="{x2-x1}" height="{y2-y1}" rx="{radius}" fill="{bg}"/>{embed_logo(brand, mark_box)}'


def make_banner(brands: list[str], spec: dict, background_brand: str, destination: Path) -> None:
    width, height = spec["w"], spec["h"]
    with Image.open(BACKGROUND / f"{background_brand}.png") as opened:
        base = ImageOps.fit(opened.convert("RGB"), (width, height), Image.Resampling.LANCZOS).convert("RGBA")
    # Keep every mark inside the same source-derived platform safe area.
    x, y, safe_w, safe_h = map(int, spec["safe"])
    if len(brands) == 1:
        card_w, card_h = int(safe_w * .68), int(safe_h * .44)
        cards = [(x + (safe_w - card_w) // 2, y + (safe_h - card_h) // 2,
                  x + (safe_w + card_w) // 2, y + (safe_h + card_h) // 2)]
    else:
        columns = 2 if safe_h > safe_w else len(brands)
        rows = math.ceil(len(brands) / columns)
        gap = max(4, int(min(safe_w, safe_h) * .025))
        card_w = (safe_w - gap * (columns - 1)) // columns
        card_h = min((safe_h - gap * (rows - 1)) // rows, int(card_w * .7))
        top = y + (safe_h - rows * card_h - (rows - 1) * gap) // 2
        cards = [(x + (i % columns) * (card_w + gap), top + (i // columns) * (card_h + gap),
                  x + (i % columns) * (card_w + gap) + card_w, top + (i // columns) * (card_h + gap) + card_h)
                 for i in range(len(brands))]
    background = BACKGROUND / f"{background_brand}.png"
    payload = base64.b64encode(background.read_bytes()).decode("ascii")
    svg = f'<image href="data:image/png;base64,{payload}" x="0" y="0" width="{width}" height="{height}" preserveAspectRatio="xMidYMid slice"/>'
    for brand, card in zip(brands, cards):
        svg += logo_card(base, brand, card)
    destination.parent.mkdir(parents=True, exist_ok=True)
    png = destination.with_suffix(".png")
    base.convert("RGB").save(png, optimize=True)
    svg_file(destination, width, height, svg, spec["surface"] + " neon banner")
    for p in (png, destination):
        record(p, "neon-banner", brands, spec["name"], background)


def make_template(brand: str, spec: dict, destination: Path, category: str = "social-template") -> None:
    width, height = spec["w"], spec["h"]
    x, y, safe_w, safe_h = map(int, spec["safe"])
    accent = BRANDS[brand][1]
    canvas = Image.new("RGBA", (width, height), "#ffffff")
    draw = ImageDraw.Draw(canvas)
    margin = max(8, min(safe_w, safe_h) // 35)
    variant = spec.get("variant", "logo")
    if spec.get("kind") == "profile":
        draw.rounded_rectangle((x, y, x + safe_w, y + safe_h), radius=margin * 3, fill=box_for_brand(brand), outline=accent, width=margin)
        mark_box = (x + 3 * margin, y + 3 * margin, x + safe_w - 3 * margin, y + safe_h - 3 * margin)
        put_logo(canvas, brand, mark_box, variant)
        svg = f'<rect width="{width}" height="{height}" fill="#ffffff"/><rect x="{x}" y="{y}" width="{safe_w}" height="{safe_h}" rx="{margin*3}" fill="{box_for_brand(brand)}" stroke="{accent}" stroke-width="{margin}"/>{embed_logo(brand, mark_box, variant)}'
        destination.parent.mkdir(parents=True, exist_ok=True)
        png = destination.with_suffix(".png")
        canvas.convert("RGB").save(png, optimize=True)
        svg_file(destination, width, height, svg, spec["surface"])
        for p in (png, destination):
            record(p, category, [brand], spec["name"], variant=variant)
        return
    portrait = safe_h > safe_w * 1.15 or spec.get("layout") == "stacked"
    if spec.get("kind") == "letterhead":
        offset = .30 if "office" in spec["name"] else (.52 if "technical" in spec["name"] else 0)
        logo_box = (x + margin + int(safe_w * offset), y + margin, x + int(safe_w * (offset + .42)), y + int(safe_h * .12))
        draw.rounded_rectangle(logo_box, radius=margin, fill=box_for_brand(brand))
        put_logo(canvas, brand, logo_box)
        line = max(2, round(min(width, height) * .002))
        draw.line((x, y + int(safe_h * .16), x + safe_w, y + int(safe_h * .16)), fill=accent, width=line)
        draw.line((x, y + int(safe_h * .95), x + safe_w, y + int(safe_h * .95)), fill=accent, width=line)
        svg = (f'<rect width="{width}" height="{height}" fill="#fff"/><g id="correspondence"><desc>Blank writing area.</desc></g>'
               f'<rect x="{logo_box[0]}" y="{logo_box[1]}" width="{logo_box[2]-logo_box[0]}" height="{logo_box[3]-logo_box[1]}" rx="{margin}" fill="{box_for_brand(brand)}"/>'
               + embed_logo(brand, logo_box)
               + f'<path d="M{x} {y+int(safe_h*.16)} H{x+safe_w} M{x} {y+int(safe_h*.95)} H{x+safe_w}" stroke="{accent}" stroke-width="{line}"/>')
        destination.parent.mkdir(parents=True, exist_ok=True)
        png = destination.with_suffix(".png")
        canvas.convert("RGB").save(png, optimize=True)
        svg_file(destination, width, height, svg, spec["surface"])
        for p in (png, destination):
            record(p, category, [brand], spec["name"])
        return
    if portrait:
        logo_box = (x + margin, y + margin, x + safe_w - margin, y + int(safe_h * .23))
        slot = (x + margin, y + int(safe_h * .30), x + safe_w - margin, y + int(safe_h * .89))
    else:
        if "image-first" in spec["name"]:
            slot = (x + margin, y + margin, x + int(safe_w * .51), y + safe_h - margin)
            logo_box = (x + int(safe_w * .57), y + margin, x + safe_w - margin, y + int(safe_h * .64))
        else:
            logo_box = (x + margin, y + margin, x + int(safe_w * .43), y + int(safe_h * .64))
            slot = (x + int(safe_w * .49), y + margin, x + safe_w - margin, y + safe_h - margin)
    card_bg = box_for_brand(brand)
    draw.rounded_rectangle(logo_box, radius=margin, fill=card_bg)
    put_logo(canvas, brand, logo_box, variant)
    line = max(2, round(min(width, height) * .004))
    draw.rectangle(slot, outline="#aab4bc", width=line)
    label = "[Insert image]"
    size = min(max(14, int(min(slot[2] - slot[0], slot[3] - slot[1]) * .075)), 42)
    draw.text(((slot[0] + slot[2]) // 2, (slot[1] + slot[3]) // 2), label,
              font=font(size), fill="#52616e", anchor="mm")
    draw.rectangle((x, y + safe_h - line, x + safe_w, y + safe_h), fill=accent)
    svg = (
        f'<rect width="{width}" height="{height}" fill="#ffffff"/>'
        f'<g id="client-artwork"><desc>Replace the placeholder with your own image.</desc>'
        f'<rect x="{slot[0]}" y="{slot[1]}" width="{slot[2]-slot[0]}" height="{slot[3]-slot[1]}" fill="none" stroke="#aab4bc" stroke-width="{line}"/>'
        f'<text x="{(slot[0]+slot[2])//2}" y="{(slot[1]+slot[3])//2}" text-anchor="middle" dominant-baseline="middle" font-family="DejaVu Sans,sans-serif" font-weight="bold" font-size="{size}" fill="#52616e">[Insert image]</text></g>'
        f'<g id="brand-layout"><rect x="{logo_box[0]}" y="{logo_box[1]}" width="{logo_box[2]-logo_box[0]}" height="{logo_box[3]-logo_box[1]}" rx="{margin}" fill="{card_bg}"/>'
        + embed_logo(brand, logo_box, variant)
        + f'<rect x="{x}" y="{y+safe_h-line}" width="{safe_w}" height="{line}" fill="{accent}"/></g>'
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    png = destination.with_suffix(".png")
    canvas.convert("RGB").save(png, optimize=True)
    svg_file(destination, width, height, svg, spec["surface"] + " editable image template")
    for p in (png, destination):
        record(p, category, [brand], spec["name"], variant=variant)


def make_ecosystem_template(brands: list[str], spec: dict, destination: Path) -> None:
    width, height = spec["w"], spec["h"]
    x, y, safe_w, safe_h = map(int, spec["safe"])
    canvas = Image.new("RGBA", (width, height), "#ffffff")
    draw = ImageDraw.Draw(canvas)
    margin = max(8, min(safe_w, safe_h) // 35)
    if safe_h > safe_w:
        group = (x, y, x + safe_w, y + int(safe_h * .45))
        slot = (x + margin, y + int(safe_h * .50), x + safe_w - margin, y + safe_h - margin)
    else:
        group = (x, y, x + int(safe_w * .44), y + safe_h)
        slot = (x + int(safe_w * .49), y + margin, x + safe_w - margin, y + safe_h - margin)
    columns = 2 if len(brands) > 3 else len(brands)
    rows = math.ceil(len(brands) / columns)
    gw, gh = group[2] - group[0], group[3] - group[1]
    cell_w, cell_h = gw // columns, gh // rows
    brand_svg = '<g id="brand-layout">'
    for i, brand in enumerate(brands):
        cx, cy = group[0] + (i % columns) * cell_w, group[1] + (i // columns) * cell_h
        card = (cx + margin, cy + margin, cx + cell_w - margin, cy + cell_h - margin)
        brand_svg += logo_card(canvas, brand, card)
    line = max(2, round(min(width, height) * .004))
    draw.rectangle(slot, outline="#aab4bc", width=line)
    size = min(max(14, int(min(slot[2] - slot[0], slot[3] - slot[1]) * .075)), 42)
    draw.text(((slot[0] + slot[2]) // 2, (slot[1] + slot[3]) // 2), "[Insert image]",
              font=font(size), fill="#52616e", anchor="mm")
    svg = (f'<rect width="{width}" height="{height}" fill="#ffffff"/><g id="client-artwork"><desc>Replace the placeholder with your own image.</desc>'
           f'<rect x="{slot[0]}" y="{slot[1]}" width="{slot[2]-slot[0]}" height="{slot[3]-slot[1]}" fill="none" stroke="#aab4bc" stroke-width="{line}"/>'
           f'<text x="{(slot[0]+slot[2])//2}" y="{(slot[1]+slot[3])//2}" text-anchor="middle" dominant-baseline="middle" font-family="DejaVu Sans,sans-serif" font-weight="bold" font-size="{size}" fill="#52616e">[Insert image]</text></g>'
           + brand_svg + '</g>')
    destination.parent.mkdir(parents=True, exist_ok=True)
    png = destination.with_suffix(".png")
    canvas.convert("RGB").save(png, optimize=True)
    svg_file(destination, width, height, svg, spec["surface"] + " ecosystem image template")
    for p in (png, destination):
        record(p, "ecosystem-social-template", brands, spec["name"])


def badge(brand: str, sheet_name: str, index: int, columns: int, phase: int = 0, label: str = "") -> Image.Image:
    sheet_path = SHEETS / f"{brand}-{sheet_name}.png"
    with Image.open(sheet_path) as sheet:
        width, height = sheet.size
        x1, x2 = round(width * (index % columns) / columns), round(width * ((index % columns) + 1) / columns)
        inset = round((x2 - x1) * .06)
        x1, x2 = x1 + inset, x2 - inset
        if sheet_name == "archive":
            middle = height * (.28 if index < columns else .69)
        else:
            middle = height * (.25 if index < columns else .72)
        crop_height = min(height / 2, (x2 - x1) * 1.65)
        tile = sheet.crop((x1, round(middle - crop_height / 2), x2, round(middle + crop_height / 2))).convert("RGBA")
    luminance = tile.convert("RGB").convert("L")
    if brand in ("pretrend", "aiwars") and sheet_name == "v1":
        luminance = ImageOps.invert(luminance)
    mask = luminance.point(lambda value: max(0, min(255, (value - 25) * 10)))
    tile.putalpha(ImageChops.multiply(tile.getchannel("A"), mask))
    bounds = tile.getchannel("A").getbbox()
    if bounds is None:
        raise ValueError(f"No visible artwork in {sheet_path}: {index}")
    tile = tile.crop(bounds)
    im = Image.new("RGBA", (384, 384), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)
    accent = BRANDS[brand][1]
    draw.rounded_rectangle((5, 5, 378, 378), radius=45, fill="#101b28", outline=accent, width=7 + phase % 3)
    picture = ImageOps.contain(tile, (330, 265), Image.Resampling.LANCZOS)
    im.alpha_composite(picture, ((384 - picture.width) // 2, 18 + (265 - picture.height) // 2))
    if label:
        text = label.replace("_", " ").replace("-", " ").upper()
        f = font(22)
        while f.getlength(text) > 270:
            f = font(f.size - 1)
        draw.rounded_rectangle((45, 271, 339, 305), radius=9, fill="#f3f6f7")
        draw.text((192, 288), text, font=f, fill="#172333", anchor="mm")
    draw.rounded_rectangle((56, 315, 328, 365), radius=10, fill=box_for_brand(brand))
    put_logo(im, brand, (65, 320, 319, 360), "logomark")
    return im


def gif_frame(image: Image.Image) -> Image.Image:
    rgba = image.convert("RGBA")
    quantized = rgba.convert("RGB").quantize(colors=255)
    palette = quantized.getpalette()[:765]
    result = Image.new("P", rgba.size)
    result.putpalette(([0, 0, 0] + palette + [0] * 768)[:768])
    alpha = rgba.getchannel("A")
    result.putdata([pixel + 1 if a >= 128 else 0 for pixel, a in zip(quantized.getdata(), alpha.getdata())])
    result.info["transparency"] = 0
    return result


def make_discord(brand: str) -> None:
    base = V4 / "brands" / brand / "discord"
    v1_sheet = SHEETS / f"{brand}-v1.png"
    archive_sheet = SHEETS / f"{brand}-archive.png"
    for index, concept in enumerate(CONCEPTS[brand]):
        path = base / "v1-concepts" / "emoji-png-128" / f"{brand}-{concept}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        badge(brand, "v1", index, 5).resize((128, 128), Image.Resampling.LANCZOS).save(path, optimize=True)
        record(path, "discord-emoji", [brand], concept, v1_sheet)
    for label, concept in STICKERS[brand].items():
        path = base / "v1-concepts" / "sticker-png-320" / f"{brand}-{label}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        badge(brand, "v1", CONCEPTS[brand].index(concept), 5, label=label).resize((320, 320), Image.Resampling.LANCZOS).save(path, optimize=True)
        record(path, "discord-sticker", [brand], label, v1_sheet)
    for index, concept in enumerate(ARCHIVED[brand]):
        for folder, size in (("emoji-png-128", 128), ("sticker-png-320", 320)):
            path = base / "archived-concepts" / folder / f"{brand}-{concept}.png"
            path.parent.mkdir(parents=True, exist_ok=True)
            badge(brand, "archive", index, 7, label=concept if size == 320 else "").resize((size, size), Image.Resampling.LANCZOS).save(path, optimize=True)
            record(path, "discord-emoji" if size == 128 else "discord-sticker", [brand], concept, archive_sheet)
    for concept in ANIMATED[brand]:
        path = base / "animated-emojis" / f"{brand}-{concept}.gif"
        path.parent.mkdir(parents=True, exist_ok=True)
        frames = [gif_frame(badge(brand, "v1", CONCEPTS[brand].index(concept), 5, phase=i).resize((128, 128), Image.Resampling.LANCZOS)) for i in range(6)]
        frames[0].save(path, save_all=True, append_images=frames[1:], duration=120, loop=0, disposal=2, transparency=0, optimize=False)
        record(path, "discord-animated-emoji", [brand], concept, v1_sheet)


def supplement_specs() -> list[dict]:
    result = []
    for name, width, height, kind, layout, variant in [
        ("announcement-headline-first", 1080, 1080, "", "stacked", "logo"),
        ("announcement-image-first", 1080, 1080, "", "side", "logo"),
        ("announcement-side-image", 1080, 1080, "", "side", "logo"),
        ("website-hero", 1920, 640, "", "", "logo"),
        ("discord-server", 960, 540, "", "", "logo"),
        ("linkedin-company", 1512, 256, "", "", "logo"),
        ("linkedin-personal", 1584, 396, "", "", "logo"),
        ("document-header-standard", 1600, 320, "", "", "logo"),
        ("document-header-compact", 1600, 320, "", "stacked", "logo"),
        ("avatar-full-logo", 1024, 1024, "profile", "", "logo"),
        ("avatar-logomark", 1024, 1024, "profile", "", "logomark"),
        ("avatar-source-circle", 1024, 1024, "profile", "", "logomark-circle"),
        ("letterhead-formal-a4", 2480, 3508, "letterhead", "", "logo"),
        ("letterhead-office-a4", 2480, 3508, "letterhead", "", "logo"),
        ("letterhead-technical-a4", 2480, 3508, "letterhead", "", "logo"),
    ]:
        margin = int(min(width, height) * .06)
        result.append({"name": name, "surface": name.replace("-", " ").title(), "w": width, "h": height,
                       "safe": [margin, margin, width - margin * 2, height - margin * 2], "kind": kind, "layout": layout, "variant": variant})
    return result


def main() -> None:
    if any((V4 / part).exists() for part in ("MANIFEST.json", "brands", "ecosystem")):
        raise SystemExit("V4 already exists. Refusing to overwrite review artwork.")
    for brand in BRANDS:
        if not (BACKGROUND / f"{brand}.png").is_file() or not all((SHEETS / f"{brand}-{name}.png").is_file() for name in ("v1", "archive")) or not source(brand, "logo", "svg").is_file():
            raise SystemExit(f"Missing original source or banner background for {brand}")
    for brand in BRANDS:
        for spec in SPECS:
            path = Path(spec["platform"]) / (spec["name"] + ".svg")
            make_template(brand, spec, V4 / "brands" / brand / "social-templates" / path)
            make_banner([brand], spec, brand, V4 / "brands" / brand / "neon-banners" / path)
        for spec in supplement_specs():
            make_template(brand, spec, V4 / "brands" / brand / "supplemental" / (spec["name"] + ".svg"), "supplemental-template")
        make_discord(brand)
        print(f"Built {BRANDS[brand][0]}", flush=True)
    for name, brands in [
        ("four-brands", ["vitruveo", "verticalfoundation", "pretrend", "aiwars"]),
        ("five-brands", list(BRANDS)),
    ]:
        for spec in SPECS:
            path = Path(spec["platform"]) / (spec["name"] + ".svg")
            make_banner(brands, spec, "vitruveo", V4 / "ecosystem" / name / "neon-banners" / path)
            make_ecosystem_template(brands, spec, V4 / "ecosystem" / name / "social-templates" / path)
    (V4 / "MANIFEST.json").write_text(json.dumps({
        "version": "V4", "status": "unreviewed", "assets": MANIFEST,
        "backgrounds": [{"brand": b, "path": relative(BACKGROUND / f"{b}.png"), "sha256": digest(BACKGROUND / f"{b}.png"),
                         "origin": "AI-generated, background only; separate from authentic source marks"} for b in BRANDS],
    }, indent=2) + "\n", encoding="utf-8")
    print(f"Built {len(MANIFEST)} V4 files.", flush=True)


if __name__ == "__main__":
    main()
