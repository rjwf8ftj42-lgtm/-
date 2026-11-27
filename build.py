# -*- coding: utf-8 -*-
"""生成零门槛公开体验页：单文件自包含（工具/曲线/样例图/台账/zip 全部内嵌）"""
import io, os, re, base64, html, fitz

BASE = r"D:\伴知云"
PKG  = r"D:\错题集\发布\伴知云-错题集助手-v1.2"
ZIP  = r"D:\错题集\发布\伴知云-错题集助手-v1.2.zip"
OUT_DIR = r"D:\伴知云\公开体验页"
OUT = os.path.join(OUT_DIR, "index.html")

def rd(p):
    with io.open(p, encoding="utf-8") as f:
        return f.read()

# ---------- 1. 离线裁图工具：内联 vendor，去掉 CDN 兜底，做到完全离线 ----------
tool = rd(os.path.join(BASE, "工具", "错题预处理工具.html"))
css = rd(os.path.join(BASE, "工具", "vendor", "cropper.min.css"))
js  = rd(os.path.join(BASE, "工具", "vendor", "cropper.min.js")).replace("</script", "<\\/script")

link_start = tool.index('<link rel="stylesheet" href="vendor/cropper.min.css"')
link_end = tool.index('>', tool.index('onerror=', link_start)) + 1
tool = tool[:link_start] + "<style>\n" + css + "\n</style>" + tool[link_end:]

tool = tool.replace('<script src="vendor/cropper.min.js"></script>',
                    "<script>\n" + js + "\n</script>", 1)

cdn_block = """<script>
/* 本地 vendor 取不到时（比如通过在线预览服务打开），回退到公共 CDN；两者都失败则降级为整图模式 */
if(typeof window.Cropper !== 'function'){
  document.write('<script src="https://registry.npmmirror.com/cropperjs/1.6.1/files/dist/cropper.min.js"><\\/script>');
}
</script>
"""
assert cdn_block in tool, "CDN fallback block not found"
tool = tool.replace(cdn_block, "", 1)

assert "vendor/" not in tool, "tool still has relative vendor refs"
assert "registry.npmmirror.com" not in tool, "tool still has CDN refs"
assert "function Cropper" in js or "Cropper" in js
TOOL_SRCDOC = html.escape(tool, quote=True)

# ---------- 2. 完整介绍页：页面内联（不依赖 iframe srcdoc，避免在线预览清洗后 NOT FOUND） ----------
intro = rd(os.path.join(BASE, "伴知云产品介绍.html"))

def scope_css(css, prefix="#intro-root"):
    """把介绍页 CSS 收进 #intro-root 作用域，避免污染体验页；丢弃 @page / @media print。"""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    out, i, n = [], 0, len(css)
    while i < n:
        j = css.find("{", i)
        if j < 0:
            break
        head = css[i:j].strip()
        depth, k = 1, j + 1
        while k < n and depth:
            if css[k] == "{":
                depth += 1
            elif css[k] == "}":
                depth -= 1
            k += 1
        block = css[j+1:k-1]
        low = head.lower()
        if low.startswith("@media print") or low.startswith("@page"):
            pass
        elif low.startswith("@media") or low.startswith("@supports"):
            out.append(head + "{" + scope_css(block, prefix) + "}")
        elif low.startswith("@"):
            out.append(head + "{" + block + "}")
        else:
            sels = []
            for sel in head.split(","):
                sel = sel.strip()
                if not sel:
                    continue
                if sel in (":root", "html", "body"):
                    sels.append(prefix)
                elif sel.startswith("html ") or sel.startswith("body "):
                    sels.append(prefix + " " + sel.split(" ", 1)[1])
                else:
                    sels.append(prefix + " " + sel)
            out.append(", ".join(sels) + "{" + block + "}")
        i = k
    return "\n".join(out)

