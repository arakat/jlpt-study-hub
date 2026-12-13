#!/usr/bin/env python3
"""為 jlpt-study-hub/weeks/ 下全部 16 週文法講義例句合成高音質元氣女聲（ja-JP-NanamiNeural +6Hz）外部 .m4a，
徹底取代瀏覽器機器聲 speechSynthesis，確保 iPhone 主畫面 App 100% 順暢發音！
"""

import hashlib
import html as html_lib
import importlib.util
import re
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

# 16 週文法講義：所有日文句型與例句的精準漢字假名對照表（[漢字|平假名]，預設轉為片假名並支援一鍵切換平假名／隱藏）
PAT_RUBY = {
    "～間に": "～[間|あいだ]に",
    "～最中に（さいちゅうに）": "～[最中|さいちゅう]に",
    "～て以来（いらい）": "～て[以来|いらい]",
    "～かと思うと／～かと思ったら": "～かと[思|おも]うと／～かと[思|おも]ったら",
    "～に対して": "～に[対|たい]して",
    "～一方で": "～[一方|いっぽう]で",
    "～反面（はんめん）": "～[反面|はんめん]",
    "～に関して（かんして）": "～に[関|かん]して",
    "～を通じて／～を通して": "～を[通|つう]じて／～を[通|とお]して",
    "～に限らず（にかぎらず）": "～に[限|かぎ]らず",
    "～に沿って（にそって）": "～に[沿|そ]って",
    "～に従って（にしたがって）": "～に[従|したが]って",
    "～に違いない（にちがいない）": "～に[違|ちが]いない",
    "混淆組①：うちに vs 間に": "混淆組①：うちに vs [間|あいだ]に",
    "～と言われている": "～と[言|い]われている",
}

