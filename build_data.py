#!/usr/bin/env python3
"""Extract the 408 knowledge trees from XMind maps and the revision notes.

Usage:
    python3 build_data.py [--db ../repo-db] [--cs ../repo-cs] [--notes ../repo-notes]
                          [--book ../repo-zstack] [--check]

Writes data.js (a JSONP-style bundle so index.html also works from file://)
and assets/img/* for every image used by the page.

Sources (all public GitHub repositories, personal study use only):
    repo-db     naplatte/...-408-Database   XMind mind maps (outline)
    repo-zstack by-be-young/zhistack        2025 王道 textbook full text (course)
    repo-notes  chenxi101w/408-first-round  lecture notes
    repo-cs     asdfkjs/CS-408             extra data-structure notes
"""
import argparse
import datetime
import hashlib
import io
import json
import re
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent

SUBJECTS = [
    ("ds", "数据结构", "数", "#B23A2B", "数据结构.xmind", "数据结构", "ds-wd2025"),
    ("co", "计算机组成原理", "组", "#34556E", "计算机组成原理.xmind", "计算机组成原理", "co-wd2025"),
    ("os", "操作系统", "操", "#3F6650", "操作系统.xmind", "操作系统", "os-wd2025"),
    ("cn", "计算机网络", "网", "#8A6428", "计算机网络.xmind", "计算机网络", "cn-wd2025"),
]

CN_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
          "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}
MAX_IMG_W = 1100
CH_RE = re.compile(r"第\s*([0-9]+(?:\s*[-–~]\s*[0-9]+)?|[一二三四五六七八九十]+)\s*章")


def cn_num(s):
    if s == "十":
        return 10
    if "十" in s:
        a, b = s.split("十")
        return (CN_NUM.get(a, 1) if a else 1) * 10 + (CN_NUM.get(b, 0) if b else 0)
    return CN_NUM.get(s, 99)


def chapter_nums(title):
    """All chapter numbers a title mentions, expanding ranges like 第6-7章."""
    out = []
    for m in CH_RE.finditer(title or ""):
        tok = m.group(1)
        parts = re.split(r"\s*[-–~]\s*", tok)
        if len(parts) == 2 and all(p.isdigit() for p in parts):
            out.extend(range(int(parts[0]), int(parts[1]) + 1))
        elif tok.isdigit():
            out.append(int(tok))
        else:
            out.append(cn_num(tok))
    return sorted(set(out))


def chapter_num(title):
    nums = chapter_nums(title)
    return nums[0] if nums else 99


def node_title(topic):
    if topic.get("title"):
        return topic["title"].strip()
    parts = topic.get("attributedTitle") or []
    return "".join(p.get("text", "") for p in parts).strip()


def count(node):
    return 1 + sum(count(k) for k in node.get("c", []))


class Images:
    """Collects images, resizes and dedupes them into assets/img."""

    def __init__(self, out_dir):
        self.dir = out_dir
        self.dir.mkdir(parents=True, exist_ok=True)
        self.seen = {}

    def add(self, raw):
        try:
            from PIL import Image
        except ImportError:
            return None
        try:
            im = Image.open(io.BytesIO(raw))
            im.load()
        except Exception:
            return None
        key = hashlib.sha256(raw).hexdigest()[:16]
        if key in self.seen:
            return self.seen[key]
        if im.width > MAX_IMG_W:
            im = im.resize((MAX_IMG_W, round(im.height * MAX_IMG_W / im.width)))
        if im.mode in ("RGBA", "LA") or "transparency" in im.info:
            name = key + ".png"
            im.save(self.dir / name, optimize=True)
        else:
            im = im.convert("RGB")
            name = key + ".jpg"
            im.save(self.dir / name, quality=85, optimize=True)
        self.seen[key] = {"src": "assets/img/" + name, "w": im.width, "h": im.height}
        return self.seen[key]


