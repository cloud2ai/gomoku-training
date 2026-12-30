"""Independently check the six Gomoku boards and their complete answer sets."""

import argparse
import ast
from itertools import product
from pathlib import Path
import re

CELLS = set(product(range(1, 16), repeat=2))
WINDOWS = [
    line for row, col in CELLS for dr, dc in ((1, 0), (0, 1), (1, 1), (-1, 1))
    if (line := {(row + dr * i, col + dc * i) for i in range(5)}) <= CELLS
]
EXPECTED = (
    ("defend-1", "defend", {(8, 10)}),
    ("defend-2", "defend", {(7, 7)}),
    ("win-1", "win", {(8, 5), (8, 10)}),
    ("win-2", "win", {(6, 10)}),
    ("double-1", "double", {(8, 5), (8, 9)}),
    ("double-2", "double", {(8, 8)}),
)


def read_puzzles(path):
    text = path.read_text(encoding="utf-8")
    declarations = re.findall(r"\bconst\s+puzzles\s*=\s*(\[.*?\])\s*;", text, re.S)
    if len(declarations) != 1:
        raise ValueError("找不到唯一的 puzzles 题库")
    literal = re.sub(r"([\{,]\s*)(id|type|black|white)\s*:", r'\1"\2":', declarations[0])
    return ast.literal_eval(literal)


def positions(entries):
    if not isinstance(entries, list):
        raise ValueError("棋子坐标必须是列表")
    result = set()
    for item in entries:
        if not isinstance(item, list) or len(item) != 2 or any(type(p) is not int for p in item):
            raise ValueError(f"无效坐标 {item!r}")
        cell = tuple(item)
        if cell not in CELLS or cell in result:
            raise ValueError(f"坐标越界或重复 {cell}")
        result.add(cell)
    return result


def wins_now(side, opponent):
    return set().union(*(line - side for line in WINDOWS
                          if not line & opponent and len(line - side) == 1))


def solutions(kind, black, white):
    own_wins = wins_now(black, white)
    white_wins = wins_now(white, black)
    if kind == "win":
        return own_wins
    if kind == "defend":
        if own_wins or not white_wins:
            raise ValueError("防守题必须有白方胜点且黑方不能直接获胜")
        return {p for p in white_wins if not (white_wins - {p})}
    if len(own_wins) > 1:
        raise ValueError("初始盘面已经有双威胁")
    return {
        p for p in CELLS - black - white - own_wins
        if not (white_wins - {p}) and len(wins_now(black | {p}, white)) >= 2
    }


def check(path):
    puzzles = read_puzzles(path)
    if not isinstance(puzzles, list) or len(puzzles) != len(EXPECTED):
        raise ValueError("题库必须包含六道题")
    failures = []
    for number, (puzzle, (identifier, kind, expected)) in enumerate(zip(puzzles, EXPECTED), 1):
        try:
            if not isinstance(puzzle, dict) or puzzle.get("id") != identifier or puzzle.get("type") != kind:
                raise ValueError(f"应为 {identifier} / {kind}")
            black, white = positions(puzzle.get("black")), positions(puzzle.get("white"))
            if black & white or any(line <= black or line <= white for line in WINDOWS):
                raise ValueError("黑白重叠或初始盘面已经成五")
            actual = solutions(kind, black, white)
            if actual != expected:
                raise ValueError(f"预期 {sorted(expected)}，实际 {sorted(actual)}")
            print(f"第 {number} 题 {identifier}：{sorted(actual)}")
        except ValueError as error:
            failures.append(f"第 {number} 题 {identifier}：{error}")
    if failures:
        raise ValueError("\n".join(failures))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("page", type=Path)
    args = parser.parse_args()
    try:
        check(args.page)
    except (OSError, SyntaxError, ValueError) as error:
        parser.exit(1, f"题库检查失败\n{error}\n")
    print(f"通过：六道题，按 {len(WINDOWS)} 条五格线独立核对。")


if __name__ == "__main__":
    main()
