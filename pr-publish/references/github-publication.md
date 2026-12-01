# GitHub 发布操作参考

## 保存和检查

使用 `gh api repos/{owner}/{repo}/pulls/{number}` 保存完整 JSON，另存原 body 字节及 SHA256。解析 head 的 `repo.full_name`、`ref`、`sha` 和 base，不能假设 PR 分支位于 upstream 仓库。证据仓库另记其默认分支、目标 ref 和树。

使用仓库贡献模板和实际现状；不要执行历史会话中的固定 PR 编号、Release ID、资产数量或旧正文生成器。首次读取成功后再比较当前与候选版本。

## 正文请求

通过程序将 UTF-8 候选文件读入 `{"body": text}`，写入本次 session 下的请求 JSON；再用 `gh api --method PATCH repos/{owner}/{repo}/pulls/{number} --input <request.json>`。需要创建 PR 时按本次授权使用 `gh pr create --body-file <body.md>` 及实际 base/head。

发送前再次保存 live body/head，检查批准的 diff 仍适用；请求只包含本次获准字段。回读并比较正文，保留 API 原文和比较结果。GitHub 可能使用 CRLF；比较时记录换行归一策略，同时保留原始响应，不能据此忽略其他内容变化。

正文 API 没有可靠的 CAS。读取后出现他人变更时保存双方原文，按本次已授权的追加或修改边界合并；涉及新的删除/修改先确认，避免用回滚覆盖别人的正文。

## 资产与 Release

查询已有 Release 和资产的 ID、状态、size、digest、URL。按 tag 查询不到 draft 时列举 releases 找到真实 ID；不要因 404 就重复创建。使用新 tag 或新资产名称，复用同名资产前核验实际内容一致。

上传新文件可使用 `gh release upload <tag> <file> --repo <owner/repo>`，不使用 `--clobber`。创建/发布 Release 和调整 draft 状态只按本次明确授权执行。

上传后查询服务端 digest/size；digest 不可用时完整下载至新临时文件并计算 SHA256。以普通读者身份验证公开链接，登录状态或 API 管理权限不等于公开可访问。

逐包检查实际成员与复现依赖，保留源码身份、启动参数、模型/输入、日志、原张量/媒体及比较工具。原始视频下载不完整时先验证 size/hash 和完整解码；静态图仅作为配对预览，不能替代原视频或精度计算。

## 渲染和播放

优先使用 GitHub 的编辑预览或实际页面。需要辅助渲染时，使用 `POST /markdown` 的 `mode: "gfm"`、正确仓库 `context` 和候选 `text`，检查返回 HTML；该接口的覆盖范围不保证与实际 PR 数学或媒体渲染完全相同。

使用浏览器检查图片加载与视频实际播放，记录目标 URL、观察及检查时间。外链不提供内嵌播放器时提供清晰的播放/下载入口及必要可见对比，并验证实际入口；不要把“缩略图显示”写成“视频播放通过”。

正文中的非英文实际 prompt 给出标注为 English rendering 的译文，原始 request 文件与实验不变。检查未批准的旧正文非英文问题时，提出最小翻译 diff，不自行翻译替换。

## 分支更新

正常推送以 fast-forward 保留远端提交；受验 rebase 的推送需要时使用 `git push --force-with-lease=<branch>:<observed SHA> <remote> <local ref>:<branch>`。先验证实际 remote 与 ref；lease 拒绝后重新读取并处理远端变化。

大证据仓库只更新少量技能/文档时，可使用 Git Data API：读取目标 ref 及 commit/tree，创建所需 blobs；以该树作为 `base_tree` 创建增量 tree；创建以观察 commit 为 parent 的 commit；用 `force: false` 更新 ref。更新拒绝后重新读取并检查目标文件，不能强制覆盖或重复应用过期修改。不要从空树重建仓库而丢掉旧证据。

发布后检查目标路径的实际 blob 与本地字节/hash 一致，所有范围外 tree 条目保留。记录 commit URL、parent、tree、目标路径和发布回执；不要把文件更新成功当作相关 PR 的 CI 或 NPU 验证通过。
