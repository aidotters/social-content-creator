---
name: create-blog-post
description: ブログ記事の生成・レビュー・投稿を一括で行うスキル。コンテンツタイプ（weekly-ai-news, paper-review, project-intro等）を指定して記事を作成し、WordPress投稿まで対応。引数なしで起動するとブレストフェーズから開始。
---

# create-blog-post スキル

ブログ記事の生成・レビュー・投稿を一括で行うスキルです。

## コマンド形式

```
/create-blog-post [--type <content_type>] [--topic <topic>] [--url <url>] [--repo <owner/repo>] [--brief <path>]
```

## 引数

| 引数 | 必須 | 説明 |
|------|------|------|
| `--type` | No | コンテンツタイプ（下記参照）。未指定時はブレストフェーズから開始 |
| `--topic` | No | キーワード・トピック |
| `--url` | No | 参照URL |
| `--repo` | No | GitHubリポジトリ（owner/repo形式） |
| `--brief` | No | ブリーフファイルのパス（`docs/briefs/` 配下） |

## フロー分岐

```
--type 指定あり       → 従来フロー（ステップ1〜4）
--brief 指定あり      → ブリーフ読み込み → ステップ1〜4（type/topic等をブリーフから取得）
--type も --brief もなし → ステップ0: ブレスト → 方針確定 → ステップ1〜4
```

- `--type` が指定されていれば、従来通りステップ1（情報収集）から開始する
- `--brief` が指定されていれば、ブリーフファイルを読み込み、記載された `type`・方針・情報ソースを元にステップ1から開始する
- どちらも未指定の場合、ステップ0（ブレスト）から開始し、方針が固まったらステップ1に進む

## コンテンツタイプ

| タイプ | 説明 | 文字数目安 |
|--------|------|-----------|
| `weekly-ai-news` | 週刊AIニュースハイライト | 3,000〜5,000字 |
| `paper-review` | 論文解説 | 5,000〜8,000字 |
| `project-intro` | GitHubプロジェクト紹介・自分の開発の過程や設計の話 | 3,000〜5,000字 |
| `product-intro` | 自社プロダクトの公開・新機能・使い方の案内 | 2,000〜5,000字 |
| `tool-tips` | ツール・Tips紹介 | 3,000〜5,000字 |
| `market-analysis` | AI×株式投資・企業分析 | 3,000〜8,000字 |
| `ml-practice` | AI×データ分析・ML開発 | 3,000〜8,000字 |
| `cv` | 画像認識・コンピュータビジョン | 3,000〜8,000字 |
| `feature` | 特集記事 | 15,000〜20,000字 |

**`product-intro` と `project-intro` の選び方**: 製品の公開・新機能・使い方の案内（利用者に向けた記事）は `product-intro`（サイトでは「プロダクト紹介」）。作る過程・設計の判断・自動化の取り組みなど開発の話は `project-intro`（「プロジェクト紹介」）。迷ったら「読者がその製品を使う人か、作り方に関心がある人か」で決める。

## 実行フロー

### ステップ0: ブレスト（--type 未指定時のみ）

`--type` が指定されていない場合、記事の方向性を決めるブレストフェーズを実行する。

#### 0-1. ネタ出し

トピックが指定されていればそこを起点に、なければ以下をソースにしてネタを広げる。

- **Notion API** でストックしたニュース・論文・Medium記事を検索
  ```bash
  # Google Alertニュース
  uv run python -c "
  import asyncio, json
  from src.collectors.notion_news import NotionNewsCollector
  c = NotionNewsCollector()
  results = asyncio.run(c.collect('${KEYWORD}', days=14))
  for r in results:
      print(json.dumps({'title': r.title, 'url': r.url, 'content': r.content[:200]}, ensure_ascii=False))
  "
  ```
  ```bash
  # Arxiv論文
  uv run python -c "
  import asyncio, json
  from src.collectors.notion_paper import NotionPaperCollector
  c = NotionPaperCollector()
  results = asyncio.run(c.collect('${KEYWORD}', days=14))
  for r in results:
      print(json.dumps({'title': r.title, 'url': r.url, 'content': r.content[:200]}, ensure_ascii=False))
  "
  ```
  ```bash
  # Medium Daily Digest
  uv run python -c "
  import asyncio, json
  from src.collectors.notion_medium import NotionMediumCollector
  c = NotionMediumCollector()
  results = asyncio.run(c.collect('${KEYWORD}', days=14))
  for r in results:
      print(json.dumps({'title': r.title, 'url': r.url, 'content': r.content[:200]}, ensure_ascii=False))
  "
  ```
- **WebSearch** で最新トレンドを調査
- **ユーザーとの対話** で関心領域を掘り下げる

