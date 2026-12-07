"""StaticSitePublisherのテスト。"""

import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest

from src.errors import StaticSitePublishError
from src.models.blog_post import BlogPost
from src.publishers.static_site import StaticSitePublisher


@pytest.fixture
def site_repo(tmp_path: Path) -> Path:
    """記事の書き出し先となる空のgitリポジトリ。"""
    repo = tmp_path / "aidotters-website"
    repo.mkdir()
    for args in (
        ["git", "init", "-q"],
        ["git", "config", "user.email", "test@example.com"],
        ["git", "config", "user.name", "test"],
    ):
        subprocess.run(args, cwd=repo, check=True, capture_output=True)
    (repo / "README.md").write_text("test\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-qm", "init"], cwd=repo, check=True, capture_output=True)
    return repo


@pytest.fixture
def remote_repo(tmp_path: Path, site_repo: Path) -> Path:
    """site_repo の push 先となる bare リポジトリ。"""
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True, capture_output=True)
    subprocess.run(
        ["git", "remote", "add", "origin", str(remote)],
        cwd=site_repo,
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "push", "-q", "-u", "origin", "HEAD"],
        cwd=site_repo,
        check=True,
        capture_output=True,
    )
    return remote


@pytest.fixture
def publisher(site_repo: Path) -> StaticSitePublisher:
    return StaticSitePublisher(site_repo=site_repo)


@pytest.fixture
def weekly_post() -> BlogPost:
    return BlogPost(
        title="【2026年8月第1週】週刊AIニュースハイライト",
        subtitle="今週の動向",
        content="## 主要ニュース\n\n本文。",
        content_type="weekly-ai-news",
        slug="202681ai",
        created_at=datetime(2026, 8, 2, 7, 47, tzinfo=UTC),
    )


@pytest.fixture
def paper_post() -> BlogPost:
    return BlogPost(
        title="【論文解説】SkillClaw",
        content="## 概要\n\n本文。",
        content_type="paper-review",
        slug="skillclaw",
        created_at=datetime(2026, 4, 11, tzinfo=UTC),
    )


def test_missing_repo_raises_value_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("AIDOTTERS_SITE_REPO", raising=False)
    monkeypatch.setattr("src.publishers.static_site.load_dotenv", lambda: None)
    with pytest.raises(ValueError, match="AIDOTTERS_SITE_REPO"):
        StaticSitePublisher()


def test_non_git_dir_raises_value_error(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="gitリポジトリではありません"):
        StaticSitePublisher(site_repo=tmp_path)


def test_weekly_slug_uses_publish_date(
    publisher: StaticSitePublisher, weekly_post: BlogPost
) -> None:
    # タイトルの「第N週」表記は過去に重複した実績があるため使わない
    assert publisher.resolve_slug(weekly_post) == "2026-08-02"


def test_weekly_slug_uses_jst_date(publisher: StaticSitePublisher, weekly_post: BlogPost) -> None:
    # UTC の 8/2 22:00 は日本時間では 8/3。日本の夜に書いた記事が前日扱いにならないこと
    weekly_post.created_at = datetime(2026, 8, 2, 22, 0, tzinfo=UTC)
    assert publisher.resolve_slug(weekly_post) == "2026-08-03"


def test_non_weekly_slug_uses_post_slug(
    publisher: StaticSitePublisher, paper_post: BlogPost
) -> None:
    assert publisher.resolve_slug(paper_post) == "skillclaw"


@pytest.mark.parametrize("bad_slug", ["日本語スラグ", "Upper-Case", "with space", "-leading"])
def test_invalid_slug_rejected(
    publisher: StaticSitePublisher, paper_post: BlogPost, bad_slug: str
) -> None:
    paper_post.slug = bad_slug
    with pytest.raises(StaticSitePublishError, match="slug"):
        publisher.resolve_slug(paper_post)


def test_frontmatter_contains_only_schema_keys(
    publisher: StaticSitePublisher, weekly_post: BlogPost
) -> None:
    front = publisher.build_frontmatter(weekly_post, published=True)
    assert "type: 'weekly-ai-news'" in front
    assert "status: 'published'" in front
    # サイト側 zod スキーマが受け付けないキーを出さない（出すとサイトのビルドが落ちる）
    for forbidden in ("slug:", "content_type:", "wordpress_url:", "categories:", "tags:"):
        assert forbidden not in front


def test_frontmatter_escapes_single_quotes(
    publisher: StaticSitePublisher, paper_post: BlogPost
) -> None:
    paper_post.title = "It's a test"
    assert "title: 'It''s a test'" in publisher.build_frontmatter(paper_post, published=False)


