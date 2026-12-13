#!/usr/bin/env python3
"""將每日 NHK 互動短文、日文單字複習庫、16 週文法講義與 N3/N2 攻略同步到 jlpt-study-hub 並重建首頁 index.html。

用法：
  python3 /Users/takara/work/jlpt-study-hub/sync_to_github.py          # 僅更新本地網站檔案與首頁
  python3 /Users/takara/work/jlpt-study-hub/sync_to_github.py --push   # 更新並自動 git commit + push 到 GitHub Pages
"""

import datetime
import html as html_lib
import json
import re
import shutil
import subprocess
import sys
import urllib.parse
from pathlib import Path

HUB_DIR = Path("/Users/takara/work/jlpt-study-hub")
NHK_SRC = Path("/Users/takara/work/JLPT每日NHK短文")
VOCAB_SRC = Path("/Users/takara/work/日文單字複習庫")
N2_SRC = Path("/Users/takara/work/N2日語JLPT")


def url_rel(path_str: str) -> str:
    return "/".join(urllib.parse.quote(part) for part in path_str.split("/"))


def md_to_simple_html(title: str, md_text: str) -> str:
    """將 Markdown 攻略檔轉成手機易讀的日式暖色 HTML 頁面。"""
    lines = md_text.splitlines()
    out = []
    in_ul = False
    in_table = False

    def inline_fmt(s: str) -> str:
        s = html_lib.escape(s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
        s = re.sub(r"&lt;(https?://[^&]+)&gt;", r'<a href="\1" target="_blank">\1</a>', s)
        return s

    for raw in lines:
        s = raw.strip()
        if not s:
            if in_ul:
                out.append("</ul>")
                in_ul = False
            if in_table:
                out.append("</tbody></table></div>")
                in_table = False
            continue
        if s.startswith("|"):
            if re.match(r"^\|\s*[-:]+", s):
                continue
            cols = [c.strip() for c in s.strip("|").split("|")]
            if not in_table:
                in_table = True
                ths = "".join(f"<th>{inline_fmt(c)}</th>" for c in cols)
                out.append(f'<div class="tbl-wrap"><table><thead><tr>{ths}</tr></thead><tbody>')
            else:
                tds = "".join(f"<td>{inline_fmt(c)}</td>" for c in cols)
                out.append(f"<tr>{tds}</tr>")
            continue
        if in_table:
            out.append("</tbody></table></div>")
            in_table = False

        if s.startswith("---"):
            if in_ul:
                out.append("</ul>")
                in_ul = False
            out.append("<hr/>")
        elif s.startswith("### "):
            if in_ul:
                out.append("</ul>")
                in_ul = False
            out.append(f"<h3>{inline_fmt(s[4:])}</h3>")
        elif s.startswith("## "):
            if in_ul:
                out.append("</ul>")
                in_ul = False
            out.append(f"<h2>{inline_fmt(s[3:])}</h2>")
        elif s.startswith("# "):
            if in_ul:
                out.append("</ul>")
                in_ul = False
            out.append(f"<h1>{inline_fmt(s[2:])}</h1>")
        elif s.startswith("> "):
            if in_ul:
                out.append("</ul>")
                in_ul = False
            out.append(f"<blockquote>{inline_fmt(s[2:])}</blockquote>")
        elif s.startswith("- ") or re.match(r"^\d+\.\s+", s):
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            item_txt = re.sub(r"^(-\s+|\d+\.\s+)", "", s)
            out.append(f"<li>{inline_fmt(item_txt)}</li>")
        else:
            if in_ul:
                out.append("</ul>")
                in_ul = False
            out.append(f"<p>{inline_fmt(s)}</p>")

    if in_ul:
        out.append("</ul>")
    if in_table:
        out.append("</tbody></table></div>")

    title_esc = html_lib.escape(title)
    body_html = "\n".join(out)
    return f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1" />
<title>{title_esc}</title>
<style>
  body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"PingFang TC","Microsoft JhengHei",sans-serif; background:#f6f3ec; color:#2e2924; line-height:1.75; padding-bottom:48px; }}
  .top {{ background:#1f4e78; color:#fff; padding:14px 16px; display:flex; align-items:center; gap:10px; }}
  .top a {{ color:#fff; text-decoration:none; font-size:14px; font-weight:700; background:rgba(255,255,255,0.16); padding:5px 11px; border-radius:999px; }}
  .wrap {{ max-width:820px; margin:16px auto; padding:0 14px; }}
  .paper {{ background:#fffdf9; border:1px solid #e7e0d3; border-radius:16px; padding:20px 18px; box-shadow:0 2px 10px rgba(70,52,32,0.04); }}
  h1 {{ font-size:20px; color:#1f4e78; margin:0 0 12px; }}
  h2 {{ font-size:17px; color:#1f4e78; margin:22px 0 10px; border-left:4px solid #2e75b6; padding-left:10px; }}
  h3 {{ font-size:15px; color:#387654; margin:16px 0 8px; }}
  blockquote {{ margin:10px 0; padding:10px 12px; background:#f2ede3; border-left:4px solid #8c6239; border-radius:8px; font-size:14px; }}
  code {{ background:#f2ede3; padding:1px 5px; border-radius:4px; font-size:13px; }}
  .tbl-wrap {{ overflow-x:auto; margin:10px 0; }}
  table {{ width:100%; border-collapse:collapse; font-size:13px; }}
  th, td {{ padding:8px; border-bottom:1px solid #e7e0d3; text-align:left; }}
  th {{ background:#f2ede3; color:#1f4e78; }}
  hr {{ border:none; border-top:1px dashed #d8cfc0; margin:18px 0; }}
</style>
</head>
<body>
  <div class="top"><a href="../index.html">← 回學習首頁</a><span>{title_esc}</span></div>
  <div class="wrap"><div class="paper">{body_html}</div></div>
</body>
</html>"""


def sync_files():
    HUB_DIR.mkdir(parents=True, exist_ok=True)
    (HUB_DIR / ".nojekyll").write_text("", encoding="utf-8")

    # 1. 同步 NHK 每日互動網頁（僅複製 .html 與 .md，不佔額外 .m4a 空間）
    nhk_dst = HUB_DIR / "nhk"
    nhk_dst.mkdir(parents=True, exist_ok=True)
    for p in sorted(NHK_SRC.glob("*.html")):
        shutil.copy2(p, nhk_dst / p.name)
    for p in sorted(NHK_SRC.glob("*.md")):
        shutil.copy2(p, nhk_dst / p.name)

    # 2. 同步日文單字複習庫與每日 20 詞輕量包
    vocab_dst = HUB_DIR / "vocab"
    vocab_daily_dst = vocab_dst / "每日20詞"
    vocab_daily_dst.mkdir(parents=True, exist_ok=True)
    for fname in ("日文單字複習庫.html", "vocab_db.json"):
        src = VOCAB_SRC / fname
        if src.exists():
            shutil.copy2(src, vocab_dst / fname)
    if (VOCAB_SRC / "每日20詞").exists():
        for p in sorted((VOCAB_SRC / "每日20詞").glob("*.html")):
            shutil.copy2(p, vocab_daily_dst / p.name)

    # 3. 轉譯 N2 攻略與 51 週總計畫表為手機易讀 HTML
    guides_dst = HUB_DIR / "guides"
    guides_dst.mkdir(parents=True, exist_ok=True)
    guide_links = []
    if N2_SRC.exists():
        for md in sorted(N2_SRC.rglob("*.md")):
            out_name = md.stem + ".html"
            out_path = guides_dst / out_name
            out_path.write_text(md_to_simple_html(md.stem, md.read_text(encoding="utf-8")), encoding="utf-8")
            guide_links.append((md.stem, f"guides/{out_name}"))

    # 4. 彙整最新資料生成手機 App 風格首頁 index.html
    nhk_htmls = sorted(nhk_dst.glob("*.html"), key=lambda p: p.name, reverse=True)
    day_htmls = sorted(vocab_daily_dst.glob("*.html"), key=lambda p: p.name, reverse=True)

    total_words = 0
    if (vocab_dst / "vocab_db.json").exists():
        try:
            total_words = len(json.loads((vocab_dst / "vocab_db.json").read_text(encoding="utf-8")))
        except Exception:
            pass

    latest_nhk = nhk_htmls[0] if nhk_htmls else None
    latest_day = day_htmls[0] if day_htmls else None
    updated_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    nhk_items_html = "".join(
        f'<a class="list-item" href="{url_rel("nhk/" + p.name)}"><span>📰 {html_lib.escape(p.stem)}</span><span class="arrow">→</span></a>'
        for p in nhk_htmls
    )
    day_items_html = "".join(
        f'<a class="list-item" href="{url_rel("vocab/每日20詞/" + p.name)}"><span>📖 {html_lib.escape(p.stem)}</span><span class="arrow">→</span></a>'
        for p in day_htmls
    )
    guide_items_html = "".join(
        f'<a class="list-item" href="{url_rel(href)}"><span>🗺️ {html_lib.escape(name)}</span><span class="arrow">→</span></a>'
        for name, href in guide_links
    )

    latest_nhk_card = (
        f'<a class="hero-card" href="{url_rel("nhk/" + latest_nhk.name)}">'
        f'<div class="hero-tag">今日最新 NHK 互動高光短文</div>'
        f'<div class="hero-title">{html_lib.escape(latest_nhk.stem)}</div>'
        f'<div class="hero-sub">🔊 真人級女聲變速高光 ＋ 10 個單字點讀發音 ＋ 閱讀測驗</div>'
        f'</a>'
        if latest_nhk else ""
    )

    latest_day_card = (
        f'<a class="hero-card warm" href="{url_rel("vocab/每日20詞/" + latest_day.name)}">'
        f'<div class="hero-tag">今日 N3 每日 20 詞複習</div>'
        f'<div class="hero-title">{html_lib.escape(latest_day.stem)}</div>'
        f'<div class="hero-sub">✨ 點例句助詞看「為什麼這樣用」＋ 重音 ＋ 閃卡／SRS／測驗</div>'
        f'</a>'
        if latest_day else ""
    )

    index_html = f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, viewport-fit=cover" />
<meta name="apple-mobile-web-app-capable" content="yes" />
<meta name="apple-mobile-web-app-status-bar-style" content="default" />
<meta name="apple-mobile-web-app-title" content="JLPT日語學習" />
<title>🇯🇵 我的 JLPT N3→N2 每日學習站</title>
<style>
  :root {{
    --bg: #f6f3ec;
    --card: #fffdf9;
    --sub: #f2ede3;
    --text: #2e2924;
    --muted: #7c7267;
    --border: #e7e0d3;
    --primary: #1f4e78;
    --accent: #2e75b6;
    --warm: #8c6239;
    --green: #387654;
  }}
  * {{ box-sizing: border-box; -webkit-tap-highlight-color: transparent; }}
  body {{
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "PingFang TC", "Microsoft JhengHei", sans-serif;
    background: var(--bg);
    color: var(--text);
    padding-bottom: 48px;
  }}
  header {{
    background: linear-gradient(135deg, var(--primary), var(--accent));
    color: #fff;
    padding: 24px 16px 20px;
  }}
  .h-inner {{ max-width: 680px; margin: 0 auto; }}
  header h1 {{ margin: 0; font-size: 21px; }}
  header p {{ margin: 6px 0 0; font-size: 13px; opacity: 0.9; }}

  .countdown-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
    margin-top: 14px;
  }}
  .cd-box {{
    background: rgba(255,255,255,0.16);
    border-radius: 14px;
    padding: 10px 12px;
  }}
  .cd-lbl {{ font-size: 11px; opacity: 0.9; }}
  .cd-num {{ font-size: 20px; font-weight: 800; margin-top: 2px; }}

  .container {{ max-width: 680px; margin: 0 auto; padding: 16px 14px; }}

  .hero-card {{
    display: block;
    text-decoration: none;
    color: #fff;
    background: linear-gradient(135deg, #2563eb, #1f4e78);
    border-radius: 18px;
    padding: 16px 18px;
    margin-bottom: 12px;
    box-shadow: 0 4px 14px rgba(31, 78, 120, 0.18);
  }}
  .hero-card.warm {{
    background: linear-gradient(135deg, #9a6b3f, #6e4725);
    box-shadow: 0 4px 14px rgba(110, 71, 37, 0.18);
  }}
  .hero-tag {{
    display: inline-block;
    font-size: 11px;
    font-weight: 700;
    background: rgba(255,255,255,0.22);
    padding: 3px 9px;
    border-radius: 999px;
    margin-bottom: 8px;
  }}
  .hero-title {{ font-size: 17px; font-weight: 800; line-height: 1.4; }}
  .hero-sub {{ font-size: 12px; opacity: 0.92; margin-top: 6px; }}

  .quick-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
    margin-bottom: 16px;
  }}
  .q-card {{
    display: block;
    text-decoration: none;
    color: var(--text);
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 14px;
    box-shadow: 0 2px 8px rgba(70,52,32,0.04);
  }}
  .q-icon {{ font-size: 22px; }}
  .q-title {{ font-size: 15px; font-weight: 800; margin-top: 6px; color: var(--primary); }}
  .q-sub {{ font-size: 12px; color: var(--muted); margin-top: 3px; }}

  .section {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 18px;
    padding: 16px;
    margin-bottom: 14px;
  }}
  .section h2 {{
    margin: 0 0 10px;
    font-size: 15px;
    color: var(--primary);
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}
  .list-item {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    text-decoration: none;
    color: var(--text);
    padding: 11px 10px;
    border-bottom: 1px solid var(--border);
    font-size: 14px;
    font-weight: 600;
    border-radius: 8px;
  }}
  .list-item:last-child {{ border-bottom: none; }}
  .list-item:hover {{ background: var(--sub); }}
  .arrow {{ color: var(--muted); flex-shrink: 0; }}
  footer {{ text-align: center; font-size: 12px; color: var(--muted); margin-top: 20px; }}
</style>
</head>
<body>
  <header>
    <div class="h-inner">
      <h1>🇯🇵 我的 JLPT N3 → N2 每日學習站</h1>
      <p>每天 08:00 自動更新｜iPhone Safari「加入主畫面」即可像 App 一樣點開學習</p>
      <div class="countdown-grid">
        <div class="cd-box">
          <div class="cd-lbl">🎯 第一關：2027/07/04 N3</div>
          <div class="cd-num" id="cdN3">計算中...</div>
        </div>
        <div class="cd-box">
          <div class="cd-lbl">🏆 最終關：2027/12/05 N2</div>
          <div class="cd-num" id="cdN2">計算中...</div>
        </div>
      </div>
    </div>
  </header>

  <div class="container">
    {latest_nhk_card}
    {latest_day_card}

    <div class="quick-grid">
      <a class="q-card" href="{url_rel('vocab/日文單字複習庫.html')}">
        <div class="q-icon">🗂️</div>
        <div class="q-title">總單字複習庫</div>
        <div class="q-sub">累計 {total_words} 詞｜閃卡・SRS・測驗</div>
      </a>
      <a class="q-card" href="{url_rel('weeks/00_N3十六週課程總導覽.html')}">
        <div class="q-icon">📘</div>
        <div class="q-title">N3 16 週文法講義</div>
        <div class="q-sub">W01～W16 每週文法重點</div>
      </a>
    </div>

    <div class="section">
      <h2><span>📰 每日 NHK 互動高光短文</span><span style="font-size:12px;color:var(--muted);">共 {len(nhk_htmls)} 篇</span></h2>
      {nhk_items_html}
    </div>

    <div class="section">
      <h2><span>📖 N3 每日 20 詞獨立複習包</span><span style="font-size:12px;color:var(--muted);">共 {len(day_htmls)} 天</span></h2>
      {day_items_html}
    </div>

    <div class="section">
      <h2><span>🗺️ 全年學習計畫與 N2 自學攻略</span><span style="font-size:12px;color:var(--muted);">共 {len(guide_links)} 份</span></h2>
      {guide_items_html}
    </div>

    <footer>最後自動同步時間：{updated_str}（台灣時間）</footer>
  </div>

<script>
  function setCountdown(elId, targetStr) {{
    const now = new Date();
    const target = new Date(targetStr + "T09:00:00+08:00");
    const days = Math.max(0, Math.ceil((target - now) / 86400000));
    document.getElementById(elId).textContent = "倒數 " + days + " 天";
  }}
  setCountdown("cdN3", "2027-07-04");
  setCountdown("cdN2", "2027-12-05");
</script>
</body>
</html>
"""
    (HUB_DIR / "index.html").write_text(index_html, encoding="utf-8")
    print(f"✅ 已重建網站首頁與同步所有學習網頁：{HUB_DIR}（NHK {len(nhk_htmls)} 篇、每日20詞 {len(day_htmls)} 包、總字庫 {total_words} 詞）")


def git_push():
    today = datetime.date.today().isoformat()
    subprocess.run(["/opt/homebrew/bin/git", "-C", str(HUB_DIR), "add", "-A"], check=True)
    status = subprocess.run(["/opt/homebrew/bin/git", "-C", str(HUB_DIR), "status", "--porcelain"], capture_output=True, text=True, check=True).stdout.strip()
    if not status:
        print("ℹ️ GitHub 內容已是最新，無需重複推送。")
        return
    subprocess.run(["/opt/homebrew/bin/git", "-C", str(HUB_DIR), "commit", "-m", f"每日自動更新 JLPT 學習內容 ({today})"], check=True)
    subprocess.run(["/opt/homebrew/bin/git", "-C", str(HUB_DIR), "push", "origin", "main"], check=True)
    print("🚀 已成功自動推送更新至 GitHub Pages！")


def main():
    sync_files()
    if "--push" in sys.argv:
        git_push()


if __name__ == "__main__":
    main()
