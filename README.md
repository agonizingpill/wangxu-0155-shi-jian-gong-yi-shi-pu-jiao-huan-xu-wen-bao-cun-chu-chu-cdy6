# 食笺 · 公益食谱交换的续问与保存出处

城市公益食谱投稿、交换刊授权及普通保存说明经在线校验后生成可逐句核对原刊页码并可随授权撤销的多轮回答。主要处理仅检索到题名无章节证据则澄清，撤回投稿授权后不再返回节录文本。

## 启动和演示

```sh
python3 -m app demo
python3 -m app seed
python3 -m app commands --role operator
python3 -m app call search-titles --role viewer --body '{"dialog":"dialog7","collection":"spring","visitor":"observer","day":22,"phrase":"lemon noodle","scope":"excerpt"}'
python3 -m unittest -q
```

Docker 启动使用 `docker compose up -d --build --wait`。Gateway 监听 `http://127.0.0.1:19914`，可用 `GET /health` 探测。`SERVICE_PORT` 可覆盖端口，`SERVICE_DATABASE` 可覆盖本地 SQLite 路径。`./data/service.sqlite3` 为默认本地文件。结束时运行 `docker compose down`；仅需清除本地状态时追加 `-v`。

HTTP 先 `POST /session` 取得短期令牌，然后将 JSON 发送给 `POST /commands/<命令>`。角色和本地演示口令对应 `admin/admin-demo`、`operator/operator-demo`、`viewer/viewer-demo`。详细 HTTP 协议见 [接口说明](docs/http.md)，通用配置见 [.env.example](.env.example)。

## 业务操作

- 三角色均可用 `collection-record`、`club-booklets`、`language-booklets`、`topic-match`、`club-coverage`、`club-supply`、`pickup-record`、`recipe-sources`、`publication-page`、`citation-sections`、`publisher-coverage`、`recipe-excerpt-metadata`、`dialog-record`、`search-titles`、`answer-followup`。
- 操作员和管理员可用 `editor-columns`、`held-collections`、`stall-pickup`、`submit-recipe`、`recipe-record`、`booklet-recipes`、`author-recipes`、`small-portions`、`culinary-topics`、`withdrawn-recipes`、`search-recipe-titles`、`license-record`、`permission-history`、`contributor-grants`、`active-excerpt`、`license-types`、`expiring-rights`、`file-note`、`note-record`、`deleted-sections`、`start-search`、`collection-sessions`、`dialog-resolution`、`answer-citations`、`expired-sessions`、`visitor-context`。
- 管理员专用 `open-collection`、`hold-collection`、`withdraw-recipe`、`grant-sharing`、`revoked-licenses`、`revoke-license`、`remove-note`。

[值班交接](docs/shift.md)列出工作流、业务规则和故障分支。实例数据放在 `fixtures/day.json`，业务处理位于 `domain/`，`runtime/` 提供本地 HTTP、授权、审计与 SQLite WAL，`tests/` 包含回归测试。

## 运行环境

使用 Python 3.11.2 标准库及 SQLite WAL。Compose 启动 API、Gateway、Worker、存储健康检查和审计五个服务，共用名为 `state` 的持久化卷。自带 `unittest` 测试套件，也可用环境已有的 `pytest -q` 执行。许可见 [MIT LICENSE](LICENSE)。