async def test_publish_writes_to_type_directory(
    publisher: StaticSitePublisher, weekly_post: BlogPost, site_repo: Path
) -> None:
    result = await publisher.publish(weekly_post, status="publish")

    assert result.success
    assert result.url == "/blog/weekly-ai-news/2026-08-02/"
    written = site_repo / "src/content/blog/weekly-ai-news/2026-08-02.md"
    assert written.exists()
    text = written.read_text(encoding="utf-8")
    assert text.startswith("---\n")
    assert "## 主要ニュース" in text


async def test_publish_draft_sets_draft_status(
    publisher: StaticSitePublisher, paper_post: BlogPost, site_repo: Path
) -> None:
    await publisher.publish(paper_post, status="draft")
    text = (site_repo / "src/content/blog/paper-review/skillclaw.md").read_text(encoding="utf-8")
    assert "status: 'draft'" in text


async def test_publish_commits_file(
    publisher: StaticSitePublisher, weekly_post: BlogPost, site_repo: Path
) -> None:
    await publisher.publish(weekly_post, status="publish")

    log = subprocess.run(
        ["git", "log", "-1", "--pretty=%s"],
        cwd=site_repo,
        check=True,
        capture_output=True,
        text=True,
    )
    assert weekly_post.title in log.stdout
    status = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=site_repo,
        check=True,
        capture_output=True,
        text=True,
    )
    assert status.stdout == ""


async def test_publish_without_commit_leaves_file_untracked(
    publisher: StaticSitePublisher, weekly_post: BlogPost, site_repo: Path
) -> None:
    await publisher.publish(weekly_post, status="publish", commit=False)

    # -uall を付けないと未追跡ディレクトリが "?? src/" にまとめられ、ファイル名が見えない
    status = subprocess.run(
        ["git", "status", "--porcelain", "-uall"],
        cwd=site_repo,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "src/content/blog/weekly-ai-news/2026-08-02.md" in status.stdout


async def test_publish_duplicate_slug_raises(
    publisher: StaticSitePublisher, weekly_post: BlogPost
) -> None:
    await publisher.publish(weekly_post, status="publish")
    with pytest.raises(StaticSitePublishError, match="既に存在"):
        await publisher.publish(weekly_post, status="publish")


async def test_publish_does_not_push_by_default(
    publisher: StaticSitePublisher, weekly_post: BlogPost, remote_repo: Path
) -> None:
    # push した時点でサイトのデプロイが走るため、既定では push しない
    await publisher.publish(weekly_post, status="publish")

    log = subprocess.run(
        ["git", "log", "--oneline"],
        cwd=remote_repo,
        check=True,
        capture_output=True,
        text=True,
    )
    assert weekly_post.title not in log.stdout


async def test_publish_pushes_when_requested(
    publisher: StaticSitePublisher, weekly_post: BlogPost, remote_repo: Path
) -> None:
    await publisher.publish(weekly_post, status="publish", push=True)

    log = subprocess.run(
        ["git", "log", "--oneline"],
        cwd=remote_repo,
        check=True,
        capture_output=True,
        text=True,
    )
    assert weekly_post.title in log.stdout


async def test_publish_overwrite_replaces_content(
    publisher: StaticSitePublisher, weekly_post: BlogPost, site_repo: Path
) -> None:
    await publisher.publish(weekly_post, status="publish")
    weekly_post.content = "## 差し替え後\n\n新しい本文。"
    result = await publisher.publish(weekly_post, status="publish", overwrite=True)

    assert result.success
    text = (site_repo / "src/content/blog/weekly-ai-news/2026-08-02.md").read_text(encoding="utf-8")
    assert "差し替え後" in text


@pytest.fixture
def source_image(tmp_path: Path) -> Path:
    """アイキャッチの元画像（生成器が吐くのと同じ 1344x768 の PNG）。"""
    from PIL import Image

    path = tmp_path / "20260802-232949-202681ai.png"
    Image.new("RGB", (1344, 768), (11, 16, 32)).save(path)
    return path


async def test_publish_attaches_image_next_to_markdown(
    publisher: StaticSitePublisher,
    weekly_post: BlogPost,
    site_repo: Path,
    source_image: Path,
) -> None:
    await publisher.publish(weekly_post, status="publish", featured_image_path=source_image)

    image = site_repo / "src/content/blog/weekly-ai-news/2026-08-02.webp"
    assert image.is_file()
    text = (site_repo / "src/content/blog/weekly-ai-news/2026-08-02.md").read_text(encoding="utf-8")
    # サイト側は image() スキーマで解決するため、記事から見た相対パスであること
    assert "image: './2026-08-02.webp'" in text


async def test_publish_commits_image_with_markdown(
    publisher: StaticSitePublisher,
    weekly_post: BlogPost,
    site_repo: Path,
    source_image: Path,
) -> None:
    """画像がコミットに入らないと、frontmatter だけが指してサイトのビルドが落ちる。"""
    await publisher.publish(weekly_post, status="publish", featured_image_path=source_image)

    status = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=site_repo,
        check=True,
        capture_output=True,
        text=True,
    )
    assert status.stdout == ""


