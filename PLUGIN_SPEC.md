# ok-script 插件打包规范摘要

来源：ok-script 官方文档 `docs/plugins.md` 与本机 `ok/core/script_packager.py` 实现。

- 官方文档：<https://github.com/ok-oldking/ok-script/blob/HEAD/docs/plugins.md>
- 官方英文页：<https://github.com/ok-oldking/ok-script/blob/HEAD/docs/en/plugins.md>
- 打包实现：<https://github.com/ok-oldking/ok-script/blob/HEAD/ok/core/script_packager.py>

## 必须项

- 插件目录必须包含 `manifest.json`。
- `file_name` 是插件 ID，只能是字母、数字、下划线、连字符、点；不能以下划线以外的点开头，且必须是单层目录名。
- 安装到 `ok_import/` 时，目录名必须等于 `file_name`。
- `script_name` 是管理页显示名；`version` 是字符串，GitHub 更新要求严格递增。
- `tasks` 与 `custom_tabs` 的入口格式是 `[模块名, 类名]`，模块相对插件目录，支持 `ui.main` 这种嵌套模块。
- 任务类继承 `BaseTask` 或 `TriggerTask`；自定义页继承 `CustomTab`。
- 纯任务插件可不声明 `custom_tabs`，或显式写 `[]`。

## 本插件的 manifest

```json
{
  "file_name": "nte-zhengtutandang",
  "script_name": "征途坦荡·空炮积分（限时任务）",
  "version": "1.0.0",
  "tasks": [
    ["zhengtutandang_task", "ZhengTuTanDangTask"]
  ],
  "custom_tabs": []
}
```

## 发行包

- 支持 `.zip` 与 `.okscript`，本质是 zip。
- `manifest.json` 必须在压缩包根目录，或唯一一层子目录内。
- 若使用单层目录包装，所有文件都必须在同一子目录内。
- 禁止绝对路径、路径穿越、盘符、符号链接、重复路径。
- 单个包最多 100 MB、10000 个成员。
- GitHub 安装只扫描 Release 中上传的 `.zip` / `.okscript` 附件，不使用 GitHub 自动生成的源码包。
- 安装相同 ID 会暂存更新，重启后生效；更新版本必须严格高于已安装版本。
- GUI 的“从 GitHub 添加”保存的是 `仓库 + Release tag + 资产文件名`，更新检查会列出该仓库最新稳定 Release 中所有 `.zip` / `.okscript` 资产；安装时会校验资产里的 `file_name` 是否匹配当前插件。
- 因此**不强制每个脚本一个仓库**：同一仓库可以在同一 Release 中发布多个不同 `file_name` 的插件资产。但多插件共用同一仓库会共用 Release tag，更新列表更容易混淆。实践上推荐一个插件一个仓库，或做成统一版本号的多插件合集仓库。

## 不应进入插件包的文件

- `AGENTS.md`、其他 Agent 指令文件。
- 测试文件、开发脚本、日志、截图、用户配置。
- `__pycache__/`、`.pyc`。
- 宿主已有的依赖，不应重复打包。

本插件的 `build.py` 已按此规则只收录运行必需文件。
