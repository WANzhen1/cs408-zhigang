#!/usr/bin/env python3
"""Extract the 408 knowledge trees from XMind maps and the DS revision notes.

Usage:
    python3 build_data.py [--db ../repo-db] [--cs ../repo-cs] [--check]

Writes data.js (a JSONP-style bundle so index.html also works from file://).
"""
import argparse
import datetime
import json
import re
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent

SUBJECTS = [
    ("ds", "数据结构", "数", "#B23A2B", "数据结构.xmind"),
    ("co", "计算机组成原理", "组", "#34556E", "计算机组成原理.xmind"),
    ("os", "操作系统", "操", "#3F6650", "操作系统.xmind"),
    ("cn", "计算机网络", "网", "#8A6428", "计算机网络.xmind"),
]

CN_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
          "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}


def chapter_num(title):
    m = re.search(r"第([一二三四五六七八九十]+)章", title or "")
    if not m:
        return 99
    s = m.group(1)
    if s == "十":
        return 10
    if "十" in s:
        a, b = s.split("十")
        return (CN_NUM.get(a, 1) if a else 1) * 10 + (CN_NUM.get(b, 0) if b else 0)
    return CN_NUM.get(s, 99)


def node_title(topic):
    if topic.get("title"):
        return topic["title"].strip()
    parts = topic.get("attributedTitle") or []
    return "".join(p.get("text", "") for p in parts).strip()


def convert(topic):
    node = {"t": node_title(topic)}
    kids = [convert(c) for c in topic.get("children", {}).get("attached", [])]
    kids = [k for k in kids if k["t"]]
    if kids:
        node["c"] = kids
    return node


def count(node):
    return 1 + sum(count(k) for k in node.get("c", []))


def extract_mindmap(path):
    with zipfile.ZipFile(path) as z:
        sheets = json.loads(z.read("content.json"))
    root = sheets[0]["rootTopic"]
    chapters = []
    for c in root.get("children", {}).get("attached", []):
        n = convert(c)
        if n["t"]:
            chapters.append(n)
    chapters.sort(key=lambda n: chapter_num(n["t"]))
    return node_title(root), chapters


def extract_notes(path):
    if not path.exists():
        return []
    sections, cur = [], None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            if cur:
                sections.append(cur)
            cur = {"title": line[2:].strip(), "md": []}
        elif cur is not None:
            cur["md"].append(line)
    if cur:
        sections.append(cur)
    out = []
    for s in sections:
        md = "\n".join(s["md"]).strip()
        if md:
            out.append({"title": s["title"], "n": chapter_num(s["title"]), "md": md})
    return out


def build(db_dir, cs_dir):
    subjects = []
    for sid, name, seal, tone, fname in SUBJECTS:
        f = db_dir / fname
        if not f.exists():
            sys.exit(f"missing mind map: {f}")
        root, chapters = extract_mindmap(f)
        subjects.append({
            "id": sid, "name": name, "seal": seal, "tone": tone,
            "root": root, "chapters": chapters,
        })
    notes = extract_notes(cs_dir / "数据结构" / "408数据结构复习笔记.md")
    for s in subjects:
        if s["id"] == "ds":
            s["notes"] = notes
    return {
        "generatedAt": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d"),
        "subjects": subjects,
    }


def check(data):
    assert len(data["subjects"]) == 4, "expected four subjects"
    total = 0
    for s in data["subjects"]:
        assert s["chapters"], f"{s['id']}: no chapters"
        nums = [chapter_num(c["t"]) for c in s["chapters"]]
        assert nums == sorted(nums), f"{s['id']}: chapters out of order"

        def walk(n):
            assert n["t"].strip(), f"{s['id']}: empty title"
            for k in n.get("c", []):
                walk(k)

        for c in s["chapters"]:
            walk(c)
        n = sum(count(c) for c in s["chapters"])
        assert n > 900, f"{s['id']}: only {n} nodes"
        total += n
    notes = data["subjects"][0].get("notes", [])
    assert any(x["md"] for x in notes), "no notes extracted"
    assert sum(len(x["md"]) for x in notes) > 4000, "notes too small"
    print(f"ok: 4 subjects, {total} knowledge nodes, {len(notes)} note sections")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(HERE.parent / "repo-db"))
    ap.add_argument("--cs", default=str(HERE.parent / "repo-cs"))
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--out", default=str(HERE / "data.js"))
    args = ap.parse_args()

    data = build(Path(args.db), Path(args.cs))
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    out = Path(args.out)
    out.write_text("window.DATA=" + payload + ";\n", encoding="utf-8")
    if args.check:
        check(data)
    print(f"wrote {out} ({out.stat().st_size / 1024:.0f} KiB)")


if __name__ == "__main__":
    main()
