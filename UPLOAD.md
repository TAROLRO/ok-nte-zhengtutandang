# 上传到 GitHub

假设 GitHub 用户名为 `TAROLRO`，仓库名为 `ok-nte-zhengtutandang`。如不同，请替换命令中的用户名。

## 1. 构建发行包

```bash
python build.py
```

确认产物存在：

```bash
ls dist/nte-zhengtutandang.okscript
```

## 2. 初始化并推送仓库

在本目录执行：

```bash
git init -b main
git add .
git commit -m "Initial release of zhengtutandang plugin"
gh repo create TAROLRO/ok-nte-zhengtutandang --public --source=. --remote=origin --push
```

如果仓库已存在，改用：

```bash
git remote add origin https://github.com/TAROLRO/ok-nte-zhengtutandang.git
git push -u origin main
```

## 3. 创建 Release 并上传插件包

```bash
git tag v1.0.0
git push origin v1.0.0
gh release create v1.0.0 dist/nte-zhengtutandang.okscript \
  --title "v1.0.0" \
  --notes "Initial plugin release for ok-nte v1.5.9."
```

ok-nte 插件页从 GitHub 安装时，会在 Release 附件中寻找 `.zip` 或 `.okscript`，不会使用 GitHub 自动生成的源码压缩包。后续升级需同时递增 `manifest.json` 的 `version` 并创建新 Release；版本必须严格高于已安装版本。

## 4. 复刻活动后的恢复

活动复刻时，从 GitHub Release 重新安装或更新本插件即可，无需改动 ok-nte 宿主文件。
