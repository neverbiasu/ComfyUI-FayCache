# CacheForge Design Document

## 架构总览

```
CacheModel 节点 → 检测模型 → policy 决策 → 安装 hook → 返回 patch 后的 clone
```

一条流水线：选择方法，模型自己上报家族，策略自动匹配。不用独立适配器选择，不用 YAML 配置文件，不用 Config 节点串联。

## 节点设计

| 节点 | 功能 | 输入 | 输出 |
|------|------|------|------|
| **CacheModel** | 给模型加上缓存策略 | MODEL, policy, policy_strength, start_step, end_step, compute_interval, change_threshold, max_skip_steps | MODEL, STRING(debug_info) |

只有一个核心节点。方法切换由前端 JS 动态控制 widget 显隐（KJNodes 模式）：

```python
policy = "interval"  →  显示: compute_interval, start_step, end_step
policy = "teacache"  →  显示: change_threshold, max_skip_steps, start_step, end_step
```

- **必须 `model.clone()`** — 不破坏原图（ComfyUI DAG 语义）
- **使用 `model.set_model_unet_function_wrapper()`** — 官方扩展点，ControlNet/LoRA 等兼容
- debug_info 返回当前方法、模型家族、支持状态

### 为什么不设计单独的 Inspector/Cache 子分类？

CacheForge 目前只有一个节点。多层级 Category（`CacheForge/cache`, `CacheForge/inspector`, `CacheForge/config`）对单节点无意义。但为了可扩展性：

| 阶段 | 节点数 | Category 设计 |
|------|--------|---------------|
| v1 (1 节点) | 1-2 | `CacheForge/` 单层 |
| v2 (3-5 节点) | 3-5 | `CacheForge/cache`, `CacheForge/inspector`, `CacheForge/legacy` |
| v3 (6+) | 6+ | 两层分目录 |

**v1 原则：Simple > Minimal。** Simple 是为单一目的设计清晰的接口（单个节点、动态 widget），Minimal 是砍掉可用性。Prefer simple over minimal。

### 为什么不需要独立 Config 节点？

KJNodes/AnimateDiff 的 Config 节点用于串联多个独立设置。CacheForge 的设置全部随方法联动——选择方法 = 选择参数集。前端动态 widget 直接修改节点参数，：

- 不需要额外的鼠标操作选择 config 节点再连线
- 用户直观：选 interval，出现 interval 参数框
- 参数随节点保存和加载，不会丢配置

只有当一个方法的参数需要独立复用/切换时才考虑 Config 节点。v1 不需要。

### 为什么不支持 ToMe？

ToMe（Token Merging）不是缓存方法。它是在每步中替换注意力计算（token merge/unmerge），不是步间跳过计算。to 和 缓存方法是正交的：ToMe 可以和 interval 或 teacache 同时使用。如果 ToMe 接入，应该:

1. 独立为 `CacheModelToMe` 节点（to 方法类似）。
2. 注册为 `CacheForge/cache` 下的独立节点。
3. 可以和 CacheModel 串联：`CacheModel(interval) → CacheModelToMe → KSampler`。

但 v1 不做。v1 只关注步间跳过。

## 检测策略：跟随 ComfyUI model_config

模型家族识别必须跟随 ComfyUI 自己的加载链路。当前 contract：

- ComfyUI loader 根据 checkpoint `state_dict` 结构完成模型配置检测。
- CacheForge runtime 不重新扫 `state_dict`。
- CacheForge 优先读取 ComfyUI 已经挂在 `ModelPatcher.model.model_config` 上的配置；如果节点函数参数叫 `model`，路径是 `model.model.model_config`。
- `diffusion_model` 属性检查只能作为源码验证后的 fallback 或 capability 细分，不作为主路径。

源码确认：

| 问题 | 源码位置 |
|------|----------|
| checkpoint loader 设置 `model_config` | `/tmp/cacheforge-references/ComfyUI/comfy/sd.py:1853-1905` |
| checkpoint 检测函数 | `/tmp/cacheforge-references/ComfyUI/comfy/model_detection.py:44-86`, `1130-1144` |
| supported model 匹配 | `/tmp/cacheforge-references/ComfyUI/comfy/supported_models_base.py:56-65` |
| `model_config` 存储位置 | `/tmp/cacheforge-references/ComfyUI/comfy/model_base.py:151-168` |
| KSampler 接收 `MODEL` | `/tmp/cacheforge-references/ComfyUI/nodes.py:1580-1607` |

## 支持矩阵算法

```
Adapter 上报能力集 → Policy 声明需求集 → Registry 算差集

差集为空    且 Policy 标记 experimental → NEEDS_CALIBRATION
差集为空    且 Policy 无标记          → ADAPTER_COMPATIBLE
差集不为空                              → UNSUPPORTED
```

策略不直接引用适配器，它们只声明能力需求：

```python
class IntervalCachePolicy:
    name = "interval"
    required_capabilities = {"residual-stream"}
```

## 缓存策略

### Interval（工程 baseline，不是论文方法）

每 N 步计算一次，其余步复用。这个策略用于证明 ComfyUI wrapper
lifecycle、cache reset、support matrix、benchmark harness 是否成立；它不是某篇
paper 的正式方法，也不能在未校准前声称画质稳定。论文/项目出处统一记录在
`docs/cache-method-provenance.md`。

