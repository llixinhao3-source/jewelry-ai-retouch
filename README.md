![Retouch Lab](cover.svg)

# 通用配对图像色彩校正 · RGB LoRA Lab

[训练代码](adapter.py) · [实测记录](metrics.json) · [ComfyUI API 工作流](workflow.json)

冻结 RGB 恒等矩阵，只训练低秩增量 BA。每个像素共享同一变换，可用于商品图、插画及扫描件的全局色偏实验。不学习纹理或几何，权重仅适用于本仓库节点，无法加载到 SDXL 或 Flux。

```sh
python3 -m pip install -r requirements.txt
python3 adapter.py
python3 check.py
```

固定 seed 42，rank 2，180 步，6 张合成训练图与 3 张独立测试图。按图计算 [0,1] RGB 平均绝对误差后等权平均，原图 **0.10368**，校正后 **0.00335**。测试图与训练图施加相同通道衰减，指标包含背景。首张测试图的输入、输出、目标保存为 comparison.png。真实商品仍需核对高光、刻印和颜色。

### 换成自己的数据

准备 data/train/input、data/train/target、data/test/input、data/test/target，放入同名、等尺寸、对齐且获授权的 RGB PNG。按商品分组隔离训练与测试。运行 `python3 adapter.py --data data --rank 1`，再对照 rank 2。每轮先备份输出，训练会覆盖本目录的权重与对照图。小规模内存训练。

### ComfyUI

把仓库放到 custom_nodes 下，在仓库目录训练后重启 ComfyUI。将自己的 sample.png 放入 input。workflow.json 是 API 格式，可在本机用以下命令排队。check.py 验证连线和节点推理，完整服务需另测。

```sh
python3 -c 'import json; print(json.dumps({"prompt":json.load(open("workflow.json"))}))' | curl -H 'Content-Type: application/json' --data-binary @- http://127.0.0.1:8188/prompt
```

---

## 原版网页演示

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
