from __future__ import annotations

import argparse
import sys
from typing import Any

from .slugify import DEFAULT_SEPARATOR, slugify

_LATE = ('algorithm', 'backend', 'replacement_stage')
_SAME = ('entities', 'decimal', 'hexadecimal', 'max_length', 'word_boundary', 'save_order', 'separator',
         'stopwords', 'lowercase', 'replacements', 'allow_unicode')


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Slug string')
    source = parser.add_argument_group(description='Input')
    source.add_argument('input_string', nargs='*', help='Text to slugify')
    source.add_argument('--stdin', action='store_true', help='Take the text from STDIN')

    def switch(name, text, off=None):
        parser.add_argument(name, action='store_false' if off else 'store_true', default=bool(off), help=text,
                            **({'dest': off} if off else {}))

    switch('--no-entities', 'Do not convert HTML entities to unicode', 'entities')
    switch('--no-decimal', 'Do not convert HTML decimal to unicode', 'decimal')
    switch('--no-hexadecimal', 'Do not convert HTML hexadecimal to unicode', 'hexadecimal')
    parser.add_argument('--max-length', type=int, default=0, help='Output string length, 0 for no limit')
    switch('--word-boundary', 'Truncate to complete word even if length ends up shorter than --max_length')
    switch('--save-order', 'When set and --max_length > 0 return whole words in the initial order')
    parser.add_argument('--separator', type=str, default=DEFAULT_SEPARATOR,
                        help='Separator between words. By default ' + DEFAULT_SEPARATOR)
    parser.add_argument('--stopwords', nargs='+', help='Words to discount')
    parser.add_argument('--regex-pattern', help='Python regex pattern for disallowed characters')
    switch('--no-lowercase', 'Activate case sensitivity', 'lowercase')
    parser.add_argument('--replacements', nargs='+',
                        help='Additional replacement rules e.g. "|->or", "%%->percent".')
    switch('--allow-unicode', 'Allow unicode characters')
    parser.add_argument('--algorithm', choices=('legacy', 'modern'), default=argparse.SUPPRESS,
                        help='Slug algorithm (legacy default; modern explicitly opts into changed output)')
    parser.add_argument('--backend', choices=('auto', 'text-unidecode', 'unidecode', 'anyascii'),
                        default=argparse.SUPPRESS,
                        help='Transliteration backend (auto preserves legacy preference)')
    parser.add_argument('--replacement-stage', choices=('both', 'pre', 'post'), default=argparse.SUPPRESS,
                        help='Apply replacement rules before, after, or both sides of cleanup')

    args = parser.parse_args(argv[1:])
    if args.stdin and args.input_string:
        parser.error('Input strings and --stdin cannot work together')
    if args.replacements:
        if not all('->' in rule for rule in args.replacements):
            parser.error('Replacements must be of the form: ORIGINAL->REPLACED')
        args.replacements = [rule.split('->', 1) for rule in args.replacements]
    args.input_string = sys.stdin.read() if args.stdin else ' '.join(args.input_string)
    return args


def slugify_params(args: argparse.Namespace) -> dict[str, Any]:
    params = {'text': args.input_string, **{name: getattr(args, name) for name in _SAME}}
    params.update((name, getattr(args, name)) for name in _LATE if hasattr(args, name))
    if args.regex_pattern is not None:
        params['regex_pattern'] = args.regex_pattern
    return params


def main(argv: list[str] | None = None) -> None:
    """Run this program."""
    params = slugify_params(parse_args(sys.argv if argv is None else argv))
    try:
        print(slugify(**params))
    except KeyboardInterrupt:
        sys.exit(-1)


if __name__ == '__main__':
    main()