决策：
```
if step % interval == 0 and start_step <= step <= end_step:
    compute
else:
    skip (residual = cached_residual; output = input + residual)
```

### TeaCache（累积距离阈值）

动态决策。计算输入变化累积量，达到阈值才计算。

See `docs/teacache-flux-design.md` for the full source-grounded design slice,
including parameter mapping, capability requirements, risk analysis, and a
decision flowchart.

决策：
```
accumulated += polynomial(coefficients, rel_l1(current, prev))
if accumulated >= threshold and start_step <= step <= end_step:
    compute
    accumulated = 0
else:
    skip
```

残差公式：
```
compute_step:  residual = output - input
skip_step:     output = input + cached_residual
```

FLUX-specific polynomial coefficients are stored as a per-family preset
(5 floats: `[4.98651651e+02, -2.83781631e+02, 5.58554382e+01,
-3.82021401e+00, 2.64230861e-01]`), not exposed as user-facing widgets in v1.

## CFG 状态管理

CFG 模式下 cond 和 uncond 的演化速度不同。独立维护两个流：

```python
# 明确字符串键
diffusion_model.cache_state = {
    "uncond": {"accumulated": 0.0, "prev_modulated": None, "prev_residual": None},
    "cond":  {"accumulated": 0.0, "prev_modulated": None, "prev_residual": None},
}
```

决策使用 OR 逻辑：只要有一个流需要计算，两个流都计算。

## 状态生命周期

| 时间点 | 动作 |
|--------|------|
| 采样开始 (step == 0) | 重置累积器，清空 tensor 引用 |
| 每步 (step > 0) | 区间/阈值判断 |
| 采样结束 (step >= total_steps) | tensor 引用置 None |
| 节点 gc | clone 出作用域后自动回收 |

利用 `transformer_options['sample_sigmas']` 中第一个 timestep 匹配来判断采样启动。

## 模型 Patching

**使用 ComfyUI 官方 wrapper API，不是直接 hook 或 monkey-patch。**

```python
def wrapper(apply_model, args):
    transformer_options = args["c"]["transformer_options"]
    return apply_model(args["input"], args["timestep"], **args["c"])

model.set_model_unet_function_wrapper(wrapper)
```

这个 API 保证：
- ControlNet 和 LoRA 仍然工作
- 不会污染其他采样器实例
- 多个 wrapper 可以组合

注意：当前 ComfyUI 的 `set_model_unet_function_wrapper()` 是单槽赋值（`comfy/model_patcher.py:610-611`），不是自动 append。CacheForge 如果发现已有 wrapper，必须显式组合。
真实调用签名来自 `comfy/samplers.py:331-332` 和 `522-523`：`model_function_wrapper(model.apply_model, args_dict)`；`transformer_options` 位于 `args_dict["c"]["transformer_options"]`。

## 错误处理

- **不支持的模型/方法组合** → `RuntimeError`，明确说明不支持原因
- **缺少源码验证后的模型元数据** → 标记为不支持，不 crash
- **可选依赖缺失** → `logging.warning`，其余节点正常加载
- **缓存决策异常** → fallback 到正常计算，log warning
- **设备不匹配** → 缓存 tensor 自动移动到输入所在设备

## 内存管理

- 缓存 tensor 在 skip_step 后设为 None，不被长时持有
- clone 上的 hook 在采样完成后自然释放
- 不在类上维护跨采样的全局缓存状态

## 定价与方法匹配

全局只有一个 CacheModel 节点，动态 widget 而非分拆节点：

| 方法 | 策略 | 适用场景 | v1 优先 |
|------|------|----------|---------|
| interval | GenericIntervalCachePolicy | 工程 baseline，需实测校准 | ✅ |
| teacache | TeaCacheResidualPolicy | 动态跳过，DiT 模型 | ✅ |

policy 类型在节点内部通过 `cacheforge` 注册表解析为具体策略。

## 加载策略

使用显式 import，动态加载仅用于可选策略：

```python
# 核心模块显式导入
from .adapters.flux import FluxLikeDiTAdapter

# 可选策略 try/except 包裹
try:
    from .policies.teacache import TeaCacheResidualPolicy
except ImportError:
    logging.warning("teacache not available")
```

## 开发路线

```
Phase 1 (当前) + Phase 2 (通用 Patcher)
```

- Phase 1: `cacheforge` 库 + 1 个 CacheModel 节点，interval / teacache，DiT / UNet 系列
- Phase 2: 通用 ModelPatcher 模式，解耦检测 / 补丁 / 决策，三阶段管道。在架构达到 3+ 适配器、4+ 策略时重构，不在 v1 预构。

## 设计原则

1. **Prefer Simple over Minimal** — 为用户设计清晰的单一用途接口，而不是过度精简但需要用户自组装的原始组件。
2. **检测跟随 ComfyUI** — runtime 优先使用 ComfyUI 已有 `model_config`，不重复 checkpoint/state_dict 检测。
3. **策略声明能力，适配器提供能力** — 不互相引用，靠注册表匹配。
4. **ComfyUI 优先** — 使用官方 API（`clone`, `set_model_unet_function_wrapper`），不绕开。
5. **拒绝预构** — 不为 n=1 的情况设计 n>=3 的抽象。用简单 bool flag (experimental) 管理生命周期，不用策略解释器。
6. **明确失败** — 不支持 = RuntimeError，不接受静默透传。
