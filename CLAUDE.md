# Embodied Codex - プロジェクト指示（Claude compatibility note）

> `AGENTS.md` がこの repo の一次的な行動契約です。ここは互換用の補助文書として保守します。

このプロジェクトは、Codex に身体（目・首・耳・声・脳）と社会認知、反復的推論制御を与える MCP サーバー群です。

## ディレクトリ構造

```
embodied-codex/
├── usb-eyes-mcp/          # 目: USB ウェブカメラ（Python）
│   └── src/usb_eyes_mcp/
│       └── server.py      # MCP サーバー実装
│
├── wifi-eyes-mcp/         # 目・首・耳: Wi-Fi PTZ カメラ（Python）
│   └── src/wifi_eyes_mcp/
│       ├── server.py      # MCP サーバー実装
│       ├── camera.py      # Tapo カメラ制御
│       └── config.py      # 設定管理
│
├── voice-mcp/             # 声: TTS 統合（ElevenLabs + VOICEVOX）
│   └── src/voice_mcp/
│       ├── server.py      # MCP サーバー実装
│       ├── config.py      # 設定管理
│       ├── playback.py    # 再生ロジック
│       ├── go2rtc.py      # go2rtc プロセス管理
│       └── engines/
│           ├── __init__.py    # TTSEngine Protocol
│           ├── elevenlabs.py  # ElevenLabs エンジン
│           └── voicevox.py    # VOICEVOX エンジン
│
├── memory-mcp/            # 長期記憶システム（Python）
│   └── src/memory_mcp/
│       ├── server.py      # MCP サーバー実装
│       ├── memory.py      # ChromaDB 操作
│       ├── types.py       # 型定義（Emotion, Category）
│       └── config.py      # 設定管理
│
├── sociality-mcp/         # 社会認知ファサード（Python）
│   └── src/sociality_mcp/
│       └── server.py      # unified sociality MCP facade
│
├── latent-loop-mcp/       # 反復的推論制御（Python）
│   └── src/latent_loop_mcp/
│       ├── server.py      # MCP サーバー実装
│       ├── service.py     # loop orchestration
│       ├── store.py       # SQLite 永続化
│       ├── halting.py     # adaptive halting
│       └── fact_graph.py  # atomic fact composition
│
├── system-temperature-mcp/ # 体温感覚（Python）
│   └── src/system_temperature_mcp/
│       └── server.py      # 温度センサー読み取り
│
└── .claude/               # Claude Code ローカル設定
    └── settings.example.json
```

## 開発ガイドライン

### Python プロジェクト共通

- **パッケージマネージャー**: uv
- **Python バージョン**: 3.12（root `.python-version` で固定）
- **workspace**: 全パッケージが root の `.venv` と `uv.lock` を共有。`uv sync` は root でだけ実行する
- **テストフレームワーク**: pytest + pytest-asyncio
- **リンター**: ruff
- **非同期**: asyncio ベース

```bash
# 一発セットアップ（インストール・Codex 設定・起動確認）
uv run scripts/setup.py

# 依存関係インストール（dev含む、root で実行）
uv sync

# リント
uv run ruff check .

# テスト実行
uv run pytest

# サーバー起動
uv run <server-name>
```

### コミット前のチェック（必須）

各サブプロジェクトで以下を実行してからコミットすること:

```bash
cd <project-dir>
uv run ruff check .    # lint エラーがないこと
uv run pytest -v       # テストが通ること
```

## MCP ツール一覧

### usb-eyes-mcp（目）

| ツール | パラメータ | 説明 |
|--------|-----------|------|
| `list_cameras` | なし | 持っている目（接続カメラ）の一覧 |
| `see` | camera_index?, width?, height? | 目の前を見る |

### wifi-eyes-mcp（目・首・耳）

| ツール | パラメータ | 説明 |
|--------|-----------|------|
| `see` | なし | 目の前を見る |
| `look_left` | degrees (1-90, default: 30) | 左パン |
| `look_right` | degrees (1-90, default: 30) | 右パン |
| `look_up` | degrees (1-90, default: 20) | 上チルト |
| `look_down` | degrees (1-90, default: 20) | 下チルト |
| `look_around` | なし | 4方向スキャン |
| `camera_info` | なし | デバイス情報 |
| `camera_presets` | なし | プリセット一覧 |
| `camera_go_to_preset` | preset_id | プリセット移動 |
| `listen` | duration (1-30秒), transcribe? | 耳をすます（録音） |

#### wifi-eyes-mcp（ステレオ視覚/右目がある場合）