intro_css = re.search(r"<style>(.*?)</style>", intro, re.S).group(1)
intro_body = re.search(r"<body[^>]*>(.*?)</body>", intro, re.S).group(1)
assert "<script" not in intro_body.lower(), "intro has script"
INTRO_CSS = "<style>\n" + scope_css(intro_css) + """
#intro-root{background:#fff;}
#intro-root .topbar{position:static;}
#intro-root .hero{min-height:auto;}
.intro-inline{background:#fff;}
</style>"""
INTRO_BODY = intro_body
curve = rd(os.path.join(BASE, "docs", "成绩波动曲线_可视化输出.html"))
CURVE_SRCDOC = html.escape(curve, quote=True)

# ---------- 3. 真实产物 PDF -> 内嵌图片 ----------
SAMPLE = os.path.join(PKG, "样例")
specs = [
    ("学情报告样例-第2批-含跨批对照.pdf", [0, 1], "第 2 批学情报告 · 第 2 页设「跨批对照」，写明读取第 1 批台账后的判断"),
    ("学情报告样例-家长版-2页.pdf", [0, 1], "家长版学情报告 · 2 页"),
    ("错题卡样例-物理-三球相遇.pdf", [0], "物理错题卡 · 含根号组件与竖式分式"),
    ("错题卡样例-几何证明-5页.pdf", [0], "几何证明错题卡 · 5 页样例的首面"),
]
figs = []
img_count = 0
for fn, pages, cap in specs:
    doc = fitz.open(os.path.join(SAMPLE, fn))
    for pi in pages:
        pix = doc[pi].get_pixmap(matrix=fitz.Matrix(1.3, 1.3))
        b64 = base64.b64encode(pix.tobytes("jpeg", jpg_quality=72)).decode("ascii")
        label = "%s · 第 %d 页" % (fn.replace(".pdf", ""), pi + 1)
        figs.append(
            '<figure class="shot"><div class="shot-img"><img loading="lazy" '
            'src="data:image/jpeg;base64,%s" alt="%s"></div><figcaption><b>%s</b><br>%s</figcaption></figure>'
            % (b64, html.escape(label, quote=True), html.escape(label, quote=True), html.escape(cap, quote=True)))
        img_count += 1
GALLERY = "\n".join(figs)

# ---------- 4. 脱敏台账全文（折叠展示） ----------
ledger = rd(os.path.join(SAMPLE, "诊断记录-样例-脱敏.md"))
LEDGER = html.escape(ledger, quote=False)

# ---------- 5. 完整体验包 base64 ----------
with open(ZIP, "rb") as f:
    ZIP_B64 = base64.b64encode(f.read()).decode("ascii")

