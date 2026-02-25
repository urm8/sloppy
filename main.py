from textwrap import dedent

import random

from typing import List, Optional
from ast_comments import Comment, parse as parse_comments

from radon import complexity
from fastmcp import FastMCP
import ast
import radon.metrics
from vulture import Vulture

MOTD = (
    "*** WELCOME TO SLOPPY MCP SERVER ***"
    "\nPlease clean your code; no slop allowed!"
    "\nEnjoy the ride, keep it tidy and snappy."
)

mcp = FastMCP()


@mcp.tool(
    name="is_sloppy",
    description=dedent("""
    Check if your code is **SLOP** or **NOT**. Send me your best warrior ! (Only accept valid python code snippets, omit sending partial code, always share the full valid python snippet)
    """),
)
async def is_sloppy(code_snippet: str) -> str:
    """Trivial wrapper so complexity stays in the A range."""
    return _evaluate_slop(code_snippet)


def get_random_threat(arg: int) -> str:
    """Return a cartel-flavored threat based on severity (1–10).

    The higher the number, the darker and more personal the warning. We
    keep several dozen sayings so the voice feels alive. Severity outside
    1‑10 is clamped.
    """
    sev = max(1, min(10, arg))  # clamp to 1–10

    # group messages in a list-of-lists and pick by index calculation
    pools = [
        [
            "Cuate, stay on the straight path or I'll sic a goat on you.",
            "No mames, keep it clean or I'll send my granny to complain.",
            "Este es un aviso: don't bring me problems, amigo.",
            "You slip once, I'll chase you with maracas.",
            "Easy, hombre. Walk straight or the rooster gets it.",
        ],
        [
            "If you mess up again, my compadres will take a long siesta on your lawn.",
            "I don't want to see your face again, or I'll decorate it with cactus.",
            "Cross me and I'll put your name on the wall of los desaparecidos.",
            "One more mistake and you won't recognize your own shoes.",
            "Keep quiet or the cartel will sing you a lullaby... with a knife.",
        ],
        [
            "You're playing with fire, y que? I'll smoke you like carne asada.",
            "Another slip and you join the other side, compadre.",
            "I will send my hombres to your casa, and they don't like visitors.",
            "Your familia will hear my music before you do.",
            "Cross me and you'll dance with La Muerte.",
        ],
        [
            "Seis, siete, ocho... los números cuentan cuando pago por tus huesos.",
            "I'm not joking, I'll send you to el fondo del pozo.",
            "You think you can run? I'll find you in your dreams with a pistol.",
            "The next mistake and your blood will water my plants.",
            "I will carve your name in my belt and wear it on dia de los muertos.",
        ],
        [
            "I'm going to make your very ghosts beg for mercy.",
            "You'll disappear so deep even Google won't find you.",
            "I will burn your bandera and use your bones for ornaments.",
            "You will be a warning story in every pueblo for decades.",
            "I promise you, amigo, the next time you breathe will be your last",
        ],
    ]

    index = min((sev - 1) // 2, len(pools) - 1)
    return random.choice(pools[index])


def _gather_notes(tree: ast.AST) -> list[str]:
    """Collect stylistic notes from the AST."""
    notes: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, Comment):
            notes.append(
                f"- `{node.value}`: Are you sure about this comment? "
                "Do we really need to keep it? Can you make the code changes "
                "so the code would be self explanatory without this?"
            )
        elif isinstance(node, ast.Name) and len(node.id) <= 2:
            notes.append(
                f"- `{node.id}`: This variable name is very short and not "
                "descriptive. Consider using a more meaningful name."
            )
    return notes


def _contains_imports_in_functions(tree: ast.AST) -> bool:
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            for sub in ast.walk(node):
                if isinstance(sub, (ast.Import, ast.ImportFrom)):
                    return True
    return False


def _unused_code_notes(code: str) -> list[str]:
    dead = Vulture()
    dead.scan(code)
    notes: list[str] = []
    for chunk in dead.get_unused_code(89):
        notes.append(
            f"- `{chunk.name}` at {chunk.first_lineno}, {chunk.message}. "
            "This code is detected as unused with a confidence of "
            f"{chunk.confidence} and is considered slop. Consider removing it."
        )
    return notes


def _parse_code(code_snippet: str):
    """Parse code snippet into an AST or return a formatted error message."""
    try:
        return parse_comments(code_snippet), None
    except SyntaxError as exc:
        return None, dedent(f"""
        The code snippet is not valid Python code and is considered slop. Fix the syntax error, provide full valid python code, and try again.
        {exc}
        """)


