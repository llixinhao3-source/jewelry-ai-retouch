![Visual AI Lab](cover.svg)

# 视觉校正与迁移评测 · Visual AI Lab

## V18 · 相机移位后，哪些差异仍值得复核？

[自动配准](registration.py)用 SIFT 双向特征匹配和 RANSAC 估计有限的平移、旋转与等比缩放。先检查内点、空间分布、残差和重叠范围，再将两张图对齐到原图坐标。比较只覆盖共同可见区域。输出给出变换矩阵、覆盖率、输入摘要和疑点框。

用一张公开咖啡照片做 6 次受控实验，每种变换分别保留原样或插入 14 × 14 像素黑块。

| 条件 | 无缺陷 | 插入缺陷 |
| --- | --- | --- |
| 平移 12、−8 像素 | 未报警 | 定位到黑块 |
| 旋转 4°，放大 3%，叠加平移 | 未报警 | 定位到黑块 |
| 旋转 25° | 人工复核 | 人工复核 |

[初版](registration-baseline.json)在旋转样本上多报了 14 个连通像素。将参考图按估计矩阵往返采样，让两图经历相近的插值后，[复测](registration-results.json)不再出现该误报。同一批开发案例用于调试。插值和 1 像素邻域容差可能掩盖细小缺损，未覆盖边缘、反光和细刻字仍需逐处人工检查。对已严格对齐的图片继续用 V17 原像素检查。

```bash
python -m pip install -r requirements-registration.txt
python -m unittest test_registration test_pair
python registration.py original.png candidate.png
python verify_registration.py ../assets/coffee.png --baseline
python verify_registration.py ../assets/coffee.png
```

仅接受相同尺寸的 RGB 或灰度照片。输入为 scikit-image v0.22.0 的 CC0 coffee.png，配套目录由企业平台提供。[适用范围配置](business/registration.json)独立于检测代码。缺少纹理、重叠不足或变换过大时返回 manual_review，不能作为放行依据。

## V17 · 整图变化很小，指针还是完整的吗？

[成对质检](project_check.py)增加原分辨率的横向、纵向 RGB 边缘检查。按 32 像素网格给出消失、新增边缘数量和最多 12 个优先复核区域。即使全图像素差没有触发旧阈值，局部结构变化也能触发复核。

[自制钟表示例](structure-results.json)里，擦掉指针上 3 × 4 像素后，边缘保留率仍有 99.7552%，但局部丢失 8 条边缘。新增标记时保留率仍是 100%，同时检测到 18 条新增边缘。两项都要看。原图及整体提亮 10 级未触发结构报警。

运行 `python structure.py` 重算，`python -m unittest test_pair` 包括 3840 × 2160 右下角缺陷定位。仅适用于逐像素对齐、同角度图像。阈值见[业务配置](business/structure.json)。轻微位移、压缩或反光变化可能误报。边缘保留不能证明刻字内容、材质或颜色正确。

## V5 · 企业短片项目联调

[项目质检适配器](project_check.py) 从标准输入读取 reference 和 candidate 两个本地路径。只供可信服务调用。返回两份文件的 SHA-256、成对检查编号、状态和像素差异框。无报警仍需核对授权与文案。

