#!/usr/bin/env python3
"""
Hypothes.is アノテーション エクスポート & TEI/XML 変換

Usage:
    python hypothes_export.py              # JSON + TEI/XML を出力
    python hypothes_export.py --json-only  # JSONのみ出力
    python hypothes_export.py --tei-only   # 既存JSONからTEI/XML変換のみ
"""

import argparse
import json
import os
import urllib.request
import urllib.parse
from collections import defaultdict
from pathlib import Path
from xml.sax.saxutils import escape

BASE_DIR = Path(__file__).parent
OUTPUT_DIR = BASE_DIR / "output"
API_URL = "https://api.hypothes.is/api"


# --- .env 読み込み ---

def load_env():
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        raise FileNotFoundError(f".env ファイルが見つかりません: {env_path}")
    with open(env_path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ[k.strip()] = v.strip()


# --- API ---

def api_get(endpoint, params=None):
    api_key = os.environ["HYPOTHESIS_API_KEY"]
    url = f"{API_URL}/{endpoint}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url)
    req.add_header("Authorization", f"Bearer {api_key}")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())


def fetch_all_annotations():
    """認証ユーザーの全アノテーションを取得"""
    profile = api_get("profile")
    user = profile["userid"]
    if not user:
        raise RuntimeError("APIキーが正しく認証されていません（userid=null）")
    print(f"User: {user}")

    all_annotations = []
    limit = 200
    offset = 0

    result = api_get("search", {"user": user, "limit": limit, "offset": 0})
    total = result["total"]
    print(f"Total: {total} annotations")

    all_annotations.extend(result["rows"])
    offset += limit

    while offset < total:
        print(f"  Fetching {offset}/{total}...")
        result = api_get("search", {"user": user, "limit": limit, "offset": offset})
        all_annotations.extend(result["rows"])
        offset += limit

    return all_annotations


def export_json(annotations, output_path):
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(annotations, f, ensure_ascii=False, indent=2)
    print(f"Saved JSON: {output_path} ({len(annotations)} annotations)")


# --- TEI/XML 変換 ---

def get_text_quote(annotation):
    for target in annotation.get("target", []):
        for sel in target.get("selector", []):
            if sel.get("type") == "TextQuoteSelector":
                return sel
    return None


def to_tei(annotations, output_path):
    by_uri = defaultdict(list)
    for a in annotations:
        by_uri[a["uri"]].append(a)

    lines = []
    lines.append('<?xml version="1.0" encoding="UTF-8"?>')
    lines.append('<?xml-model href="http://www.tei-c.org/release/xml/tei/custom/schema/relaxng/tei_all.rng"')
    lines.append('  type="application/xml" schematypens="http://relaxng.org/ns/structure/1.0"?>')
    lines.append('<TEI xmlns="http://www.tei-c.org/ns/1.0">')
    lines.append('  <teiHeader>')
    lines.append('    <fileDesc>')
    lines.append('      <titleStmt>')
    lines.append('        <title>Hypothes.is Annotations Export</title>')
    lines.append('      </titleStmt>')
    lines.append('      <publicationStmt>')
    lines.append('        <p>Exported from Hypothes.is API</p>')
    lines.append('      </publicationStmt>')
    lines.append('      <sourceDesc>')

    for i, (uri, anns) in enumerate(by_uri.items()):
        title = anns[0].get("document", {}).get("title", [""])[0]
        lines.append(f'        <bibl xml:id="src-{i}">')
        lines.append(f'          <title>{escape(title)}</title>')
        lines.append(f'          <ref target="{escape(uri)}">{escape(uri)}</ref>')
        lines.append(f'        </bibl>')

    lines.append('      </sourceDesc>')
    lines.append('    </fileDesc>')
    lines.append('  </teiHeader>')
    lines.append('  <text>')
    lines.append('    <body>')

    for i, (uri, anns) in enumerate(by_uri.items()):
        title = anns[0].get("document", {}).get("title", [""])[0]
        lines.append(f'      <div corresp="#src-{i}">')
        lines.append(f'        <head>{escape(title)}</head>')

        for a in sorted(anns, key=lambda x: x["created"]):
            ann_id = a["id"]
            text = a.get("text", "")
            tags = a.get("tags", [])
            quote = get_text_quote(a)

            lines.append(f'        <ab xml:id="ann-{escape(ann_id)}">')

            if quote:
                lines.append(f'          <quote>{escape(quote["exact"])}</quote>')

            if text:
                lines.append(f'          <note type="annotation"')
                lines.append(f'                corresp="{escape(a["links"]["html"])}"')
                lines.append(f'                when="{a["created"]}">')
                lines.append(f'            {escape(text)}')
                lines.append(f'          </note>')

            for tag in tags:
                lines.append(f'          <note type="tag">{escape(tag)}</note>')

            lines.append(f'        </ab>')

        lines.append(f'      </div>')

    lines.append('    </body>')
    lines.append('  </text>')
    lines.append('</TEI>')

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"Saved TEI/XML: {output_path}")


# --- メイン ---

def main():
    parser = argparse.ArgumentParser(description="Hypothes.is annotation exporter")
    parser.add_argument("--json-only", action="store_true", help="JSONのみ出力")
    parser.add_argument("--tei-only", action="store_true", help="既存JSONからTEI/XML変換のみ")
    args = parser.parse_args()

    load_env()
    OUTPUT_DIR.mkdir(exist_ok=True)

    json_path = OUTPUT_DIR / "annotations.json"
    tei_path = OUTPUT_DIR / "annotations.xml"

    if args.tei_only:
        with open(json_path, encoding="utf-8") as f:
            annotations = json.load(f)
        to_tei(annotations, tei_path)
    else:
        annotations = fetch_all_annotations()
        export_json(annotations, json_path)
        if not args.json_only:
            to_tei(annotations, tei_path)


if __name__ == "__main__":
    main()