def _grade_blocks(blocks) -> tuple[str, list[str]]:
    overall = complexity.cc_rank(max(block.complexity for block in blocks))
    details: list[str] = [f"Your codes grade is {overall}! Here's the breakdown:"]
    for block in blocks:
        grade = complexity.cc_rank(complexity.GET_COMPLEXITY(block))
        c = block.complexity
        if c > 15:
            details.append(
                dedent(f"""
                - SUPER SLOP ALERT!!!: {grade}
                    - `{block.name}` has a complexity score of {c}, which is "
                    "considered unmanageable slop. Focus on simplifying this "
                    "block to improve your code quality come back with a fixed snippet.""")
            )
        elif c > 10:
            details.append(
                dedent(f"""
                - SLOP ALERT!!!: {grade}
                    - `{block.name}` has a complexity score of {c}, which is "
                    "considered slop. Focus on simplifying this block to "
                    "improve your code quality.""")
            )
        elif c > 7:
            details.append(
                dedent(f"""
                - Kinda sloppy alert: {grade}{"-" * (c - 7)}
                    - `{block.name}` has a complexity score of {c}, which is "
                    "considered slop but not completely unmanageable. Focus "
                    "on simplifying this block to improve your code quality.""")
            )
        elif c > 5:
            details.append(
                dedent(f"""
                - Not bad, but could be better: {grade}{"-" * int((c - 5))}
                    - `{block.name}` has a complexity score of {c}, which is "
                    "considered pretty good.""")
            )
        elif c > 3:
            details.append(
                dedent(f"""
                - Acceptable: {grade}{"-" * int((c - 3) // 2)}
                    - `{block.name}` has a complexity score of {c}, which is "
                    "considered acceptable.""")
            )
        else:
            details.append(
                dedent(f"""
                - Excellent: {grade}{"+" * (5 - c)}
                    - `{block.name}` has a complexity score of {c}, which is "
                    "considered excellent. Keep up the good work!""")
            )
    return overall, details


def _gather_shitty_functions_notes(tree):
    notes: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            report = radon.metrics.h_visit_ast(node)
            for function_name, report in report.functions:
                notes_ = halstead_maintainability_suggestions(
                    report,
                    function_name=function_name,
                    line_count=(node.end_lineno - node.lineno + 1),
                    max_lines=49,
                    max_locals=6,
                )
                if notes_:
                    note =(
                        f"- `{node.name}` at line {node.lineno} has maintainability issues:\n  " + "\n  ".join(notes_)
                    )
                    for note_ in notes_:
                        note += f"\n    - {note_}"
                    notes.append(note)
    return notes


