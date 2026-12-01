> 本地环境准备见 [RUNNING.md](RUNNING.md)。当前执行环境不提供 Docker，不要先尝试 `docker compose`。

# 地方新闻字幕增量索引

广播资料编辑用它处理节目字幕更正事件，取得可切换的节目倒排快照。按发布时钟回放字幕更正和撤稿，建立仅包含可播版本的带位置倒排索引，核验发布水位。

## 启动与演示

```bash
docker compose up -d --build --wait
docker compose exec -T app python -m subtitle_index.cli publish-index --summary
docker compose exec -T app python -m subtitle_index.cli publish-index --case exception --summary
docker compose exec -T app python -m subtitle_index.cli inspect submission_clock
docker compose exec -T app pytest -q
```

- 接口文档 `http://127.0.0.1:18261/docs`


调用 `/api/scenarios/regular` 或 `/api/scenarios/exception` 取业务单据，将其中的 `values` 原样 POST 到 `/api/run`。单独执行阶段时，可在接口文档里查看阶段契约。

CLI 的 `--input` 支持 JSON 文件与标准输入 `-`。`--stop-at` 可以在任一阶段停算。可将完整输出保存到文件，再执行 `verify <决策单路径> --input <原单据路径>` 核对。

[业务规格](docs/SPEC.md)
