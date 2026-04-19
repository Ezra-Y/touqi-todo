# governance-spec

## 1. 负责范围
- 归档：管理内容的稳定状态与可见范围。
- 权限：定义谁可读、谁可改、谁可导出。
- 版本：记录有效变更并保留历史差异。

## 2. 归档规则
- `draft`：刚记录，尚未整理完成。
- `organized`：已整理，可回看与继续修改。
- `archived`：阶段稳定，进入归档状态。

规则：
- 只有整理完成的内容才适合进入 `archived`。
- 归档不等于锁死，仍可在后续产生新版本。

## 3. 权限动作
- `read`：读取。
- `edit`：编辑。
- `export`：参与导出。
- `archive`：变更归档状态。

## 4. 权限模板
- `private_owner`：仅 owner 全权限。
- `shared_readonly`：owner 全权限，其他对象只读。
- `shared_editable`：owner 全权限，指定对象可读可改。
- `export_limited`：仅 owner 或指定执行者可导出。

约束：
- 未配置权限时，默认 `private_owner`。
- `public` 不得默认获得 `edit` 或 `archive`。

## 4.1 导出字段控制（最小约定）
- `masked_fields`：用于导出阶段的字段控制；字段保留在导出结构中，但字段值被遮蔽。
- `removed_fields`：用于导出阶段的字段控制；字段在导出结果中直接剔除。
- `can_archive`：导出快照中的归档权限动作快照，用于表示谁可变更归档状态。
- 这些字段可按条目配置，并由导出脚本写入 `permissions_snapshot`。
- 未显式声明 `masked_fields` / `removed_fields` 时，系统可按默认保守策略执行遮蔽或剔除。

## 5. 版本规则
- 初始版本为 `1`。
- 以下字段变化时升版：
  - `title`
  - `content`
  - `content_type`
  - `recipients`
  - `tags`
  - `status`
  - `permission_profile`
- 仅格式微调不升版。

## 6. 变更日志最小字段
- `entry_id`
- `from_version`
- `to_version`
- `changed_fields`
- `changed_at`
- `changed_by`