JP_RUBY = {
    "忘れないうちに、メモしておきます。": "[忘|わす]れないうちに、メモしておきます。",
    "留守の間に、荷物が届いていた。": "[留守|るす]の[間|あいだ]に、[荷物|にもつ]が[届|とど]いていた。",
    "会議の最中に、携帯が鳴ってしまった。": "[会議|かいぎ]の[最中|さいちゅう]に、[携帯|けいたい]が[鳴|な]ってしまった。",
    "日本に来たばかりで、まだ道が分からない。": "[日本|にほん]に[来|き]たばかりで、まだ[道|みち]が[分|わ]からない。",
    "先生に聞いたところ、試験は来月だそうです。": "[先生|せんせい]に[聞|き]いたところ、[試験|しけん]は[来月|らいげつ]だそうです。",
    "大学を卒業して以来、彼とは会っていない。": "[大学|だいがく]を[卒業|そつぎょう]して[以来|いらい]、[彼|かれ]とは[会|あ]っていない。",
    "この写真をみるたびに、旅行を思い出す。": "この[写真|しゃしん]をみるたびに、[旅行|りょこう]を[思|おも]い[出|だ]す。",
    "銀行へ行くついでに、郵便を出してきた。": "[銀行|ぎんこう]へ[行|い]くついでに、[郵便|ゆうびん]を[出|だ]してきた。",
    "晴れたかと思うと、急に雨が降り出した。": "[晴|は]れたかと[思|おも]うと、[急|きゅう]に[雨|あめ]が[降|ふ]り[出|だ]した。",
    "よく考えてからでないと、返事できない。": "よく[考|かんが]えてからでないと、[返事|へんじ]できない。",
    "皆さんのおかげで、無事に終わりました。": "[皆|みな]さんのおかげで、[無事|ぶじ]に[終|お]わりました。",
    "寝不足のせいで、授業に集中できない。": "[寝不足|ねぶそく]のせいで、[授業|じゅぎょう]に[集中|しゅうちゅう]できない。",
    "台風のため、本日の試合は中止になった。": "[台風|たいふう]のため、[本日|ほんじつ]の[試合|しあい]は[中止|ちゅうし]になった。",
    "人によって考え方がまったく違う。": "[人|ひと]によって[考|かんが]え[方|かた]がまったく[違|ちが]う。",
    "富士山が見えることから、この町は人気がある。": "[富士山|ふじさん]が[見|み]えることから、この[町|まち]は[人気|にんき]がある。",
    "緊張のあまり、名前を言い間違えてしまった。": "[緊張|きんちょう]のあまり、[名前|なまえ]を[言|い]い[間違|まちが]えてしまった。",
    "その話を聞いて、笑わずにはいられなかった。": "その[話|はなし]を[聞|き]いて、[笑|わら]わずにはいられなかった。",
    "高いからといって、必ずおいしいわけではない。": "[高|たか]いからといって、[必|かなら]ずおいしいわけではない。",
    "自分も知らないくせに、偉そうに言う。": "[自分|じぶん]も[知|し]らないくせに、[偉|えら]そうに[言|い]う。",
    "買ってはみたものの、一度も使っていない。": "[買|か]ってはみたものの、[一度|いちど]も[使|つか]っていない。",
    "この店は値段が安いわりに、量が多い。": "この[店|みせ]は[値段|ねだん]が[安|やす]いわりに、[量|りょう]が[多|おお]い。",
    "兄は静かなのに対して、弟はとても明るい。": "[兄|あに]は[静|しず]かなのに[対|たい]して、[弟|おとうと]はとても[明|あか]るい。",
    "仕事は忙しい一方で、やりがいも大きい。": "[仕事|しごと]は[忙|いそが]しい[一方|いっぽう]で、やりがいも[大|おお]きい。",
    "スマホは便利な反面、目が疲れやすい。": "スマホは[便利|べんり]な[反面|はんめん]、[目|め]が[疲|つか]れやすい。",
    "大雨にもかかわらず、大勢の人が集まった。": "[大雨|おおあめ]にもかかわらず、[大勢|おおぜい]の[人|ひと]が[集|あつ]まった。",
    "私にとって、家族の健康が一番大切だ。": "[私|わたし]にとって、[家族|かぞく]の[健康|けんこう]が[一番|いちばん][大切|たいせつ]だ。",
    "この件に関しては、後ほどメールでご連絡します。": "この[件|けん]に[関|かん]しては、[後|のち]ほどメールでご[連絡|れんらく]します。",
    "留学生として、2年間東京に住んでいた。": "[留学生|りゅうがくせい]として、2[年間|ねんかん][東京|とうきょう]に[住|す]んでいた。",
    "国際会議は来月、大阪において開かれる。": "[国際会議|こくさいかいぎ]は[来月|らいげつ]、[大阪|おおさか]において[開|ひら]かれる。",
    "ニュースを通じて、世界の動きを知ることができる。": "ニュースを[通|つう]じて、[世界|せかい]の[動|うご]きを[知|し]ることができる。",
    "社長をはじめ、社員全員がイベントに参加した。": "[社長|しゃちょう]をはじめ、[社員全員|しゃいんぜんいん]がイベントに[参加|さんか]した。",
    "このアニメは子供に限らず、大人にも人気がある。": "このアニメは[子供|こども]に[限|かぎ]らず、[大人|おとな]にも[人気|にんき]がある。",
    "この映画は実話をもとに作られた。": "この[映画|えいが]は[実話|じつわ]をもとに[作|つく]られた。",
    "マニュアルに沿って作業を進めてください。": "マニュアルに[沿|そ]って[作業|さぎょう]を[進|すす]めてください。",
    "年をとるに従って、体力が少しずつ落ちてきた。": "[年|とし]をとるに[従|したが]って、[体力|たいりょく]が[少|すこ]しずつ[落|お]ちてきた。",
    "秋が深まるにつれて、朝晩が冷え込んできた。": "[秋|あき]が[深|ふか]まるにつれて、[朝晩|あさばん]が[冷|ひ]え[込|こ]んできた。",
    "もうすぐ結果が届くはずだ。": "もうすぐ[結果|けっか]が[届|とど]くはずだ。",
    "こんなに並んでいるから、おいしい店に違いない。": "こんなに[並|なら]んでいるから、おいしい[店|みせ]に[違|ちが]いない。",
    "温かいうちに召し上がってください。": "[温|あたた]かいうちに[召|め]し[上|あ]がってください。",
    "新聞が読めるように毎日勉強している。": "[新聞|しんぶん]が[読|よ]めるように[毎日|まいにち][勉強|べんきょう]している。",
    "来月から大阪で働くことになった。": "[来月|らいげつ]から[大阪|おおさか]で[働|はたら]くことになった。",
    "雨が降りそうだ（快下了）／雨が降るそうだ（聽說會下）。": "[雨|あめ]が[降|ふ]りそうだ（快下了）／[雨|あめ]が[降|ふ]るそうだ（聽說會下）。",
    "天気予報によると、明日は雪になるらしい。": "[天気予報|てんきよほう]によると、[明日|あした]は[雪|ゆき]になるらしい。",
    "外はだいぶ冷え込んでいるようだ。": "[外|そと]はだいぶ[冷|ひ]え[込|こ]んでいるようだ。",
    "来週の会議はオンラインで行うということだ。": "[来週|らいしゅう]の[会議|かいぎ]はオンラインで[行|おこな]うということだ。",
    "適度な運動は健康にいいと言われている。": "[適度|てきど]な[運動|うんどう]は[健康|けんこう]にいいと[言|い]われている。",
    "決めたルールはきちんと守るべきだ。": "[決|き]めたルールはきちんと[守|まも]るべきだ。",
    "そんなに気にする必要はない、心配することはないよ。": "そんなに[気|き]にする[必要|ひつよう]はない、[心配|しんぱい]することはないよ。",
    "終電を逃したから、タクシーで帰るしかない。": "[終電|しゅうでん]を[逃|のが]したから、タクシーで[帰|かえ]るしかない。",
    "合格発表の結果が気になってたまらない。": "[合格発表|ごうかくはっぴょう]の[結果|けっか]が[気|き]になってたまらない。",
    "一人暮らしを始めて、最初は寂しくてしかたなかった。": "[一人|ひとり][暮|ぐ]らしを[始|はじ]めて、[最初|さいしょ]は[寂|さび]しくてしかたなかった。",
    "彼女は英語ばかりでなく、日本語も流暢だ。": "[彼女|かのじょ]は[英語|えいご]ばかりでなく、[日本語|にほんご]も[流暢|りゅうちょう]だ。",
    "電気をつけっぱなしで寝てしまった。": "[電気|でんき]をつけっぱなしで[寝|ね]てしまった。",
    "忙しくて、めったに映画館へ行けない。": "[忙|いそが]しくて、めったに[映画館|えいがかん]へ[行|い]けない。",
    "テストは思ったほど、それほど難しくなかった。": "テストは[思|おも]ったほど、それほど[難|むずか]しくなかった。",
    "今日は暖かくて、まるで春みたいだ。": "[今日|きょう]は[暖|あたた]かくて、まるで[春|はる]みたいだ。",
    "おそらく彼はもう空港に着いているはずだ。": "おそらく[彼|かれ]はもう[空港|くうこう]に[着|つ]いているはずだ。",
    "部長、こちらの資料をご覧になりましたか。": "[部長|ぶちょう]、こちらの[資料|しりょう]をご[覧|らん]になりましたか。",
    "例：「いくら」一定配「ても」，「決して」一定配否定！": "例：「いくら」一定配「ても」，「[決|けっ]して」一定配否定！",
    "雨が降ってきた。そこで、試合を中止にした。": "[雨|あめ]が[降|ふ]ってきた。そこで、[試合|しあい]を[中止|ちゅうし]にした。",
    "この結果から、新しい傾向が分かった。": "この[結果|けっか]から、[新|あたら]しい[傾向|けいこう]が[分|わ]かった。",
    "だからこそ、毎日の習慣が大切なのだ。": "だからこそ、[毎日|まいにち]の[習慣|しゅうかん]が[大切|たいせつ]なのだ。",
    "確認作者真正的轉折（しかし・実は）後再下筆。": "確認作者真正的轉折（しかし・[実|じつ]は）後再下筆。",
    "例：一番言いたいことは何ですか。": "例：[一番|いちばん][言|い]いたいことは[何|なん]ですか。",
    "例：すみません、写真を一枚お願いできますか。": "例：すみません、[写真|しゃしん]を[一枚|いちまい]お[願|ねが]いできますか。",
    "例：もう宿題やっちゃった？ → うん、さっき終わったよ。": "例：もう[宿題|しゅくだい]やっちゃった？ → うん、さっき[終|お]わったよ。",
}


