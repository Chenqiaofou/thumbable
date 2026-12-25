<h1 align="center">thumbable</h1>
<p align="center"><b>我解决了 AI 写的网页，手机上一打开就歪的问题。</b><br>整页左右晃，想点修改点成了删除，「保存」被浏览器挡住。<br><a href="README.md">English</a> · 中文</p>

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/film-zh-dark.svg"><img src="docs/film-zh-light.svg" width="880" alt="thumbable：手机上的一个应用。整页左右晃，想点修改点成了删除，主按钮被浏览器挡住。thumbable 一个个圈出来，写着差多少、是哪一行，AI 一个个修好，再量一遍：找到 3 处，修好 3 处"></picture></p>

在你的应用文件夹里运行：

```bash
npx skills add Chenqiaofou/thumbable
```

然后对你的 AI 编程工具说：

> 把手机页面修好。

它用真的浏览器，按四种手机屏幕把每一页打开，**量出**哪里不对：哪个文件、哪一行、怎么改。AI 去修，修完它再量一遍，直到一个不剩。**电脑上的样子不会被改坏**，它会一起核对。

需要 Python 3.9 以上，和 Chrome、Chromium、Edge 里的任意一个。别的都不用装。

<details><summary>别的装法</summary>

**Claude Code 插件**

```
/plugin marketplace add Chenqiaofou/thumbable
/plugin install thumbable@thumbable
```

**没有 Node，或者你的 AI 工具不认技能？** 换成说这句：

> 下载 https://github.com/Chenqiaofou/thumbable ，把里面的 `skills/thumbable` 文件夹复制到这里的 `.agents/skills/thumbable`，然后照里面的 `SKILL.md` 把我的手机页面修好。

**想让所有项目都能用**：第一行命令后面加 `-g`。

</details>

## 它能找到什么

<p align="center">
<img src="docs/kinds/slide-zh.svg" width="270" alt="整页左右晃：手指一碰整页就滑走，改好后不动了">
<img src="docs/kinds/small-zh.svg" width="270" alt="按钮太小，点不准：手指盖住两个小图标，改好后点得准一个大按钮">
<img src="docs/kinds/bar-zh.svg" width="270" alt="保存被浏览器挡住：保存按钮在浏览器栏下面，改好后在上面">
<img src="docs/kinds/cut-zh.svg" width="270" alt="字被切掉：标题跑出屏幕，改好后分成两行">
<img src="docs/kinds/window-zh.svg" width="270" alt="弹窗比屏幕还高：弹窗超出屏幕，改好后能滚动，按钮一直在">
<img src="docs/kinds/squeeze-zh.svg" width="270" alt="字挤成一竖条：字在照片旁边挤成一条，改好后在照片下面">
<img src="docs/kinds/hover-zh.svg" width="270" alt="只有鼠标才找得到的按钮：鼠标移上去才出现的按钮，改好后一直都在">
<img src="docs/kinds/zoom-zh.svg" width="270" alt="一点输入框，整页就放大：一点输入框整页突然放大，改好后不放大">
<img src="docs/kinds/table-zh.svg" width="270" alt="表格撑破页面：表格带着整页一起滑，改好后只有表格自己滑">
</p>

`viewport` 没写或写错、禁止双指缩放、输入框可能被键盘盖住，它也会说。

## 你会得到什么

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/result-zh-dark.webp"><img src="docs/result-zh-light.webp" width="826" alt="最后得到的网页：手机上修好了，修好了 4 处，没有剩下的。两台手机并排，左边原来，带红圈和编号，右边现在，旁边列着原来的毛病"></picture></p>

一张双击就能打开的网页：左边原来，右边现在，四种手机尺寸都能切换。这张是真的，另一个 AI 只听了那一句话，就修好了一个旅行小应用。

## 它会怎么说

一个小店页面的真实输出，6 处里的 2 处，略有删短（脚本说英文，AI 会用你的语言讲给你听）：

```
6 things to fix, the worst first:
 2. The page slides sideways because of a row that does not wrap
    on / (usual phone, small phone, large phone): <div.actions> ends 128 px behind the edge (the screen is 390 px wide)
    app.css:7   `display: flex` in `.actions`
    -> add `flex-wrap: wrap` to <div.actions>. Tried here: then the page fits. ...
 3. The bar of the browser lies on 3 buttons at the bottom
    on / (every phone): "Home", "Orders", "Me": 82 px too low at first, because of `height: 100vh` ...
    app.css:3   `height: 100vh` in `.shell`
    -> write `height: 100dvh;` after it ...
```

修完之后：

```
6 fixed, 0 left, 0 new.
On a computer it looks the same as before.
```

- **找的是原因，不是受害的。** 一张表格太宽，整页都跟着乱。它告诉你的是那张表格。
- **改法自己先试过。** 写着「Tried here」的，是脚本真的在浏览器里改过，改完页面就合适了。
- **本来就该横着滑的不算错**：轮播图、一排标签、装在自己框里的表格和代码。
- **拿不准的单独列**，让 AI 看了再定。
- **每次都告诉 AI 下一步做什么。** 看不了图的 AI 会拿到完整的文字版，还会被提醒要老实说没看过。

## 它很小心

