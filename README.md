![Retouch Lab](cover.svg)

# 白底精修实验室 · Retouch Lab

调节白底阈值，比较商品边缘和高光。保护区内的像素保持原值。

**[下载演示包](https://github.com/llixinhao3-source/jewelry-ai-retouch/archive/refs/heads/main.zip)**　·　[核心实现](core.js)　·　[测试用例](test.cjs)　·　[作品集](https://github.com/llixinhao3-source)

解压后用桌面 Chrome 打开 `index.html`。核心流程无需安装依赖或配置密钥。使用模拟或公开材料。

## 为什么单独测高光？

银色高光与灰背景可能亮度相同。合成戒圈提供精确掩码，单元测试额外使用中性高光验证保护区。阈值升到 250 后观察背景残留。

Canvas 自制样本 → 跳过掩码 → 按最低通道值与色差筛选背景 → 导出 PNG。自选图等比放入 480 × 480 画布，无自动分割，可能误改银色细节。本项目是像素基线，不含训练权重，不能代表真实精修通过率。

## 复现与测试

```sh
git clone https://github.com/llixinhao3-source/jewelry-ai-retouch.git
cd jewelry-ai-retouch
node --test test.cjs
```

Node.js 22+ · Tests exercise the domain logic. Open `index.html` locally for the interactive demo. Browser APIs require separate device checks.

`core.js` 实现业务规则，`app.js` 负责页面交互。公开原型由 AI 辅助开发，功能范围以本仓库为准。
