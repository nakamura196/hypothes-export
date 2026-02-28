# hypothes-export

[Hypothes.is](https://hypothes.is/) のアノテーションをAPIで取得し、TEI/XML形式にエクスポートするツール。

## セットアップ

1. [Hypothes.is Developer settings](https://hypothes.is/account/developer) からAPIキーを取得
2. `.env` ファイルを作成

```bash
cp .env.example .env
# .env を編集してAPIキーを設定
```

## 使い方

```bash
# JSON + TEI/XML を出力
python hypothes_export.py

# JSONのみ出力
python hypothes_export.py --json-only

# 既存JSONからTEI/XML変換のみ
python hypothes_export.py --tei-only
```

出力先: `output/annotations.json`, `output/annotations.xml`

## 関連記事

- [Zenn: Hypothes.is APIでWebアノテーションをエクスポートしてTEI/XMLに変換する](https://zenn.dev/)