async def test_publish_overwrite_keeps_existing_image(
    publisher: StaticSitePublisher,
    weekly_post: BlogPost,
    site_repo: Path,
    source_image: Path,
) -> None:
    """画像を渡さずに上書き publish しても、既にある画像の参照を落とさない。"""
    await publisher.publish(weekly_post, status="publish", featured_image_path=source_image)
    weekly_post.content = "## 差し替え後\n\n新しい本文。"
    await publisher.publish(weekly_post, status="publish", overwrite=True)

    text = (site_repo / "src/content/blog/weekly-ai-news/2026-08-02.md").read_text(encoding="utf-8")
    assert "image: './2026-08-02.webp'" in text
    assert (site_repo / "src/content/blog/weekly-ai-news/2026-08-02.webp").is_file()


async def test_publish_without_image_omits_key(
    publisher: StaticSitePublisher, paper_post: BlogPost, site_repo: Path
) -> None:
    await publisher.publish(paper_post, status="publish")

    text = (site_repo / "src/content/blog/paper-review/skillclaw.md").read_text(encoding="utf-8")
    assert "image:" not in text


def test_attach_image_missing_file_raises(
    publisher: StaticSitePublisher, weekly_post: BlogPost, tmp_path: Path
) -> None:
    with pytest.raises(StaticSitePublishError):
        publisher.attach_image(weekly_post, tmp_path / "存在しない.png")


NEWS_WEEKLY = "src/content/news/2026-08-weekly-ai-news-2026-08-02.md"


async def test_publish_writes_news_entry(
    publisher: StaticSitePublisher, weekly_post: BlogPost, site_repo: Path
) -> None:
    """公開すると、トップのお知らせ用の項目も同じコミットに入る。"""
    await publisher.publish(weekly_post, status="publish")

    text = (site_repo / NEWS_WEEKLY).read_text(encoding="utf-8")
    assert f"title: '記事「{weekly_post.title}」を公開しました'" in text
    assert "date: 2026-08-02" in text
    assert "products: [aidotters]" in text
    assert "(/blog/weekly-ai-news/2026-08-02/)" in text
    # 題名には「。」を付けない・要約と本文の文は「。」で終える
    title_line = next(line for line in text.splitlines() if line.startswith("title:"))
    assert not title_line.rstrip("'").endswith("。")
    summary_line = next(line for line in text.splitlines() if line.startswith("summary:"))
    assert summary_line.rstrip("'").endswith("。")
    assert "今週の動向。" in text

    status = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=site_repo,
        check=True,
        capture_output=True,
        text=True,
    )
    assert status.stdout == ""


async def test_publish_draft_writes_no_news(
    publisher: StaticSitePublisher, weekly_post: BlogPost, site_repo: Path
) -> None:
    await publisher.publish(weekly_post, status="draft")
    assert not (site_repo / NEWS_WEEKLY).exists()


async def test_publish_news_products_override(
    publisher: StaticSitePublisher, paper_post: BlogPost, site_repo: Path
) -> None:
    await publisher.publish(paper_post, status="publish", news_products=["econ", "aidotters"])

    text = (site_repo / "src/content/news/2026-04-paper-review-skillclaw.md").read_text(
        encoding="utf-8"
    )
    assert "products: [econ, aidotters]" in text
    assert "date: 2026-04-11" in text


async def test_publish_keeps_existing_news(
    publisher: StaticSitePublisher, weekly_post: BlogPost, site_repo: Path
) -> None:
    """手で直したお知らせは、記事を上書き publish しても書き換えない。"""
    path = site_repo / NEWS_WEEKLY
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("手で直した中身\n", encoding="utf-8")

    await publisher.publish(weekly_post, status="publish")
    assert path.read_text(encoding="utf-8") == "手で直した中身\n"


def test_build_news_rejects_empty_products(
    publisher: StaticSitePublisher, weekly_post: BlogPost
) -> None:
    with pytest.raises(StaticSitePublishError):
        publisher.build_news(weekly_post, "/blog/weekly-ai-news/2026-08-02/", [])


def test_news_date_uses_jst(publisher: StaticSitePublisher, paper_post: BlogPost) -> None:
    """UTC の 15 時以降は日本時間で翌日になる。"""
    paper_post.created_at = datetime(2026, 4, 11, 16, 0, tzinfo=UTC)
    text = publisher.build_news(paper_post, "/blog/paper-review/skillclaw/", ["aidotters"])
    assert "date: 2026-04-12" in text