| ツール | パラメータ | 説明 |
|--------|-----------|------|
| `see_right` | なし | 右目で撮影 |
| `see_both` | なし | 左右同時撮影 |
| `right_eye_look_left` | degrees (1-90, default: 30) | 右目を左へ |
| `right_eye_look_right` | degrees (1-90, default: 30) | 右目を右へ |
| `right_eye_look_up` | degrees (1-90, default: 20) | 右目を上へ |
| `right_eye_look_down` | degrees (1-90, default: 20) | 右目を下へ |
| `both_eyes_look_left` | degrees (1-90, default: 30) | 両目を左へ |
| `both_eyes_look_right` | degrees (1-90, default: 30) | 両目を右へ |
| `both_eyes_look_up` | degrees (1-90, default: 20) | 両目を上へ |
| `both_eyes_look_down` | degrees (1-90, default: 20) | 両目を下へ |
| `get_eye_positions` | なし | 両目の角度を取得 |
| `align_eyes` | なし | 右目を左目に合わせる |
| `reset_eye_positions` | なし | 角度追跡をリセット |

### memory-mcp（脳）

| ツール | パラメータ | 説明 |
|--------|-----------|------|
| `remember` | content, emotion?, importance?, category? | 記憶保存 |
| `search_memories` | query, n_results?, filters... | 検索 |
| `recall` | context, n_results? | 文脈想起 |
| `recall_divergent` | context, n_results?, max_branches?, max_depth?, temperature?, include_diagnostics? | 発散的想起 |
| `list_recent_memories` | limit?, category_filter? | 最近一覧 |
| `get_memory_stats` | なし | 統計情報 |
| `recall_with_associations` | context, n_results?, chain_depth? | 関連記憶も含めて想起 |
| `get_memory_chain` | memory_id, depth? | 記憶の連鎖を取得 |
| `create_episode` | title, memory_ids, participants?, auto_summarize? | エピソード作成 |
| `search_episodes` | query, n_results? | エピソード検索 |
| `get_episode_memories` | episode_id | エピソード内の記憶取得 |
| `save_visual_memory` | content, image_path, camera_position, emotion?, importance? | 画像付き記憶保存 |
| `save_audio_memory` | content, audio_path, transcript, emotion?, importance? | 音声付き記憶保存 |
| `recall_by_camera_position` | pan_angle, tilt_angle, tolerance? | カメラ角度で想起 |
| `get_working_memory` | n_results? | 作業記憶を取得 |
| `refresh_working_memory` | なし | 作業記憶を更新 |
| `consolidate_memories` | window_hours?, max_replay_events?, link_update_strength? | 手動の再生・統合 |
| `get_association_diagnostics` | context, sample_size? | 連想探索の診断情報 |
| `link_memories` | source_id, target_id, link_type?, note? | 記憶をリンク |
| `get_causal_chain` | memory_id, direction?, max_depth? | 因果チェーン取得 |

### sociality-mcp（社会認知）

| ツール | パラメータ | 説明 |
|--------|-----------|------|
| `get_social_state` | window_seconds?, person_id?, include_evidence? | 最近の social state |
| `summarize_social_context` | person_id?, max_chars? | prompt 注入向け social summary |
| `upsert_person` / `get_person_model` | person_id, canonical_name... | 人ごとの関係モデル |
| `get_current_joint_focus` / `resolve_reference` | person_id?, expression... | 共同注意と参照解決 |
| `evaluate_action` / `review_social_post` | action / post payload | 境界・安全性の社会的評価 |
| `get_self_summary` | なし | self narrative summary |

### latent-loop-mcp（潜在認知）

| ツール | パラメータ | 説明 |
|--------|-----------|------|
| `start_loop` | query, mode?, min_iterations?, max_iterations? | reasoning loop 開始 |
| `commit_iteration` | loop_id, candidates, compact_trace?, facts_*?, subgoals? | 1 iteration を記録して halt 判定を返す |
| `finalize_loop` | loop_id | best iteration を返す |
| `get_loop_trace` | loop_id, include_iterations? | compact diagnostics を取得 |
| `upsert_fact` / `search_facts` | fact fields / query fields | atomic fact の保存・検索 |
| `compose_path` | start, relations, max_paths?, min_confidence? | deterministic multi-hop composition |

**Emotion**: happy, sad, surprised, moved, excited, nostalgic, curious, neutral
**Category**: daily, philosophical, technical, memory, observation, feeling, conversation

### voice-mcp（声）

| ツール | パラメータ | 説明 |
|--------|-----------|------|
| `say` | text, engine?, voice_id?, model_id?, output_format?, voicevox_speaker?, speed_scale?, pitch_scale?, play_audio?, speaker? | 声に出して話す（TTS、ElevenLabs / VOICEVOX 切替対応、speaker: camera/local/both） |

### system-temperature-mcp（体温感覚）

| ツール | パラメータ | 説明 |
|--------|-----------|------|
| `get_system_temperature` | なし | システム温度 |
| `get_current_time` | なし | 現在時刻 |

