"""Command line interface for the local inventory example."""
import argparse
import json
import sys

from .shared import InventoryError
from .store import InventoryStore


def main(argv=None):
    parser = argparse.ArgumentParser(description="本地库存管理示例")
    parser.add_argument("--data", required=True, help="库存JSON文件路径")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    add = commands.add_parser("add")
    add.add_argument("sku")
    add.add_argument("--name", required=True)
    add.add_argument("--quantity", required=True, type=int)
    adjust = commands.add_parser("adjust")
    adjust.add_argument("sku")
    adjust.add_argument("--delta", required=True, type=int)
    serve = commands.add_parser("serve")
    serve.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)
    try:
        if args.command == "serve":
            if not 0 <= args.port <= 65535:
                raise InventoryError("INVALID_INPUT", "Port must be between 0 and 65535", 400)
            from .server import make_server
            try:
                server = make_server(args.data, port=args.port)
            except OSError as exc:
                raise InventoryError("SERVER_ERROR", "Could not bind local HTTP server", 500) from exc
            try:
                print(f"Serving inventory on http://127.0.0.1:{server.server_port}", file=sys.stderr, flush=True)
                server.serve_forever()
            except KeyboardInterrupt:
                pass
            finally:
                server.server_close()
            return 0
        store = InventoryStore(args.data)
        if args.command == "list":
            result = {"items": store.list_items()}
        elif args.command == "add":
            result = {"item": store.create_item(args.sku, args.name, args.quantity)}
        else:
            result = {"item": store.adjust_stock(args.sku, args.delta)}
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except InventoryError as exc:
        print(json.dumps(exc.to_dict(), ensure_ascii=False), file=sys.stderr)
        return 2
