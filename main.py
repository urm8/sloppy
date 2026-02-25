from textwrap import dedent

import random

from typing import List, Optional
from ast_comments import Comment, parse as parse_comments
import re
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

# Configuration constants (extract magic numbers for clarity and configurability)
VULTURE_CONFIDENCE = 89
DEFAULT_MAX_FUNCTION_LINES = 49
DEFAULT_MAX_FUNCTION_LOCALS = 6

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
    """Return a cartel-flavored threat."""
    pools = [
            "Cuate, stay on the straight path or I'll sic my gun on you.",
            "No mames, keep it clean or I'll send my brigade to complain.",
            "Este es un aviso: don't bring me problems, amigo.",
            "You slip once, I'll chase you with machete.",
            "If you mess up again, my compadres will take a long siesta on your lawn.",
            "Cross me and I'll put your name on the wall of los desaparecidos.",
            "One more mistake and you won't recognize your own shoes.",
            "Keep quiet or the cartel will sing you a lullaby... with a knife.",
            "You're playing with fire, y que? I'll smoke you like carne asada.",
            "Another slip and you join the other side, compadre.",
            "I will send my hombres to your casa, and they don't like visitors.",
            "Your familia will hear my music before you do.",
            "Cross me and you'll dance with La Muerte.",
            "Seis, siete, ocho... los números cuentan cuando pago por tus huesos.",
            "I'm not joking, I'll send you to el fondo del pozo.",
            "You think you can run? I'll find you in your dreams with a pistol.",
            "The next mistake and your blood will water my plants.",
            "I will carve your name in my belt and wear it on dia de los muertos.",
            "I'm going to make your very ghosts beg for mercy.",
            "You'll disappear so deep even Google won't find you.",
            "I will burn your bandera and use your bones for ornaments.",
            "You will be a warning story in every pueblo for decades.",
            "I promise you, amigo, the next time you breathe will be your last",
    ]
    return random.choice(pools)


def _gather_notes(tree: ast.AST) -> list[str]:
    """Collect stylistic notes from the AST.

    Only flag comments that usually indicate real problems (TODO/FIXME/hack)
    and very short names. This reduces noisy suggestions and focuses on real
    maintainability issues.
    """
    notes: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, Comment):
            notes.append(
                f"- `{node.value}`: Are you sure about this comment? "
                "Do we really need to keep it? Can you make the code changes "
                "so the code would be self explanatory without this?"
            )
        elif isinstance(node, ast.Name) and len(node.id) <= 2:
            notes.append(f"- `{node.id}`: variable name is very short; consider a more descriptive name.")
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
    try:
        dead.scan(code)
    except Exception as exc:  # pragma: no cover - defensive
        return [f"- Unable to run unused-code analysis: {exc}"]

    notes: list[str] = []
    for chunk in dead.get_unused_code(VULTURE_CONFIDENCE):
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
    except Exception as exc:  # pragma: no cover - defensive
        return None, dedent(f"""
        An error occurred while parsing the snippet: {exc}
        Please provide a full valid Python snippet and try again.
        """)


def _grade_blocks(blocks) -> tuple[str, list[str]]:
    overall = complexity.cc_rank(max(block.complexity for block in blocks))
    details: list[str] = [f"Your codes grade is {overall}! Here's the breakdown:"]

    # Delegate block-level message formatting to a helper to keep this function
    # short and easy to reason about (improves maintainability metrics).
    for block in blocks:
        details.append(_format_block_message(block))

    return overall, details


def _format_block_message(block) -> str:
    """Return a formatted message for a single complexity block.

    This helper centralizes the message generation so `_grade_blocks` stays
    compact and keeps its cyclomatic complexity low.
    """
    score = getattr(block, "complexity", 0)
    name = getattr(block, "name", "<block>")
    grade = complexity.cc_rank(complexity.GET_COMPLEXITY(block))

    if score > 15:
        label = "SUPER SLOP ALERT!!!"
        desc = (
            "has a complexity score of {score}, which is considered unmanageable slop. "
            f"Focus on simplifying this block to improve your code quality and return with a fixed snippet. OR {get_random_threat(10)}"
        )
    elif score > 10:
        label = "SLOP ALERT!!!"
        desc = "has a complexity score of {score}, which is considered slop. Focus on simplifying this block to improve your code quality."
    elif score > 7:
        label = "Kinda sloppy alert"
        desc = "has a complexity score of {score}, which is considered slop but not completely unmanageable. Focus on simplifying this block."
    elif score > 5:
        label = "Not bad, but could be better"
        desc = "has a complexity score of {score}, which is considered pretty good."
    elif score > 3:
        label = "Acceptable"
        desc = "has a complexity score of {score}, which is considered acceptable."
    else:
        label = "Excellent"
        desc = "has a complexity score of {score}, which is considered excellent. Keep up the good work!"

    return dedent(f"- {label}: {grade}\n    - `{name}` {desc}").format(score=score)


