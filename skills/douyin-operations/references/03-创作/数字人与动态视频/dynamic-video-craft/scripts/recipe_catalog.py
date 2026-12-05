#!/usr/bin/env python3
"""Search the offline link index; never download or execute upstream files."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--library', choices=['shotcraft', 'talkcraft'])
    parser.add_argument('--query', default='')
    parser.add_argument('--id')
    parser.add_argument('--limit', type=int, default=12)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    if args.limit < 1:
        parser.error('--limit must be positive')
    path = Path(__file__).resolve().parents[1] / 'references' / 'recipe-index.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    matches = []
    for card in data['cards']:
        if args.library and card['library'] != args.library:
            continue
        if args.id and card['id'] != args.id:
            continue
        fields = [card['id'], card.get('category', ''), card.get('categoryZh', ''), *card.get('tags', []),
                  card.get('summary', ''), card.get('use', ''), card.get('energy', '')]
        for style in card.get('styles', []):
            fields.extend([style['key'], style.get('label', ''), style.get('summary', '')])
        haystack = ' '.join(fields).casefold()
        if not all(term in haystack for term in args.query.casefold().split()):
            continue
        matches.append(card)
    shown = matches[:args.limit]
    if args.json:
        print(json.dumps({'snapshot': data['snapshot'], 'total': len(matches), 'cards': shown}, ensure_ascii=False, indent=2))
    else:
        print(f'{len(matches)} matches; showing {len(shown)}. Snapshot: {data["snapshot"]}')
        for card in shown:
            print(f'\n[{card["library"]}] {card["id"]} ({card.get("categoryZh") or card.get("category", "")})')
            if card.get('summary'):
                print(f'  What: {card["summary"]}')
            if card.get('use'):
                print(f'  Use when: {card["use"]}')
            if card.get('duration') or card.get('energy'):
                print(f'  Duration/energy: {card.get("duration", "")} | {card.get("energy", "")}')
            print(f'  Card: {card["sourceUrl"]}')
            if card.get('implementationUrl'):
                print(f'  Implementation: {card["implementationUrl"]}')
            for style in card.get('styles', []):
                print(f'  Style: {style["key"]} | Preview: {style.get("previewUrl", "unavailable")}')
            if card.get('previewUrl'):
                print(f'  Preview: {card["previewUrl"]}')
        if not matches:
            print('No match. Try another Chinese or English keyword (all words must match); this index is keyword lookup, not semantic search.')


if __name__ == '__main__':
    main()
