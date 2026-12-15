"""src/*.txt 콘텐츠를 파싱해 template.html에 넣어 index.html을 만든다."""
import json, re, sys, pathlib, hashlib

ROOT = pathlib.Path(__file__).parent
CAT_OK = set("DTBMSNIF")

def parse(lang):
    units = []
    ext = {}  # 확장 대사: "@+ 제목" 블록 → 해당 장면 뒤에 이어 붙임
    for f in sorted((ROOT / "src").glob(f"{lang}x*.txt")):
        cur_t = None
        for n, raw in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("@+"):
                cur_t = line[2:].strip(); ext.setdefault(cur_t, []); continue
            parts = [p.strip() for p in line.split("|")]
            want = 3 if lang == "en" else 4
            if cur_t is None or len(parts) != want:
                sys.exit(f"bad ext line {f.name}:{n}: {line}")
            ext[cur_t].append({"s": parts[0], "t": parts[1], "ko": parts[2]} if lang == "en" else {"s": parts[0], "t": parts[1], "rd": parts[2], "ko": parts[3]})
    for f in sorted(p for p in (ROOT / "src").glob(f"{lang}*.txt") if not p.name.startswith(f"{lang}x")):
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
            if line.startswith("%"):  # 명대사 메타: 작품 | 연도 | 장면 설명 | 유튜브 검색어 | 이모지
                # 6번째(선택): 유튜브 영상 주소, 7번째(선택): 사진 주소
                f5 = [p.strip() for p in line[1:].split("|")]
                if not 5 <= len(f5) <= 7:
                    sys.exit(f"bad film meta (5~7 fields) {where}: {line}")
                f5 += [""] * (7 - len(f5))
                cur["film"] = {"work": f5[0], "year": f5[1], "scene": f5[2], "yt": f5[3], "emoji": f5[4], "video": f5[5], "image": f5[6]}
                continue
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
    titles = {u["title"] for u in units}
    for t in ext:
        if t not in titles:
            sys.exit(f"ext title not found ({lang}): {t}")
    for u in units:
        u["lines"] += ext.get(u["title"], [])
    short = [f'{u["title"]}({len(u["lines"])})' for u in units if len(u["lines"]) < 10]
    print(f"  {lang}: {len(short)} scenes under 10 lines")
    for u in units:
        if u["cat"] == "F" and "film" not in u:
            sys.exit(f"film scene without meta: {u['title']}")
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
