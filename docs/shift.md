# 食笺 · 公益食谱交换的续问与保存出处值班交接

上游提供城市公益食谱投稿、交换刊授权及普通保存说明，下游采用可逐句核对原刊页码并可随授权撤销的多轮回答。

仅检索到题名无章节证据则澄清，撤回投稿授权后不再返回节录文本。在线计算依据为题名词项重合相关性、明确章节检索、当前许可和文段出处引用。

## 模块和业务规则

- 公益食谱交换刊。以交换刊归属、主题和语言开展来源归档，交换会暂停后不发布新答复。
- 投稿食谱与出处。食谱按投稿作者和交换刊记录人数、菜名及主题。改名或撤稿不沿用旧版会话。
- 投稿授权条款。作者单独授予题名或节录范围和时间；撤销并不抹去旧引用的证据链，但阻止继续显示文本。
- 分章节来源片段。维护普通食谱的配料、保存、署名和供餐片段，文本引用保留对应原册页；查找只选择当前获准版本。
- 多轮查找与返引答复。首轮食谱检索建立候选主题，续问限定出处段落并固定版次。权限撤回和段落修订立即使历史答复不可复显；无足够证据则返回澄清。

## 使用演示记录走完整班次

1. `search-titles`（viewer）提交 `{"dialog": "dialog7", "collection": "spring", "visitor": "observer", "day": 22, "phrase": "lemon noodle", "scope": "excerpt"}`。响应状态 200，核对 `{}`。
2. `start-search`（operator）提交 `{"dialog": "dialog7", "collection": "spring", "visitor": "observer", "day": 22, "phrase": "lemon noodle", "scope": "excerpt"}`。响应状态 200，核对 `{"dialog": "dialog7"}`。
3. `answer-followup`（operator）提交 `{"dialog": "dialog7", "turn": "turn1", "kind": "storage", "day": 22}`。响应状态 200，核对 `{"state": "cited"}`。
4. `revoke-license`（admin）提交 `{"license_key": "permission1", "revision": 1}`。响应状态 200，核对 `{"revision": 2}`。
5. `answer-followup`（operator）提交 `{"dialog": "dialog7", "turn": "turn2", "kind": "storage", "day": 23}`。响应状态 200，核对 `{"reason": "context_revoked", "answer": null}`。

## 流动书摊取书

每场书摊只去一家社团，一次带齐该社当天可展的交换刊。

- 可展条件：刊仍在交流（`collections.state='sharing'`）、书仍在社里（没被别的场次借走）、该刊至少有一篇在刊投稿在取书当天处于获准的节录授权内。尚未收稿的空刊不会增加可展册数。
- 选社顺序：先比可展册数（多一本就能多借给一户），再比这些投稿覆盖的不同菜系数（菜系多，读者能翻到的做法也多），最后按社名排序保证确定。
- 供刊查询：`club-supply`（或 `club-coverage`）传 `{"day":22,"language":"zh"}` 返回各社可展册数、刊号、菜系与推荐取书社团。`language` 缺省为 `zh`。
- 取书：`club-supply` 或 `stall-pickup` 传 `{"session":"stall-am","day":22}`。同一场次重试返回原来那批，不会重复借刊；两场同时提交会各自领到互不重叠的刊号，只剩一家有书时一场拿齐、另一场返回 `state:"shortage"`。
- 回查：`pickup-record` 传 `{"session":"stall-am"}` 返回该场取书社团、刊号和投稿菜系。
