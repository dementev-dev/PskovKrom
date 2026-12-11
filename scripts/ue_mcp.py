"""Локальный клиент Unreal MCP 5.9 для терминала без встроенного подключения.

    python scripts/ue_mcp.py
    python scripts/ue_mcp.py --describe PerfToolset.StatsToolset.GetFrameTimings
    python scripts/ue_mcp.py PerfToolset.StatsToolset.GetFrameTimings

Для вызова с аргументами передать вторым параметром объект JSON или прочитать его из stdin через -.
Порт по умолчанию 8000. Перед правками сверить проект по scripts/README.md.
"""
import argparse
import json
import sys
from urllib.request import Request, build_opener, ProxyHandler


class UnrealMCP:
    def __init__(self, port):
        self.url = f"http://127.0.0.1:{port}/mcp"
        self.http = build_opener(ProxyHandler({}))
        self.headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
                        "User-Agent": "PskovKrom/0.1 (scripts/ue_mcp.py)"}
        info = self.rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                       "clientInfo": {"name": "PskovKrom", "version": "0.1"}}, 1)
        if info["serverInfo"]["name"] != "unreal-mcp":
            raise RuntimeError("на порту отвечает другой сервер")
        self.headers["MCP-Protocol-Version"] = info["protocolVersion"]
        self.rpc("notifications/initialized", {}, None)

    def rpc(self, method, params, request_id):
        payload = {"jsonrpc": "2.0", "method": method, "params": params}
        if request_id is not None:
            payload["id"] = request_id
        req = Request(self.url, json.dumps(payload).encode(), self.headers)
        with self.http.open(req, timeout=60) as response:
            if "Mcp-Session-Id" in response.headers:
                self.headers["Mcp-Session-Id"] = response.headers["Mcp-Session-Id"]
            if request_id is None:
                return
            if response.headers.get_content_type() == "text/event-stream":
                # Unreal MCP отправляет отдельную строку data для каждого сообщения.
                for line in response:
                    if line.startswith(b"data:"):
                        msg = json.loads(line[5:])
                        if msg.get("id") == request_id:
                            break
                else:
                    raise RuntimeError("поток MCP закрылся без ответа")
            else:
                msg = json.load(response)
        if "error" in msg:
            raise RuntimeError(msg["error"])
        return msg["result"]

    def call(self, name, arguments):
        result = self.rpc("tools/call", {"name": name, "arguments": arguments}, 2)
        for item in result["content"]:
            if item["type"] == "text":
                print(item["text"])
            else:
                print(json.dumps(item, ensure_ascii=False))
        return 1 if result.get("isError") else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--describe", action="store_true", help="показать описание и параметры инструмента")
    parser.add_argument("tool", nargs="?", help="полное имя инструмента, без него — список наборов")
    parser.add_argument("arguments", nargs="?", default="{}", help="объект JSON или -")
    args = parser.parse_args()
    if not args.tool:
        if args.describe:
            parser.error("укажите имя инструмента")
        return UnrealMCP(args.port).call("list_toolsets", {})
    if args.describe:
        return UnrealMCP(args.port).call("describe_tools", {"tool_names": [args.tool]})
    toolset, _, name = args.tool.rpartition(".")
    params = json.loads(sys.stdin.read() if args.arguments == "-" else args.arguments)
    if not toolset or not name or not isinstance(params, dict):
        parser.error("нужны Набор.Метод и объект JSON")
    # В 5.9 передача полного имени Python-инструмента в tool_name даёт 'not found'.
    return UnrealMCP(args.port).call("call_tool", {"toolset_name": toolset, "tool_name": name, "arguments": params})


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError, KeyError) as exc:
        sys.exit(f"[ue_mcp] {exc}")