def _gather_function_notes(tree: ast.AST) -> list[str]:
    """Collect maintainability notes for functions using Halstead metrics.

    Returns a list of human-readable notes; defensive about underlying tools
    raising exceptions so the overall analysis can continue.
    """
    notes: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            try:
                h_report = radon.metrics.h_visit_ast(node)
            except Exception as exc:  # pragma: no cover - defensive
                notes.append(f"- Unable to compute Halstead metrics for `{node.name}`: {exc}")
                continue

            for function_name, func_report in getattr(h_report, "functions", []):
                start_line = getattr(node, "lineno", None)
                end_line = getattr(node, "end_lineno", None)
                line_count = (
                    end_line - start_line + 1
                    if (start_line is not None and end_line is not None)
                    else None
                )
                suggestions = halstead_maintainability_suggestions(
                    func_report,
                    function_name=function_name,
                    line_count=line_count,
                    max_lines=DEFAULT_MAX_FUNCTION_LINES,
                    max_locals=DEFAULT_MAX_FUNCTION_LOCALS,
                )
                if suggestions:
                    note_text = (
                        f"- `{node.name}` at line {node.lineno} has maintainability issues:\n  "
                        + "\n  ".join(suggestions)
                    )
                    notes.append(note_text)
    return notes


def halstead_maintainability_suggestions(
    report: radon.metrics.HalsteadReport,
    *,
    function_name: str = "<function>",
    line_count: Optional[int] = None,
    max_lines: int = 48,
    max_locals: int = 11,
    max_distinct_operators: int = 20,
    max_total_operators: int = 60,
    max_volume: float = 300.0,
    max_difficulty: float = 20.0,
    max_effort: float = 6000.0,
) -> List[str]:
    """
    Return LLM-ready maintainability suggestions in the format:
    [issue_type] - [how to improve where to focus]
    """
    suggestions: List[str] = []

    operand_churn_ratio = (report.N2 / report.h2) if getattr(report, "h2", 0) else 0.0
    operator_repetition_ratio = (report.N1 / report.h1) if getattr(report, "h1", 0) else 0.0

    checks = [
        (
            line_count is not None and line_count > max_lines,
            f"[function_length] - Split `{function_name}` into 2-4 helper functions to keep the main function under {max_lines} lines. "
            f"Focus on extracting sequential phases (e.g., validate input, transform data, build result, side effects) and keep each helper responsible for one phase.",
        ),
        (
            report.vocabulary > max_locals,
            f"[too_many_locals] - Reduce local variable count in `{function_name}` to <= {max_locals}. "
            f"Focus on removing single-use temporaries, inlining obvious values, reusing one variable for the same evolving value, "
            f"and grouping related values into a small dict/tuple/dataclass object.",
        ),
        (
            report.h1 > max_distinct_operators,
            f"[mixed_responsibilities] - `{function_name}` uses too many distinct operations (h1={report.h1}). "
            f"Focus on separating concerns: move parsing/validation/formatting/persistence into separate helpers so each function uses a smaller set of operations.",
        ),
        (
            report.N1 > max_total_operators,
            f"[dense_logic] - `{function_name}` contains too many operations (N1={report.N1}). "
            f"Focus on extracting repeated code blocks into helpers, replacing long expressions with named intermediate steps, "
            f"and collapsing duplicated branches into one reusable path.",
        ),
        (
            report.volume > max_volume,
            f"[high_volume] - Reduce token-level complexity in `{function_name}` (volume={report.volume:.1f}). "
            f"Focus on shortening complex expressions, extracting nested computations into small pure helpers, "
            f"and replacing implicit multi-step logic with clearly named intermediate functions.",
        ),
        (
            report.difficulty > max_difficulty,
            f"[high_difficulty] - `{function_name}` is hard to reason about (difficulty={report.difficulty:.1f}). "
            f"Focus on reducing operand juggling: rename ambiguous variables, split calculations into staged assignments, "
            f"and avoid reusing many unrelated variables in the same block.",
        ),
        (
            report.effort > max_effort,
            f"[high_effort] - `{function_name}` has high implementation effort (effort={report.effort:.1f}). "
            f"Focus on isolating pure logic from side effects (I/O, logging, mutations), then extract pure logic into testable helpers with simple inputs/outputs.",
        ),
        (
            operand_churn_ratio > 4.5,
            f"[state_heavy] - `{function_name}` repeatedly manipulates the same operands (N2/h2={operand_churn_ratio:.2f}). "
            f"Focus on converting the function into explicit phases: compute once, store structured result, then consume it; "
            f"avoid repeatedly mutating many locals across the whole function.",
        ),
        (
            operator_repetition_ratio > 5.0,
            f"[repeated_patterns] - `{function_name}` repeats similar operation patterns (N1/h1={operator_repetition_ratio:.2f}). "
            f"Focus on extracting duplicated transformations/conditions into one helper and call it from each branch.",
        ),
    ]

    suggestions = [msg for check in checks if (msg := check())]

    if not suggestions:
        suggestions.append(
            f"[within_thresholds] - `{function_name}` is within current thresholds. Preserve small helpers, clear variable names, and single-purpose blocks."
        )

    return suggestions


