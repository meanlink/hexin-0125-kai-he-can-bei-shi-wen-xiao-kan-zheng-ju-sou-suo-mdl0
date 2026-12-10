# 楷核 · 残碑释文校勘证据搜索

青垆旧刻小组整理一批民间碑拓。主编为待补字格开校勘单，把有明确母本、页格及光照质量的候选提交双人审读。衍生拓本只算同一份证据。

## 启动

```sh
python3 -m app demo
python3 -m unittest -q
docker compose up --build --wait
```

API 默认监听 `127.0.0.1:19834`。本地 CLI 操作通过 `python3 -m app commands --role operator` 查看。
服务端使用 Python 3.11.2 标准库。SQLite 持久化、HTTP 调用、权限及备份流程见 [运行文档](docs/operating.md)。
演示账号及登录方式见 [角色说明](docs/roles.md)。

## 业务记录

- **原碑版面**。以碑面板组约束行列坐标，隔离原碑会暂停所有校勘票。。写入 `register-plate`，查询 `list-plate`，操作 `plate-grid`, `hold-plate`。
- **拓片母本**。母本编号用于排除重拓产生的重复票数。召回立即影响证据资格。。写入 `log-rubbing`，查询 `list-copy`，操作 `rubbing-lineage`, `recall-rubbing`。
- **审读字形**。读字位置受原碑与本件拓片同时约束，镜像和低置信标注置为人工复核。。写入 `enter-transcription`，查询 `list-reading`，操作 `verify-glyph-cell`。
- **残字校勘位**。按残字掩码过滤，按质量乘置信度排序，每个母本只保留一条最可信审读。。写入 `open-glyph-ticket`，查询 `list-ticket`，操作 `glyph-evidence-shortlist`。
- **双人校订票**。独立母本不足时保留人工复核。多数与分歧均显式列出。。写入 `file-glyph-review`，查询 `list-verdict`，操作 `print-glyph-review`。

## CLI 示例

```sh
python3 -m app seed
python3 -m app call rubbing-lineage --role viewer --body '{"record_id": "R-P4"}'
python3 -m app call print-glyph-review --role viewer --body '{"record_id": "V-17"}'
python3 -m app call recall-rubbing --role admin --body '{"record_id": "R-T2", "expected": 1}'
python3 -m app call print-glyph-review --role viewer --body '{"record_id": "V-17"}'
```

示例记录和验证命令在 `fixtures/`、`tests/`。授权边界和动作返回的记录版次均可从 HTTP 响应核查。
