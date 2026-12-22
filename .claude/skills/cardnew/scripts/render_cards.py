"""카드뉴스 HTML을 카드별 1080x1080 PNG로 저장하고, 글자 잘림과 이미지 누락을 검사한다.

사용법:
    py .claude/skills/cardnew/scripts/render_cards.py <cards.html> <출력 폴더> [--count 8]

HTML 규칙:
    - 카드마다 <section class="card"> 하나, 크기는 정확히 1080x1080px
    - 잘림 검사 대상 텍스트 요소에는 클래스나 태그 제한 없음 (카드 안의 모든 요소를 검사)

결과:
    <출력 폴더>/card-01.png ... card-08.png
    <출력 폴더>/../render-report.json   (검사 결과)
    종료 코드 0 = 문제 없음, 1 = 문제 발견, 2 = 실행 오류
"""

import argparse
import json
import struct
import sys
from pathlib import Path

CARD_SIZE = 1080
MIN_PNG_BYTES = 5_000  # 이보다 작으면 빈 이미지로 의심

# 카드 안의 요소들을 검사하는 브라우저 측 코드
CHECK_JS = r"""
(card) => {
  const issues = [];
  const cardRect = card.getBoundingClientRect();
  const label = (el) => {
    const t = (el.innerText || el.alt || el.src || '').trim().replace(/\s+/g, ' ');
    return `<${el.tagName.toLowerCase()}${el.className ? ' class="' + el.className + '"' : ''}> "${t.slice(0, 40)}"`;
  };

  if (Math.round(cardRect.width) !== 1080 || Math.round(cardRect.height) !== 1080) {
    issues.push({type: 'card_size', detail: `카드 크기 ${cardRect.width}x${cardRect.height} (1080x1080이어야 함)`});
  }

  for (const el of card.querySelectorAll('*')) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;

    // 1) 내용이 박스보다 커서 잘리는 경우 (overflow hidden/clip, line-clamp, ellipsis)
    const clips = ['hidden', 'clip', 'scroll', 'auto'];
    const clipX = clips.includes(cs.overflowX);
    const clipY = clips.includes(cs.overflowY);
    if ((clipX && el.scrollWidth > el.clientWidth + 1) || (clipY && el.scrollHeight > el.clientHeight + 1)) {
      if ((el.innerText || '').trim()) {
        issues.push({type: 'text_clipped', detail: `내용이 박스를 넘쳐 잘림: ${label(el)}`});
      }
    }
    if (cs.textOverflow === 'ellipsis' && el.scrollWidth > el.clientWidth + 1) {
      issues.push({type: 'text_ellipsis', detail: `말줄임(…) 처리됨: ${label(el)}`});
    }

    // 2) 텍스트가 카드 경계를 벗어나는 경우
    for (const node of el.childNodes) {
      if (node.nodeType !== Node.TEXT_NODE || !node.textContent.trim()) continue;
      const range = document.createRange();
      range.selectNodeContents(node);
      for (const r of range.getClientRects()) {
        if (r.left < cardRect.left - 1 || r.right > cardRect.right + 1 ||
            r.top < cardRect.top - 1 || r.bottom > cardRect.bottom + 1) {
          issues.push({type: 'text_out_of_card', detail: `텍스트가 카드 밖으로 나감: ${label(el)}`});
          break;
        }
      }
    }

    // 3) 이미지 누락
    if (el.tagName === 'IMG') {
      if (!el.complete || el.naturalWidth === 0) {
        issues.push({type: 'image_missing', detail: `이미지 로드 실패: ${el.getAttribute('src')}`});
      }
    }
    const bg = cs.backgroundImage;
    if (bg && bg.startsWith('url(')) {
      el.dataset.bgCheck = bg;
    }
  }
  return issues;
}
"""

# 배경 이미지 로드 확인 (url(...)마다 Image 객체로 로드해 본다)
BG_CHECK_JS = r"""
async () => {
  const urls = new Set();
  for (const el of document.querySelectorAll('[data-bg-check]')) {
    for (const m of el.dataset.bgCheck.matchAll(/url\(["']?(.*?)["']?\)/g)) urls.add(m[1]);
  }
  const failed = [];
  await Promise.all([...urls].map(u => new Promise(res => {
    if (u.startsWith('data:')) return res();
    const img = new Image();
    img.onload = () => res();
    img.onerror = () => { failed.push(u); res(); };
    img.src = u;
  })));
  return failed;
}
"""


def png_size(path: Path):
    with path.open("rb") as f:
        head = f.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", head[16:24])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("out_dir")
    ap.add_argument("--count", type=int, default=8)
    args = ap.parse_args()

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("playwright가 설치되어 있지 않습니다: py -m pip install playwright && py -m playwright install chromium")
        return 2

    html = Path(args.html).resolve()
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    report = {"html": str(html), "out_dir": str(out_dir), "expected": args.count,
              "cards": [], "page_issues": [], "ok": False}

    failed_requests = []
    console_errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": CARD_SIZE, "height": CARD_SIZE}, device_scale_factor=1)
        page.on("requestfailed", lambda r: failed_requests.append(r.url))
        page.on("console", lambda m: m.type == "error" and console_errors.append(m.text))
        page.goto(html.as_uri(), wait_until="networkidle")
        page.evaluate("document.fonts.ready")

        cards = page.locator("section.card")
        n = cards.count()
        if n != args.count:
            report["page_issues"].append({"type": "card_count", "detail": f"카드 {n}장 발견 ({args.count}장이어야 함)"})

        for i in range(n):
            card = cards.nth(i)
            issues = card.evaluate(CHECK_JS)
            png = out_dir / f"card-{i + 1:02d}.png"
            card.screenshot(path=str(png))
            report["cards"].append({"index": i + 1, "file": str(png), "issues": issues})

        for u in page.evaluate(BG_CHECK_JS):
            report["page_issues"].append({"type": "image_missing", "detail": f"배경 이미지 로드 실패: {u}"})
        browser.close()

    for u in failed_requests:
        report["page_issues"].append({"type": "request_failed", "detail": f"리소스 로드 실패: {u}"})
    for m in console_errors:
        report["page_issues"].append({"type": "console_error", "detail": m})

    # 저장된 PNG 파일 검사
    for i in range(1, args.count + 1):
        png = out_dir / f"card-{i:02d}.png"
        entry = next((c for c in report["cards"] if c["index"] == i), None)
        if entry is None:
            entry = {"index": i, "file": str(png), "issues": []}
            report["cards"].append(entry)
        if not png.exists():
            entry["issues"].append({"type": "png_missing", "detail": "PNG 파일 없음"})
            continue
        size = png_size(png)
        if size != (CARD_SIZE, CARD_SIZE):
            entry["issues"].append({"type": "png_size", "detail": f"PNG 크기 {size} (1080x1080이어야 함)"})
        if png.stat().st_size < MIN_PNG_BYTES:
            entry["issues"].append({"type": "png_blank", "detail": f"파일이 너무 작음({png.stat().st_size} bytes) - 빈 이미지 의심"})

    report["cards"].sort(key=lambda c: c["index"])
    total = len(report["page_issues"]) + sum(len(c["issues"]) for c in report["cards"])
    report["ok"] = total == 0

    report_path = out_dir.parent / "render-report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"검사 결과: {'문제 없음' if report['ok'] else f'문제 {total}건'} -> {report_path}")
    for issue in report["page_issues"]:
        print(f"  [페이지] {issue['detail']}")
    for c in report["cards"]:
        for issue in c["issues"]:
            print(f"  [카드 {c['index']}] {issue['detail']}")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