def hira_to_kata(s: str) -> str:
    return "".join(chr(ord(c) + 0x60) if "\u3041" <= c <= "\u3096" else c for c in s)


def render_ruby_markup(text: str) -> str:
    """將 [漢字|平假名] 轉成 <ruby>漢字<rt data-hira="平假名">片假名</rt></ruby>。"""
    parts = []
    pos = 0
    for m in re.finditer(r"\[([^|\]]+)\|([^\]]+)\]", text):
        if m.start() > pos:
            parts.append(html_lib.escape(text[pos : m.start()]))
        kanji = html_lib.escape(m.group(1))
        hira = html_lib.escape(m.group(2))
        kata = html_lib.escape(hira_to_kata(m.group(2)))
        parts.append(f'<ruby>{kanji}<rt data-hira="{hira}">{kata}</rt></ruby>')
        pos = m.end()
    if pos < len(text):
        parts.append(html_lib.escape(text[pos:]))
    return "".join(parts)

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
        pat_html = render_ruby_markup(PAT_RUBY.get(pat, pat))
        jp_html = render_ruby_markup(JP_RUBY.get(jp, jp))
        grammar_cards.append(f"""
        <div class="g-card">
          <div class="g-head">
            <span class="g-badge">{idx+1}</span>
            <span class="g-pat">{pat_html}</span>
            <button type="button" class="btn-spk" onclick="playClip('{audio_url}', this)">🔊 唸例句</button>
          </div>
          <div class="g-row"><strong>接續／要點：</strong>{html_lib.escape(conn)}</div>
          <div class="g-row"><strong>繁中語感：</strong>{html_lib.escape(meaning)}</div>
          <div class="g-ex" onclick="playClip('{audio_url}', this.previousElementSibling.previousElementSibling.previousElementSibling.querySelector('.btn-spk'))">
            <div class="jp">{jp_html}</div>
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
  .g-pat {{ font-size: 16px; font-weight: 800; color: var(--primary); flex: 1; line-height: 2.05; }}
  .btn-spk {{
    border: 1px solid #cbd5e1; background: #fff; color: var(--primary);
    border-radius: 999px; padding: 6px 12px; font-size: 13px; font-weight: 700; cursor: pointer;
  }}
  .btn-spk.active {{ background: var(--primary); color: #fff; border-color: var(--primary); }}
  .g-row {{ font-size: 13px; line-height: 1.65; margin: 3px 0; color: #334155; }}
  .g-ex {{
    margin-top: 8px; padding: 11px 13px; border-radius: 8px;
    background: #eef6ff; border-left: 3px solid var(--accent);
    cursor: pointer;
  }}
  .g-ex .jp {{ font-size: 16px; font-weight: 600; color: #0f172a; line-height: 2.25; }}
  .g-ex .zh {{ font-size: 13px; color: #475569; margin-top: 4px; }}
  ruby rt {{
    font-size: 10.5px;
    color: #2e75b6;
    font-weight: 700;
    letter-spacing: 0.02em;
  }}
  body.hide-ruby rt {{ display: none; }}
  .kana-btn {{
    border: 1px solid rgba(255,255,255,0.4);
    background: rgba(255,255,255,0.18);
    color: #fff;
    border-radius: 999px;
    padding: 5px 11px;
    font-size: 12px;
    font-weight: 700;
    cursor: pointer;
  }}
  .card-head-row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    flex-wrap: wrap;
    margin-bottom: 12px;
  }}
  .card-head-row h2 {{ margin: 0; }}
  .kana-pill {{
    border: 1px solid #cbd5e1;
    background: #eef6ff;
    color: var(--primary);
    border-radius: 999px;
    padding: 5px 12px;
    font-size: 12px;
    font-weight: 700;
    cursor: pointer;
  }}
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
    <div style="display:flex;align-items:center;gap:8px;">
      <button type="button" class="kana-btn" id="btnKanaTop" onclick="cycleKana()">ア 片假名</button>
      <a href="../../index.html">🏠 首頁</a>
    </div>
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
      <div class="card-head-row">
        <h2>📚 本週核心文法與解題重點提煉（點 🔊 真人級元氣女聲朗讀）</h2>
        <button type="button" class="kana-pill" id="btnKanaCard" onclick="cycleKana()">ア 漢字標音：片假名</button>
      </div>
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

  function toKata(s) {{
    return String(s || "").replace(/[\\u3041-\\u3096]/g, ch => String.fromCharCode(ch.charCodeAt(0) + 0x60));
  }}
  let kanaMode = localStorage.getItem("jlpt_kana_mode") || "kata";
  function applyKanaMode() {{
    document.body.classList.toggle("hide-ruby", kanaMode === "off");
    document.querySelectorAll("rt[data-hira]").forEach(rt => {{
      const h = rt.dataset.hira || "";
      rt.textContent = kanaMode === "kata" ? toKata(h) : h;
    }});
    const topBtn = document.getElementById("btnKanaTop");
    const cardBtn = document.getElementById("btnKanaCard");
    if (topBtn) {{
      topBtn.textContent = kanaMode === "kata" ? "ア 片假名" : (kanaMode === "hira" ? "あ 平假名" : "仮 隱藏假名");
    }}
    if (cardBtn) {{
      cardBtn.textContent = kanaMode === "kata" ? "ア 漢字標音：片假名" : (kanaMode === "hira" ? "あ 漢字標音：平假名" : "仮 漢字標音：隱藏");
    }}
  }}
  function cycleKana() {{
    kanaMode = kanaMode === "kata" ? "hira" : (kanaMode === "hira" ? "off" : "kata");
    localStorage.setItem("jlpt_kana_mode", kanaMode);
    applyKanaMode();
  }}
  applyKanaMode();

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
