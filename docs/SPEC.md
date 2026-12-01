# 地方新闻字幕增量索引 · 业务规格

广播资料编辑提交节目字幕更正事件。按发布时钟回放字幕更正和撤稿，建立仅包含可播版本的带位置倒排索引，核验发布水位。

最终输出为可切换的节目倒排快照。决策状态以 `result.decision` 为准，`stages` 按计算顺序保留输入与结果摘要。

## 决策阶段

### `submission_clock`

冻结入库水位和播出生效时间，记录尚未对旧快照可见的事件数。

输入字段 `events`（rows）、`as_of`（int）。

可复算核对项 `future_caption_count`、`visible_captions.1.rev`。

### `caption_revisions`

按节目和修订号合并，修订号冲突时隔离节目并保留撤销证据。

输入字段 `visible_captions`（rows）。

可复算核对项 `active_captions.0.text`、`revision_conflicts`。

### `broadcast_terms`

分词用原始 Unicode 词段位置。对每个词段单独兼容归一，位置保持在原字幕。

输入字段 `active_captions`（rows）、`stop_terms`（words）。

可复算核对项 `word_streams.1.terms.1.ordinal`、`word_streams.1.terms.1.start`。

### `program_postings`

构造有位置倒排和可重现的文档统计。词表规则更改会使旧指纹失效。

输入字段 `word_streams`（rows）、`stop_terms`（words）。

可复算核对项 `broadcast_index.供水.df`、`broadcast_index.供水.postings.NB-721.1`。

### `snapshot_promote`

上线闸按强制检索词、节目覆盖和不一致修订检验快照。

输入字段 `broadcast_index`（obj）、`broadcast_docs`（obj）、`index_sha`（str）、`must_retain`（words）、`required_programs`（words）、`minimum_documents`（int）、`revision_conflicts`（words）。

可复算核对项 `decision`、`document_count`。

## 单据与核对

`rows` 是由对象组成的数组，`obj` 是键值对象，`words` 是字符串数组，`ints` 是整数数组。数值须有限。快照中的后续字段由前序模块派生。

单据时点使用业务输入约定的分钟或日序，具体单位见阶段规则。运行指纹以按键排序的 UTF-8 JSON 计算 SHA-256。相同单据与策略重跑生成同一指纹。

下游动作由 `result.handoff` 记录。业务状态与请求错误分别处理。字段缺失或无效返回 422。有效单据依据模块输出给出签发、冻结、转派或保留证据的结论。
