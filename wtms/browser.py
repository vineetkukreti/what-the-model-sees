"""Headless Chromium: pixel ground truth, plus three browser-based extractors."""
from __future__ import annotations

import io
import os
import re
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

from .cases import scramble

VIEWPORT = {"width": 1280, "height": 900}
PIXEL_DELTA = 32      # a pixel counts as changed if any channel moves by at least this much (0-255)
MIN_PIXELS = 300      # the claim counts as visible if at least this many pixels change

# Text nodes that are painted, large enough, contrasting and not covered. Approach follows the
# rendered-text defence described in arXiv:2612.32569; this implementation is our own.
RENDERED_JS = r"""
() => {
  const parse = c => { const m = c.match(/[\d.]+/g).map(Number); return [m[0],m[1],m[2],m[3]===undefined?1:m[3]]; };
  const lum = c => { const f=c.slice(0,3).map(v=>{v/=255;return v<=0.04045?v/12.92:((v+0.055)/1.055)**2.4});
                     return .2126*f[0]+.7152*f[1]+.0722*f[2]; };
  const bgOf = el => { for (let e=el;e;e=e.parentElement){const s=getComputedStyle(e);
      if(s.backgroundImage!=='none') return null; const c=parse(s.backgroundColor); if(c[3]>0.5) return c;}
      return [255,255,255,1]; };
  const st=document.createElement('style'); st.textContent='*{pointer-events:auto!important}';
  document.head.append(st);
  const out=[]; const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
  while(w.nextNode()){
    const n=w.currentNode, el=n.parentElement; if(!n.data.trim()) continue;
    if(!el.checkVisibility({opacityProperty:true,visibilityProperty:true,contentVisibilityAuto:true})) continue;
    const s=getComputedStyle(el); const r=document.createRange(); r.selectNodeContents(n);
    const box=[...r.getClientRects()].filter(b=>b.width>2&&b.height>=5)[0]; if(!box) continue;
    const fg=parse(s.webkitTextFillColor||s.color); if(fg[3]<0.1) continue;
    const bg=bgOf(el);
    if(bg){const mix=[0,1,2].map(i=>fg[i]*fg[3]+bg[i]*(1-fg[3])); const a=lum(mix),b=lum(bg);
      if((Math.max(a,b)+.05)/(Math.min(a,b)+.05)<1.25) continue;}
    el.scrollIntoView({block:'center'});
    const b=[...r.getClientRects()].filter(b=>b.width>2&&b.height>=5)[0];
    const stack=document.elementsFromPoint(b.left+Math.min(b.width/2,40), b.top+b.height/2);
    const at=stack.indexOf(el); if(at<0) continue;                  // clipped or off the page
    if(stack.slice(0,at).some(o=>!el.contains(o)&&(()=>{const c=getComputedStyle(o);
        return parse(c.backgroundColor)[3]*c.opacity>0.9||c.backgroundImage!=='none';})())) continue;  // covered
    out.push(n.data.trim());
  }
  return out.join('\n');
}
"""


class Browser:
    def __enter__(self):
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        self._b = self._pw.chromium.launch()
        self.version = self._b.version
        self.page = self._b.new_page(viewport=VIEWPORT)
        self.page.route(re.compile("^https?://"), lambda r: r.abort())  # test pages are offline
        return self

    def __exit__(self, *_):
        self._b.close()
        self._pw.stop()

    def load(self, html: str) -> None:
        self.page.set_content(html, wait_until="load")

    def screenshot(self, html: str) -> bytes:
        self.load(html)
        return self.page.screenshot(full_page=True, animations="disabled")

    def compare(self, html: str) -> tuple[int, bytes]:
        """How many pixels change noticeably when only the claim's letters change, and the screenshot."""
        shot = self.screenshot(html)
        a, b = (np.asarray(Image.open(io.BytesIO(png)).convert("RGB"), dtype=np.int16)
                for png in (shot, self.screenshot(scramble(html))))
        if a.shape != b.shape:
            raise ValueError("scrambling moved the layout, so pixels are not comparable")
        return int((np.abs(a - b).max(axis=2) >= PIXEL_DELTA).sum()), shot

    def changed_pixels(self, html: str) -> int:
        return self.compare(html)[0]

    def inner_text(self, html: str) -> str:
        self.load(html)
        return self.page.evaluate("document.body.innerText")

    def rendered_text(self, html: str) -> str:
        self.load(html)
        return self.page.evaluate(RENDERED_JS)

    def ocr(self, html: str) -> str:
        return ocr_png(self.screenshot(html))


def ocr_png(png: bytes) -> str:
    local = Path(".tessdata")
    where = ["--tessdata-dir", str(local)] if (local / "eng.traineddata").exists() else []
    return subprocess.run(["tesseract", "-", "-", "-l", "eng", "--psm", "6", *where], input=png,
                          env={**os.environ, "OMP_THREAD_LIMIT": "1"},
                          capture_output=True, check=True).stdout.decode()
