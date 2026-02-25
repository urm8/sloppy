from textwrap import dedent
from ast_comments import Comment, parse as parse_comments

from radon import complexity
from fastmcp import FastMCP
import ast
import radon

# message-of-the-day banner displayed when clients connect
# each line is limited to 80 characters as per server MOTD policy
MOTD = (
    "*** WELCOME TO SLOPPY MCP SERVER ***"  # contains SLOPPY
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

def get_random_threat(arg: int) -> str:
    """arg is a severity level from 1 to 10, the higher the more severe the threat."""
    raise NotImplementedError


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

    # from radon import complexity


    blocks = complexity.cc_visit_ast(tree)

    if not blocks:
        return "No measurable blocks found in the snippet. Nothing to grade."

    overall_grade = complexity.cc_rank(sum((complexity.GET_COMPLEXITY(block) for block in blocks), 0.0) / len(blocks))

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
        msg.append(f"Overall the code you gave is a fucking slop, either fix it or {get_random_threat(1)}")


    if notes:
        msg.append("\nAlso, here are some notes:")
        for note in notes:
            msg.append(note)

    return "\n".join(msg)




async def main(*method):
    print(method)
    if method and method[0] == '--file':
        return print(_evaluate_slop(open(method[1]).read()))
    if any('help' in arg for arg in method):
        print("Usage: main.py [help] [stdio]?[mcp]?[sse]? | --file <filename>" )
        print('Run the MCP in different modes. If no mode is specified, it defaults to stdio mode.')
        print("DEFAULT [stdio]")
        print("Options:")
        print("  help    Show this help message")
        print("  stdio   Run the MCP in standard input/output mode")
        print("  mcp     Run the MCP in server mode")
        print("  sse     Run the MCP in server-sent events mode")
    if not method or any('stdio' in arg for arg in method):
        return await mcp.run_stdio_async(show_banner=True)
    elif any('mcp' in arg for arg in method):
        return await mcp.run_http_async(transport='http')
    elif any('sse' in arg for arg in method):
        return await mcp.run_http_async(transport='sse')
    else:
        print("Invalid mode specified. Use 'help' for usage information.")


if __name__ == "__main__":
    import asyncio
    import sys

    asyncio.run(main(*sys.argv[1:]))