- 用一个看不见的窗口和一份空白的浏览器资料，不碰你自己的浏览器。
- 它会点开菜单和弹窗，但不碰删除、购买、付款、发送、保存、退出登录、退出团队、取消订阅，中英文都认。链接也一样，还会看图标和网址。不碰的东西照样量大小。它不填表单；菜单打开的时候，会改数据的请求一律拦住。
- 要登录才能看？它打开一个窗口，你自己登录一次。AI 不会问你要密码。
- 它写的东西都在 `thumbable` 这一个文件夹里，git 会忽略它，随时可以删。

## 它准不准？

我们拿 13 个它没见过的开源应用试，只跑一次：它有把握的 22 条里，**20 条是真的**，另外漏掉了 3 处。还有 3 个应用交给没听说过 thumbable 的 AI，只说那一句话，修到一处不剩，电脑上和原来一样。

<details><summary>全部数字</summary>

| | 修之前 | 修之后 | 谁修的 |
|---|---|---|---|
| 自己写的菜谱应用，React + Tailwind 4 | 6 处 | 0 | Claude Haiku，只说一句话 |
| 自己写的旅行应用，Vue 3 + 普通 CSS | 4 处 | 0 | Claude Haiku，只说一句话 |
| [Simple social dashboard](https://github.com/lscblack/simple_social_dashboard_pure_html_css_js)，开源，普通网页 | 14 处 | 0 | Claude Haiku，只说一句话 |

这几个 AI 之前都没见过 thumbable。它们卡住的地方，都改回脚本里了：有一个先量成了占着同一个端口的另一个项目（现在会说出来并停下），那 14 处大多是同一个原因（现在只列 4 处）。

**它说得准不准？** 我们找了 13 个它没见过的开源应用（38 页，有 2048、CyberChef、两个后台面板、两个博客，还有 React、Vue、Svelte 版的 TodoMVC），只跑一次，再自己把每一页看一遍：

- 它有把握的 22 条里，**20 条是真的**，2 条不是。那 20 条里有 2 条指错了代码的位置。
- 它说「拿不准」的还有 4 条，其实都没毛病。
- 我们自己看出来、它漏掉的有 3 处。

之后我们改了 thumbable，13 个应用又全跑了一遍：两条误报和 4 条多余的「拿不准」都没有了，漏掉的 3 处现在能找到 2 处。剩下那处是输入框里的提示字被切掉，它现在还不量。

自动测试里，每种毛病都有一个「坏的」和一个「好的」小页面，还有几个看着像坏、其实没坏的。在 GitHub 的 Windows、Mac 和 Linux 电脑上，用 Python 3.9 和最新版都全部通过。

</details>

<details><summary>和 ghost-qa、responsive-audit 这些有什么不同？</summary>

| | 看什么 | 需要装 | 适合 |
|---|---|---|---|
| **thumbable** | 只看手机：四种尺寸、浏览器栏、刘海、手指，还有点开以后的样子 | Python 和你已经有的浏览器 | 从头到尾把手机页面修好 |
| [ghost-qa](https://github.com/avivgerz-hue/ghost-qa) | 什么都看：报错、网络、无障碍、速度、三种屏幕的排版 | Node.js 和 Playwright | 说「做完了」之前，把整个前端查一遍 |
| [responsive-audit](https://github.com/brijeshyadav2312/responsive-audit) | 到底在哪个宽度开始乱，从手机到电视 | Node.js 和 Playwright | 合并代码前自动把关 |
| [mobile-refine](https://github.com/kyisaiah47/mobile-refine) | 到了手机上，最要紧的东西是不是还在最前面 | Node.js 和 Playwright | 重新想一遍手机上怎么排 |
| [mobile-responsive](https://github.com/AsadSumbul/mobile-responsive) | 教 AI 怎么写，带一个找出「谁太宽」的脚本 | 脚本要 Node.js 和 Playwright | 写新页面 |

<sub>依据各项目自己的页面，2026 年 12 月。</sub>

</details>

**还没试过**：真的手机、亲手在 Windows 和 Linux 上用、Claude 以外的 AI。要是在那些地方不对，[告诉我](https://github.com/Chenqiaofou/thumbable/issues)。

## 它不做什么

- 它是 Chrome 装成手机，和真 iPhone 上的 Safari 会有差别，尤其是键盘弹出来的时候。请拿自己的手机看一眼。
- 你的电脑不一定有 iPhone 上的字体，同样的字可能宽一点或窄一点。要是放不放得下只差在这上面，它会说明，并放进「拿不准」。
- 它只会量。好不好看，只有你和 AI 看得出来，所以才给你图。
- 一次最多看 12 页，没看的会列出来，加上 `--most 40` 就会接着看。没有链接能到的页面，要自己告诉它。
- 只管网页，不管应用商店里的 App。

## 自己运行

选 Claude Code 的话，技能在 `.claude/skills`，其他大多在 `.agents/skills`。Windows 上写 `python`。

```bash
python3 .claude/skills/thumbable/scripts/thumbable.py look http://localhost:5173
```

[MIT](LICENSE)。最上面的动图是用 [followshot](https://github.com/Chenqiaofou/followshot) 做的。深色模式也乱？用 [owlight](https://github.com/Chenqiaofou/owlight)。