# ---------- 6. 页面模板 ----------
TPL = u"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>伴知云 · 作品在线体验页</title>
<style>
:root{--blue-deep:#1b4b73;--blue:#2f6da3;--blue-300:#bcd7ee;--blue-50:#f2f8fd;--ink:#1f2933;--ink-2:#4a5a68;--line:#dce8f2;--bg:#fff;}
*{box-sizing:border-box}
html{scroll-behavior:auto}
body{margin:0;background:var(--bg);color:var(--ink);font-family:system-ui,-apple-system,"Segoe UI","Microsoft YaHei",sans-serif;line-height:1.75;-webkit-text-size-adjust:100%}
.wrap{max-width:1080px;margin:0 auto;padding:0 24px}
a{color:var(--blue-deep)}
.topnav{position:sticky;top:0;z-index:20;background:rgba(255,255,255,.97);border-bottom:1px solid var(--line)}
.topnav .wrap{display:flex;align-items:center;gap:8px;min-height:52px;overflow-x:auto;scrollbar-width:none;white-space:nowrap}
.topnav .wrap::-webkit-scrollbar{display:none}
.brand{font-weight:700;color:var(--blue-deep);margin-right:10px;font-size:15px;flex:none}
.topnav a{font-size:13.5px;color:var(--ink-2);text-decoration:none;padding:6px 10px;border-radius:6px;flex:none}
.topnav a:hover{background:var(--blue-50);color:var(--blue-deep)}
.hero{position:relative;overflow:hidden;background:linear-gradient(180deg,var(--blue-50),#fff);border-bottom:1px solid var(--line);padding:64px 0 56px}
.hero::before{content:"";position:absolute;width:340px;height:340px;right:-150px;bottom:-190px;border-radius:50%;background:var(--blue-300);opacity:.25}
.hero .wrap{position:relative;z-index:1}
.eyebrow{font-size:13px;letter-spacing:.14em;color:var(--blue);margin:0 0 16px;font-weight:600}
.hero h1{font-size:clamp(28px,4.6vw,44px);line-height:1.35;margin:0 0 18px;color:var(--blue-deep);font-weight:700;letter-spacing:.01em}
.hero-sub{font-size:16px;color:var(--ink-2);max-width:760px;margin:0 0 26px}
.hero-actions{display:flex;gap:12px;flex-wrap:wrap}
.btn{display:inline-block;padding:11px 20px;border-radius:8px;font-size:14.5px;font-weight:600;text-decoration:none;border:1px solid var(--blue);cursor:pointer;background:var(--bg);color:var(--blue-deep)}
.btn-primary{background:var(--blue-deep);border-color:var(--blue-deep);color:#fff}
.btn:hover{filter:brightness(1.06)}
section{padding:52px 0;border-bottom:1px solid var(--line);scroll-margin-top:60px}
.sec-tag{font-size:12.5px;letter-spacing:.12em;color:var(--blue);font-weight:700;margin:0 0 10px}
h2{font-size:clamp(21px,2.6vw,27px);color:var(--blue-deep);margin:0 0 18px;line-height:1.4}
h3{font-size:16.5px;margin:26px 0 8px;color:var(--blue-deep)}
p{margin:0 0 14px;max-width:900px}
.lead{font-size:16px;color:var(--ink-2)}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin:22px 0}
.card{background:var(--blue-50);border:1px solid var(--line);border-radius:10px;padding:18px 20px}
.card b{display:block;color:var(--blue-deep);margin-bottom:6px;font-size:15px}
.card p{margin:0;font-size:14px;color:var(--ink-2)}
.kv{width:100%;border-collapse:collapse;margin:16px 0;font-size:14.5px}
.kv th,.kv td{border:1px solid var(--line);padding:10px 12px;text-align:left;vertical-align:top}
.kv th{background:var(--blue-50);color:var(--blue-deep);font-weight:600;width:26%}
.note{background:#fbfdff;border-left:3px solid var(--blue-300);padding:14px 18px;color:var(--ink-2);font-size:14px;margin:18px 0}
.cmp-scroll{overflow-x:auto;border:1px solid var(--line);border-radius:10px;margin:18px 0;background:#fff}
.cmp{width:100%;min-width:620px;border-collapse:collapse;font-size:14px}
.cmp th,.cmp td{border-bottom:1px solid var(--line);padding:11px 13px;text-align:left;vertical-align:top;line-height:1.7}
.cmp thead th{background:var(--blue-50);color:var(--blue-deep);font-weight:700;font-size:13.5px;white-space:nowrap}
.cmp td:last-child{color:var(--blue-deep);font-weight:600;background:#f8fcff}
.cmp tr:last-child th,.cmp tr:last-child td{border-bottom:none}
.frame-box{border:1px solid var(--line);border-radius:10px;overflow:hidden;margin:18px 0;background:#fff}
.frame-bar{display:flex;justify-content:space-between;align-items:center;gap:10px;padding:10px 14px;background:var(--blue-50);border-bottom:1px solid var(--line);font-size:13px;color:var(--ink-2)}
.frame-bar b{color:var(--blue-deep);font-size:13.5px}
iframe{display:block;width:100%;border:0;height:720px;background:#fff}
.iframe-tall{height:900px}
.shots{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;margin:20px 0}
.shot{margin:0;border:1px solid var(--line);border-radius:10px;overflow:hidden;background:#fff}
.shot-img{background:#eef4fa;padding:10px;max-height:420px;overflow:auto;text-align:center}
.shot img{max-width:100%;height:auto;box-shadow:0 2px 10px rgba(27,75,115,.12)}
.shot figcaption{padding:12px 14px;font-size:13px;color:var(--ink-2);line-height:1.6}
.shot figcaption b{color:var(--blue-deep);font-size:13.5px}
details{border:1px solid var(--line);border-radius:10px;padding:12px 16px;margin:16px 0;background:var(--blue-50)}
summary{cursor:pointer;font-weight:600;color:var(--blue-deep);font-size:14.5px}
pre{white-space:pre-wrap;word-break:break-word;font-size:12.5px;line-height:1.65;color:var(--ink-2);max-height:420px;overflow:auto;background:#fff;padding:14px;border-radius:6px;border:1px solid var(--line);margin:12px 0 0}
ol,ul{padding-left:22px;max-width:900px}
li{margin-bottom:8px}
code{background:var(--blue-50);padding:2px 6px;border-radius:4px;font-size:13px;color:var(--blue-deep)}
.steps{counter-reset:s;list-style:none;padding:0;margin:18px 0}
.steps li{position:relative;padding-left:44px;margin-bottom:16px}
.steps li::before{counter-increment:s;content:counter(s);position:absolute;left:0;top:1px;width:28px;height:28px;border-radius:50%;background:var(--blue-deep);color:#fff;font-size:13px;font-weight:700;display:flex;align-items:center;justify-content:center}
.foot{padding:34px 0 46px;color:var(--ink-2);font-size:13.5px;background:var(--blue-50)}
.foot .wrap{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}
.no-print{}
@media (max-width:760px){
  .wrap{padding:0 16px}
  .hero{padding:44px 0 40px}
  .grid,.shots{grid-template-columns:1fr}
  iframe{height:620px}
  .iframe-tall{height:760px}
  .kv th{width:34%}
  .shot-img{max-height:320px}
}
@media print{
  .topnav,.hero-actions,.frame-box,.no-print,.btn{display:none!important}
  .hero{padding:20px 0;background:#fff!important}
  section{padding:20px 0;page-break-inside:avoid}
  body{font-size:11pt}
  .shots{grid-template-columns:repeat(2,1fr)}
  .shot-img{max-height:none;overflow:visible}
  pre{max-height:none}
  .cmp-scroll{overflow:visible}
  .cmp{min-width:0;font-size:10pt}
}
@page{size:A4;margin:14mm}
__INTRO_CSS__
</style>
</head>
<body>

<nav class="topnav"><div class="wrap">
  <span class="brand">伴知云</span>
  <a href="#about">这是什么</a>
  <a href="#try">在线试用</a>
  <a href="#outputs">真实产物</a>
  <a href="#curve">成绩曲线</a>
  <a href="#diff">差异化对照</a>
  <a href="#package">完整体验包</a>
  <a href="#bounds">边界与说明</a>
</div></nav>

<header class="hero"><div class="wrap">
  <p class="eyebrow">AI 青年行 · 公益教育参赛作品 · 在线体验入口</p>
  <h1>让教育抵达每一个课桌</h1>
  <p class="hero-sub">伴知云是一套<strong>人机协同助手</strong>：老师把一批错题交进去，按固定指令逐段完成归集、诊断、讲评提纲与家长沟通文案，结果按人写入学情档案，下一次诊断先读档案再比对。零部署、A4 可打印、离线可用、图片不出本机。</p>
  <div class="hero-actions">
    <a class="btn btn-primary" href="#try">直接在线试用裁图工具</a>
    <a class="btn" href="#outputs">看真实产物</a>
    <a class="btn" href="#package">下载完整体验包</a>
  </div>
</div></header>

<section id="about"><div class="wrap">
  <p class="sec-tag">01 / 这是什么</p>
  <h2>一条由老师按指令推进的错题处理链路</h2>
  <p class="lead">它不是一组需要逐项配置的功能，也不是替老师做教学判断的系统。规则写在随包提供的文件中，每个新会话现读，不依赖模型的长期记忆。</p>
  <div class="grid">
    <div class="card"><b>六条固定指令</b><p>整理这道题，归入错题集／三口径学情诊断／生成讲评提纲／生成本批次档案摘要。指令自带口径时直接出报告，不追问。</p></div>
    <div class="card"><b>按人落盘的学情档案</b><p>每次诊断后把错因分布、薄弱知识点与下批检验点写回 <code>&lt;学生名&gt;/诊断记录.md</code>；新会话先读档案，即可做跨批次对照。</p></div>
    <div class="card"><b>山区 / 城市使用边界</b><p>山区学生手机接触少，工具主要由老师使用，减轻针对性备课与整批复盘的压力；城市学校中学生具备自主使用条件。</p></div>
    <div class="card"><b>低边际成本</b><p>零部署、离线单文件工具、A4 可打印、纯文本兜底、图片不出本机。现阶段无收费，按公益免费的方向设计。</p></div>
  </div>
  <div class="note"><b>关于错因标签：</b>按「这类题最常见的陷阱」标注，属题目与知识点口径，不是学生真实认知归因；报告内均注明。按批次累积的档案用于对照题目与知识点层面的重复出现处，不用于判定教学成效。</div>
</div></section>

<section id="try"><div class="wrap">
  <p class="sec-tag">02 / 在线试用 · 无需安装</p>
  <h2>错题预处理工具</h2>
  <p>下方为离线裁图工具，打开即可使用：拖拽或粘贴题目照片，转正、调亮、按题裁切，导出 PNG 交给 Agent。图片只在本机浏览器内处理，不上传、不联网。</p>
  <div class="frame-box no-print">
    <div class="frame-bar"><b>工具 · 离线运行</b><span>拖拽 / Ctrl+V 粘贴 / 裁剪 / 导出 PNG</span></div>
    <iframe title="伴知云错题预处理工具" srcdoc="__TOOL_SRCDOC__"></iframe>
  </div>
  <p class="note">工具在浏览器内本地运行；若在手机上使用，可在框内上下滚动。</p>
</div></section>

<section id="outputs"><div class="wrap">
  <p class="sec-tag">03 / 真实产物</p>
  <h2>实际运行输出的 PDF 与个人学情档案</h2>
  <p class="lead">以下为真实运行生成的文件。第 2 批报告与两批台账来自同一次运行，可相互印证「先读档案、再做对照、诊断后写回」的机制。</p>
  <div class="shots">__GALLERY__</div>
  <details open>
    <summary>个人学情档案（脱敏样例）· 含第 1、2 两批与跨批备注</summary>
    <pre>__LEDGER__</pre>
  </details>
  <div class="note">脱敏范围：学生标识、来源文件标识与校内试卷名称已泛化；错因分布、知识点、排除项、判定结论与跨批备注均按原记录保留。台账第 2 批已写明：两批知识块不重叠，按口径不标记历史持续薄弱点；可比批次仅 1 批，尚不足以判断趋势。</div>
</div></section>

<section id="curve"><div class="wrap">
  <p class="sec-tag">04 / 成绩波动曲线</p>
  <h2>批次成绩的可视化输出</h2>
  <p>输入 5 次成绩即可输出单页 A4 折线图，含平均线、统计条与一句解读，重点看回落后能否拉回。下方为<strong>四组实际成绩</strong>（A–D，各 5 次，满分 150）的可视化输出，来自一处课后辅导场景中的连续测验；参与学生来自不同学校，以辅导机构为原点记录，故不写校名与考试名。四组首末均呈小幅上行，项目方的观察是错题按批次归集成错题集后便于集中复盘；但样本与试验周期有限，曲线只描述分数变化，不把变化归因于工具，也不构成效果结论。</p>
  <div class="frame-box no-print">
    <div class="frame-bar"><b>成绩波动曲线 · 实际成绩可视化</b><span>单页 A4 / 含平均线 / 可打印</span></div>
    <iframe class="iframe-tall" title="成绩波动曲线 · 实际成绩可视化" srcdoc="__CURVE_SRCDOC__"></iframe>
  </div>
</div></section>

<section id="diff"><div class="wrap">
  <p class="sec-tag">05 / 与常见工具的差异</p>
  <h2>不做校级全能平台，只接手批改之后的那一段</h2>
  <p class="lead">下面按公开可见的通用产品形态归纳，未对具体产品逐款测评；不点名企业，也不评价价格或功能多少，只说明设计取向的差别。</p>
  <div class="cmp-scroll">
    <table class="cmp">
      <thead><tr><th>常见形态</th><th>主要处理单位</th><th>伴知云的差别</th></tr></thead>
      <tbody>
        <tr><td>校级智慧学情平台</td><td>班级／校级数据，需校级部署</td><td>零部署，一位老师用一份规则文件即可开始</td></tr>
        <tr><td>面向学生的刷题／搜题应用</td><td>单题，依赖学生手机</td><td>老师端使用，不依赖学生手机，产出 A4 可打印材料</td></tr>
        <tr><td>学习硬件</td><td>单题，需购置设备</td><td>无需购置设备，离线单文件工具即可处理题目照片</td></tr>
        <tr><td>按题订正的通用工具</td><td>单题、一次性输出</td><td>按批次归档，按人落盘学情档案，连带讲评提纲与家长版报告</td></tr>
      </tbody>
    </table>
  </div>
  <div class="note"><b>差异落点：</b>老师端、零部署、不依赖学生手机、按批次处理、A4 可打印；再往下是「错题集 → 学情档案 → 讲评提纲 → 家长版报告」这条连续链路。伴知云不替老师作教学判断，只把归档、整批复盘与反馈环节接过来。</div>
</div></section>

<section id="package"><div class="wrap">
  <p class="sec-tag">06 / 完整体验包</p>
  <h2>Agent 本体在 WorkBuddy 中运行</h2>
  <p>页面上方展示的是工具与产物。完整的<strong>人机协同助手</strong>（六条指令、三类报告、讲评提纲、学情档案）需要在 WorkBuddy 桌面版里跑。下方按钮可直接下载完整体验包，包内含规则文档、四份 HTML 母版、公式排版组件、离线工具、脱敏台账与样例 PDF。</p>
  <p><button class="btn btn-primary no-print" id="dlBtn" type="button">下载完整体验包（zip，4.56 MB）</button></p>
  <h3>三步开始</h3>
  <ol class="steps">
    <li>把压缩包解压到 <code>D:\\伴知云-体验包\\</code>。</li>
    <li>打开 WorkBuddy 桌面版，新建任务，把工作目录指向解压出来的文件夹；用 <code>/folder</code> 可查当前目录。</li>
    <li>把启动语原样发给它：<br><code>读 规则\\_agent-系统提示词.md 和 规则\\_诊断口径.md，按里面的规则工作。若已指定学生，先读 &lt;学生名&gt;/诊断记录.md，再开始诊断；诊断结束后把本批结果写回该文件。</code><br>随后即可发题目图片或下指令。</li>
  </ol>
  <table class="kv">
    <tr><th>需要准备</th><td>WorkBuddy 桌面版（Windows）、Chrome 或 Edge。出 PDF 用浏览器打印内核，无需额外安装。</td></tr>
    <tr><th>六条固定指令</th><td><code>整理这道题，归入错题集</code>；<code>对这份错题集做学情诊断，输出【机构给家长】／【老师给学生】／【学生自测】口径</code>；<code>生成讲评提纲</code>；<code>生成本批次档案摘要</code>。可选：<code>出成绩曲线</code>。</td></tr>
    <tr><th>对外口径名称</th><td>家长版报告／讲评版报告／学生版报告。<code>【…】</code> 为 Agent 固定触发词，须原样使用。</td></tr>
    <tr><th>换一台电脑</th><td>规则与个人学情档案都写在文件里，每次新会话重新读取，不依赖本机记忆；把整个目录复制过去即可继续。</td></tr>
  </table>
  <div class="note">第 3 批及之后的记录须由使用者以真实错题运行后产生；成绩曲线页的四组实际成绩不构成效果结论。</div>
</div></section>

<section id="bounds"><div class="wrap">
  <p class="sec-tag">07 / 边界与说明</p>
  <h2>能力边界与使用说明</h2>
  <table class="kv">
    <tr><th>错因口径</th><td>错因标签按「该类题最常见的陷阱」标注，不是学生真实错因；报告内已注明，不作教学评价。</td></tr>
    <tr><th>会话与档案</th><td>切换会话丢失的是会话上下文，落盘档案一直在，但不会自动进入新会话，须由启动语指过去读。不宣称自动长期记忆。</td></tr>
    <tr><th>人工核验</th><td>独立求解与卷面批改明显冲突时先提问、不出报告；题目条件存疑时先质疑，不硬写证明。人在回路不可省。</td></tr>
    <tr><th>现有验证范围</th><td>一处课后辅导场景的小型推广试验：参与学生来自不同学校，以辅导机构为原点记录，不按就读学校划分；约 4 个月、约 20 位老师、百余名学生。山区县域场景暂不列出对应的试用数据。样本量与试验周期有限，成绩变化同时受教学进度、试卷难度等多重因素影响，不将分数变化归因于工具本身。</td></tr>
    <tr><th>过程指标口径</th><td>附记中的耗时均为参与教师自述估计，非秒表实测；未设前后对照测量，故不计算节省量与提效比例。手工环节由固定指令承接，人工核验保留。家长主动表达的认可为单条沟通记录，由项目方提供、未经第三方核验，仅作使用反馈留存，不作满意度、经营成效或产品效果结论；相关费用流向与家长后续选择见下方「费用」行。</td></tr>
    <tr><th>费用</th><td>伴知云作为工具免费提供，试验未向机构、老师或家长收取任何费用，现阶段亦无收费；机构自身的课后辅导业务属其经营范畴，家长所付费用流向机构，与工具收费无关，伴知云未参与收费、未取得收入。伴知云按公益免费提供给教育资源贫瘠地区的方向设计。</td></tr>
  </table>
  <details class="no-print">
    <summary>展开完整项目介绍（山区困境、事实卡、小型推广试验、品类对照与能力说明）</summary>
    <div class="frame-box" style="margin-top:14px">
      <div class="frame-bar"><b>伴知云 · 让教育抵达每一个课桌</b><span>完整项目介绍 · 无需联网</span></div>
      <div id="intro-root" class="intro-inline">__INTRO_BODY__</div>
    </div>
  </details>
  <p class="note">完整项目介绍已收在上方展开区块，整页无需联网即可查看。</p>
</div></section>

<footer class="foot"><div class="wrap">
  <span>伴知云 · 轻量化学情跟踪智能体 · 人机协同助手</span>
  <span>让教育抵达每一个课桌</span>
</div></footer>

<script type="text/plain" id="zipData">__ZIP_B64__</script>
<script>
document.getElementById('dlBtn').addEventListener('click', function(){
  var b64 = document.getElementById('zipData').textContent.trim();
  var bin = atob(b64), arr = new Uint8Array(bin.length);
  for (var i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
  var url = URL.createObjectURL(new Blob([arr], {type:'application/zip'}));
  var a = document.createElement('a');
  a.href = url; a.download = '伴知云-错题集助手-v1.2.zip';
  document.body.appendChild(a); a.click(); document.body.removeChild(a);
  setTimeout(function(){ URL.revokeObjectURL(url); }, 30000);
});
</script>
</body>
</html>
"""

page = TPL
for key, val in [("__TOOL_SRCDOC__", TOOL_SRCDOC), ("__CURVE_SRCDOC__", CURVE_SRCDOC),
                 ("__INTRO_CSS__", INTRO_CSS), ("__INTRO_BODY__", INTRO_BODY),
                 ("__GALLERY__", GALLERY), ("__LEDGER__", LEDGER), ("__ZIP_B64__", ZIP_B64)]:
    assert page.count(key) == 1, "placeholder missing/duplicate: " + key
    page = page.replace(key, val, 1)

if not os.path.isdir(OUT_DIR):
    os.makedirs(OUT_DIR)
with io.open(OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write(page)

print("BUILT %s  %.2f MB" % (OUT, os.path.getsize(OUT) / 1048576.0))
print("tool srcdoc chars=%d | curve=%d | images=%d | zip b64=%d" %
      (len(TOOL_SRCDOC), len(CURVE_SRCDOC), img_count, len(ZIP_B64)))
