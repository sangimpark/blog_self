"""posts/*.md 초안을 네이버 블로그 붙여넣기용 HTML로 바꾼다.

서식 규칙 (작성지침 "네이버 서식"):
- `## 소주제` → <blockquote>, 글자 24px. 네이버 인용구로 바뀌는 것 확인 (2026-12-16)
- 한 줄 전체 `**소항목**` → 파란색 굵게 19px, 바로 아래 문단과 붙여 쓴다
- 문단 사이에는 빈 줄(<p><br></p>)을 넣는다. 네이버 에디터는 문단 여백을 버리기 때문
- `💬`로 시작하는 줄 → 초록색 굵게
- 본문·표 16px, 가운데 정렬, 배경색 없음
- [이미지/지도/영상/링크 자리]·(사진 캡션) → 회색 자리표시
- 앞부분 메타 정보와 "보완할 부분" 이후는 넣지 않는다. 단 `#태그` 줄은 본문 맨 끝에 붙인다 (사용자 요청 2026-12-18)

사용: python3 tools/naver_copy.py posts/글.md 출력.html
"""
import html, re, sys

BLUE, GREEN, INK, GRAY = "#0078cb", "#00a84b", "#333333", "#999999"
BASE = f"margin:0;text-align:center;color:{INK};font-size:16px;line-height:1.8"
GAP = f'<p style="{BASE}"><br></p>'


def inline(t):
    t = html.escape(t)
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)


def para(lines):
    first = lines[0].strip()
    if first.startswith("## "):
        return f'<blockquote style="margin:0;text-align:center;color:#666666"><span style="font-size:24px">{inline(first[3:])}</span></blockquote>'
    if re.fullmatch(r"\*\*[^*]+\*\*", first) and len(lines) == 1:
        return "HEAD" + f'<p style="{BASE};font-size:19px;font-weight:bold;color:{BLUE}">{inline(first[2:-2])}</p>'
    if first.startswith("|"):
        return table(lines)
    if first == "---":
        return ""
    out, tip = [], False
    for l in lines:
        s = l.strip()
        tip = tip or s.startswith("💬")
        if tip:
            out.append(f'<b style="color:{GREEN}">{inline(s)}</b>')
        elif re.match(r"^\[(이미지|지도|영상|CPA 링크|사진)|^\((사진|영상|링크|지도)", s) or s.endswith("링크 자리]"):
            out.append(f'<span style="color:{GRAY};font-size:13px">{inline(s)}</span>')
        else:
            out.append(inline(s))
    return f'<p style="{BASE}">' + "<br>".join(out) + "</p>"


def table(lines):
    rows = [r.strip().strip("|").split("|") for r in lines if not re.fullmatch(r"\|?[\s:|-]+\|?", r.strip())]
    td = f"border:1px solid #dddddd;padding:8px 10px;text-align:center;color:{INK};font-size:16px"
    h = "".join(f'<th style="{td};font-weight:bold">{inline(c.strip())}</th>' for c in rows[0])
    b = "".join("<tr>" + "".join(f'<td style="{td}">{inline(c.strip())}</td>' for c in r) + "</tr>" for r in rows[1:])
    return f'<table style="border-collapse:collapse;margin:0 auto 16px"><tr>{h}</tr>{b}</table>'


def convert(md):
    m = re.match(r"---\n(.*?)\n---\n", md, re.S)
    meta = dict(re.findall(r"^(\S+):\s*(.*)$", m.group(1), re.M)) if m else {}
    body = md[m.end():] if m else md
    body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
    body, *rest = re.split(r"\n---\n보완할 부분", body)
    tags = [l.strip() for l in "".join(rest).splitlines() if re.match(r"#[^#\s]", l.strip())]
    if tags:
        body = body.rstrip() + "\n\n" + "\n".join(tags)
    blocks = [b.splitlines() for b in re.split(r"\n\s*\n", body.strip()) if b.strip()]
    parts, out = [p for p in map(para, blocks) if p], []
    for i, p in enumerate(parts):
        head = p.startswith("HEAD")
        if head:
            p = p[4:]
        if out and not out[-1].endswith("<!--h-->"):
            out.append(GAP)
        out.append(p + ("<!--h-->" if head else ""))
    html_ = "\n".join(out).replace("<!--h-->", "")
    return meta.get("제목", ""), html_


PAGE = """<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>복사용: {title}</title>
<meta name="claude:search" content="네이버 블로그에 붙여넣기 위한 복사용 원고 페이지. 소제목은 파란색, 팁 줄은 초록색으로 미리 칠해져 있고, 본문 복사 버튼으로 서식째 복사한다.">
<style>
html,body{{margin:0;background:transparent}}
#bg{{position:fixed;inset:0;background:#fff;z-index:-1}}
#bar{{position:sticky;top:0;display:flex;gap:10px;flex-wrap:wrap;align-items:center;padding:12px 16px;background:#f2f4f6;border-bottom:1px solid #ddd;font:15px/1.4 sans-serif;color:#222}}
#bar button{{min-height:44px;padding:0 18px;border:0;border-radius:8px;background:#03c75a;color:#fff;font:bold 16px sans-serif;cursor:pointer}}
#bar button:focus-visible{{outline:3px solid #0078cb}}
#msg{{color:#555}}
#doc{{max-width:720px;margin:0 auto;padding:24px 16px 80px;font-family:sans-serif}}
</style></head><body><div id="bg"></div>
<div id="bar"><button id="copy" type="button">본문 복사</button><span id="msg">버튼을 누르고 네이버 에디터 본문에 Ctrl+V 하세요.</span></div>
<div id="doc">{body}</div>
<script>{{
const doc=document.getElementById('doc'),msg=document.getElementById('msg');
function selectDoc(){{const r=document.createRange();r.selectNodeContents(doc);const s=getSelection();s.removeAllRanges();s.addRange(r)}}
document.getElementById('copy').addEventListener('click',async()=>{{
 try{{
  const h=new Blob([doc.innerHTML],{{type:'text/html'}}),t=new Blob([doc.innerText],{{type:'text/plain'}});
  await navigator.clipboard.write([new ClipboardItem({{'text/html':h,'text/plain':t}})]);
  msg.textContent='복사됐어요. 네이버 에디터 본문에 Ctrl+V 하세요.';
 }}catch(e){{selectDoc();msg.textContent='자동 복사가 막혔어요. 본문이 선택돼 있으니 Ctrl+C 를 누르세요.'}}
}});
}}</script></body></html>
"""

if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    title, body = convert(open(src, encoding="utf-8").read())
    open(dst, "w", encoding="utf-8").write(PAGE.format(title=html.escape(title), body=body))
    print(dst, title)
