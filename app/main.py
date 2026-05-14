import argparse
import os
from pyexpat.errors import messages
import subprocess
import sys

import json

from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)
    tools= [
               {
                "type": "function",
                "function": {
                    "name": "Read",
                    "description": "Read and return the contents of a file",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "file_path": {
                                "type": "string",
                                "description": "The path to the file to read"
                            }
                        },
                        "required": ["file_path"]
                    }
                 }
               },
               {
                "type": "function",
                "function": {
                    "name": "Write",
                    "description": "Write content to a file",
                    "parameters": {
                    "type": "object",
                    "required": ["file_path", "content"],
                    "properties": {
                        "file_path": {
                        "type": "string",
                        "description": "The path of the file to write to"
                        },
                        "content": {
                        "type": "string",
                        "description": "The content to write to the file"
                        }
                    }
                    }
                }
                },
                {
                "type": "function",
                "function": {
                    "name": "Bash",
                    "description": "Execute a shell command",
                    "parameters": {
                    "type": "object",
                    "required": ["command"],
                    "properties": {
                        "command": {
                        "type": "string",
                        "description": "The command to execute"
                        }
                    }
                    }
                }
                }
        ]
    messages=[{"role": "user", "content": args.p}]
    while True:
        chat = client.chat.completions.create(
            model="anthropic/claude-haiku-4.5",
            messages=messages,
            tools=tools
        )

        message = chat.choices[0].message
        messages.append(
            {
                "role": "assistant",
                "content": message.content,
                "tool_calls": message.tool_calls,
            }
        )

        if not message.tool_calls:
            print(message.content)
            break
        else:
            for tc in message.tool_calls:
                if tc.type == "function" and tc.function.name == "Read":
                    args = json.loads(tc.function.arguments)
                    file_path = args["file_path"]
                    with open(file_path, "r") as f:
                        file_contents = f.read()
                    messages.append({"role": "tool", "tool_call_id": tc.id, "content": file_contents})
                elif tc.type == "function" and tc.function.name == "Write":
                    args = json.loads(tc.function.arguments)
                    file_path = args["file_path"]
                    content = args["content"]
                    with open(file_path, "w") as f:
                        f.write(content)
                    messages.append({"role": "tool", "tool_call_id": tc.id, "content": ""})
                elif tc.type == "function" and tc.function.name == "Bash":
                    args = json.loads(tc.function.arguments)
                    command = args["command"]
                    completed_process = subprocess.run(
                        command,
                        shell=True,
                        capture_output=True,
                        text=True,
                    )
                    result = completed_process.stdout + completed_process.stderr
                    messages.append({"role": "tool", "tool_call_id": tc.id, "content": result})




if __name__ == "__main__":
    main()