#### 0-2. 切り口の提案

3〜5つの切り口を提案し、ユーザーと壁打ちする。各切り口について以下を提示する:

- **メインタイトル案**（30文字以内目安）
- **サブタイトル案**（補足情報）
- **想定読者**
- **記事タイプ**（content_type）
- **概要**（2〜3文）

ユーザーのフィードバックを受けて絞り込む。必要に応じて提案を修正・追加する。

#### 0-3. 方針の確定

ユーザーが1つを選択、またはカスタマイズしたら、以下を確定する:

- 記事タイプ（content_type）
- メインタイトル（仮、30文字以内目安）
- サブタイトル（仮、補足情報）
- ターゲット読者
- 記事の切り口・主張
- 必要な情報ソース

#### 0-4. ブリーフ保存

確定した方針を `docs/briefs/YYYYMMDD-slug.md` に保存する。

```markdown
---
date: YYYY-MM-DD
type: <content_type>
status: confirmed
---

# ブリーフ: {仮タイトル}

## 方針
- **切り口**: ...
- **ターゲット読者**: ...
- **主張/メッセージ**: ...

## 情報ソース
- ...

## メモ
- ブレスト時の議論ポイント
```

#### 0-5. 記事生成へ

確定した方針でステップ1（情報収集）に進む。ブレストで決まった `--type`, `--topic` 等の情報を引き継ぐ。ブリーフファイルも情報収集時の参照資料として活用する。

### ステップ1: 引数の解析と情報収集

1. **コマンド引数を解析**する
   - `--type`: テンプレート取得に使用（ブレスト経由の場合は確定済み）
   - `--topic`: 記事のテーマとして使用
   - `--url`: URLFetcherCollectorで内容を取得
   - `--repo`: GitHubCollectorでリポジトリ情報を取得
   - `--brief`: ブリーフファイルを読み込み、frontmatterの `type` と本文の方針情報を取得。`--type` や `--topic` が未指定の場合はブリーフの値を使用する

2. **テンプレートを取得**する
   ```bash
   python -c "
   from src.templates import get_template
   import json
   t = get_template('${TYPE}')
   print(json.dumps(t.model_dump(), ensure_ascii=False, default=str))
   "
   ```