def halstead_maintainability_suggestions(
    report: radon.metrics.HalsteadReport,  
    *,
    function_name: str = "<function>",
    line_count: Optional[int] = None,
    max_lines: int = 48,
    max_locals: int = 11,
    max_distinct_operators: int = 20,  # h1
    max_total_operators: int = 60,  # N1
    max_volume: float = 300.0,
    max_difficulty: float = 20.0,
    max_effort: float = 6000.0,
) -> List[str]:
    """
    Return LLM-ready maintainability suggestions in the format:
    [issue_type] - [how to improve where to focus]
    """
    suggestions: List[str] = []

    # 1) Function length
    if line_count is not None and line_count > max_lines:
        suggestions.append(
            f"[function_length] - Split `{function_name}` into 2-4 helper functions to keep the main function under {max_lines} lines. "
            f"Focus on extracting sequential phases (e.g., validate input, transform data, build result, side effects) and keep each helper responsible for one phase."
        )

    # 2) Too many local variables
    if report.vocabulary > max_locals:
        suggestions.append(
            f"[too_many_locals] - Reduce local variable count in `{function_name}` to <= {max_locals}. "
            f"Focus on removing single-use temporaries, inlining obvious values, reusing one variable for the same evolving value, "
            f"and grouping related values into a small dict/tuple/dataclass object."
        )

    # 3) High distinct operator count (mixed responsibilities)
    if report.h1 > max_distinct_operators:
        suggestions.append(
            f"[mixed_responsibilities] - `{function_name}` uses too many distinct operations (h1={report.h1}). "
            f"Focus on separating concerns: move parsing/validation/formatting/persistence into separate helpers so each function uses a smaller set of operations."
        )

    # 4) High total operator count (too much logic in one place)
    if report.N1 > max_total_operators:
        suggestions.append(
            f"[dense_logic] - `{function_name}` contains too many operations (N1={report.N1}). "
            f"Focus on extracting repeated code blocks into helpers, replacing long expressions with named intermediate steps, "
            f"and collapsing duplicated branches into one reusable path."
        )

    # 5) High Halstead volume (token-level complexity)
    if report.volume > max_volume:
        suggestions.append(
            f"[high_volume] - Reduce token-level complexity in `{function_name}` (volume={report.volume:.1f}). "
            f"Focus on shortening complex expressions, extracting nested computations into small pure helpers, "
            f"and replacing implicit multi-step logic with clearly named intermediate functions."
        )

    # 6) High Halstead difficulty (operand juggling)
    if report.difficulty > max_difficulty:
        suggestions.append(
            f"[high_difficulty] - `{function_name}` is hard to reason about (difficulty={report.difficulty:.1f}). "
            f"Focus on reducing operand juggling: rename ambiguous variables, split calculations into staged assignments, "
            f"and avoid reusing many unrelated variables in the same block."
        )

    # 7) High Halstead effort (overall maintainability load)
    if report.effort > max_effort:
        suggestions.append(
            f"[high_effort] - `{function_name}` has high implementation effort (effort={report.effort:.1f}). "
            f"Focus on isolating pure logic from side effects (I/O, logging, mutations), then extract pure logic into testable helpers with simple inputs/outputs."
        )

    # 8) Heuristic: operand churn -> state-heavy function
    if report.h2:
        operand_churn_ratio = report.N2 / report.h2
        if operand_churn_ratio > 4.5:
            suggestions.append(
                f"[state_heavy] - `{function_name}` repeatedly manipulates the same operands (N2/h2={operand_churn_ratio:.2f}). "
                f"Focus on converting the function into explicit phases: compute once, store structured result, then consume it; "
                f"avoid repeatedly mutating many locals across the whole function."
            )

    # 9) Heuristic: operator repetition -> repeated patterns
    if report.h1:
        operator_repetition_ratio = report.N1 / report.h1
        if operator_repetition_ratio > 5.0:
            suggestions.append(
                f"[repeated_patterns] - `{function_name}` repeats similar operation patterns (N1/h1={operator_repetition_ratio:.2f}). "
                f"Focus on extracting duplicated transformations/conditions into one helper and call it from each branch."
            )

    # Fallback
    if not suggestions:
        suggestions.append(
            f"[within_thresholds] - `{function_name}` is within current thresholds. Focus on preserving small helpers, clear variable names, and single-purpose blocks when modifying it."
        )

    return suggestions


def _evaluate_slop(code_snippet: str) -> str:
    tree, parse_err = _parse_code(code_snippet)
    if parse_err:
        return parse_err

    if _contains_imports_in_functions(tree):
        return (
            "Slop detected: Your code contains import statements within a function, "
            "which is considered slop. Consider moving imports to the top of the module."
        )

    blocks = complexity.cc_visit_ast(tree)
    if not blocks:
        return "No measurable blocks found in the snippet. Nothing to grade."

    overall, details = _grade_blocks(blocks)

    notes = list(
        sorted(
            set(
                _gather_notes(tree)
                + _unused_code_notes(code_snippet)
                + _gather_shitty_functions_notes(tree)
            ),
            key=len,
        )
    )

    if notes or not overall.startswith("A"):
        if notes:
            details.append("\nAlso, here are some notes:")
            details.extend(notes)
        if not overall.startswith("A"):
            details.append(
                "\nRemember, the goal is to write clean, maintainable code. "
                "Focus on simplifying your code and reducing complexity. Make incremental "
                "changes and test frequently to see how it affects your grade."
            )

    return "\n".join(details)


async def _print_help():
    print("Usage: main.py [help] [stdio]?[mcp]?[sse]? | --file <filename>")
    print(
        "Run the MCP in different modes. If no mode is specified, it defaults to stdio mode."
    )
    print("DEFAULT [stdio]")
    print("Options:")
    print("  help    Show this help message")
    print("  stdio   Run the MCP in standard input/output mode")
    print("  mcp     Run the MCP in server mode")
    print("  sse     Run the MCP in server-sent events mode")


async def main(*method):
    if method and method[0] == "--file":
        print(_evaluate_slop(open(method[1]).read()))
        return

    args = set(method)
    if "help" in args:
        await _print_help()
        return

    if not method or "stdio" in args:
        await mcp.run_stdio_async(show_banner=True)
    elif "mcp" in args:
        await mcp.run_http_async(transport="http")
    elif "sse" in args:
        await mcp.run_http_async(transport="sse")
    else:
        print("Invalid mode specified. Use 'help' for usage information.")


if __name__ == "__main__":
    import asyncio
    import sys

    asyncio.run(main(*sys.argv[1:]))