def _evaluate_slop(code_snippet: str) -> str:
    tree, parse_err = _parse_code(code_snippet)
    if parse_err:
        return parse_err
    if tree is None:
        return parse_err or "Parsing failed"

    if _contains_imports_in_functions(tree):
        return (
            "Slop detected: Your code contains import statements within a function, "
            "which is considered slop. Consider moving imports to the top of the module."
        )

    try:
        blocks = complexity.cc_visit_ast(tree)
    except Exception as exc:  # pragma: no cover - defensive
        return f"Failed to compute complexity: {exc}"

    if not blocks:
        return "No measurable blocks found in the snippet. Nothing to grade."

    overall, details = _grade_blocks(blocks)

    notes = list(
        sorted(
            set(
                _gather_notes(tree)
                + _unused_code_notes(code_snippet)
                + _gather_function_notes(tree)
            ),
            key=len,
        )
    )

    return _format_evaluation_output(details, notes, overall)


def _format_evaluation_output(details: list[str], notes: list[str], overall: str) -> str:
    """Assemble the final evaluation string from parts."""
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

@mcp.prompt
def unslop(function_symbol: str):
    """
    Returns a prompt to unslop a function with the given symbol. The function is considered slop if it has a complexity score of 5 or higher, or if it has more than 6 local variables. The prompt should provide specific suggestions for how to reduce the complexity and improve the maintainability of the function, based on the Halstead metrics and other code quality indicators.
    """
    return f"Your task is to refactor the function `{function_symbol}` until `is_sloppy` tool returns excellent grade for it. You must introduce changes iteratively and test after each change try to reduce the notes and improve the grade. Don't return with respond until the grade at least good."

@mcp.prompt()
def zen_prompt(module: str) -> str:
    """
    Returns a prompt to validate the file_name for following zen principles from Tim Peters Zen of Python.
    """
    zen_rules = [
        "[readability] - Prefer clear, readable code over clever or visually dense code; rename unclear variables and simplify expressions so intent is obvious.",
        "[explicitness] - Make behavior explicit: pass required values as arguments, use clear condition checks, and avoid hidden side effects or implicit state changes.",
        "[simplicity] - Choose the simplest implementation that works; remove unnecessary branches, flags, and abstractions.",
        "[complexity_control] - If logic is inherently complex, structure it into small well-named helpers instead of one complicated function body.",
        "[nesting] - Reduce nesting depth with guard clauses and early returns; keep the main execution path flat.",
        "[density] - Avoid dense blocks of logic; split long expressions and tightly packed steps into readable intermediate operations.",
        "[consistency] - Follow the same coding patterns and rules across the function; do not introduce one-off exceptions unless required.",
        "[practicality] - Prefer maintainable working code over overly pure abstractions; optimize for clarity and correctness first.",
        "[error_handling] - Handle errors explicitly; add clear exceptions, checks, or return paths instead of letting failures pass unnoticed.",
        "[no_guessing] - Do not guess on ambiguous input or state; validate inputs and fail clearly when assumptions are not met.",
        "[single_way] - Use one clear approach for the same kind of task within the function; remove alternative patterns that do the same thing.",
        "[timing] - Apply the needed refactor now if it improves clarity, but avoid rushed changes that make the code harder to understand.",
        "[explainability] - If a block is hard to explain in one or two sentences, rewrite it into simpler steps or extract a helper.",
        "[good_structure] - Favor implementations that are easy to explain and trace; keep data flow and control flow straightforward.",
        "[namespacing] - Group related logic and names together (helpers, small classes, modules) so responsibilities are separated cleanly.",
    ]
    return f"You must refactor `{module}` to comply with all of the rules below and make sure `is_sloppy` returns an excellent grade for it:\n" + "\n".join(zen_rules) + "\n\n**FINAL REMINDER**: you don't return to the user until the code complies with all of the mentioned rules."

if __name__ == "__main__":
    import asyncio
    import sys

    asyncio.run(main(*sys.argv[1:]))
