"""プロダクト紹介 テンプレート。"""

from src.models.template import ContentTemplate, TemplateSection


def create_template() -> ContentTemplate:
    """自社プロダクトの公開・新機能・使い方を案内するテンプレートを作成する。"""
    return ContentTemplate(
        content_type="product-intro",
        name="プロダクト紹介",
        description="自社プロダクトの公開・新機能・使い方を利用者に案内する記事",
        min_words=2000,
        max_words=5000,
        sections=[
            TemplateSection(
                title="何ができるようになったか",
                description="公開・追加した機能と、利用者にとって何が良くなるかを最初に示す",
            ),
            TemplateSection(
                title="使い方",
                description="画面の操作や設定を手順どおりに、画面の表記のまま説明する",
            ),
            TemplateSection(
                title="使いどころ・例",
                description="具体的な場面や作例で、どう役立つかを見せる",
            ),
            TemplateSection(
                title="注意点・今後",
                description="制約・料金・提供状況など、利用前に知っておくこと",
            ),
            TemplateSection(
                title="まとめ",
                description="要点と、プロダクトのページへの案内",
            ),
        ],
        style_guide="です・ます調。利用者の目線で、何ができて何が良くなるかを先に書く。"
        "画面の表記はプロダクトのとおりに書き、事実（料金・提供状況）を推測で書かない。"
        "作る過程や設計の話が中心なら project-intro（プロジェクト紹介）を使う。"
        "メインタイトルは30文字以内目安。補足情報はサブタイトルとして分離する。",
    )