在[企业 Agent](https://github.com/llixinhao3-source/enterprise-ai-agent) 中按联调指南运行完整流程。接口为本地 JSON 进程协议，没有开放网络端口。

## V4 · 修图后哪里发生了变化，谁来决定返工？

同一角度、像素对齐的原图和交付图进入[局部差异检测](inspect_pair.py)。按[业务规则](business/inspection.json)在原分辨率上滑窗检查，报告高差异区域的前 20 个候选框，坐标为左上闭、右下开。整体偏移单独提示。人工核对后记录通过或返工，变更图片内容、顺序或规则会生成独立记录。SQLite 保存在本地 data 目录，保留每次决定和备注，不含账号认证。

```sh
pip install -r requirements.txt
python inspect_pair.py original.png delivery.png
python inspect_pair.py original.png delivery.png --decision rework --note '请核对边缘'
python -m unittest test_pair
```

### 实拍底图上的受控检查

[scikit-image v0.22.0](https://github.com/scikit-image/scikit-image/tree/v0.22.0/skimage/data) 的 coffee.png（Rachel Michetti，CC0）与 clock_motion.png（Stefan van der Walt，公有领域）。下载后分别执行 `python inspect_pair.py coffee.png` 和 `python inspect_pair.py clock_motion.png`。仅在内存中对 RGB 高位做翻转，模拟局部强烈变色，不保存改图。

| 人工注入条件 | 结果 |
|---|---|
| 两张原图自比 | 0/2 报警 |
| 2×2 像素 | 0/8 定位，全部漏检 |
| 4×4、8×8、16×16 像素 | 24/24 定位 |

[咖啡杯明细](inspection-results.json) · [挂钟明细](inspection-clock.json)。这些变化来自两张底图，每种尺寸各测四个位置。当前门槛要求单窗内至少 16 个像素的任意通道差达到 40。低对比变化、细小刻字和真实修图缺陷仍需人工检查。正常调色也可能报警，未报警不能直接判定合格。

## V3 · 什么情况下应该保留原图？

[自动校正节点](quality-workflow.json)默认关闭。开启后仅处理单张 64×64 RGB 实验图。[业务规则](business/quality.json)检查对比度、上边缘的偏色和纵向边缘密度，选择文档或零件 LoRA。输出若改变过大、丢失边缘或未减轻偏色，就退回原图。色卡没有可靠的中性参照，建议人工判断。节点返回图像与原因码。

| 合成检查组 | 自动校正 | 直接保留 | 保留并建议复核 |
|---|---:|---:|---:|
| 偏色 | 24 | 0 | 12 |
| 干净 | 0 | 24 | 12 |
| 低照度 | 0 | 0 | 36 |

[108 例明细](quality-results.json)来自 3 类 × 12 个新种子 × 3 种条件，同一底图的变体相关。24 次校正后平均绝对误差均下降。路由使用输入像素，只有评测时才看目标图。阈值针对合成分布设计，真实场景误改率未知。

按 V2 生成权重后运行 `python quality.py` 和 `python -m unittest test_quality`。在本地 ComfyUI 加载插件后运行 `python verify_quality.py /path/to/ComfyUI/input 8188`。[6 次 CPU 服务回执](quality-service.json)包括开关对照，输出与本地推理偏差不超过 1 个 8 位色阶。修改规则后重启服务。

### 自愿提交失败样本

仅使用有权留存的开发图，测试集独立保管。运行 `python feedback.py input.png` 将需要复核的图以原始浮点像素和原因码保存在已忽略的 data/review，按内容去重。人工查看原图后运行 `python feedback.py --review ID document`，也可选 component、chart 或 reject。运行 `python feedback.py` 列出候选。拒绝只改状态，删除需移除对应的两个本地文件。进入训练前仍需配对目标图并排除评测集，程序不自动训练或上传。

## V2 · 同一个底模，按拍摄场景选择校正参数

商品图适配器直接用于扫描文档和零件会加重偏色。现在冻结同一个微型扩散底模，按三类图像分别训练 rank 2 输出层 LoRA。每类用 8 张合成图训练 180 步，4 张不同种子的图评测。每个适配器只有 54 个可训练参数。用户需明确选择场景并确认存在偏色，默认原样输出。

| 逐图均值，越小越好 | 偏色输入 MAE | 原商品适配器 | 分场景适配器 | 边缘 MAE，输入 → 新适配 | 干净图误开校正 MAE |
| --- | ---: | ---: | ---: | ---: | ---: |
| 文档 | 0.03864 | 0.04497 | 0.02064 | 0.02217 → 0.01541 | 0.02953 |
| 零件 | 0.03042 | 0.04597 | 0.01711 | 0.02798 → 0.01879 | 0.02427 |
| 色卡 | 0.02301 | 0.06192 | 0.01291 | 0.02042 → 0.00894 | 0.02147 |

[配置与数据划分](business/profiles.json) · [训练与推理](profiles.py) · [12 张逐图对照](profile-results.json) · [ComfyUI 工作流](profile-workflow.json) · [服务回执](profile-service.json)

```sh
python -m pip install -r requirements.txt
python diffusion.py
python profiles.py
python -m unittest test_profiles
```

在独立副本运行，训练会写入同名权重。保存模型后可将仓库作为 ComfyUI 自定义节点包加载。在本机 ComfyUI 0.3.76 CPU 服务上执行下列命令，第二个参数替换为实际端口。输入目录应为该服务正在使用的目录，其中不能有同名 profile-*.png。脚本会生成三张测试输入，通过 API 分别提交关闭与启用校正的工作流，再读取 PNG 与直接推理结果比较。

```sh
python verify_profiles.py /path/to/ComfyUI/input 8188
```

本地共验证 6 次，关闭时三组逐像素相同，开启时相对直接推理的最大通道误差小于 1 个 8 位灰阶。另复测下方两套旧工作流。服务对照仅验证推理一致性。样本为 64 × 64 程序生成图，训练和评测共用相同偏色机制，未验证真实照片或不同光源。边缘指标仅看水平方向相邻差异，无法证明刻印与几何完好。不同于下方旧迁移实验，两次样本编号和图形不同，请在同表内比较。


同一个校正模型，换一类图像还能用吗？训练使用自制戒指图。保持权重不变，用[合成文档、零件和色卡](business/patterns.py)做迁移测试，每类 4 张，分别输入偏色版和干净原图。

| 偏色输入 | 平均绝对误差，处理前 → 后 | 水平方向检测的边缘误差，前 → 后 |
|---|---:|---:|
| 文档线条 | 0.03777 → 0.04442 | 0.02173 → 0.04362 |
| 零件轮廓 | 0.03442 → 0.07539 | 0.03102 → 0.07442 |
| 色卡 | 0.02134 → 0.06105 | 0.02025 → 0.06392 |

**结论**　三个组的平均误差均上升，干净原图也被改动。对这三类输入应保留原图。能复用的是评测方法，现有权重不宜直接跨场景部署。样本为 64 × 64 的几何图案，仅用于检查失效情形。

按下方步骤生成权重后运行 `python transfer.py`，对照[逐图结果](transfer-results.json)。每组数组依次是全图和边缘 MAE，越小越好。

## 训练案例 · 商品白底校正

**业务问题**　棚拍亮度不均时，整体平均误差下降，商品轮廓是否也更接近目标？[验收要求与数据分组](business/studio.json) 独立于 [模型实现](diffusion.py)。

### 训练和对照

在本目录执行以下命令，会覆盖同名实验输出。环境为 Python 3.12、PyTorch 2.8 CPU。

```sh
python -m pip install -r requirements.txt
python adapter.py
python diffusion.py
```

先用 12 张自制图训练微型卷积去噪器 300 步，以原图为条件预测干净残差。冻结底模，用 8 张偏色和光照变化样本训练输出层 rank 2 LoRA，54 个可训练参数，180 步。推理使用固定种子和 16 步确定性反向更新。自有图对可用 python diffusion.py --data data，目录同下方 RGB 实验，最短边至少 32 像素，底模预训练仍用合成图。

| 三张独立合成测试图的均值 | 输入 | 底模 | 适配后 |
| --- | ---: | ---: | ---: |
| RGB MAE | 0.11270 | 0.06187 | 0.01365 |
| 水平相邻像素色差大于 0.05 处的 MAE | 0.08035 | 0.04470 | 0.01602 |

[逐图数据](diffusion-results.json) · panel-0.png 至 panel-2.png 依次展示输入、底模、适配、目标。只测 96 × 96 合成图，边缘指标无法验证刻印、链节和镶爪。权重只适配本模型，无法直接用于 SDXL 或 FLUX。

### ComfyUI 服务实测

将本目录作为一个包放入 ComfyUI/custom_nodes，训练后将 sample.png 复制到 ComfyUI/input，重启本机服务。在本项目目录运行 `python verify_service.py 8188`，端口按实际设置。脚本会提交两个真实生成任务。

[扩散工作流](diffusion-workflow.json) · [服务回执摘要](service-results.json) · [验证脚本](verify_service.py)

本地 ComfyUI 0.3.76 CPU 测试通过 LoadImage → 自定义节点 → SaveImage，查询 history 后取回 PNG，两个工作流相对直接推理的最大通道误差均小于 1 个 8 位灰阶。扩散节点限制每批总像素不超过 1024²。

## 通用配对图像色彩校正 · RGB LoRA Lab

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

把仓库放到 custom_nodes 下，在仓库目录训练后重启 ComfyUI。将自己的 sample.png 放入 input。workflow.json 是 API 格式，可在本机用以下命令排队。check.py 验证连线和节点推理，服务验证见上方实测记录。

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
