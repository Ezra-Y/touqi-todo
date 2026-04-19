# review-result-spec

## 1. 负责范围
本规范负责“未进入导出分支时”的正常结果表达，包括：
- 整理完成后的回看结果
- 当前不建议导出
- 用户选择暂不导出
- 当前暂无可导出内容
- 当前仅部分内容达到可导出状态
- 周期回看后的阶段结果

本规范不负责：
- 已确认导出后的执行结果
- PDF 成品层表达
- 导出前二次筛选与导出底稿结构

## 2. 主线定位
- 默认主线应为：`记录 -> 整理 -> 边界确认 -> 回看结果`。
- 回看结果本身就是正常完成态，不是导出失败、导出延期或导出前置工序的变体。
- 只有当用户明确要求，且当前内容已经 ready，才从回看结果切入导出分支。

## 3. 回看结果卡最小结构（固定）
回看结果至少包含以下输出位：
- `what_happened_line`：现在发生了什么。
- `progress_line`：这次整理到了什么程度。
- `boundary_line`：当前边界状态是什么。
- `next_step_line`：下一步更适合做什么。
- `return_window_line`：建议什么时候再回来。
- `optional_export_branch_line`：仅当用户主动问到或当前已 ready 时，说明“如果你现在要留版本，可以进入导出分支”。

使用约束：
- 前 5 项中，`what_happened_line / progress_line / next_step_line / return_window_line` 为必填。
- `boundary_line` 在本次涉及对象范围、权限变化、遮蔽/剔除时为必填。
- `optional_export_branch_line` 只能是可选分支提示，不能反客为主覆盖回看结果主线。

### 3.1 `review_snapshot` 结构（供运行时与导出链路复用）
当回看结果需要被脚本或导出链路复用时，最小快照结构为：
- `review_status`：`organizing` / `reviewed` / `stale`
- `reviewed_at`：最近一次回看完成时间（ISO-8601）
- `progress.status`
- `progress.summary_line`
- `boundary.status`
- `boundary.summary_line`
- `next_step.action`
- `next_step.user_line`
- `next_review_window`
- `semantic_shift_insight`
- `export_readiness.ready`
- `export_readiness.reason`
- `export_readiness.checked_at`
- `export_readiness.user_line`

约束：
- `export_readiness` 是“是否适合进入导出分支”的判断，不等于用户已经决定导出。
- `semantic_shift_insight` 优先在该快照生成时产出，供后续导出链路复用。
- 若当前没有快照，不影响用户可见回看结果成立；但自动建议导出时，运行时应优先依赖该快照而不是仅看记录量阈值。

## 4. 场景模板
### 4.1 整理完成，进入正常回看
- `what_happened_line`: `这次整理已经收拢到当前阶段。`
- `progress_line`: `已有 {progress_hint} 进入可回看状态，其余内容仍可继续补充。`
- `next_step_line`: `建议先按当前结果回看一遍，再决定是否继续补内容或调整边界。`
- `return_window_line`: `建议在 {next_window} 再回来复查一次。`

### 4.2 当前不建议导出
- `what_happened_line`: `这次整理已经有进展，但还不必立刻导出。`
- `progress_line`: `当前已整理出 {progress_hint}，仍有内容或边界待补充。`
- `next_step_line`: `建议先继续整理，或把对象范围与权限边界再确认一次。`
- `return_window_line`: `建议在 {next_window} 再回来看看。`

### 4.3 用户选择暂不导出
- `what_happened_line`: `这次先不导出也没关系。`
- `progress_line`: `当前整理状态已经保留，这一阶段不会丢失。`
- `next_step_line`: `你可以下次继续整理、补充，或在需要时再留一个阶段版本。`
- `return_window_line`: `建议在 {next_window} 再回来继续。`

### 4.4 当前暂无可导出内容
- `what_happened_line`: `当前还没有形成适合留成安心册版本的内容。`
- `progress_line`: `现有内容与边界状态已经保留，但还不足以形成可留存阶段版。`
- `next_step_line`: `建议继续记录、整理，或先把边界与对象关系补齐。`
- `return_window_line`: `建议在 {next_window} 再回来复查。`

说明：
- 当实际并未执行导出时，用户可见层优先使用“当前暂无可导出内容”，而不是“空导出”。

### 4.5 当前仅部分内容达到可导出状态
- `what_happened_line`: `当前只有部分内容整理到了可留阶段版本的状态。`
- `progress_line`: `已整理好的部分可以继续保留，未整理好或受限的部分仍会留在当前工作区。`
- `next_step_line`: `如果你想先把主干内容稳定下来，可以继续整理剩余部分；如果你只想留当前阶段，也可在需要时进入导出分支。`
- `return_window_line`: `建议在 {next_window} 再回来复查一次。`

说明：
- 当实际并未执行导出时，用户可见层优先使用“当前仅部分内容达到可导出状态”，而不是“部分导出”。

### 4.6 当前已整理到可导出阶段
- `what_happened_line`: `这次整理已经收到了一个可留版本的阶段。`
- `progress_line`: `当前主干内容、边界信息与回看节奏已经比较稳定。`
- `next_step_line`: `如果你只是想继续保持当前状态，可以先离开；如果你现在想留存这一阶段，可以进入导出分支。`
- `return_window_line`: `建议在 {next_window} 再回来做下一次复查或补充。`
- `optional_export_branch_line`: `如果你现在明确要留版本，我可以继续生成安心册 PDF。`

## 5. 与语义洞察和回看窗口的关系
- `semantic_shift_insight` 的首要使用场景是整理完成后的回看结果或周期回看结果。
- 回看结果可引用 `semantic_shift_insight.summary` 来说明“本阶段发生了什么变化、这说明什么”，但没有该字段时也必须能独立成立。
- 回看结果应优先给出 `next_review_window.user_line`，帮助用户形成“现在可以离开，之后何时再回来”的节奏感。

## 6. 与导出规范的边界
- 当用户仍处于回看/整理主线时，结果表达遵循本规范，不进入 `output-spec.md` 的导出结果语义树。
- 当用户明确要求导出，且当前内容进入导出分支后，才切换到 `output-spec.md` 与 `post-export-ux-spec.md`。
- `post-export-ux-spec.md` 只负责“PDF 已生成之后”的结果，不负责通用回看结果。
