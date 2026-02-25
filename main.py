from textwrap import dedent
from ast_comments import Comment, parse as parse_comments

from radon import complexity
from fastmcp import FastMCP
import ast
import radon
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
    Check if your code is **slop** or **hot**.
    * If you change the function provide the whole function.
    * If you change the class provide the whole class.
    * If you change the module provide the whole module.
    Send me your best warrior !
    """)
)
async def is_sloppy(code_snippet: str) -> str:
    """Trivial wrapper so complexity stays in the A range."""
    return _evaluate_slop(code_snippet)

import random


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
            "Easy, hombre. Walk straight or the rooster gets it."
        ],
        [
            "If you mess up again, my compadres will take a long siesta on your lawn.",
            "I don't want to see your face again, or I'll decorate it with cactus.",
            "Cross me and I'll put your name on the wall of los desaparecidos.",
            "One more mistake and you won't recognize your own shoes.",
            "Keep quiet or the cartel will sing you a lullaby... with a knife."
        ],
        [
            "You're playing with fire, y que? I'll smoke you like carne asada.",
            "Another slip and you join the other side, compadre.",
            "I will send my hombres to your casa, and they don't like visitors.",
            "Your familia will hear my music before you do.",
            "Cross me and you'll dance with La Muerte."
        ],
        [
            "Seis, siete, ocho... los números cuentan cuando pago por tus huesos.",
            "I'm not joking, I'll send you to el fondo del pozo.",
            "You think you can run? I'll find you in your dreams with a pistol.",
            "The next mistake and your blood will water my plants.",
            "I will carve your name in my belt and wear it on dia de los muertos."
        ],
        [
            "I'm going to make your very ghosts beg for mercy.",
            "You'll disappear so deep even Google won't find you.",
            "I will burn your bandera and use your bones for ornaments.",
            "You will be a warning story in every pueblo for decades.",
            "I promise you, amigo, the next time you breathe will be your last"
        ],
    ]

    index = min((sev - 1) // 2, len(pools) - 1)
    return random.choice(pools[index])

def _evaluate_slop(code_snippet: str) -> str:
    try:
        tree = parse_comments(code_snippet)
    except SyntaxError as e:
        return dedent(f"""
        The code snippet is not valid Python code and is considered slop. Fix the syntax error, provide valid code, and try again.
        {e}
        """)

    notes = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef)):
            for subnode in ast.walk(node):
                if isinstance(subnode, (ast.Import, ast.ImportFrom)):
                    return "Slop detected: Your code contains import statements within a function, which is considered slop. Consider moving imports to the top of the module."
        if isinstance(node, Comment):
            notes.append(f"- `{node.value}`: Are you sure about this comment ? Do we really need to keep it ? Can you make the code changes so the code would be self explanatory without this ? ")
        if isinstance(node, ast.Name):
            if len(node.id) <= 2:
                notes.append(f"- `{node.id}`: This variable name is very short and not descriptive. Consider using a more meaningful name to improve code readability.")



    blocks = complexity.cc_visit_ast(tree)
    deadcode = Vulture()
    deadcode.scan(code_snippet)

    for code in deadcode.get_unused_code(89):
        notes.append(f"- `{code.name}` at {code.first_lineno}, {code.message}. This code is detected as unused with a confidence of {code.confidence} and is considered slop. Consider removing it to improve code cleanliness.")



    if not blocks:
        return "No measurable blocks found in the snippet. Nothing to grade."

    overall_grade = complexity.cc_rank(max(block.complexity for block in blocks))
    msg = [f"Your codes grade is {overall_grade}! Here's the breakdown:"]

    targets = {
        ('A', "Excelent, this is definitely not a slop, good job"),
        ('B', "Good job, but you can do better champ"),
        ('C', "Solid \"B\", keep it up, there is a room for improvement here"),
        ('D', "Slop, focus on this blocks to unslop them and come back with your fix"),
        ('F', "This is unmanageable slop, do something about this or (<your family will resign you> (severe threats from 80-90s blockbuster action movies from evil guys))")
    }

    for block in blocks:
        grade = complexity.cc_rank(complexity.GET_COMPLEXITY(block))
        if block.complexity > 15:
            msg.append(
                dedent(f"""
                - SUPER SLOP ALERT!!!: {grade}
                    - `{block.name}` has a complexity score of {block.complexity}, which is considered unmanageable slop. Focus on simplifying this block to improve your code quality come back with a fixed snippet.""")
            )
        if block.complexity > 10:
            msg.append(
                dedent(f"""
                - SLOP ALERT!!!: {grade}
                    - `{block.name}` has a complexity score of {block.complexity}, which is considered slop. Focus on simplifying this block to improve your code quality.""")
            )
        elif block.complexity > 7:
            msg.append(
                dedent(f"""
                - Kinda sloppy alert: {grade}{'-' * ((block.complexity - 7) )}
                    - `{block.name}` has a complexity score of {block.complexity}, which is considered slop but not completely unmanageable. Focus on simplifying this block to improve your code quality.""")
            )
        elif block.complexity > 5:
            msg.append(
                dedent(f"""
                - Not bad, but could be better: {grade}{'-' * int((block.complexity - 5))}
                    - `{block.name}` has a complexity score of {block.complexity}, which is considered pretty good.""")
            )
        elif block.complexity > 3:
            msg.append(
                dedent(f"""
                - Acceptable: {grade}{'-' * int((block.complexity - 3) // 2)}
                    - `{block.name}` has a complexity score of {block.complexity}, which is considered acceptable.""")
            )
        else:
            msg.append(
                dedent(f"""
                - Excellent: {grade}{'+' * (5 - block.complexity)}
                    - `{block.name}` has a complexity score of {block.complexity}, which is considered excellent. Keep up the good work!""")
            )

    if overall_grade == 'A':
        msg.append("Overall, your code is excellent and not considered slop. Great job!")
    elif overall_grade == 'B':
        msg.append("Overall, your code is good but there is room for improvement. Keep working on simplifying your code to avoid slop. Can you make it to the A grade ?")
    elif overall_grade == 'C':
        msg.append("Overall, your code is slop come back with a better version, focus on simplifying your code to improve your grade.")
    elif overall_grade in ('D', 'F'):
        msg.append(f"Don't come until you unslop this fucking slop amigo ! {get_random_threat(random.randint(1, 10))}")


    if notes:
        msg.append("\nAlso, here are some notes:")
        for note in notes:
            msg.append(note)
    
    if overall_grade != 'A':
        msg.append("\nRemember, the goal is to write clean, maintainable code. Focus on simplifying your code and reducing complexity. Make incremental changes and test frequently to see how it affects your grade. You can do it, amigo!")

    return "\n".join(msg)




async def _print_help():
    print("Usage: main.py [help] [stdio]?[mcp]?[sse]? | --file <filename>")
    print('Run the MCP in different modes. If no mode is specified, it defaults to stdio mode.')
    print("DEFAULT [stdio]")
    print("Options:")
    print("  help    Show this help message")
    print("  stdio   Run the MCP in standard input/output mode")
    print("  mcp     Run the MCP in server mode")
    print("  sse     Run the MCP in server-sent events mode")


async def main(*method):
    if method and method[0] == '--file':
        print(_evaluate_slop(open(method[1]).read()))
        return

    args = set(method)
    if 'help' in args:
        await _print_help()
        return

    if not method or 'stdio' in args:
        await mcp.run_stdio_async(show_banner=True)
    elif 'mcp' in args:
        await mcp.run_http_async(transport='http')
    elif 'sse' in args:
        await mcp.run_http_async(transport='sse')
    else:
        print("Invalid mode specified. Use 'help' for usage information.")


if __name__ == "__main__":
    import asyncio
    import sys

    asyncio.run(main(*sys.argv[1:]))
