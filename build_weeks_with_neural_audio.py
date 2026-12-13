#!/usr/bin/env python3
"""為 jlpt-study-hub/weeks/ 下全部 16 週文法講義例句合成高音質元氣女聲（ja-JP-NanamiNeural +6Hz）外部 .m4a，
徹底取代瀏覽器機器聲 speechSynthesis，確保 iPhone 主畫面 App 100% 順暢發音！
"""

import hashlib
import html as html_lib
import importlib.util
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HUB_DIR = Path("/Users/takara/work/jlpt-study-hub")
WEEKS_DIR = HUB_DIR / "weeks"
AUDIO_DIR = HUB_DIR / "audio"

UVX = "/opt/homebrew/bin/uvx"
FFMPEG = "/opt/homebrew/bin/ffmpeg"
VOICE = "ja-JP-NanamiNeural"
PITCH = "+6Hz"
RATE = "+3%"

# 載入既有 WEEKS 課程資料
spec = importlib.util.spec_from_file_location(
    "bwp",
    "/Users/takara/.gemini/antigravity-cli/brain/5673dd6a-535b-47fd-bb71-fba353631d24/scratch/build_weekly_packs.py",
)
bwp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bwp)


def synth_clip(text: str) -> str:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    key = hashlib.md5(f"{VOICE}|{PITCH}|{RATE}|{text}".encode("utf-8")).hexdigest()[:16]
    fname = f"wk_{key}.m4a"
    out = AUDIO_DIR / fname
    if out.exists() and out.stat().st_size > 500:
        return fname

    with tempfile.TemporaryDirectory() as td:
        mp3 = Path(td) / "in.mp3"
        res = subprocess.run(
            [
                UVX,
                "edge-tts",
                "--voice",
                VOICE,
                f"--pitch={PITCH}",
                f"--rate={RATE}",
                "--text",
                text,
                "--write-media",
                str(mp3),
            ],
            capture_output=True,
            text=True,
        )
        if res.returncode != 0 or not mp3.exists() or mp3.stat().st_size < 400:
            raise RuntimeError(f"edge-tts 合成失敗 ({text[:15]}): {res.stderr}")
        subprocess.run(
            [
                FFMPEG,
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-i",
                str(mp3),
                "-c:a",
                "aac",
                "-b:a",
                "64k",
                "-ar",
                "24000",
                "-ac",
                "1",
                "-movflags",
                "+faststart",
                str(out),
            ],
            check=True,
        )
    return fname


def render_week_html_with_audio(w: dict, audio_lookup: dict) -> str:
    title_esc = html_lib.escape(w["title"])
    videos_li = "".join(
        f'<li><label><input type="checkbox" /> <span>{html_lib.escape(v)}</span></label></li>'
        for v in w["videos"]
    )

    grammar_cards = []
    for idx, (pat, conn, meaning, jp, zh) in enumerate(w["grammar"]):
        fname = audio_lookup[jp]
        audio_url = f"../../audio/{fname}"
        grammar_cards.append(f"""
        <div class="g-card">
          <div class="g-head">
            <span class="g-badge">{idx+1}</span>
            <span class="g-pat">{html_lib.escape(pat)}</span>
            <button type="button" class="btn-spk" onclick="playClip('{audio_url}', this)">🔊 唸例句</button>
          </div>
          <div class="g-row"><strong>接續／要點：</strong>{html_lib.escape(conn)}</div>
          <div class="g-row"><strong>繁中語感：</strong>{html_lib.escape(meaning)}</div>
          <div class="g-ex" onclick="playClip('{audio_url}', this.previousElementSibling.previousElementSibling.previousElementSibling.querySelector('.btn-spk'))">
            <div class="jp">{html_lib.escape(jp)}</div>
            <div class="zh">{html_lib.escape(zh)}</div>
          </div>
        </div>""")

    tips_li = "".join(f"<li>{html_lib.escape(t)}</li>" for t in w["tips"])

    return f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, viewport-fit=cover" />