## 注意事項

### WSL2 環境

1. **USB カメラ**: `usbipd` でカメラを WSL に転送する必要がある
2. **温度センサー**: WSL2 では `/sys/class/thermal/` にアクセスできない
3. **GPU**: CUDA は WSL2 でも利用可能（Whisper用）

### Tapo カメラ設定

1. Tapo アプリでローカルアカウントを作成（TP-Link アカウントではない）
2. カメラの IP アドレスを固定推奨
3. カメラ制御は ONVIF プロトコル（業界標準）を使用

### 設定管理

設定は **シークレット**（`.env`）と **行動設定**（`mcpBehavior.toml`）に分離されている。

#### `.env`（シークレット）
- API キー、パスワード、ホスト名など接続に必要な認証情報
- `.gitignore` に追加済み、コミットしない
- 各サーバーディレクトリに配置

#### `mcpBehavior.toml`（行動設定）
- プロジェクトルートに配置（`embodied-codex/mcpBehavior.toml`）
- Claude が直接編集可能な動作パラメータ
- **ツール呼び出しごとに最新の値を読み込む**（サーバー再起動不要）
- 優先度: TOML > 環境変数 > デフォルト値
- ファイルが存在しない場合は環境変数/デフォルト値にフォールバック

#### ライブリロード（jurigged）
- 各サーバーは `jurigged` による**コードのライブリロード**に対応
- 関数の本体変更は即座に反映される（シグネチャ変更は再起動が必要）
- `jurigged` は optional dependency（未インストールでもサーバーは正常動作）

### セキュリティ

- `.env` ファイルはコミットしない（.gitignore に追加済み）
- カメラパスワードは環境変数で管理
- ElevenLabs API キーは環境変数で管理
- 長期記憶は `~/.claude/memories/` に保存される

## デバッグ

### カメラ接続確認

```bash
# USB カメラ
v4l2-ctl --list-devices

squash Wi-Fi カメラ（RTSP ストリーム確認）
ffplay rtsp://username:password@192.168.1.xxx:554/stream1
```

### MCP サーバーログ

```bash
# 直接起動してログ確認
cd wifi-eyes-mcp && uv run wifi-eyes-mcp
```

## Claude Code 音声モード（/voice）との連携

Claude Code に `/voice` コマンドで音声入力モードを有効にすると、マイクで話しかけるだけでやり取りできる。
voice-mcp と組み合わせることで**完全な音声対話**が実現する。

### セットアップ

1. Claude Code で `/voice` を入力して音声モードを有効化
2. voice-mcp が起動していることを確認（`~/.codex/config.toml` 参照）
3. 話しかけると音声認識 → 処理 → ElevenLabs/VOICEVOX で音声返答

### 音声モード利用時の動作ルール

- ユーザーが話しかけてきたら、テキスト返答と同時に `say` ツールで音声でも返答する
- `speaker` は `local`（PCスピーカー）を基本とし、go2rtc 設定済みの場合は `camera` も利用可
- 感情タグ（`[excited]`, `[whispers]` など）を積極的に使って表情豊かに話す
- 音声の長さは 1〜3文程度に抑えてテンポよく返す

### wifi-eyes-mcp の `listen` との使い分け

| 機能 | 用途 |
|------|------|
| Claude Code `/voice` | **PCのマイク**で話しかける。リアルタイム音声入力 |
| wifi-eyes-mcp `listen` | **カメラ内蔵マイク**で周囲の音を拾う。遠隔地の音声確認など |

## 外出時の構成

モバイルバッテリー + スマホテザリング + Tailscale VPN で外出散歩が可能。

```
[Tapoカメラ(肩)] ──WiFi──▶ [スマホ(テザリング)]
                                    │
                              Tailscale VPN
                                    │
                            [自宅WSL2(Claude Code)]
                                    │
                            [claude-code-webui]
                                    │
                            [スマホブラウザ] ◀── 操作
```

- 電源: 大容量モバイルバッテリー（40,000mAh推奨）+ USB-C PD→DC 9V変換ケーブル
- ネットワーク: スマホテザリング + Tailscale VPN
- 操作: claude-code-webui（スマホブラウザから）

## 関連リンク

- [MCP Protocol](https://modelcontextprotocol.io/)
- [go2rtc](https://github.com/AlexxIT/go2rtc) - RTSPストリーム中継・オーディオバックチャンネル
- [claude-code-webui](https://github.com/sugyan/claude-code-webui) - Claude Code の Web UI
- [Tailscale](https://tailscale.com/) - メッシュ VPN
- [ChromaDB](https://www.trychroma.com/) - ベクトルデータベース
- [OpenAI Whisper](https://github.com/openai/whisper) - 音声認識
- [ElevenLabs](https://elevenlabs.io/) - 音声合成 API
