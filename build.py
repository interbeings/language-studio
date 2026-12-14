"""src/*.txt 콘텐츠를 파싱해 template.html에 넣어 index.html을 만든다."""
import json, re, sys, pathlib, hashlib

ROOT = pathlib.Path(__file__).parent
CAT_OK = set("DTBMSNI")

def parse(lang):
    units = []
    for f in sorted((ROOT / "src").glob(f"{lang}*.txt")):
        cur = None
        for n, raw in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            where = f"{f.name}:{n}"
            if line.startswith("@"):
                m = re.match(r"@([A-Z])(\d)\s+(.+?)\s*\|\s*(.+)$", line)
                if not m or m.group(1) not in CAT_OK:
                    sys.exit(f"bad header {where}: {line}")
                cur = {"cat": m.group(1), "lv": int(m.group(2)), "title": m.group(3), "tag": m.group(4), "lines": [], "keys": []}
                units.append(cur)
                continue
            if cur is None:
                sys.exit(f"content before header {where}")
            is_key = line.startswith("*")
            parts = [p.strip() for p in line.lstrip("*").split("|")]
            if lang == "en":
                want = 3
            else:
                want = 4
            if len(parts) != want:
                sys.exit(f"expected {want} fields, got {len(parts)} at {where}: {line}")
            if is_key:
                k = {"e": parts[0], "m": parts[1], "n": parts[2]} if lang == "en" else {"e": parts[0], "rd": parts[1], "m": parts[2], "n": parts[3]}
                cur["keys"].append(k)
            else:
                l = {"s": parts[0], "t": parts[1], "ko": parts[2]} if lang == "en" else {"s": parts[0], "t": parts[1], "rd": parts[2], "ko": parts[3]}
                cur["lines"].append(l)
    for u in units:
        if not u["lines"] or len(u["keys"]) < 2:
            sys.exit(f"unit too small: {u['title']}")
    # 수준 순으로 정렬(같은 수준 안에서는 작성 순서 유지)
    units.sort(key=lambda u: u["lv"])
    for i, u in enumerate(units):
        u["id"] = lang + hashlib.md5(u["title"].encode()).hexdigest()[:8]  # 제목 기반 고정 ID (장면을 추가해도 진도 유지)
    if len({u["id"] for u in units}) != len(units):
        sys.exit(f"duplicate titles in {lang}")
    return units

data = {lang: parse(lang) for lang in ("en", "zh", "ja")}
for k, v in data.items():
    print(k, len(v), "units")
tpl = (ROOT / "template.html").read_text(encoding="utf-8")
out = tpl.replace("__DATA__", json.dumps(data, ensure_ascii=False, separators=(",", ":")))
(ROOT / "index.html").write_text(out, encoding="utf-8")
print("index.html", len(out) // 1024, "KB")