<title>{title_esc}</title>
<style>
  :root {{
    --primary: #1f4e78;
    --accent: #2e75b6;
    --bg: #f4f7fb;
    --card: #ffffff;
    --text: #1e293b;
    --muted: #64748b;
    --border: #e2e8f0;
  }}
  * {{ box-sizing: border-box; -webkit-tap-highlight-color: transparent; }}
  body {{
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Hiragino Sans", "PingFang TC", "Microsoft JhengHei", sans-serif;
    background: var(--bg);
    color: var(--text);
    padding-bottom: 48px;
  }}
  .top-back {{
    background: #163a5a;
    padding: 8px 14px;
    padding-top: max(8px, env(safe-area-inset-top));
    display: flex;
    align-items: center;
    justify-content: space-between;
  }}
  .top-back a {{
    color: #fff;
    text-decoration: none;
    font-size: 13px;
    font-weight: 700;
    background: rgba(255,255,255,0.18);
    padding: 5px 12px;
    border-radius: 999px;
  }}
  header {{
    background: linear-gradient(135deg, var(--primary), var(--accent));
    color: #fff;
    padding: 18px 16px;
  }}
  header .meta {{ font-size: 12px; opacity: 0.9; margin-bottom: 4px; }}
  header h1 {{ margin: 0; font-size: 19px; line-height: 1.4; }}
  .container {{ max-width: 820px; margin: 0 auto; padding: 16px 14px; }}
  .card {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 16px 18px;
    margin-bottom: 14px;
    box-shadow: 0 1px 4px rgba(15,23,42,0.05);
  }}
  .card h2 {{
    margin: 0 0 12px;
    font-size: 16px;
    color: var(--primary);
    border-left: 4px solid var(--accent);
    padding-left: 10px;
  }}
  .checklist {{ list-style: none; padding: 0; margin: 0; }}
  .checklist li {{ padding: 8px 0; border-bottom: 1px dashed var(--border); font-size: 14px; }}
  .checklist li:last-child {{ border-bottom: none; }}
  .checklist input {{ transform: scale(1.2); margin-right: 8px; accent-color: var(--primary); }}
  .g-card {{
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 14px;
    margin-bottom: 12px;
    background: #fcfdff;
  }}
  .g-card:last-child {{ margin-bottom: 0; }}
  .g-head {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-bottom: 8px; }}
  .g-badge {{
    display: inline-flex; align-items: center; justify-content: center;
    width: 24px; height: 24px; border-radius: 999px;
    background: var(--primary); color: #fff; font-size: 12px; font-weight: 700;
  }}
  .g-pat {{ font-size: 16px; font-weight: 800; color: var(--primary); flex: 1; }}
  .btn-spk {{
    border: 1px solid #cbd5e1; background: #fff; color: var(--primary);
    border-radius: 999px; padding: 6px 12px; font-size: 13px; font-weight: 700; cursor: pointer;
  }}
  .btn-spk.active {{ background: var(--primary); color: #fff; border-color: var(--primary); }}
  .g-row {{ font-size: 13px; line-height: 1.65; margin: 3px 0; color: #334155; }}
  .g-ex {{
    margin-top: 8px; padding: 10px 12px; border-radius: 8px;
    background: #eef6ff; border-left: 3px solid var(--accent);
    cursor: pointer;
  }}
  .g-ex .jp {{ font-size: 15px; font-weight: 600; color: #0f172a; }}
  .g-ex .zh {{ font-size: 13px; color: #475569; margin-top: 2px; }}
  .tips {{ margin: 0; padding-left: 20px; font-size: 14px; line-height: 1.75; color: #334155; }}
  .note-box {{
    width: 100%; min-height: 90px; padding: 10px; border-radius: 10px;
    border: 1px solid #cbd5e1; font-family: inherit; font-size: 14px;
  }}
</style>
</head>
<body>
  <div id="jlpt-home-back-bar" class="top-back">
    <a href="../00_N3十六週課程總導覽.html">← 回 16 週導覽</a>
    <a href="../../index.html">🏠 首頁</a>
  </div>
  <header>
    <div class="meta">📅 {html_lib.escape(w["dates"])} ｜ JLPT N3 16 週通關計畫（{w["code"]}）</div>
    <h1>{title_esc}</h1>
  </header>

  <audio id="wkAudio" preload="none" playsinline></audio>

  <div class="container">
    <div class="card">
      <h2>🎯 本週學習任務與打卡清單</h2>
      <p style="margin:0 0 10px; font-size:14px; color:#334155;"><strong>本週目標：</strong>{html_lib.escape(w["goal"])}</p>
      <ul class="checklist">
        {videos_li}
        <li><label><input type="checkbox" /> <span>🎧 搭配聽力：{html_lib.escape(w["listening"])}</span></label></li>
        <li><label><input type="checkbox" /> <span>📰 每日 1 篇《JLPT每日NHK短文》互動高光網頁（共 5～7 篇）</span></label></li>
      </ul>
    </div>

    <div class="card">
      <h2>📚 本週核心文法與解題重點提煉（點 🔊 真人級元氣女聲朗讀）</h2>
      {"".join(grammar_cards)}
    </div>

    <div class="card">
      <h2>💡 本週學習提醒與易錯點</h2>
      <ul class="tips">{tips_li}</ul>
    </div>

    <div class="card">
      <h2>✏️ 課堂隨手筆記區（自動儲存在本機瀏覽器）</h2>
      <textarea id="noteBox" class="note-box" placeholder="看老師影片時，可以把講義補充頁數、老師特別強調的例句或生字記在這裡..."></textarea>
    </div>
  </div>

<script>
  const STORAGE_KEY = "jlpt_n3_note_{w['code']}";
  const noteEl = document.getElementById("noteBox");
  noteEl.value = localStorage.getItem(STORAGE_KEY) || "";
  noteEl.addEventListener("input", () => localStorage.setItem(STORAGE_KEY, noteEl.value));

  const wkAudio = document.getElementById("wkAudio");
  let activeBtn = null;

  function playClip(url, btn) {{
    if (activeBtn) {{
      activeBtn.classList.remove("active");
      activeBtn.textContent = "🔊 唸例句";
    }}
    activeBtn = btn;
    if (activeBtn) {{
      activeBtn.classList.add("active");
      activeBtn.textContent = "🔈 播放中";
    }}
    wkAudio.pause();
    wkAudio.src = url;
    wkAudio.load();
    wkAudio.onended = () => {{
      if (activeBtn) {{
        activeBtn.classList.remove("active");
        activeBtn.textContent = "🔊 唸例句";
      }}
    }};
    wkAudio.onerror = () => {{
      if (activeBtn) {{
        activeBtn.classList.remove("active");
        activeBtn.textContent = "🔊 重試";
      }}
    }};
    const p = wkAudio.play();
    if (p && p.catch) {{
      p.catch(() => {{
        if (activeBtn) {{
          activeBtn.classList.remove("active");
          activeBtn.textContent = "🔊 再點一次";
        }}
      }});
    }}
  }}
</script>
</body>
</html>
"""


def main():
    all_jp = []
    seen = set()
    for w in bwp.WEEKS:
        for _, _, _, jp, _ in w["grammar"]:
            if jp not in seen:
                seen.add(jp)
                all_jp.append(jp)

    print(f"準備為 16 週文法講義共 {len(all_jp)} 句例句合成真人級元氣女聲（{VOICE} {PITCH}）...", flush=True)
    audio_lookup = {}
    with ThreadPoolExecutor(max_workers=6) as pool:
        futs = {pool.submit(synth_clip, jp): jp for jp in all_jp}
        done = 0
        for fut in futs:
            jp = futs[fut]
            audio_lookup[jp] = fut.result()
            done += 1
            if done % 15 == 0 or done == len(all_jp):
                print(f"🔊 合成進度：{done}/{len(all_jp)}", flush=True)

    for w in bwp.WEEKS:
        wk_dir = WEEKS_DIR / w["folder"]
        wk_dir.mkdir(parents=True, exist_ok=True)
        out_html = wk_dir / f'{w["code"]}_重點文法講義.html'
        out_html.write_text(render_week_html_with_audio(w, audio_lookup), encoding="utf-8")

    print(f"✅ 全部 16 週文法講義（{len(all_jp)} 句真人級元氣女聲 .m4a）升級完成！")


if __name__ == "__main__":
    main()