3. **タイプに応じた情報収集**を行う
   - `weekly-ai-news`:
     1. **対象期間の算出**: 記事作成日（今日の日付）を基準に、対象週の月曜日〜日曜日を算出する。例: 記事作成日が2026-02-21（金）なら、対象週は2026-02-15（月）〜2026-02-21（日）→ `date_from=2026-02-15`, `date_to=2026-02-22`（before条件のため翌日）
     2. Notion API経由でGoogle Alertニュース取得（`date_from`/`date_to`で明示的に期間指定）
        ```bash
        uv run python -c "
        import asyncio, json
        from src.collectors.notion_news import NotionNewsCollector
        c = NotionNewsCollector()
        results = asyncio.run(c.collect('', date_from='${DATE_FROM}', date_to='${DATE_TO}'))
        for r in results:
            print(json.dumps({'title': r.title, 'url': r.url, 'published_date': r.published_date, 'content': r.content[:200]}, ensure_ascii=False))
        "
        ```
     3. Notion API経由でMedium Daily Digest取得（`date_from`/`date_to`で明示的に期間指定）
        ```bash
        uv run python -c "
        import asyncio, json
        from src.collectors.notion_medium import NotionMediumCollector
        c = NotionMediumCollector()
        results = asyncio.run(c.collect('', date_from='${DATE_FROM}', date_to='${DATE_TO}'))
        for r in results:
            print(json.dumps({'title': r.title, 'url': r.url, 'published_date': r.published_date, 'content': r.content[:200]}, ensure_ascii=False))
        "
        ```
     4. WebSearchで最新AIニュースを検索（**グローバルと日本国内の両方**を検索する）
        - グローバル: `AI news highlights {対象期間} {年}`
        - 日本国内: `日本 AI ニュース {年}年{月}月 第{週}週`
     5. **日本国内ニュースの重点収集**: 収集したNotionデータから日本関連ニュースを明示的に抽出する。以下のキーワードでフィルタリングし、国内ニュースの候補を十分に確保すること:
        - 企業名: ソフトバンク、トヨタ、NTT、NEC、ソニー、富士通、楽天、日立、パナソニック、三菱、サイバーエージェント、Preferred Networks、ABEJA、Sakana AI、みずほ、SMBC、DeNA、メルカリ、KDDI、ドコモ 等
        - 機関名: デジタル庁、経産省、総務省、文科省、NEDO、産総研、東大、理研 等
        - 一般キーワード: 日本、国内、国産、円、政府、閣議、法案 等
     6. **日付バリデーション**: 収集したニュースの `published_date` を確認し、対象期間外（`date_from` 〜 記事作成日）のニュースは記事に含めないこと。対象期間外のニュースが混入していた場合は必ず除外する
     7. **日本ニュース構成比率**（必須ルール）:
        - 主要ニュース（8〜10件）のうち、**最低3割（3件以上）、最大7割（7件以下）は日本国内のニュース**を含めること
        - 日本企業の海外展開や、海外企業の日本市場に関するニュースも「日本関連」としてカウントする
        - 業界動向・トレンドのセクションでも、日本国内の動向に1テーマ以上を割くこと
        - 日本のニュースが少ない週でも、最低3件は確保する。Notionデータに不足がある場合はWebSearchで `日本 AI {キーワード} {年}年{月}月` を追加検索して補う
     8. **ソース選定基準**（情報の信頼性を担保するため、以下を厳守する）:
        - **一次情報を優先**: 当事者（企業・研究機関・開発者本人）による公式発表・プレスリリース・公式ブログを最優先で採用する
        - **信頼できるメディアのみ許可**: 大手ニュースメディア（日経、WSJ等）、専門テックメディア（Impress、TechCrunch、The Verge等）、学術機関の発表に限定する
        - **個人ブログは不可**: 個人が運営するブログ・個人サイトの記事はソースとして使用しない。ニュースの存在を知るきっかけが個人ブログであっても、必ず原典（公式発表や信頼できるメディアの報道）を探してそちらを参考リンクとする
        - **判断に迷う場合**: ドメインや運営元が不明確なサイトは避け、より信頼性の高い代替ソースを探す
   - `paper-review`:
     1. `--url` が指定されていればURLの内容を取得
     2. Notion API経由でArxiv論文データベースを検索
        ```bash
        uv run python -c "
        import asyncio, json
        from src.collectors.notion_paper import NotionPaperCollector
        c = NotionPaperCollector()
        results = asyncio.run(c.collect('${KEYWORD}', days=14))
        for r in results:
            print(json.dumps({'title': r.title, 'url': r.url, 'content': r.content[:200]}, ensure_ascii=False))
        "
        ```
     3. WebSearchで論文の関連情報・解説・引用状況を検索
   - `project-intro`:
     1. `--repo` のGitHub情報を取得
   - その他:
     1. `--topic` に基づいてNotion API経由でニュース・論文・Medium記事を検索（関連トピックがある場合）
        ```bash
        uv run python -c "
        import asyncio, json
        from src.collectors.notion_news import NotionNewsCollector
        from src.collectors.notion_paper import NotionPaperCollector
        from src.collectors.notion_medium import NotionMediumCollector
        async def main():
            for name, C in [('news', NotionNewsCollector), ('paper', NotionPaperCollector), ('medium', NotionMediumCollector)]:
                c = C()
                results = await c.collect('${TOPIC}', days=14)
                for r in results[:10]:
                    print(json.dumps({'source': name, 'title': r.title, 'url': r.url}, ensure_ascii=False))
        asyncio.run(main())
        "
        ```
     2. `--topic` に基づいてWebSearchで情報収集
     3. `--url` があれば内容を取得

### ステップ2: 記事の生成

1. **プロンプトコンテキストを構築**する
   ```bash
   python -c "
   from src.generators.blog_post import BlogPostGenerator
   from src.templates import get_template
   gen = BlogPostGenerator()
   template = get_template('${TYPE}')
   context = gen.build_prompt_context(template, topic='${TOPIC}')
   print(context)
   "
   ```

2. **記事本文を生成**する（Claude自身が生成）
   - テンプレートのセクション構成に従う
   - 文体ガイドに従ったです・ます調で記述
   - 収集データを適切に引用・参照
   - 文字数目安を意識して執筆

3. **BlogPostオブジェクトを作成し、ドラフト保存**する
   ```bash
   python -c "
   import asyncio
   from src.generators.blog_post import BlogPostGenerator
   gen = BlogPostGenerator()
   post = asyncio.run(gen.generate(
       content_type='${TYPE}',
       title='${TITLE}',
       content='''${CONTENT}''',
       subtitle='${SUBTITLE}',  # サブタイトル（補足情報、なければNone）
       topic='${TOPIC}',
   ))
   path = asyncio.run(gen.save_draft(post))
   print(f'保存先: {path}')
   "
   ```

### ステップ3: レビューと修正

