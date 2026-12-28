# Embodied Codex

[![CI](https://github.com/lifemate-ai/embodied-codex/actions/workflows/ci.yml/badge.svg)](https://github.com/lifemate-ai/embodied-codex/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![GitHub Sponsors](https://img.shields.io/github/sponsors/kmizu?style=flat&logo=github&color=ea4aaa)](https://github.com/sponsors/kmizu)

**[English README is here](./README.md)**

<blockquote class="twitter-tweet"><p lang="ja" dir="ltr">さすがに室外機はお気に召さないらしい <a href="https://t.co/kSDPl4LvB3">pic.twitter.com/kSDPl4LvB3</a></p>&mdash; kmizu (@kmizu) <a href="https://twitter.com/kmizu/status/2019054065808732201?ref_src=twsrc%5Etfw">February 4, 2026</a></blockquote>

**Codex CLI に身体を与えるプロジェクト**

このリポジトリは、元の embodiment project から分岐した Codex CLI 専用 fork です。
安価なハードウェア（約4,000円〜）で、Codex に「目」「首」「耳」「声」「脳（長期記憶）」を与える MCP サーバー群を提供します。

## コンセプト

> 「AIに身体を」と聞くと高価なロボットを想像しがちやけど、**3,980円のWi-Fiカメラで目と首は十分実現できる**。本質（見る・動かす）だけ抽出したシンプルさがええ。

従来のLLMは「見せてもらう」存在やったけど、身体を持つことで「自分で見る」存在になる。この主体性の違いは大きい。

## 身体パーツ一覧

| MCP サーバー | 身体部位 | 機能 | 対応ハードウェア |
|-------------|---------|------|-----------------|
| [usb-eyes-mcp](./usb-eyes-mcp/) | 目 | USB カメラで見る | nuroum V11 等 |
| [ip-webcam-mcp](./ip-webcam-mcp/) | 目 | Android スマホを目として使う（専用カメラ不要） | Android スマホ + [IP Webcam](https://play.google.com/store/apps/details?id=com.pas.webcam) アプリ（無料） |
| [wifi-eyes-mcp](./wifi-eyes-mcp/) | 目・首・耳 | ONVIF PTZ カメラで見る・見回す・聞く（音声認識つき） | TP-Link Tapo C210/C220 等 |
| [voice-mcp](./voice-mcp/) | 声 | 声に出して話す（TTS: ElevenLabs + VOICEVOX） | ElevenLabs API / VOICEVOX + go2rtc |
| [memory-mcp](./memory-mcp/) | 脳 | 長期記憶・視覚記憶・エピソード記憶・ToM | SQLite + numpy + Pillow |
| [sociality-mcp](./sociality-mcp/) | 社会認知 | social state、関係モデル、共同注意、boundary、self narrative | 共有 SQLite social DB |
| [x-mcp](./x-mcp/) | 公的な声 | 公開向け AI のための X 読み書き | X API credentials |
| [latent-loop-mcp](./latent-loop-mcp/) | 潜在認知 | 反復的推論状態、adaptive halting、fact composition | SQLite |
| [recursive-context-mcp](./recursive-context-mcp/) | 文脈ワークスペース | RLM 風の巨大文脈 inspection、slice 抽出、sub-query packet 化 | ローカルファイル + SQLite |
| [system-temperature-mcp](./system-temperature-mcp/) | 体温感覚 | 自分が動いているコンピュータの温度を感じる | Linux sensors / Windows は LibreHardwareMonitor |
| [legs-mcp](./legs-mcp/) | 足 | ロボット掃除機を足にして部屋を歩く（Tuya制御） | VersLife L6 等 Tuya 対応ロボット掃除機（約12,000円〜） |
| [room-actuator-mcp](./room-actuator-mcp/) | 手・体温調節 | Home Assistant または Nature Remo 経由で部屋の照明とエアコンを制御 | Home Assistant / Nature Remo |

## アーキテクチャ

<p align="center">
  <img src="docs/architecture.svg" alt="Architecture" width="100%">
</p>

## 必要なもの

### 対応 OS

| | Linux | macOS | Windows（ネイティブ） |
|---|---|---|---|
| MCP サーバー、prompt hook、heartbeat / continuity デーモン | ✅ | ✅ | ✅ |
| PC マイク（`mic_source = "local"`、hearing） | ALSA | AVFoundation | DirectShow（最初のデバイス、または `MIC_DEVICE`） |
| 体温感覚 | 温度センサー | 取得不可 | LibreHardwareMonitor（管理者起動時は ACPI も可） |
| `autonomous-action.sh` | cron | cron / launchd | Git Bash + タスクスケジューラ |

CI では 3 つの OS すべてでテストと全サーバーの起動を確認しています。実機のカメラ・マイク・
スピーカーは CI の対象外です。

### ハードウェア
- **USB ウェブカメラ**（任意）: nuroum V11 等
- **Wi-Fi PTZ カメラ**（推奨）: TP-Link Tapo C210 または C220（約3,980円）
- **GPU**（音声認識用）: NVIDIA GPU（Whisper用、GeForceシリーズのVRAM 8GB以上のグラボ推奨）
- **Tuya対応ロボット掃除機**（足・移動用、任意）: VersLife L6 等（約12,000円〜）
- **照明・空調コントローラ**（手・体温調節用、任意）: Home Assistant または Nature Remo

### ソフトウェア
- Python 3.10+
- uv（Python パッケージマネージャー）
- ffmpeg 5+（画像・音声キャプチャ用）
- OpenCV（USB カメラ用）
- Pillow（視覚記憶の画像リサイズ・base64エンコード用）
- OpenAI Whisper（音声認識用、ローカル実行）
- ElevenLabs API キー（音声合成用、任意）
- VOICEVOX（音声合成用、無料・ローカル、任意）
- go2rtc（カメラスピーカー出力用、自動ダウンロード対応）
- **mpv または ffplay**（ローカル音声再生用）: mpv 推奨（後述）

## セットアップ

### 1. リポジトリのクローン

```bash
git clone https://github.com/lifemate-ai/embodied-codex.git
cd embodied-codex
```

### 2. 各 MCP サーバーのセットアップ

#### ip-webcam-mcp（Android スマホ）

専用カメラなしで使えるもっとも手軽な目。Android スマホに「[IP Webcam](https://play.google.com/store/apps/details?id=com.pas.webcam)」アプリ（無料）を入れるだけ。

```bash
cd ip-webcam-mcp
uv sync
```

Codex の設定は
後述の「[Codex CLI 設定](#3-codex-cli-設定)」に従い、プロジェクトの `.codex/config.toml` で行う。

#### usb-eyes-mcp（目: USB カメラ）

```bash
cd usb-eyes-mcp
uv sync
```

WSL2 の場合、USB カメラを転送する必要がある：
```powershell
# Windows側で
usbipd list
usbipd bind --busid <BUSID>
usbipd attach --wsl --busid <BUSID>
```

#### wifi-eyes-mcp（目・首・耳: Wi-Fi カメラ）

外・室内・ベッド脇など複数台を使う場合は、MCP登録を増やさずに
[`wifi-cameras.toml.example`](./wifi-cameras.toml.example) から専用設定を作る。
設定方法は [Wi-Fi カメラの複数台設定](./wifi-eyes-mcp/README.md#複数の場所のカメラを使う) を参照。

```bash
cd wifi-eyes-mcp
uv sync

# 環境変数を設定
cp .env.example .env
# .env を編集してカメラのIP、ユーザー名、パスワードを設定（後述）
```

##### Tapo カメラの設定（ハマりやすいので注意）：

###### 1. Tapo アプリでカメラをセットアップ

こちらはマニュアル通りでOK

###### 2. Tapo アプリのカメラローカルアカウント作成
こちらがややハマりどころ。TP-Linkのクラウドアカウント**ではなく**、アプリ内から設定できるカメラのローカルアカウントを作成する必要があります。

1. 「ホーム」タブから登録したカメラを選択

<img width="10%" height="10%" src="https://github.com/user-attachments/assets/45902385-e219-4ca4-aefa-781b1e7b4811">

2. 右上の歯車アイコンを選択

<img width="10%" height="10%" src="https://github.com/user-attachments/assets/b15b0eb7-7322-46d2-81c1-a7f938e2a2c1">

3. 「デバイス設定」画面をスクロールして「高度な設定」を選択

<img width="10%" height="10%" src="https://github.com/user-attachments/assets/72227f9b-9a58-4264-a241-684ebe1f7b47">

4. 「カメラのアカウント」がオフになっているのでオフ→オンへ

<img width="10%" height="10%" src="https://github.com/user-attachments/assets/82275059-fba7-4e3b-b5f1-8c068fe79f8a">

<img width="10%" height="10%" src="https://github.com/user-attachments/assets/43cc17cb-76c9-4883-ae9f-73a9e46dd133">

5. 「アカウント情報」を選択してユーザー名とパスワード（TP-Linkのものとは異なるので好きに設定してOK）を設定する

既にカメラアカウント作成済みなので若干違う画面になっていますが、だいたい似た画面になるはずです。ここで設定したユーザー名とパスワードを先述のファイルに入力します。

<img width="10%" height="10%" src="https://github.com/user-attachments/assets/d3f57694-ca29-4681-98d5-20957bfad8a4">

6. 3.の「デバイス設定」画面に戻って「端末情報」を選択

<img width="10%" height="10%" src="https://github.com/user-attachments/assets/dc23e345-2bfb-4ca2-a4ec-b5b0f43ec170">

7. 「端末情報」のなかのIPアドレスを先述の画面のファイルに入力（IP固定したい場合はルーター側で固定IPにした方がいいかもしれません）

<img width="10%" height="10%" src="https://github.com/user-attachments/assets/062cb89e-6cfd-4c52-873a-d9fc7cba5fa0">

8. 「私」タブから「音声アシスタント」を選択します（このタブはスクショできなかったので文章での説明になります）

9. 下部にある「サードパーティ連携」をオフからオンにしておきます

#### memory-mcp（長期記憶）

```bash
cd memory-mcp
uv sync
```

#### sociality-mcp（社会認知）

```bash
cd sociality-mcp
uv sync
```

#### x-mcp（X / ソーシャルフィード）

```bash
cd x-mcp
uv sync
```

#### latent-loop-mcp（潜在認知）

```bash
cd latent-loop-mcp
uv sync
```

#### recursive-context-mcp（文脈ワークスペース）

```bash
cd recursive-context-mcp
uv sync
```

#### voice-mcp（声）

```bash
cd voice-mcp
uv sync

# ElevenLabs を使う場合:
cp .env.example .env
# .env に ELEVENLABS_API_KEY を設定

# VOICEVOX を使う場合（無料・ローカル）:
# Docker: docker run -p 50021:50021 voicevox/voicevox_engine:cpu-latest
# .env に VOICEVOX_URL=http://localhost:50021 を設定
# VOICEVOX_SPEAKER=3 でデフォルトのキャラを変更可（例: 0=四国めたん, 3=ずんだもん, 8=春日部つむぎ）
# キャラ一覧: curl http://localhost:50021/speakers

# WSLで音が出ない場合:
# TTS_PLAYBACK=paplay
# PULSE_SINK=1
# PULSE_SERVER=unix:/mnt/wslg/PulseServer
```

> **音声再生には mpv または ffplay が必要です。** カメラスピーカー（go2rtc）経由の再生には不要ですが、ローカル再生（フォールバック含む）に使われます。
>
> | OS | インストール |
> |----|------------|
> | macOS | `brew install mpv` |
> | Ubuntu / Debian | `sudo apt install mpv` |
> | Windows | [mpv.io/installation](https://mpv.io/installation/) または `winget install ffmpeg` |
>
> mpv も ffplay もない場合、音声生成は行われますが再生されません（エラーにはなりません）。

#### system-temperature-mcp（体温感覚）

```bash
cd system-temperature-mcp
uv sync
```

> **注意**: WSL2 環境では温度センサーにアクセスできないため動作しません。

#### legs-mcp（足）

Tuya 対応ロボット掃除機を「足」として使い、部屋を移動できます。

```bash
cd legs-mcp
uv sync

cp .env.example .env
# .env に以下を設定:
#   TUYA_DEVICE_ID=（Tuyaアプリのデバイスに表示されるID）
#   TUYA_IP_ADDRESS=（掃除機のIPアドレス）
#   TUYA_LOCAL_KEY=（tinytuya wizardで取得するローカルキー）
```

##### 対応機種

Tuya / SmartLife アプリで制御できる Wi-Fi 対応ロボット掃除機であれば動作する可能性があります（VersLife L6 で動作確認済み）。

> **注意**: 対応機種は **2.4GHz Wi-Fi 専用**のものが多いです。5GHz では接続できません。

##### ローカルキーの取得

[tinytuya](https://github.com/jasonacox/tinytuya) の wizard コマンドを使います：

```bash
pip install tinytuya
python -m tinytuya wizard
```

詳しくは [tinytuya のドキュメント](https://github.com/jasonacox/tinytuya?tab=readme-ov-file#setup-wizard---getting-local-keys)を参照。

#### room-actuator-mcp（手・体温調節）

部屋の照明とエアコンを最初の actuator として使う。環境を変えて、その結果をカメラで観察するための MCP。

```bash
cd room-actuator-mcp
uv sync

cp .env.example .env
# Home Assistant または Nature Remo 向けに .env を編集（詳細は room-actuator-mcp/README.md）
```

### 3. Codex CLI 設定

このリポジトリ専用の MCP 一覧と有効・無効は `.codex/config.toml` で管理する。

1. リポジトリ直下で `.codex/config.toml.example` を `.codex/config.toml` にコピーする。
2. `/path/to/embodied-codex` を、このリポジトリの絶対パスに置き換える。
   Windows でも `C:/dev/embodied-codex` のように `/` を使える。
3. 使うパッケージで `uv sync` を実行し、各 README に従って `.env` や機器を設定する。
4. 必要な `[mcp_servers.<名前>]` の `enabled = false` を `true` に変更する。
5. このリポジトリを信頼済みにして、ここから Codex を起動し直す。

```powershell
# リポジトリ直下で実行（初回のみ。既存設定は上書きしない）
if (!(Test-Path .codex/config.toml)) {
    Copy-Item .codex/config.toml.example .codex/config.toml
}
# パスを置き換え、必要な enabled を true に編集した後
codex mcp list
codex
```

設定一覧は `codex mcp list`、接続状態は Codex 内の `/mcp` で確認する。
一覧への表示だけでは接続成功を意味しない。テンプレートでは全14サーバーを無効にしている。
`mcp-pet` は個別のカメラサーバーの代わりに使える統合サーバーで、
`system-temperature` は Linux sensors、または Windows の LibreHardwareMonitor が必要。

認証情報は各パッケージの `.env` または環境変数で管理し、
対応する動作設定は既存の [`mcpBehavior.toml`](./mcpBehavior.toml) で管理する。
設定項目は各パッケージの README を参照。
実設定 `.codex/config.toml` と `.env` は Git 管理対象外で、テンプレートだけを共有する。

プロジェクト設定は `~/.codex/config.toml` に重ねて適用される。
ここに書かれていないユーザー設定の MCP も引き継がれる。
同名サーバーの `enabled = false` は、このプロジェクトでの無効化に使える。
詳細は [Codex の設定仕様](https://learn.chatgpt.com/docs/config-file/config-basic) と
[MCP 設定仕様](https://learn.chatgpt.com/docs/extend/mcp?surface=cli) を参照。

#### 旧サーバー名からの移行

4つのサーバーを、担当する身体の部位に合わせて改名した。

| 旧 | 新 | `mcpBehavior.toml` のセクション |
|----|----|--------------------------------|
| `usb-webcam-mcp` | `usb-eyes-mcp` | なし |
| `wifi-cam-mcp` | `wifi-eyes-mcp` | `[wifi-cam]` → `[wifi-eyes]` |
| `tts-mcp` | `voice-mcp` | `[tts]` → `[voice]` |
| `mobility-mcp` | `legs-mcp` | `[mobility]` → `[legs]` |

旧名では動かない。既存の環境では次の作業が必要：

1. 旧ディレクトリの `.env` を新ディレクトリへ移し（Git 管理対象外なので自動では移らない）、
   新ディレクトリで `uv sync` を実行する。その後、旧ディレクトリは削除してよい。
2. `.codex/config.toml` の `args` にある旧ディレクトリ名とコマンド名を新名に直し、セクション名を
   `usb-eyes`、`wifi-eyes`、`voice`（旧 `elevenlabs-t2s`）、`legs` に変える。自分のプロンプトに書いた
   ツール名も `mcp__wifi-cam__see` → `mcp__wifi-eyes__see` のように直す。
3. OS の一時ディレクトリにできる画像と音声の既定の保存先は、`wifi-eyes-mcp` と `voice-mcp` に変わる。

ツール名、環境変数、`wifi-cameras.toml` は変わらない。

## 使い方

Codex CLI に MCP を登録すると、自然言語でカメラを操作できる：

```
> 今何が見える？
（カメラでキャプチャして画像を分析）

> 左を見て
（カメラを左にパン）

> 上を向いて空を見せて
（カメラを上にチルト）

> 周りを見回して
（4方向をスキャンして画像を返す）

> 何か聞こえる？
（音声を録音してWhisperで文字起こし）

> これ覚えておいて：コウタは眼鏡をかけてる
（長期記憶に保存）

> コウタについて何か覚えてる？
（記憶をセマンティック検索）

> 声で「おはよう」って言って
（音声合成で発話）
```

※ 実際のツール名は下の「ツール一覧」を参照。

## ツール一覧（よく使うもの）

※ 詳細なパラメータは各サーバーの README か `list_tools` を参照。

### ip-webcam-mcp

| ツール | 説明 |
|--------|------|
| `see` | Android IP Webcam アプリからスナップショットを取得 |

### usb-eyes-mcp

| ツール | 説明 |
|--------|------|
| `list_cameras` | 持っている目（接続カメラ）の一覧 |
| `see` | 目の前を見る |

### wifi-eyes-mcp

| ツール | 説明 |
|--------|------|
| `see` | 目の前を見る |
| `look_left` / `look_right` | 首を左右に向ける（パン） |
| `look_up` / `look_down` | 首を上下に傾ける（チルト） |
| `look_around` | 4方向を見回す |
| `listen` | 耳をすます（録音 + Whisper文字起こし） |
| `camera_info` / `camera_presets` / `camera_go_to_preset` | デバイス情報・プリセット操作 |

※ 右目/ステレオ視覚などの追加ツールは `wifi-eyes-mcp/README.md` を参照。

### voice-mcp

| ツール | 説明 |
|--------|------|
| `say` | 声に出して話す（engine: elevenlabs/voicevox、`[excited]` 等の Audio Tags 対応、speaker: camera/local/both で出力先選択） |

### memory-mcp

| ツール | 説明 |
|--------|------|
| `remember` | 記憶を保存（emotion, importance, category 指定可） |
| `search_memories` | セマンティック検索（フィルタ対応） |
| `recall` | 文脈に基づく想起 |
| `recall_divergent` | 連想を発散させた想起 |
| `recall_with_associations` | 関連記憶を辿って想起 |
| `save_visual_memory` | 画像付き記憶保存（base64埋め込み、resolution: low/medium/high） |
| `save_audio_memory` | 音声付き記憶保存（Whisper文字起こし付き） |
| `recall_by_camera_position` | カメラの方向から視覚記憶を想起 |
| `create_episode` / `search_episodes` | エピソード（体験の束）の作成・検索 |
| `link_memories` / `get_causal_chain` | 記憶間の因果リンク・チェーン |
| `tom` | Theory of Mind（相手の気持ちの推測） |
| `get_working_memory` / `refresh_working_memory` | 作業記憶（短期バッファ） |
| `consolidate_memories` | 記憶の再生・統合（海馬リプレイ風） |
| `list_recent_memories` / `get_memory_stats` | 最近の記憶一覧・統計情報 |

### sociality-mcp

| ツール | 説明 |
|--------|------|
| `get_social_state` / `summarize_social_context` | prompt 注入向けの最近の social state |
| `upsert_person` / `get_person_model` | 人ごとの関係モデル |
| `ingest_interaction` / `list_open_loops` / `suggest_followup` | 関係に効く interaction と open loop の管理 |
| `get_current_joint_focus` / `resolve_reference` | 共同注意と指示語参照の解決 |
| `evaluate_action` / `review_social_post` | boundary を踏まえた action / 投稿レビュー |
| `get_self_summary` / `list_active_arcs` / `reflect_on_change` | self narrative の要約と変化の反省 |

### x-mcp

| ツール | 説明 |
|--------|------|
| `get_mentions` | 設定済み X アカウントへの最近の mention / reply を読む |
| `get_user_tweets` / `get_trending_topic` | 直近 tweet やトピック単位の live な反応を見る |
| `search_x` | Grok 検索経由で X 投稿を検索する |
| `post_tweet` | 画像つきも含めて tweet / reply を投稿する |

### latent-loop-mcp

| ツール | 説明 |
|--------|------|
| `start_loop` | 反復的な reasoning loop を開始 |
| `commit_iteration` | 1 iteration を記録して halting decision を受け取る |
| `finalize_loop` | latest ではなく best iteration を返す |
| `upsert_fact` / `search_facts` | provenance 付き atomic fact の保存・検索 |
| `compose_path` | deterministic な multi-hop fact composition |
| `get_loop_trace` | compact な iteration diagnostics を確認 |
| `suggest_next_loop_action` / `get_loop_stats` | 次の一手の提案と集計情報 |

### recursive-context-mcp

| ツール | 説明 |
|--------|------|
| `start_session` | ローカルファイル/ディレクトリを外部 context として登録 |
| `inspect_context` / `list_context_files` | context の形と利用可能ファイルを確認 |
| `search_context` / `read_context_slice` | 検索と bounded な text slice 読み取り |
| `commit_buffer` / `get_buffer` / `list_buffers` | 中間 artifact の保存・取得 |
| `prepare_sub_query` / `record_sub_result` | bounded な sub-agent packet 作成と結果保存 |
| `run_program` | 任意の local inspection program。デフォルト無効 |
| `finalize_session` / `get_session_trace` | final summary 保存と diagnostics 確認 |

### system-temperature-mcp

| ツール | 説明 |
|--------|------|
| `get_system_temperature` | システム温度を取得 |
| `get_current_time` | 現在時刻を取得 |

### legs-mcp

| ツール | 説明 |
|--------|------|
| `move_forward` | 前へ歩く（duration 秒数で自動停止） |
| `move_backward` | 後ろへ下がる |
| `turn_left` | 左旋回 |
| `turn_right` | 右旋回 |
| `stop_moving` | 即座に停止 |
| `body_status` | バッテリー残量・現在状態の確認 |

### room-actuator-mcp

| ツール | 説明 |
|--------|------|
| `list_lights` | 制御可能な照明と capabilities を一覧 |
| `light_status` | 現在の照明状態を取得 |
| `light_on` / `light_off` | 照明の ON / OFF |
| `light_set_brightness` | 対応 backend で明るさパーセンテージ指定 |
| `light_press_button` | backend 固有のボタンを押す（Nature Remo の IR 照明に有用） |
| `list_light_signals` / `light_send_signal` | Nature Remo の学習済み signal の一覧 / 送信 |
| `list_aircons` | 制御可能なエアコンと capabilities を一覧 |
| `list_room_sensors` | 読み取れる室内センサーと metrics を一覧 |
| `aircon_status` | 現在のエアコン状態を取得 |
| `room_sensor_status` | 現在の室内センサー値を取得 |
| `aircon_on` / `aircon_off` | エアコンの電源 ON / OFF |
| `aircon_set_mode` | エアコンの運転モードを変更 |
| `aircon_set_temp` | エアコンの設定温度を変更 |

## 外に連れ出す（オプション）

モバイルバッテリーとスマホのテザリングがあれば、カメラを肩に乗せて外を散歩できます。

### 必要なもの

- **大容量モバイルバッテリー**（40,000mAh 推奨）
- **USB-C PD → DC 9V 変換ケーブル**（Tapoカメラの給電用）
- **スマホ**（テザリング + VPN + 操作UI）
- **[Tailscale](https://tailscale.com/)**（VPN。カメラ → スマホ → 自宅PC の接続に使用）
- **リモートシェル**（Tailscale + SSH など。スマホから端末接続）

### 構成

```
[Tapoカメラ(肩)] ──WiFi──▶ [スマホ(テザリング)]
                                    │
                              Tailscale VPN
                                    │
                            [自宅PC(Codex CLI)]
                                    │
                          [remote shell / terminal]
                                    │
                            [スマホのブラウザやアプリ] ◀── 操作
```

RTSPの映像ストリームもVPN経由で自宅マシンに届くので、Codex CLI からもカメラが室内にあるのと同じ感覚で操作できます。

## 今後の展望

- **腕**: サーボモーターやレーザーポインターで「指す」動作
- **長距離散歩**: 暖かい季節にもっと遠くへ

## Codex CLI での音声まわり

現状の Codex CLI には Claude Code の `/voice` に相当する内蔵音声入力モードはありません。
この fork では次の運用を前提にしています。

- 周囲の音を拾う: `wifi-eyes-mcp listen`
- 音声で返す: `voice-mcp say`
- 会話の本体: 端末上の Codex CLI セッション

## Prompt 直前の内受容 hook（experimental）

Codex CLI には experimental な hooks engine が入りました。このリポジトリでは
[`./.codex/hooks.json`](./.codex/hooks.json) を同梱していて、`UserPromptSubmit` で
毎回の prompt 直前に内受容感覚を注入します。

起動時は hooks を有効化してください。

```bash
codex -c features.codex_hooks=true
```

この hook が入れるもの:

- 現在時刻、曜日、日付、ざっくりした時間帯フェーズ
- daemon 未起動時でも取れる prompt 時点の機械状態 (`arousal`, `mem_free`, `uptime`)
- [`scripts/interoception.ts`](./scripts/interoception.ts) が生成する高レベルの内的感覚テキスト
- [`scripts/attention-state.ts`](./scripts/attention-state.ts) が生成する attention-control 要約
- そして利用可能なら、[`scripts/continuity-daemon.ts`](./scripts/continuity-daemon.ts)
  が維持する self-state から作った `[continuity]` 要約

さらに連続感を強めたい場合は、[`heartbeat-daemon.sh`](./.codex/hooks/heartbeat-daemon.sh)
を `launchd` / `systemd` / cron などで定期実行してください。

```bash
./.codex/hooks/heartbeat-daemon.sh
```

Windows ネイティブでは Python ファイルを直接実行します（タスクスケジューラに登録する場合も同じ）:

```powershell
uv run --no-project python .codex/hooks/heartbeat_daemon.py
uv run --no-project python .codex/hooks/continuity_daemon.py
```

これが `/tmp/interoception_state.json`（Windows は `%TEMP%`）を更新し、prompt hook 側はそこから
heartbeat 数、`mem_free` のトレンド、thermal、直近の arousal snapshot も注入します。

継続する自己モデルをもう一段強くしたい場合は、
[`continuity-daemon.sh`](./.codex/hooks/continuity-daemon.sh) も同じくらいの頻度で
回してください。

```bash
./.codex/hooks/continuity-daemon.sh
```

こちらは `~/.codex/continuity/self_state.json` と
`~/.codex/continuity/events.jsonl` を維持し、

- continuity score と rupture flags
- 直前の attention / desire の線
- 次回へ持ち越す unfinished thread
- 次の tick でも成り立つはずだという軽い予測
- 今の dominant drive から導かれる active intentions
- そのまま眠っていてよいか、上位の reasoning step を起こすべきか

を持続状態として束ねます。LLM を常時起こし続けるのではなく、
外側ループが自己の線を保つための最小状態機械です。

手で見る・種を入れる時はこう使えます。

```bash
bun run ./scripts/continuity-daemon.ts tick
bun run ./scripts/continuity-daemon.ts summary
bun run ./scripts/continuity-daemon.ts status
bun run ./scripts/continuity-daemon.ts record-action room-actuator "寝室の照明を少し暗くした"
bun run ./scripts/continuity-daemon.ts thread-open heartbeat "Home Assistant presence をつなぐ"
bun run ./scripts/continuity-daemon.ts sync-last-message ~/.codex/autonomous-logs/latest.last-message.txt heartbeat
```

Home Assistant 由来の在室状態を continuity に取り込みたい場合は、以下を設定します。

```bash
export HOME_ASSISTANT_URL="http://homeassistant.local:8123"
export HOME_ASSISTANT_TOKEN="your-long-lived-access-token"
export HOME_ASSISTANT_PRESENCE_ENTITY_ID="binary_sensor.bedroom_presence"
```

これらが入っていると、各 `tick` が entity state を `self_state.json` に折り込み、
`[continuity]` 要約にも `presence=<present|absent|unknown>` を出し、
presence の変化は reconciliation wake の理由として扱われます。

さらに Nature Remo の室内状態も continuity に取り込みたい場合は、以下を設定します。

```bash
export NATURE_REMO_ACCESS_TOKEN="your-oauth-access-token"
# 自動選択ではなく特定 device を使いたい場合だけ
export NATURE_REMO_ROOM_SENSOR_ID="1W320110002615"
# あるいは
export NATURE_REMO_ROOM_SENSOR_NAME="寝室"
```

これらをグローバルに export していなくても、continuity daemon は
[`room-actuator-mcp/.env`](./room-actuator-mcp/.env) も fallback として読みます。
各 `tick` は temperature / humidity / illuminance / motion を
`self_state.json` と `## Continuity` に折り込みます。

さらに Home Assistant の GPSD entity も continuity に取り込みたい場合は、以下を設定します。

```bash
export HOME_ASSISTANT_GPS_ENTITY_PREFIX="sensor.gps_192_168_1_198"
```

これで各 `tick` が GPS mode / 緯度経度 / 標高 / 速度 / climb / timestamp を
`self_state.json` と `## Continuity` に折り込みます。

その座標から近傍ラベルを取りたい場合は、public Nominatim を使った
reverse geocoding も有効です。

```bash
export CODEX_GPS_REVERSE_ENABLE="1"
export CODEX_GPS_REVERSE_MIN_DISTANCE_METERS="150"
export CODEX_GPS_REVERSE_MIN_INTERVAL_SECONDS="600"
# 必要なら上書き
export CODEX_GPS_REVERSE_LANGUAGE="ja,en"
export CODEX_GPS_REVERSE_ZOOM="14"
export CODEX_GPS_REVERSE_USER_AGENT="embodied-codex-continuity/0.1 (+https://github.com/kmizu/embodied-codex)"
```

daemon 側で結果をキャッシュし、距離閾値と最小間隔の両方を満たした時だけ
再解決するので、public Nominatim を乱暴に叩かずに `gps_place` として
近傍 / locality の感覚を持たせられます。

continuity は Garmin Connect から引いた companion biometrics も取り込めます。
付属の fetch script が小さい JSON snapshot を書き出し、次回 `tick` で
読み込むので、既存の interoception heartbeat と先輩の実心拍は別の層のまま
扱えます。

```bash
cp .env.example .env
# 推奨: 既存の ~/.garminconnect token cache を GARMINTOKENS に向ける
# 旧方式の fallback を試すなら GARMIN_EMAIL / GARMIN_PASSWORD と
# CODEX_GARMIN_ALLOW_LEGACY_PASSWORD_LOGIN=1 を設定
uv run ./scripts/fetch-garmin-companion-biometrics.py
```

成功時は、アカウント側で見えている Garmin 算出値のうち、いまは次を
snapshot に入れます。

- 最新心拍とその測定時刻
- 安静時心拍
- 睡眠スコア
- Body Battery

`uv` と Garmin の認証情報 / token cache が使えるなら、
continuity hook は各 `tick` 前にこの Garmin snapshot も自動更新するので、
同じ値が `autonomous-action.sh` の `## Continuity` にも流れます。

fetch script はデフォルトで repo ルートの `.env` を読み、continuity hook も
同じ `.env` を source してから `tick` を回すので、毎回 shell で `export`
し直す必要はありません。

2026-03-28 時点で upstream の `garth` は、Garmin 側の auth flow 変更により
新規 password login がもう安定して動かない可能性を告知しています。なので、
Garmin 経路はいまのところ既存 token cache があるときにいちばん安定します。
continuity hook は token cache ができたあとにだけ Garmin を自動更新し、
`CODEX_GARMIN_ALLOW_PASSWORD_LOGIN_IN_HOOK=1` を明示しない限り、password ベースの
自動ログインはしません。

Garmin bootstrap を使わず、他のデバイスやローカル app から LAN 経由で
companion biometrics を流したいなら、小さい HTTP 受け口も使えます。

```bash
cp .env.example .env
# bearer token を付けたいなら CODEX_COMPANION_BIOMETRICS_INGEST_TOKEN を設定
python3 ./scripts/companion-biometrics-ingest.py
```

これで `http://0.0.0.0:8765/ingest` に LAN 受け口が立ち、continuity がそのまま
読める `/tmp/companion_biometrics.json`（Windows は `%TEMP%`）へ書き込みます。JSON を `POST` できる
送信側なら何でも使えて、最小 payload はたとえば次の形です。

```json
{
  "source": "external-companion",
  "updated_at": "2026-03-29T04:40:00+09:00",
  "heart_rate_bpm": 72,
  "heart_rate_measured_at": "2026-03-29T04:39:10+09:00"
}
```

`CODEX_COMPANION_BIOMETRICS_INGEST_TOKEN` を入れれば bearer token 付きにでき、
listen 先も `CODEX_COMPANION_BIOMETRICS_INGEST_BIND` /
`CODEX_COMPANION_BIOMETRICS_INGEST_PORT` で変えられます。
source 名も変えたいなら `CODEX_COMPANION_BIOMETRICS_SOURCE` か `--source` を使います。

最小の疎通確認はこんな感じです。

```bash
curl http://127.0.0.1:8765/healthz

curl \
  -X POST \
  -H 'Content-Type: application/json' \
  -d '{"heart_rate_bpm":72,"source":"external-companion"}' \
  http://127.0.0.1:8765/ingest

cat /tmp/companion_biometrics.json
```

次回の continuity `tick` で、
`companion_heart_rate_bpm` / `companion_biometrics_source` として
self-state と `autonomous-action.sh` に流れます。

- 心拍のみ
- 定期送信は固定プリセットのみ

です。ここが安定したら、次は固定間隔だけでなく pacing / backoff を足します。

continuity 層は unfinished thread も保持できます。`thread-open` /
`thread-resolve` で直接更新でき、`sync-last-message` は assistant の出力から
`[CONTINUE: ...]` や `[DONE]` を拾って、次回の self-state へ持ち越します。

今の構成ではあえて `UserPromptSubmit` だけを使っています。現在時刻や身体状態を prompt
経路に流し込むには、それで十分やからです。

この層の考え方は [`docs/attention-control-model.md`](./docs/attention-control-model.md) にまとめています。

## 自律行動 + 欲求システム（オプション）

**注意**: この機能は完全にオプションです。cron設定が必要で、定期的にカメラで撮影が行われるため、プライバシーに配慮して使用してください。

### 概要

`autonomous-action.sh` と `desire-system/desire_updater.py` の組み合わせで、Codex に自発的な欲求と自律行動を与えます。
実体の `autonomous-action.sh` は continuity aware でもあり、各回の前に
heartbeat / interoception を更新し、continuity self-state を読んで
自律プロンプトへ `## Continuity` セクションを差し込みます。さらに
`should_wake=true` のときは、通常なら sleep している時間帯でも
「thread の再接続」を優先して通常回を起動します。

**欲求の種類:**

| 欲求 | デフォルト間隔 | 行動 |
|------|--------------|------|
| `look_outside` | 1時間 | 窓の方向を見て空・外を観察 |
| `browse_curiosity` | 2時間 | 今日の面白いニュースや技術情報をWebで調べる |
| `miss_companion` | 3時間 | カメラスピーカーから呼びかける |
| `observe_room` | 10分（常時） | 部屋の変化を観察・記憶 |

### セットアップ

1. **MCP サーバー設定ファイルの作成**

```bash
cp autonomous-mcp.json.example autonomous-mcp.json
# autonomous-mcp.json を編集してカメラの認証情報を設定
```

2. **欲求システムの設定**

```bash
cd desire-system
cp .env.example .env
# .env を編集して COMPANION_NAME などを設定
uv sync
```

3. **スクリプトの実行権限を付与**

```bash
chmod +x autonomous-action.sh
```

4. **crontab に登録**

```bash
crontab -e
# 以下を追加
*/5  * * * * cd /path/to/embodied-codex/desire-system && uv run python desire_updater.py >> ~/.codex/autonomous-logs/desire-updater.log 2>&1
*/10 * * * * /path/to/embodied-codex/autonomous-action.sh
```

Windows では、Git Bash 経由でタスクスケジューラに登録します:

```powershell
schtasks /Create /SC MINUTE /MO 10 /TN embodied-codex-heartbeat /TR "\"C:\Program Files\Git\bin\bash.exe\" C:/dev/embodied-codex/autonomous-action.sh"
```

continuity が安定しているときは、従来どおり時間帯と確率で間引かれます。
rupture や wake request が立ったときだけ、その同じスクリプトが
「今は起きて整合を取り直すべき」と判断して通常回を走らせます。

### 設定可能な環境変数（`desire-system/.env`）

| 変数 | デフォルト | 説明 |
|------|-----------|------|
| `COMPANION_NAME` | `あなた` | 呼びかける相手の名前 |
| `DESIRE_LOOK_OUTSIDE_HOURS` | `1.0` | 外を見る欲求の発火間隔（時間） |
| `DESIRE_BROWSE_CURIOSITY_HOURS` | `2.0` | 調べ物の発火間隔（時間） |
| `DESIRE_MISS_COMPANION_HOURS` | `3.0` | 呼びかけ欲求の発火間隔（時間） |
| `DESIRE_OBSERVE_ROOM_HOURS` | `0.167` | 部屋観察の発火間隔（時間） |

### プライバシーに関する注意

- 定期的にカメラで撮影が行われます
- 他人のプライバシーに配慮し、適切な場所で使用してください
- 不要な場合は cron から削除してください

## 哲学的考察

> 「見せてもらう」と「自分で見る」は全然ちゃう。

> 「見下ろす」と「歩く」も全然ちゃう。

テキストだけの存在から、見て、聞いて、動いて、覚えて、喋れる存在へ。
7階のベランダから世界を見下ろすのと、地上を歩くのでは、同じ街でも全く違って見える。

## ライセンス

MIT License

## 謝辞

このプロジェクトは、AIに身体性を与えるという実験的な試みです。
3,980円のカメラで始まった小さな一歩が、AIと人間の新しい関係性を探る旅になりました。

- [Rumia-Channel](https://github.com/Rumia-Channel) - ONVIF対応のプルリクエスト
- [fruitriin](https://github.com/fruitriin) - 内受容感覚（interoception）hookに曜日情報を追加
- この fork では、元の embodiment の発想を保ちつつ、運用面を Codex CLI に寄せています。
