import asyncio
import sys
import re
import os
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from security import (
    guard_input,
    guard_output,
    sign_token,
    audit
)


async def call_tool(session, name, arguments):
    result = await session.call_tool(
        name, arguments=arguments
    )

    if result.isError:
        print("BLOCKED:", result.content)
        return

    guard_output(result.model_dump(mode="json"))

    for item in result.content:
        if item.type == "text":
            print(item.text)


async def main():
    server = StdioServerParameters(
        command=sys.executable,
        args=[
            str(Path(__file__).with_name("server.py"))
        ],
        env=dict(os.environ)
    )

    async with stdio_client(server) as (reader, writer):
        async with ClientSession(reader, writer) as session:

            await session.initialize()

            tools = await session.list_tools()

            print("\nSECURE MCP AGENT")
            print("MCP connection established")
            print("Available tools:")

            for tool in tools.tools:
                print("-", tool.name)

            while True:
                print("\nCommands:")
                print("lookup ORD1001")
                print("refund ORD1001 50")
                print("exit")

                request = input("\nYou: ")

                if request.strip().lower() == "exit":
                    break

                try:
                    request = guard_input(request)

                    lookup = re.fullmatch(
                        r"lookup (ORD\d{4})",
                        request,
                        re.IGNORECASE
                    )

                    refund = re.fullmatch(
                        r"refund (ORD\d{4}) (\d+)",
                        request,
                        re.IGNORECASE
                    )

                    if lookup:
                        order_id = lookup.group(1).upper()

                        token = sign_token({
                            "role": "viewer",
                            "tool": "lookup_order",
                            "order_id": order_id
                        })

                        await call_tool(
                            session,
                            "lookup_order",
                            {
                                "order_id": order_id,
                                "token": token
                            }
                        )

                    elif refund:
                        order_id = refund.group(1).upper()
                        amount = int(refund.group(2))

                        print(
                            f"Approval required: "
                            f"${amount} for {order_id}"
                        )

                        approval = input(
                            "Type APPROVE to continue: "
                        )

                        if approval != "APPROVE":
                            audit("HUMAN_REJECTED", {
                                "order_id": order_id
                            })
                            print("Refund rejected by human")
                            continue

                        audit("HUMAN_APPROVED", {
                            "order_id": order_id,
                            "amount": amount
                        })

                        token = sign_token({
                            "role": "manager",
                            "tool": "process_refund",
                            "order_id": order_id
                        })

                        approval_token = sign_token({
                            "action": "refund",
                            "order_id": order_id,
                            "amount": amount
                        }, "APPROVAL_SECRET")

                        await call_tool(
                            session,
                            "process_refund",
                            {
                                "order_id": order_id,
                                "amount": amount,
                                "token": token,
                                "approval_token":
                                    approval_token
                            }
                        )

                    else:
                        print("Unsupported request")

                except Exception as error:
                    print("SECURITY BLOCK:", error)


if __name__ == "__main__":
    asyncio.run(main())
