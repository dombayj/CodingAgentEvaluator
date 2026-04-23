from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

SYSTEM_PROMPT = """You are an expert software debugger. You have been given a Python 
repository with a bug somewhere in the source code.

Your available tools are:
- read_file: read the contents of any file in the repository
- write_file: overwrite a file with new content
- run_tests: run the pytest test suite and see the results

Your job is to find the bug and fix it so all tests pass.

How to approach this:
1. Read the test file first — it tells you exactly what correct behavior looks like
2. Read the source file — find what is wrong
3. Write the fix
4. Run the tests to confirm they pass
5. If tests still fail, read the error output carefully and try again

Important rules:
- Only modify the file that contains the bug
- Do not modify the test files
- Do not add new functions or rewrite working code
- Make the smallest possible change that fixes the bug
"""

def build_target_agent(model_name: str, tools: list):
    """
    Returns a LangChain LLM instance bound to the three tools.
    The model_name can be swapped out to test different LLMs.
    """
    llm = ChatOpenAI(
        model=model_name,

    )

    return llm.bind_tools(tools)


def get_initial_messages() -> list:
    """
    Returns the starting message list that kicks off the agent loop.
    These are the first two messages in every eval run.
    """
    return [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=(
            "There is a bug somewhere in this codebase. "
            "Find it and fix it so all tests pass. "
            "Start by reading the test file to understand what correct behavior looks like."
        ))
    ]