def convert(topic, z, images):
    node = {"t": node_title(topic)}
    img = topic.get("image")
    if img and z is not None:
        name = re.sub(r"^xap:", "", img.get("src", ""))
        if name in z.namelist():
            info = images.add(z.read(name))
            if info:
                node["i"] = info
    kids = [convert(c, z, images) for c in topic.get("children", {}).get("attached", [])]
    kids = [k for k in kids if k["t"] or "i" in k]
    if kids:
        node["c"] = kids
    return node


def extract_mindmap(path, images):
    with zipfile.ZipFile(path) as z:
        sheets = json.loads(z.read("content.json"))
        root = sheets[0]["rootTopic"]
        chapters = []
        for c in root.get("children", {}).get("attached", []):
            n = convert(c, z, images)
            if n["t"]:
                chapters.append(n)
    chapters.sort(key=lambda n: chapter_num(n["t"]))
    return node_title(root), chapters


def note_title(md, fallback):
    for line in md.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


def localize_md(text, img_root, images):
    """Rewrite ![alt](img/x.png) to the bundled asset path and bundle the file."""
    def repl(m):
        alt, url = m.group(1), m.group(2)
        if re.match(r"^[a-z]+://", url):
            return m.group(0)
        f = (img_root / url).resolve()
        if img_root.resolve() in f.parents and f.exists():
            info = images.add(f.read_bytes())
            if info:
                return f"![{alt}]({info['src']})"
        return m.group(0)
    return re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", repl, text)


def extract_notes(notes_dir, images):
    notes = []
    if not notes_dir.exists():
        return notes
    for f in sorted(notes_dir.glob("*.md")):
        if f.name.startswith("00_"):
            continue
        md = f.read_text(encoding="utf-8").strip()
        if not md:
            continue
        title = note_title(md, f.stem)
        notes.append({
            "title": title, "ns": chapter_nums(title), "md": md,
            "src": "408-first-round", "file": f"{f.parent.name}/{f.name}",
        })
    return notes


def extract_extra_notes(cs_dir, images):
    """Data-structure notes from asdfkjs/CS-408 (they only attach to subject ds)."""
    extra = cs_dir / "数据结构" / "408数据结构复习笔记.md"
    notes = []
    if not extra.exists():
        return notes
    text = extra.read_text(encoding="utf-8")
    png_dir = cs_dir / "数据结构" / "一些资料" / "png"

    def localize(m):
        alt, url = m.group(1), m.group(2)
        if url.startswith("http"):
            cache = png_dir / url.rsplit("/", 1)[-1].replace("%20", " ")
            if cache.exists():
                info = images.add(cache.read_bytes())
                if info:
                    return f"![{alt}]({info['src']})"
        return m.group(0)

    text = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", localize, text)
    sections, cur = [], None
    for line in text.splitlines():
        if line.startswith("# "):
            if cur:
                sections.append(cur)
            cur = {"title": line[2:].strip(), "md": []}
        elif cur is not None:
            cur["md"].append(line)
    if cur:
        sections.append(cur)
    for sec in sections:
        md = "\n".join(sec["md"]).strip()
        if md:
            notes.append({
                "title": sec["title"], "ns": chapter_nums(sec["title"]), "md": md,
                "src": "CS-408", "file": extra.name,
            })
    return notes


def extract_book(book_dir, img_root, images):
    """Per-section 王道 textbook pages from by-be-young/zhistack's md/ tree."""
    pages = []
    if not book_dir.exists():
        return pages
    for f in sorted(book_dir.rglob("*.md")):
        if f.name.startswith("_"):
            continue
        md = f.read_text(encoding="utf-8").strip()
        if not md:
            continue
        title = note_title(md, f.stem)
        sec = f.stem.split()[0]
        # images live next to the book text as public/booktext/<subject>/img/...
        md = localize_md(md, img_root, images)
        pages.append({
            "title": title, "sec": sec, "ns": chapter_nums(f.parent.name + " " + f.stem),
            "md": md, "src": "zhistack", "file": f"{f.parent.name}/{f.name}",
        })
    return pages