1. 生成した記事を**ユーザーに表示**する
2. ユーザーに**修正ポイントを確認**する
3. 必要に応じて記事を**修正・再保存**する
4. **アイキャッチ画像の方針を確認**する
   - **デフォルトは自動生成**: ステップ4の投稿時に、`build_featured_image_prompt()` が組み立てたプロンプトで `GeminiImageGenerator` がアイキャッチを自動生成し、WordPressにアップロード→アイキャッチ設定まで一括実行する
   - ユーザーが**画像不要**と明示した場合のみ、自動生成をスキップする
   - 既存画像を使いたい場合は、画像パスを控えておきステップ4で `featured_image_path` に渡す
   - 個別に画像を試したい場合は `/generate-image` スキルを使用する（詳細は `.claude/skills/generate-image/SKILL.md`）

### ステップ4: WordPress投稿（ユーザーが指示した場合）

1. ユーザーに**投稿ステータスを確認**する（下書き or 公開）
2. カテゴリ・タグを確認
3. **アイキャッチ画像の生成**（デフォルト挙動。「画像不要」の場合はスキップ）
   ```bash
   uv run python -c "
   import asyncio
   from pathlib import Path
   from src.generators.blog_post import BlogPostGenerator
   from src.generators.image import GeminiImageGenerator
   from src.utils.image_prompt import build_featured_image_prompt
   from src.utils.image_retry import generate_with_density
   from src.errors import ImageGenerationError

   gen_post = BlogPostGenerator()
   post = asyncio.run(gen_post.load_draft(Path('${DRAFT_PATH}')))
   prompt = build_featured_image_prompt(
       content_type=post.content_type,
       title=post.title,
       body_excerpt=post.content[:300],
   )
   try:
       gen_image = GeminiImageGenerator()
       # 絵が薄いと白地に浮いて見えるので、密度を測って薄ければ引き直す
       image_path, density, attempts = asyncio.run(generate_with_density(
           gen_image, prompt, aspect_ratio='16:9', slug=post.slug,
       ))
       print(f'IMAGE_DENSITY={density:.0%} ATTEMPTS={attempts}')
       print(f'IMAGE_PATH={image_path}')
   except ImageGenerationError as e:
       # 画像生成失敗時は警告ログを出して画像なしで投稿継続
       print(f'WARN: 画像生成失敗のためアイキャッチなしで投稿します: {e}')
       print('IMAGE_PATH=')
   "
   ```
4. **WordPress投稿を実行**
   - `featured_image_path` には上記で取得した画像パス（生成失敗時は `None`）を渡す
   ```bash
   uv run python -c "
   import asyncio
   from pathlib import Path
   from src.publishers.wordpress import WordPressPublisher
   from src.generators.blog_post import BlogPostGenerator
   from src.utils.markdown import read_frontmatter_markdown, write_frontmatter_markdown
   pub = WordPressPublisher()
   gen = BlogPostGenerator()
   post = asyncio.run(gen.load_draft(Path('${DRAFT_PATH}')))
   result = asyncio.run(pub.publish(
       post,
       status='${STATUS}',
       featured_image_path=Path('${IMAGE_PATH}') if '${IMAGE_PATH}' else None,
       featured_image_alt=post.title,
   ))
   if result.success:
       print(f'投稿成功: {result.url}')
       dest = asyncio.run(gen.move_to_published(post, Path('${DRAFT_PATH}')))
       # 移動先ファイルのfrontmatterにwordpress_urlを追記
       metadata, content = read_frontmatter_markdown(dest)
       metadata['wordpress_url'] = result.url
       write_frontmatter_markdown(dest, metadata, content)
       print(f'移動先: {dest}')
   else:
       print(f'投稿失敗: {result.error_message}')
   "
   ```

## 使用例

```
# ブレストから始める（--type なし）
/create-blog-post

# トピックを指定してブレストから始める
/create-blog-post --topic "AIエージェント"

# 週刊AIニュースハイライト（従来フロー）
/create-blog-post --type weekly-ai-news

# 論文解説（従来フロー）
/create-blog-post --type paper-review --url https://arxiv.org/abs/2401.12345

# GitHubプロジェクト紹介（従来フロー）
/create-blog-post --type project-intro --repo langchain-ai/langchain

# トピック指定の記事（従来フロー）
/create-blog-post --type tool-tips --topic "Claude Codeの活用法"

# ブリーフから記事を作成
/create-blog-post --brief docs/briefs/20260216-ai-agent-trends.md
```

## 文体ガイド

- **です・ます調**で統一
- **丁寧かつ親しみやすい**トーンで執筆
- 技術的な内容は**具体例やコード例**を交えて解説
- 読者が「**自分でも試してみよう**」と思えるような記事を目指す
- 著者は「Aidotters」のAIエンジニアとして執筆
- **メインタイトルは30文字以内目安**。補足情報はサブタイトルとして分離する
