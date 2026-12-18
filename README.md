# FlipBelt Personal Plugin Marketplace

面向 ChatGPT/Codex 桌面客户端个人空间的独立插件市场，包含 **FlipBelt Product Intelligence（个人）** 与 **FlipBelt AI 资产中心（个人）**。两个插件都安装 Skills，各自服务均须由本人独立授权；AI 资产中心 0.2.0 另带远程 MCP 配置。

## AI 资产中心安装与连接

添加下方个人市场后，安装 **FlipBelt AI 资产中心（个人）**（`flipbelt-ai-asset-center-personal`），即可使用登记器和孵化器两项引导能力。

资产插件 **0.2.0** 包含 `.mcp.json` 和宿主 manifest 引用，入口为 `https://jtzhzt.flipbeltchina.com/mcp`。安装后在宿主连接设置中完成本人 OAuth；若客户端未加载插件的 MCP 声明，可单独添加同一 Streamable HTTP 地址。已有同名且地址正确的 `flipbelt-ai-assets` 时复用该连接。服务实现提供 13 种业务工具，可见目录随授权 scope 过滤。依赖与操作边界见 [CONNECTORS.md](plugins/flipbelt-ai-asset-center-personal/CONNECTORS.md)。

2026-10-16 已完成测试环境到正式环境发布，并独立核对公网静态文件、ready、OAuth 元数据、匿名授权挑战和同意页安全头；发布代码固定为 [210b85f](https://github.com/FlipBelt/Digital-Asset-Management-Space/commit/210b85f7f947914e98ad9fd3a1ea1799a8f6f5c9)。真实宿主安装、本人 OAuth 和登记闭环仍待验收，团队 App 绑定与千问 OAuth 也须分别完成。缺少资产工具或授权失败时继续整理私有材料，不声称已保存或登记。

此包不包含 Workspace App 引用、连接器或后端源码；Product Intelligence 的 Knowledge 服务配置保持独立。两项 Skill 的项目来源、工作树状态及摘要见插件自己的 [SOURCE-PROVENANCE.json](plugins/flipbelt-ai-asset-center-personal/SOURCE-PROVENANCE.json)。旧版 Windows 本机 16 工具 stdio 适配器仍是单独配置的兼容路径，不用于远程 OAuth。

## Product Intelligence 安装

1. 打开 ChatGPT 桌面客户端，进入个人空间的 **Codex → 插件**。
2. 点击 **添加插件市场**。
3. 按下面内容填写：

   - 来源：`https://github.com/J21NIANYI/flipbelt-personal-marketplace.git`
   - Git 引用：`main`
   - 稀疏路径：留空

4. 添加后打开 **FlipBelt Personal**。
5. 安装 **FlipBelt Product Intelligence（个人）**。
6. 打开 **设置 → MCP 服务器 → 添加服务器**，选择 **Streamable HTTP**，名称填 `flipbelt-kb`，URL 填 `https://wiki.flipbeltchina.com/mcp`，然后保存。
7. 重启 Codex，在 MCP 服务器列表中找到 `flipbelt-kb`，点击“进行身份验证”；由本人完成钉钉登录，组织选择“飞途行远”。
8. 授权完成后完全新建一个 Codex 任务，再测试知识检索、页面读取和素材读取。

图形界面是首选路径，不需要安装 Codex CLI。插件只提供专家能力，不会自动创建或替换 MCP；同名且 URL 正确的 `flipbelt-kb` 已存在时，不要重复添加，只需重新认证。

只有图形界面没有认证入口时才使用 CLI 兜底：

```bash
codex mcp login flipbelt-kb --oauth-client-registration cimd
```

不要附加自定义 `--scopes`，也不要分享浏览器授权地址、`state`、`code`、Token、Cookie 或密钥。

## Grok Build 安装

> 本节适用于 Grok Build 客户端或 CLI，不适用于 grok.com 网页端 Connector。

Grok 市场继续仅分发 Product Intelligence；AI 资产中心本次仅加入 Codex 市场。

1. 安装并登录 Grok Build。
2. 在终端执行：

   ```bash
   grok plugin marketplace add J21NIANYI/flipbelt-personal-marketplace
   grok plugin install flipbelt-product-intelligence-personal --trust
   ```

3. 按 Grok Build 当前界面或文档单独添加 Streamable HTTP MCP：名称 `flipbelt-kb`，URL `https://wiki.flipbeltchina.com/mcp`。
4. 启动 Grok Build，输入 `/mcps` 打开 MCP 面板，找到 `flipbelt-kb` 并按提示完成身份验证；钉钉组织选择“飞途行远”。
5. 授权完成后新建会话，依次验证知识检索、页面读取和素材读取。

如果插件或 MCP 没有出现，先执行：

```bash
grok plugin marketplace update
grok inspect
grok mcp doctor flipbelt-kb
```

Grok Build 与 Codex 共用同一个专家插件目录和根 MCP 地址，但 MCP 都由用户分别添加；两端保存独立的安装状态与 OAuth 凭据，不共享登录令牌。

## 与团队仓的区别

- 团队 Workspace 继续使用 `J21NIANYI/flipbelt-plugin-marketplace`，本仓不会替换或更新它。
- 本仓不引用团队 Workspace App；Product Intelligence 单独连接 `https://wiki.flipbeltchina.com/mcp`，AI 资产中心 0.2.0 内置指向 `https://jtzhzt.flipbeltchina.com/mcp` 的远程 MCP 配置。
- 每位用户分别完成所需服务的本人授权；插件不会共享账号、令牌或权限。
- Codex 与 Grok Build 使用并列的市场清单；Product Intelligence 条目指向同一个个人插件目录，不复制第二套专家能力。Codex 另含 AI 资产中心，Grok 条目保持原有单项。

## 安全边界

- 仓库不包含产品知识正文、员工数据、Token、密钥、部署脚本或生产配置。
- Product Intelligence 只允许使用 FlipBelt Knowledge 的三个只读工具。AI 资产中心远程连接按本人授权 scope 提供最多 13 种业务工具；写入须遵守幂等、私有草稿和本人对确切版本的网页确认规则。远程附件仅接受获授权文件的内容，不接受服务器文件路径。
- GitHub 仓库公开只代表安装清单可读取，不授予业务访问权限；Knowledge 仍按钉钉员工目录和 ACL 失败关闭，资产中心按服务端验证的本人身份与权限执行。

## 来源基线

Product Intelligence 的 `shared/` 与 `skills/` 从本地唯一真源 `flipbelt-product-intelligence@f9c3f95adc15c40f6ae3873f1e475ab3b080a868` 单向同步，源版本为 `0.5.0`。本仓只改变个人插件名、分发 SemVer、Skills-only Marketplace 清单、公开说明和验证适配，不从团队公开仓复制专家行为；完整来源与同步树摘要见 `SOURCE-PROVENANCE.json`。

AI 资产中心 0.2.0 从 [Digital Asset Management Space@210b85f](https://github.com/FlipBelt/Digital-Asset-Management-Space/tree/210b85f7f947914e98ad9fd3a1ea1799a8f6f5c9) 的干净提交生成，登记器、孵化器的六个技能文件逐字节复制。该插件的来源记录独立于 Product Intelligence，包内候选与验证字段不替代部署或真实宿主验收回执。
