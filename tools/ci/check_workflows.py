#!/usr/bin/env python3
"""检查 .github/workflows：upload-artifact 必须写 retention-days；发布到 Release 的文件名必须是 ASCII。

用法：
  python3 tools/ci/check_workflows.py [workflow 目录，默认 .github/workflows]
  python3 tools/ci/check_workflows.py --assets 文件...   # 上传 Release 前检查实际文件名
"""
import re
import sys
from pathlib import Path


def steps(lines):
    """按 `- ` 开头切出每个 step（含其缩进更深的后续行）。"""
    start = None
    for i, line in enumerate(lines):
        m = re.match(r'^(\s*)- ', line)
        if m:
            if start is not None:
                yield start, lines[start:i]
            start, indent = i, len(m.group(1))
        elif start is not None and line.strip() and len(line) - len(line.lstrip()) <= indent:
            yield start, lines[start:i]
            start = None
    if start is not None:
        yield start, lines[start:]


def check(path):
    lines = path.read_text(encoding='utf-8').splitlines()
    problems = []
    for start, block in steps(lines):
        text = '\n'.join(block)
        if re.search(r'uses:\s*actions/upload-artifact@', text) and 'retention-days:' not in text:
            problems.append(f'{path}:{start + 1}: upload-artifact 没写 retention-days（默认保留 90 天，占满 Actions 存储）。加上 `retention-days: 3`；安装包请直接挂到 Release。')
        release = re.search(r'gh release (upload|create)|uses:\s*softprops/action-gh-release@', text)
        if release:
            for offset, line in enumerate(block):
                if not line.lstrip().startswith('#'):
                    if re.search(r'[^\s\'"]*[^\x00-\x7f][^\s\'"]*\.(zip|exe|tar\.gz|deb|7z|msi|AppImage|dmg)\b', line):
                        problems.append(f'{path}:{start + offset + 1}: 发布资产名含非 ASCII 字符。{ASSET_FIX}')
    return problems


ASSET_FIX = 'Release 资产名请用唯一的 ASCII 名（如 Product-1.2.3-win-x64.zip），中文名放在包内或说明里。'


def check_assets(files):
    return [f'{f}: 发布资产名含非 ASCII 字符。{ASSET_FIX}' for f in files if re.search(r'[^\x00-\x7f]', Path(f).name)]


def main():
    if sys.argv[1:2] == ['--assets']:
        problems = check_assets(sys.argv[2:])
        for p in problems:
            print('::error::' + p)
        return 1 if problems else 0
    root = Path(sys.argv[1] if len(sys.argv) > 1 else '.github/workflows')
    problems = [p for f in sorted(root.glob('*.y*ml')) for p in check(f)]
    for p in problems:
        print('::error::' + p)
    print(f'{len(problems)} problem(s) in {root}')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