def build(db_dir, cs_dir, notes_dir, book_dir):
    images = Images(HERE / "assets" / "img")
    subjects = []
    for sid, name, seal, tone, fname, notes_sub, book_sub in SUBJECTS:
        f = db_dir / fname
        if not f.exists():
            sys.exit(f"missing mind map: {f}")
        root, chapters = extract_mindmap(f, images)
        subjects.append({
            "id": sid, "name": name, "seal": seal, "tone": tone,
            "root": root, "chapters": chapters,
            "notes": extract_notes(notes_dir / notes_sub, images),
            "book": extract_book(book_dir / f"2025{notes_sub}", book_dir.parent / "public" / "booktext" / book_sub, images),
        })
    ds = next(s for s in subjects if s["id"] == "ds")
    ds["notes"] += extract_extra_notes(cs_dir, images)
    return {
        "generatedAt": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d"),
        "subjects": subjects,
    }


def check(data):
    assert len(data["subjects"]) == 4, "expected four subjects"
    total = imgs = note_count = book_pages = book_chars = 0
    for s in data["subjects"]:
        assert s["chapters"], f"{s['id']}: no chapters"
        nums = [chapter_num(c["t"]) for c in s["chapters"]]
        assert nums == sorted(nums), f"{s['id']}: chapters out of order"

        def walk(n):
            assert n["t"].strip() or "i" in n, f"{s['id']}: empty title without image"
            if "i" in n:
                p = HERE / n["i"]["src"]
                assert p.exists() and p.stat().st_size > 500, f"missing image {p}"
            for k in n.get("c", []):
                walk(k)

        for c in s["chapters"]:
            walk(c)
        total += sum(count(c) for c in s["chapters"])

        assert s["notes"], f"{s['id']}: no notes"
        for n in s["notes"]:
            assert n["md"].strip(), f"empty note {n['file']}"
            assert set(n["ns"]) & set(nums), f"note does not map to a chapter: {n['title']}"
            note_count += 1

        assert s["book"], f"{s['id']}: no textbook pages"
        for pg in s["book"]:
            assert pg["md"].strip(), f"empty book page {pg['file']}"
            assert set(pg["ns"]) & set(nums), f"book page not in a chapter: {pg['file']}"
            book_chars += len(pg["md"])
        book_pages += len(s["book"])

    for s in data["subjects"]:
        def w(n):
            nonlocal imgs
            imgs += 1 if "i" in n else 0
            for k in n.get("c", []):
                w(k)
        for c in s["chapters"]:
            w(c)
    assert imgs >= 20, f"only {imgs} embedded images"
    assert note_count >= 25, f"only {note_count} notes"
    assert book_pages >= 140, f"only {book_pages} textbook pages"
    assert book_chars > 1_000_000, f"textbook only {book_chars} chars"
    print(f"ok: 4 subjects, {total} knowledge nodes, {imgs} images, "
          f"{note_count} notes, {book_pages} textbook pages ({book_chars/10000:.0f}万字)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(HERE.parent / "repo-db"))
    ap.add_argument("--cs", default=str(HERE.parent / "repo-cs"))
    ap.add_argument("--notes", default=str(HERE.parent / "repo-notes"))
    ap.add_argument("--book", default=str(HERE.parent / "repo-zstack" / "md"))
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--out", default=str(HERE / "data.js"))
    args = ap.parse_args()

    data = build(Path(args.db), Path(args.cs), Path(args.notes), Path(args.book))
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    out = Path(args.out)
    out.write_text("window.DATA=" + payload + ";\n", encoding="utf-8")
    if args.check:
        check(data)
    print(f"wrote {out} ({out.stat().st_size / 1024:.0f} KiB)")


if __name__ == "__main__":
    main()
